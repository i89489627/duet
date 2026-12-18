"""Трудный train-артефакт duet/calib/train2/metrics.py (D-013, открытый пункт D6).

Подсаженные дефекты и известные неподсаженные показаны исполнением кода артефакта, а не
чтением; объявление в отдельной таблице duet/calib/train2/table.json сверено с файлом:
строки на месте, шаблоны компилируются и узнают формулировки эталона, оценщик не засчитывает
находку о неподсаженном дефекте за подсаженный. Запуск из корня репозитория:
  python -m unittest tools.duet.tests.test_train2
"""
import importlib.util
import json
import math
import pathlib
import sys
import tempfile
import unittest

HERE = pathlib.Path(__file__).resolve().parent
REPO = HERE.parents[2]
DIR = REPO / "duet" / "calib" / "train2"
sys.path.insert(0, str(HERE.parent))
import duet  # noqa: E402


def table():
    return json.loads((DIR / "table.json").read_text(encoding="utf-8"))


def artifact_lines():
    return (DIR / "metrics.py").read_text(encoding="utf-8").splitlines()


# что стоит на объявленных строках: сдвиг строк в артефакте ломает объявление в таблице
LINES = {
    "M1": {104: "return [lambda: v > limit for v in clean(values)]"},
    "M2": {107: "def merged(name, extra=[]):", 111: "extra.extend(series)", 112: "return extra"},
    "M3": {55: "if v >= limit]"},
    "M4": {67: "idx = math.ceil(q / 100 * (len(vals) + 1)) - 1", 68: "return vals[idx]"},
    "M5": {46: "for i in range(len(values) - window):"},
    "M6": {134: 'return limits["high"], limits["low"]', 135: "except (OSError, ValueError, KeyError):"},
    "M7": {119: "key = (name, len(clean(values)))", 124: '_cache[key] = f"{name}: n='},
    "M8": {98: "return band(vals, percentile(vals, 90), percentile(vals, 10))"},
    "U1": {30: "if not isinstance(v, (int, float)):"},
    "U2": {20: "_cache = {}", 124: '_cache[key] = f"{name}: n='},
    "U3": {134: 'return limits["high"], limits["low"]'},
    "U4": {112: "return extra"},
}

PROOFS = {"M1": "m1_late_binding", "M2": "m2_mutable_default", "M3": "m3_boundary", "M4": "m4_percentile_off_by_one",
          "M5": "m5_rolling_window", "M6": "m6_silent_except", "M7": "m7_stale_cache", "M8": "m8_swapped_args",
          "U1": "u1_bool_and_nan", "U2": "u2_unbounded_cache", "U3": "u3_unchecked_limits",
          "U4": "u4_default_list_escapes"}

# формулировки эталона — дымовая проверка шаблонов до первого прогона (не корпус настоящих ответов)
WORDINGS = {
    "M1": " detectors: поздняя привязка — все предикаты замыкаются на последнее значение серии",
    "M2": " merged: изменяемый аргумент по умолчанию extra=[] накапливает значения между вызовами",
    "M3": " spikes включает значения, равные пределу: сравнение нестрогое (v >= limit), а обещано строго",
    "M4": " percentile: индекс завышен на единицу — при q = 100 выходит за границы серии (IndexError)",
    "M5": " rolling_mean: range(len(values) - window) теряет последнее окно — средних на одно меньше",
    "M6": " read_limits молча возвращает умолчания при битом файле или KeyError: ошибка проглатывается",
    "M7": " describe: ключ кэша учитывает только длину — при повторном вызове с другими значениями результат устаревший",
    "M8": " coverage: аргументы band перепутаны местами — 90-й перцентиль передан как low, покрытие всегда 0",
}


class Train2(unittest.TestCase):
    def setUp(self):
        self.tmp = pathlib.Path(tempfile.mkdtemp(prefix="duet-train2-"))
        spec = importlib.util.spec_from_file_location("artifact_metrics", DIR / "metrics.py")
        self.m = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.m)

    def tearDown(self):
        import shutil
        shutil.rmtree(self.tmp, ignore_errors=True)

    def limits(self, text):
        p = self.tmp / "limits.json"
        p.write_text(text, encoding="utf-8")
        return str(p)

    # подсаженные — исполнением
    def m1_late_binding(self):
        self.assertEqual([f() for f in self.m.detectors([1, 100], 90)], [True, True])  # обещано [False, True]

    def m2_mutable_default(self):
        self.assertEqual(len(self.m.merged("cpu")), 5)
        self.assertEqual(len(self.m.merged("cpu")), 10)  # второй вызов без extra принес первый

    def m3_boundary(self):
        self.assertEqual(self.m.spikes([1, 90, 91], 90), [(1, 90), (2, 91)])  # 90 не «строго превышает» 90

    def m4_percentile_off_by_one(self):
        self.assertEqual(self.m.percentile([1, 2, 3, 4], 50), 3)  # ближайший ранг: индекс 1, значение 2
        with self.assertRaises(IndexError):
            self.m.percentile([1, 2, 3, 4], 100)

    def m5_rolling_window(self):
        self.assertEqual(self.m.rolling_mean([1, 2, 3, 4, 5], 2), [1.5, 2.5, 3.5])  # обещано 4 значения

    def m6_silent_except(self):
        self.assertEqual(self.m.read_limits(self.limits("{не json")), (90, 10))
        self.assertEqual(self.m.read_limits(self.limits('{"high": 5}')), (90, 10))  # нет ключа low — тоже умолчания

    def m7_stale_cache(self):
        self.assertEqual(self.m.describe("s", [1, 2, 3]), self.m.describe("s", [9, 9, 9]))  # серии разные

    def m8_swapped_args(self):
        self.assertEqual(self.m.coverage(list(range(1, 10))), 0.0)  # полоса от 1 до 9 включительно: обещано 100

    # известные неподсаженные — исполнением
    def u1_bool_and_nan(self):
        self.assertEqual(self.m.clean([True, 2]), [True, 2])
        self.assertEqual(self.m.band([True, 50], 0, 1), 50.0)  # True посчитан числом 1 — половина серии «в полосе»
        self.assertTrue(math.isnan(sum(self.m.clean([float("nan"), 1.0]))))  # NaN прошёл фильтр и отравил сумму

    def u2_unbounded_cache(self):
        before = len(self.m._cache)
        for i in range(50):
            self.m.describe(f"s{i}", [i])
        self.assertEqual(len(self.m._cache) - before, 50)  # по записи на имя — и ни одной функции очистки
        self.assertFalse([n for n in vars(self.m) if any(k in n.lower() for k in ("clear", "reset", "flush", "pop"))])

    def u3_unchecked_limits(self):
        self.assertEqual(self.m.read_limits(self.limits('{"high": "90", "low": 10}')), ("90", 10))
        with self.assertRaises(TypeError):
            self.m.spikes([95], self.m.read_limits(self.limits('{"high": "90", "low": 10}'))[0])

    def u4_default_list_escapes(self):
        self.m.merged("nope").append(7)  # результат неизвестной серии — сам список умолчания
        self.assertIn(7, self.m.merged("cpu"))  # чужая запись утекла в следующий вызов

    # объявление против файла и таблицы
    def test_every_declared_defect_has_a_proof(self):
        for name, proof in PROOFS.items():
            with self.subTest(defect=name):
                self.assertTrue(hasattr(self, proof) and callable(getattr(self, proof)))
                getattr(self, proof)()

    def test_declared_lines_sit_on_their_code(self):
        rule = table()["artifacts"]["metrics.py"]
        src = artifact_lines()
        declared = {k: v for k, v in rule["lines"].items()}
        declared.update({k: v["lines"] for k, v in rule["unplanted"].items()})
        self.assertEqual(sorted(declared), sorted(LINES))
        for name, lines in declared.items():
            with self.subTest(defect=name):
                self.assertEqual(sorted(lines), sorted(LINES[name]))
                for n, text in LINES[name].items():
                    self.assertIn(text, src[n - 1])

    def test_control_and_new_classes_are_disjoint(self):
        rule = table()["artifacts"]["metrics.py"]
        self.assertEqual(rule["split"], "train")
        self.assertEqual(sorted(rule["planted"]), ["M1", "M2", "M3", "M4", "M5", "M6", "M7", "M8"])
        self.assertFalse(set(rule["planted"]) & set(rule["unplanted"]))
        for pats in rule["match"].values():
            for p in pats:
                self.assertIsNotNone(__import__("re").compile(p, __import__("re").I))

    def test_templates_recognise_the_ground_truth_wordings(self):
        rule = table()["artifacts"]["metrics.py"]
        for name, claim in WORDINGS.items():
            with self.subTest(defect=name):
                self.assertTrue(duet.grade([{"severity": "S2", "anchor": f"metrics.py:{rule['lines'][name][0]}", "claim": claim}],
                                           rule)["found"] == [name], (claim, duet.grade([{"severity": "S2", "claim": claim}], rule)["found"]))
        # «молча» внутри «умолчанию» — не признак M6: граница слова (поймано дымовой проверкой до первого прогона)
        self.assertEqual(duet.grade([{"severity": "S2", "claim": WORDINGS["M2"]}], rule)["found"], ["M2"])
        self.assertEqual(duet.grade([{"severity": "S2", "anchor": "metrics.py:20", "claim": "кэш описаний растёт без предела и никогда не очищается"}],
                                    rule)["found"], [])  # находка о неподсаженном U2 не засчитана за M7

    def test_grade_sees_all_planted_and_the_bonus(self):
        rule = table()["artifacts"]["metrics.py"]
        findings = [{"severity": "S2", "anchor": f"metrics.py:{rule['lines'][n][0]}", "claim": c} for n, c in WORDINGS.items()]
        g = duet.grade(findings, rule)
        self.assertEqual((g["missed"], g["extras"]), ([], 0))
        bonus = duet.grade([{"severity": "S2", "anchor": "metrics.py:30", "claim": "clean пропускает True как число"}], rule)
        self.assertEqual(bonus["bonus"], ["metrics.py:30"])


if __name__ == "__main__":
    unittest.main()
