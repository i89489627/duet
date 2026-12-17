"""Охрана секрета (указание владельца 2026-12-15: токены, ключи и секреты не попадают в репозиторий).

Маскировщик дирижёра знает формы секретов; команда `secrets` сканирует индекс, диапазон коммитов
и рабочее дерево, не печатая значений; хуки pre-commit и pre-push блокируют коммит и push.
Похожие на секрет строки в тестах собираются по частям: в исходнике теста не должно быть строки,
которая сама похожа на секрет, — иначе охрана дерева краснела бы на собственном тесте.
Запуск из корня репозитория:
  python -m unittest tools.duet.tests.test_secrets
"""
import contextlib
import io
import pathlib
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = pathlib.Path(__file__).resolve().parent
REPO = HERE.parents[2]  # не duet.ROOT: часть тестов набора подменяет его временным каталогом
sys.path.insert(0, str(HERE.parent))
import duet  # noqa: E402

IDENT = ["-c", "user.name=t", "-c", "user.email=t@t"]


class SecretForms(unittest.TestCase):
    def test_known_shapes_are_masked_with_their_form(self):
        fakes = [  # (похожая на секрет строка, чем заменяется, номер формы в duet.SECRET_FORMS)
            ("github" + "_pat_" + "A" * 22 + "a" * 14, "<masked>", 1),  # тонкий токен GitHub
            ("gh" + "s_" + "a" * 20, "<masked>", 1),
            ("sk-" + "ant-" + "b" * 24, "<masked>", 1),
            ("MINIMAX_API" + "_KEY=" + "x" * 40, "<masked>", 4),  # имя переменной окружения со значением
            ("AWS_SECRET" + "_ACCESS_KEY=wJalr" + "X" * 35, "<masked>", 4),
            ("https://user:" + "p" * 12 + "@github.com/o/r", "<masked>github.com/o/r", 5),  # пароль в адресе
            ("ey" + "J" + "a" * 30 + "." + "b" * 20 + ".sig", "<masked>.sig", 3),  # JWT
            ("xox" + "b-" + "1" * 20, "<masked>", 1),  # Slack — токен известного вида
        ]
        self.assertEqual(duet.secret_hits("бот 123456789:" + "a" * 35), [(1, 2)])  # Telegram
        self.assertEqual(len(duet.SECRET_FORMS), len(duet.SECRET_PATTERNS))
        for text, masked, form in fakes:
            clean, n = duet.scrub("строка\n" + text + " хвост")
            self.assertEqual((n, clean), (1, "строка\n" + masked + " хвост"), text[:10])
            self.assertEqual(duet.secret_hits("строка\n" + text + " хвост"), [(2, form)])

    def test_ordinary_text_is_not_masked(self):
        for text in ["user_password = self.clean_password", "password_hash = make_password_hash()",
                     "https://github.com/i89489627/duet.git", "git@github.com:i89489627/duet.git",
                     "token: 12345", "skill_dependencies_of_the_role", "Cyrillic_токенов: 1234567890abcdef"]:
            self.assertEqual(duet.scrub(text), (text, 0), text)

    def test_quoted_key_is_masked_like_bare_one(self):
        """JSON, словарь Python и YAML с кавычками пишут имя ключа в кавычках: между именем и
        разделителем стоит закрывающая кавычка. До правки такие строки не маскировались (0 совпадений
        исполнением) — нашла роль v0 в замере на настоящем образце REVIEW-FULL, 2026-12-16."""
        for text in ['"api' + '_key": "' + "y" * 24 + '"', "{'to" + "ken': '" + "z" * 20 + "'}",
                     "'MY_SERV" + "ICE_TOKEN': '" + "q" * 18 + "'"]:
            clean, n = duet.scrub("{" + text + "}")
            self.assertEqual((n, "<masked>" in clean), (1, True), text[:8])
            self.assertEqual(duet.secret_hits("{" + text + "}"), [(1, 4)])


    def test_compound_key_in_quotes_is_masked_and_ordinary_text_is_not(self):
        """Составные имена в нижнем регистре (client_secret, access_token) маскировщик узнавал только
        в верхнем регистре (ревью D-013, F1); здесь же — обратная сторона закрывающей кавычки: обычный
        текст с именем ключа остаётся чистым (F12), и значение с пробелом не даёт частичного
        маскирования даже с длинным первым словом (ревью REVIEW-FIXES, F5)."""
        for text in ['"client' + '_secret": "' + "y" * 24 + '"', "{'access" + "_token': '" + "z" * 20 + "'}"]:
            clean, n = duet.scrub("{" + text + "}")
            self.assertEqual((n, "<masked>" in clean), (1, True), text[:8])
            self.assertEqual(duet.secret_hits("{" + text + "}"), [(1, 6)])
        clean, n = duet.scrub('"client' + '_secret": "' + "y" * 24 + '"')  # YAML-блок: ключ и значение в кавычках, без скобок (F6)
        self.assertEqual((n, "<masked>" in clean), (1, True))
        for text in ['"to' + 'ken": "abc"', "client_secret = self.clean_password", "the to" + "ken's value is here",
                     '"re' + 'fresh_token": "short value with spaces"',
                     '"api' + '_key": "' + "a" * 16 + ' rest"']:  # длинное первое слово у значения с пробелом (F5)
            self.assertEqual(duet.scrub(text), (text, 0), text)


class SecretScan(unittest.TestCase):
    def setUp(self):
        self.repo = pathlib.Path(tempfile.mkdtemp(prefix="duet-secrets-"))
        self.git("init", "-q", "-b", "main")
        self.write("README.md", "чистый файл\n")
        self.git("add", "README.md")
        self.git("commit", "-q", "-m", "первый")

    def tearDown(self):
        shutil.rmtree(self.repo, ignore_errors=True)

    def git(self, *args):
        r = subprocess.run(["git", *IDENT, *args], cwd=self.repo, capture_output=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        return r.stdout

    def write(self, name, text):
        (self.repo / name).write_text(text, encoding="utf-8")

    def hit_names(self, *call):
        return [name for name, _ in duet.scan_secrets(self.repo, *call)[1]]

    def test_staged_sees_only_what_will_be_committed(self):
        fake = "gh" + "p_" + "a" * 36
        self.write("notes.txt", "токен " + fake + "\n\n" + fake + "\n")
        self.assertEqual(duet.scan_secrets(self.repo, "staged"), (0, []))  # не в индексе — не уйдёт
        self.git("add", "notes.txt")
        self.assertEqual(duet.scan_secrets(self.repo, "staged"), (1, [("notes.txt", [(1, 1), (3, 1)])]))
        self.git("commit", "-q", "-m", "с секретом")
        self.assertEqual(duet.scan_secrets(self.repo, "staged"), (0, []))  # уже закоммичено: индекс чист
        base = self.git("rev-list", "--max-parents=0", "HEAD").decode().strip()
        self.assertEqual(self.hit_names("range", base, "HEAD"), ["notes.txt"])
        self.assertEqual(self.hit_names("range", "HEAD", "HEAD"), [])  # пустой диапазон
        self.assertEqual(self.hit_names("range", None, "HEAD"), ["notes.txt"])  # один коммит: все файлы
        self.assertEqual(self.hit_names("tree"), ["notes.txt"])

    def test_report_prints_places_not_values(self):
        fake = "gh" + "p_" + "b" * 36
        self.write("leak.txt", fake + "\n")
        self.git("add", "leak.txt")
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = duet.secrets_report(self.repo, "staged")
        self.assertEqual(rc, 1)
        self.assertNotIn(fake, buf.getvalue())
        self.assertIn("leak.txt: строка 1 — токен известного вида", buf.getvalue())

    def test_hooks_block_a_commit_and_a_push(self):
        self.git("config", "core.hooksPath", str(HERE.parent / "hooks"))
        fake = "gh" + "p_" + "b" * 36
        self.write("leak.txt", fake + "\n")
        self.git("add", "leak.txt")
        r = subprocess.run(["git", *IDENT, "commit", "-q", "-m", "утечка"], cwd=self.repo, capture_output=True)
        self.assertEqual(r.returncode, 1, r.stderr)  # хук pre-commit
        self.assertNotIn(fake.encode(), r.stdout + r.stderr)
        self.assertIn(b"leak.txt", r.stdout + r.stderr)
        self.assertEqual(self.git("log", "--oneline").count(b"\n"), 1)  # коммит не прошёл
        subprocess.run(["git", *IDENT, "commit", "-q", "--no-verify", "-m", "утечка мимо хука"],
                       cwd=self.repo, check=True)
        bare = pathlib.Path(tempfile.mkdtemp(prefix="duet-secrets-remote-"))
        try:
            self.git("init", "-q", "--bare", "-b", "main", str(bare))
            r = subprocess.run(["git", "push", "-q", str(bare), "main"], cwd=self.repo, capture_output=True)
            self.assertEqual(r.returncode, 1, r.stderr)  # хук pre-push
            self.assertIn(b"leak.txt", r.stdout + r.stderr)
            self.assertNotIn(fake.encode(), r.stdout + r.stderr)
            on_remote = subprocess.run(["git", "-C", str(bare), "rev-parse", "--verify", "refs/heads/main"],
                                       capture_output=True)
            self.assertNotEqual(on_remote.returncode, 0)  # ссылки на origin нет: не дошло
        finally:
            shutil.rmtree(bare, ignore_errors=True)

    def test_clean_commit_passes_the_hook(self):
        self.git("config", "core.hooksPath", str(HERE.parent / "hooks"))
        self.write("docs.md", "токенов потрачено: 12345678901234567890\n")
        self.git("add", "docs.md")
        self.git("commit", "-q", "-m", "чистый")
        self.assertEqual(self.git("log", "--oneline").count(b"\n"), 2)


class Repository(unittest.TestCase):
    def test_no_secrets_in_the_repository(self):
        count, found = duet.scan_secrets(REPO, "tree")
        self.assertEqual(found, [])
        self.assertGreater(count, 100)

    def test_hooks_are_shell_scripts_with_lf(self):
        for name in ("pre-commit", "pre-push"):
            raw = (HERE.parent / "hooks" / name).read_bytes()
            self.assertTrue(raw.startswith(b"#!/bin/sh\n"), name)
            self.assertNotIn(b"\r", raw, name)
            self.assertIn(b'"$here/../duet.py" secrets --', raw, name)
        self.assertIn("tools/duet/hooks/* text eol=lf", (REPO / ".gitattributes").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
