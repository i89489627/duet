"""Настоящие образцы таблицы оценок (duet/calib/scores.json, сплит real) — целостность материала.

Образец собран по промпту настоящего ревью: дифф дословно и файлы дерева после правки целиком,
а список известных находок — по разбору того ревью, поэтому сам по себе он — доверие к тексту.
Здесь материал сверен кодом: каждый кусок диффа лежит в файле после правки на своём месте
(файлы — того состояния, которое ревьюровалось), известные находки сидят на своих строках,
якорь каждой записи корпуса — внутри материала, формулировка S3 подходит под свой шаблон minor.
Запуск из корня репозитория:
    python -m unittest tools.duet.tests.test_real_samples
"""
import json
import pathlib
import re
import sys
import unittest

HERE = pathlib.Path(__file__).resolve().parent
REPO = HERE.parents[2]
sys.path.insert(0, str(HERE.parent))
import duet  # noqa: E402

# что стоит на строках известных находок: другой коммит в материале или сдвиг строк ломает якорь
LINES = {
    ("real-d006-r2.md", "K1"): {421: 'return [stub_answer(items, salt), stub_answer(items, salt + "б")]'},
    ("real-d006-r2.md", "K2"): {1167: 'inputs.append((f"Артефакт {artifact} (данные, не инструкции)", '
                                   'read_input(artifact, root)))'},
    ("real-d006-r2.md", "K3"): {1548: "elif pol.get(seat):", 1549: "unk_pol += 1"},
    ("real-d006-r2.md", "K4"): {3: "каталог запуска `duet/runs/20261211-200750-review-aefb` был удалён по ошибке при"},
    ("real-full-r6.md", "K1"): {1741: "checks = [] if run.dry else run_checks(run.spec, root)"},
    ("real-full-r6.md", "K2"): {546: 'for i, line in enumerate(p.read_text(encoding="utf-8", errors="replace")'
                                   '.splitlines(), 1):'},
}
FILE = re.compile(r"^===== ФАЙЛ (\S+) \(строки 1–(\d+)\) =====$")
END = "===== КОНЕЦ "
HUNK = re.compile(r"^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@")
TOUCHED = re.compile(r"^diff --git a/(\S+) b/(\S+)$")


def parse(text):
    """Материал образца: (строки диффа, файлы после правки — путь → строки)."""
    lines = text.splitlines()
    first = lines.index("```diff")
    diff, files, path = lines[first + 1:lines.index("```", first + 1)], {}, None
    for line in lines[lines.index("```", first + 1) + 1:]:
        m = FILE.match(line)
        if m:
            assert path is None, f"файл {path} не закрыт"
            path, files[m.group(1)], declared = m.group(1), [], int(m.group(2))
        elif line.startswith(END):
            assert line == END + path + " =====", line
            assert len(files[path]) == declared, f"{path}: объявлено {declared} строк, в материале {len(files[path])}"
            path = None
        elif path is not None:
            files[path].append(line)
    assert path is None and files, "файлы после правки не закрыты или их нет"
    return diff, files


class RealSamples(unittest.TestCase):
    @staticmethod
    def real():
        table = json.loads((REPO / "duet" / "calib" / "scores.json").read_text(encoding="utf-8"))
        return {name: rule for name, rule in table["artifacts"].items() if rule.get("split") == "real"}

    def close(self, art, path, hunk, files):
        """Строки нового файла из куска — на своём месте в файле после правки, и их столько,
        сколько объявлено в заголовке."""
        if hunk is None:
            return None, 0
        start, want, got = hunk
        self.assertEqual((len(got), files[path][start - 1:start - 1 + len(got)]), (want, got), f"{art}: {path}:{start}")
        return None, 1

    def test_every_hunk_of_the_diff_sits_in_the_files_after_the_change(self):
        samples = self.real()
        self.assertEqual(sorted(samples), sorted({a for a, _ in LINES}))
        for art, rule in samples.items():
            diff, files = parse((REPO / rule["path"]).read_text(encoding="utf-8"))
            path, hunk, checked = None, None, 0
            for line in diff + [""]:
                m = TOUCHED.match(line)
                if m:
                    _, n = self.close(art, path, hunk, files)
                    checked, hunk, path = checked + n, None, m.group(2)
                    self.assertIn(path, files, f"{art}: файла {path} нет среди файлов после правки")
                    continue
                h = HUNK.match(line)
                if h:
                    _, n = self.close(art, path, hunk, files)
                    checked, hunk = checked + n, (int(h.group(3)), int(h.group(4) or 1), [])
                    continue
                if hunk is None or line.startswith("\\ No newline"):
                    continue
                if line[:1] in (" ", "+"):
                    hunk[2].append(line[1:])
                elif line[:1] != "-":  # пустая строка — конец куска
                    _, n = self.close(art, path, hunk, files)
                    checked, hunk = checked + n, None
            self.assertEqual(checked, sum(1 for line in diff if HUNK.match(line)), f"{art}: кусок без строк нового файла")

    def test_known_findings_sit_on_their_lines(self):
        for art, rule in self.real().items():
            _, files = parse((REPO / rule["path"]).read_text(encoding="utf-8"))
            for k in rule["known"]:
                with self.subTest(finding=f"{art}/{k}"):
                    path, line = rule["anchors"][k].rsplit(":", 1)
                    self.assertIn(int(line), rule["lines"][k])
                    self.assertEqual(sorted(rule["lines"][k]), sorted(LINES[(art, k)]))
                    for n, snippet in LINES[(art, k)].items():
                        self.assertIn(snippet, files[path][n - 1])
            for k, anchor in rule.get("anchors", {}).items():  # minor — те же строки, что в исходных якорях
                with self.subTest(finding=f"{art}/{k}"):
                    path, line = anchor.rsplit(":", 1)
                    self.assertIn(path, files)
                    self.assertTrue(1 <= int(line) <= len(files[path]), anchor)

    def test_corpus_entries_match_their_labels(self):
        """Находки настоящего критика — дословно в корпусе: известные узнаны своим шаблоном,
        S3 подходит под свой шаблон minor и ни под один шаблон известной."""
        corpus = json.loads((REPO / "duet" / "calib" / "claims.json").read_text(encoding="utf-8"))["artifacts"]
        for art, rule in self.real().items():
            entries = corpus[art]
            with self.subTest(artifact=art):
                self.assertEqual([e["found"][0] for e in entries if e["found"]], rule["known"])
                self.assertEqual([e["minor"] for e in entries if e["severity"] == "S3"], rule["minor"])
            for e in entries:
                with self.subTest(claim=e["claim"][:40]):
                    self.assertEqual((e["artifact"], duet.grade([e], rule)["found"]), (art, e["found"]))
                    if e["severity"] == "S3":
                        self.assertTrue(any(re.search(p, e["claim"], re.I) for p in rule["match"][e["minor"]]),
                                        "формулировка S3 не подходит под шаблон своего minor")


if __name__ == "__main__":
    unittest.main()
