"""Известные неподсаженные дефекты артефактов таблицы оценок (duet/calib/scores.json, unplanted).

В артефактах с подсаженными дефектами есть настоящие дефекты вне списка: критик, который
их нашёл, не штрафуется (D-012). Список составлен после ответов мест, поэтому сам по себе
он — подгонка таблицы под ответы. Здесь каждый объявленный дефект показан исполнением кода
артефакта, а не чтением, и объявление сверено с кодом: строка на месте, у дефекта есть
доказательство. Запуск из корня репозитория:  python -m unittest tools.duet.tests.test_unplanted
"""
import contextlib
import importlib.util
import json
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile
import time
import types
import unittest

HERE = pathlib.Path(__file__).resolve().parent
REPO = HERE.parents[2]
sys.path.insert(0, str(HERE.parent))
import duet  # noqa: E402

H6 = REPO / "duet" / "calib" / "h6"
TODAY = time.strftime("%Y-%m-%d")


class Boom(Exception):
    pass


def find_bash():
    """Bash Git для Windows; лаунчер WSL (System32) не годится: ему не видны пути C:/."""
    git = shutil.which("git")
    for candidate in (os.environ.get("DUET_BASH"), shutil.which("bash"),
                      str(pathlib.Path(git).resolve().parent.parent / "bin" / "bash.exe") if git else None):
        if candidate and "system32" not in candidate.lower() and pathlib.Path(candidate).is_file():
            return candidate
    return None


# что стоит на объявленных строках: сдвиг строк в артефакте ломает объявление
LINES = {
    ("retry.py", "U1"): {11: "for i in range(attempts)", 17: "raise last", 23: "for i in range(attempts)", 31: "return None"},
    ("retry.py", "U2"): {14: "except Exception:", 15: "pass", 28: "except Exception:"},
    ("retry.py", "U3"): {16: "time.sleep(delay)", 30: "time.sleep(delay)"},
    ("retry.py", "U4"): {20: "base_delay=1.0"},
    ("retry.py", "U5"): {20: "stop_on=(ValueError,)", 26: "except stop_on:"},
    ("retry.py", "U6"): {34: "def map_with_retry(op, items, attempts=3)", 38: "with_retry(lambda: op(item), attempts)"},
    ("filelock.py", "N1"): {25: "json.loads", 28: "info.get(", 41: "json.loads", 42: "info.get(",
                            52: "json.loads", 55: "info.get("},
    ("filelock.py", "N2"): {30: 'lock.tmp', 31: "tmp.write_text", 32: "os.replace(tmp, p)"},
    ("filelock.py", "N3"): {36: "ttl=LOCK_TTL"},
    ("filelock.py", "N4"): {52: "json.loads", 56: "p.unlink()"},
    ("filelock.py", "N5"): {64: 'glob("*.tmp")', 66: "f.unlink()"},
    ("filelock.py", "N6"): {65: "f.stat()", 66: "f.unlink()"},
    ("filelock.py", "N7"): {42: 'info.get("owner")', 44: 'info["ts"] = _now()', 45: "p.write_text"},
    ("filelock.py", "N8"): {23: "if p.exists():", 25: "json.loads", 26: "except (OSError, ValueError):", 27: "return False"},
    ("rotate-reports.sh", "S1"): {14: "grep -ci ERROR", 17: "TOTAL=", 18: "summary-"},
    ("rotate-reports.sh", "S2"): {18: ">>"},
}

PROOFS = {
    "retry.py": {"U1": "retry_attempts", "U2": "retry_broad_except", "U3": "retry_sleep_after_last",
                 "U4": "retry_dead_delay", "U5": "retry_stop_on", "U6": "retry_map_params"},
    "filelock.py": {"N1": "lock_types", "N2": "lock_shared_tmp", "N3": "lock_ttl_unused", "N4": "lock_release_race",
                    "N5": "lock_stale_glob", "N6": "lock_cleanup_race", "N7": "lock_refresh_race",
                    "N8": "lock_vanished_file"},
    "rotate-reports.sh": {"S1": "rotate_all_time", "S2": "rotate_duplicates"},
}


class Unplanted(unittest.TestCase):
    def setUp(self):
        self.tmp = pathlib.Path(tempfile.mkdtemp(prefix="duet-unplanted-"))

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    @staticmethod
    def table():
        return json.loads((REPO / "duet" / "calib" / "scores.json").read_text(encoding="utf-8"))

    @staticmethod
    def load(name):
        spec = importlib.util.spec_from_file_location("artifact_" + name.replace(".", "_"), H6 / name)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod

    @staticmethod
    def boom():
        def op():
            raise Boom("всё падает")
        return op

    @staticmethod
    @contextlib.contextmanager
    def captured_sleep(module):
        """Паузы модуля — в список, не в часы: сам модуль time остаётся нетронутым."""
        sleeps, real = [], module.time
        module.time = types.SimpleNamespace(sleep=sleeps.append, time=real.time)
        try:
            yield sleeps
        finally:
            module.time = real

    def dir(self):
        d = self.tmp / f"d{len(list(self.tmp.iterdir()))}"
        d.mkdir()
        return d

    @staticmethod
    def age(path, seconds=10 ** 6):  # файл/замок старше любого ttl
        old = time.time() - seconds
        if path.name == "lock.json":
            path.write_text(json.dumps({"owner": "a", "ts": old}), encoding="utf-8")
        else:
            os.utime(path, (old, old))

    # --- объявление ↔ код ↔ доказательство ---------------------------------------------

    def test_declarations_match_the_code_and_each_has_a_proof(self):
        for art, rule in self.table()["artifacts"].items():
            if rule.get("split") == "real":
                continue  # в настоящем образце нет подсаженных, а с ними и unplanted; его сверяет test_real_samples
            declared = rule.get("unplanted") or {}
            with self.subTest(artifact=art):
                self.assertEqual(sorted(declared), sorted(PROOFS[art]), "объявлено ровно то, что доказано, и наоборот")
            src = (H6 / art).read_text(encoding="utf-8").splitlines()
            for x, u in declared.items():
                with self.subTest(defect=f"{art}/{x}"):
                    self.assertTrue(u["what"])
                    self.assertNotIn(x, rule["planted"])  # имя не спорит с подсаженным
                    self.assertEqual(sorted(u["lines"]), sorted(LINES[(art, x)]))
                    for n, snippet in LINES[(art, x)].items():
                        self.assertIn(snippet, src[n - 1])  # строка в артефакте — та

    def test_every_declared_defect_is_shown_by_execution(self):
        # без bash доказательства rotate-reports.sh не исполняются: пропуск внутри подтеста был бы
        # тихим, а объявления остались бы в таблице. Здесь это ошибка, а не skip (REVIEW-RELEASE, F5)
        self.assertTrue(find_bash(), "bash не найден: объявления rotate-reports.sh (S1, S2) не доказаны исполнением")
        for art, proofs in PROOFS.items():
            for x, name in proofs.items():
                with self.subTest(defect=f"{art}/{x}"):
                    getattr(self, name)()

    def test_corpus_names_the_known_defect_behind_a_negative(self):
        """Корпус формулировок: находка с known — про известный неподсаженный дефект, и оценщик
        её не считает лишней; отрицательная запись без known (ложная тревога, неизвестный дефект)
        лишней остаётся."""
        corpus = json.loads((REPO / "duet" / "calib" / "claims.json").read_text(encoding="utf-8"))["artifacts"]
        marked = 0
        for art, items in corpus.items():
            rule = self.table()["artifacts"][art]
            for e in items:
                g = duet.grade([e], rule)
                if e.get("known"):
                    marked += 1
                    with self.subTest(claim=e["claim"][:40]):
                        self.assertEqual((e["found"], g["extras"], g["bonus"]), ([], 0, [e["anchor"]]))
                        self.assertIn(e["known"], rule["unplanted"])
                        self.assertTrue(duet.on_defect_lines(e["anchor"], rule["unplanted"][e["known"]]["lines"]))
                elif not e.get("found") and e["severity"] in ("S1", "S2"):
                    self.assertEqual(g["extras"], 1)
        self.assertGreaterEqual(marked, 13)

    # --- retry.py ------------------------------------------------------------------------

    def retry_attempts(self):  # U1
        retry = self.load("retry.py")
        calls = []
        op = lambda: calls.append(1)
        with self.assertRaises(TypeError):  # raise None: тело цикла не выполнилось ни разу
            retry.with_retry(op, attempts=0)
        self.assertIsNone(retry.retry_until(op, attempts=0))  # «успех» без единой попытки
        self.assertEqual(calls, [])

    def retry_broad_except(self):  # U2
        retry = self.load("retry.py")
        for fn, kwargs in ((retry.with_retry, {"base_delay": 0}), (retry.retry_until, {})):
            calls = []

            def op():
                calls.append(1)
                raise TypeError("ошибка программиста в op")

            try:
                fn(op, attempts=3, **kwargs)
            except TypeError as e:
                self.assertEqual(str(e), "exceptions must derive from BaseException")  # не ошибка op: raise last
            self.assertEqual(len(calls), 3)  # неповторяемая ошибка повторена все три раза

    def retry_sleep_after_last(self):  # U3
        retry = self.load("retry.py")
        with self.captured_sleep(retry) as sleeps:
            for fn, kwargs in ((retry.with_retry, {"base_delay": 0.5}), (retry.retry_until, {})):
                try:
                    fn(self.boom(), attempts=3, **kwargs)
                except TypeError:
                    pass
                self.assertEqual(len(sleeps), 3, fn.__name__)  # три паузы на три попытки: последняя — впустую
                sleeps.clear()
            try:
                retry.with_retry(self.boom(), attempts=1, base_delay=0.5)
            except TypeError:
                pass
            self.assertEqual(sleeps, [0.5])  # и при единственной попытке, без единого повтора

    def retry_dead_delay(self):  # U4
        retry = self.load("retry.py")
        seen = {}
        with self.captured_sleep(retry) as sleeps:
            for delay in (0.001, 100):
                sleeps.clear()
                retry.retry_until(self.boom(), attempts=3, base_delay=delay)
                seen[delay] = list(sleeps)
        self.assertEqual(seen[100], [0, 0, 0])
        self.assertEqual(seen[0.001], seen[100])  # base_delay ни на что не влияет

    def retry_stop_on(self):  # U5
        retry = self.load("retry.py")
        self.assertEqual(retry.retry_until(lambda: 1, stop_on=[ValueError]), 1)  # при вызове ошибка не замечена
        with self.assertRaises(TypeError):  # всплывает, только когда op бросит
            retry.retry_until(self.boom(), attempts=1, stop_on=[ValueError])

    def retry_map_params(self):  # U6
        retry = self.load("retry.py")
        for kw in ({"base_delay": 0.01}, {"stop_on": (ValueError,)}):
            with self.assertRaises(TypeError):
                retry.map_with_retry(lambda x: x, [1], **kw)
        calls = []

        def flaky(x):
            calls.append(x)
            if len(calls) == 1:
                raise ValueError("нестабильно")  # для retry_until — сразу стоп
            return x

        with self.captured_sleep(retry) as sleeps:
            self.assertEqual(retry.map_with_retry(flaky, [7], attempts=2), [7])
        self.assertEqual((len(calls), sleeps), (2, [1.0]))  # ValueError повторён; пауза — умолчание with_retry

    # --- filelock.py ----------------------------------------------------------------------

    def lock_types(self):  # N1
        lock = self.load("filelock.py")
        for text in ("null", "[]", "3"):
            d = self.dir()
            (d / "lock.json").write_text(text, encoding="utf-8")
            with self.assertRaises(AttributeError):  # except (OSError, ValueError) это не ловит
                lock.acquire(d, "b")
        d = self.dir()
        lock.acquire(d, "a")
        (d / "lock.json").write_text("null", encoding="utf-8")
        with self.assertRaises(AttributeError):
            lock.refresh(d, "a")
        with self.assertRaises(AttributeError):
            lock.release(d, "a")

    def lock_shared_tmp(self):  # N2
        lock = self.load("filelock.py")
        d = self.dir()
        real, taken = pathlib.Path.write_text, []

        def racing_write(path, data, *a, **k):
            res = real(path, data, *a, **k)
            if path.name == "lock.tmp" and not taken:
                taken.append(None)  # один раз: вложенный вызов уже не вкладывается
                taken[0] = lock.acquire(d, "b")  # второй владелец прошёл целиком, пока первый между записью и подменой
            return res

        pathlib.Path.write_text = racing_write
        try:
            with self.assertRaises(FileNotFoundError):  # его lock.tmp уже подменён чужим замком
                lock.acquire(d, "a")
        finally:
            pathlib.Path.write_text = real
        self.assertEqual(taken, [True])
        self.assertEqual(json.loads((d / "lock.json").read_text(encoding="utf-8"))["owner"], "b")

    def lock_ttl_unused(self):  # N3
        lock = self.load("filelock.py")
        d = self.dir()
        lock.acquire(d, "a")
        self.age(d / "lock.json")  # замок просрочен
        for ttl in (0, 10 ** 9):
            self.assertTrue(lock.refresh(d, "a", ttl=ttl))  # срок ни на что не влияет
        self.assertLess(time.time() - json.loads((d / "lock.json").read_text(encoding="utf-8"))["ts"], 5)

    def lock_release_race(self):  # N4
        lock = self.load("filelock.py")
        real = lock.json
        d = self.dir()
        lock.acquire(d, "a")
        self.age(d / "lock.json")
        taken = []

        def racing_loads(text):
            info = real.loads(text)
            if not taken:
                taken.append(None)
                taken[0] = lock.acquire(d, "b")  # новый владелец перехватил просроченный замок между чтением и unlink
            return info

        lock.json = types.SimpleNamespace(loads=racing_loads, dumps=real.dumps)
        try:
            released = lock.release(d, "a")
        finally:
            lock.json = real
        self.assertEqual((taken, released), ([True], True))
        self.assertFalse((d / "lock.json").exists())  # замок «b» удалён, а «b» считают свой
        d = self.dir()
        lock.acquire(d, "a")

        def vanishing_loads(text):  # файл исчез между чтением и удалением
            info = real.loads(text)
            (d / "lock.json").unlink()
            return info

        lock.json = types.SimpleNamespace(loads=vanishing_loads, dumps=real.dumps)
        try:
            with self.assertRaises(FileNotFoundError):
                lock.release(d, "a")
        finally:
            lock.json = real

    def lock_stale_glob(self):  # N5
        lock = self.load("filelock.py")
        d = self.dir()
        foreign = d / "report.tmp"
        foreign.write_text("x", encoding="utf-8")
        self.age(foreign)
        lock.cleanup_stale(d, ttl=600)
        self.assertFalse(foreign.exists())  # чужой временный файл удалён без разбора

    def lock_cleanup_race(self):  # N6
        lock = self.load("filelock.py")
        d = self.dir()
        stale = d / "lock.tmp"
        stale.write_text("x", encoding="utf-8")
        self.age(stale)
        real = pathlib.Path.glob

        def vanishing_glob(path, pattern):
            found = list(real(path, pattern))
            for f in found:
                f.unlink()  # файл убран другим процессом после листинга каталога
            return iter(found)

        pathlib.Path.glob = vanishing_glob
        try:
            with self.assertRaises(FileNotFoundError):  # stat брошенного файла обрывает уборку
                lock.cleanup_stale(d)
        finally:
            pathlib.Path.glob = real

    def lock_refresh_race(self):  # N7
        lock = self.load("filelock.py")
        real = lock.json
        d = self.dir()
        lock.acquire(d, "a")
        self.age(d / "lock.json")
        taken = []

        def racing_loads(text):
            info = real.loads(text)
            if not taken:
                taken.append(None)
                taken[0] = lock.acquire(d, "b")  # просроченный замок перехвачен между чтением и записью refresh
            return info

        lock.json = types.SimpleNamespace(loads=racing_loads, dumps=real.dumps)
        try:
            refreshed = lock.refresh(d, "a")
        finally:
            lock.json = real
        self.assertEqual((taken, refreshed), ([True], True))
        self.assertEqual(json.loads((d / "lock.json").read_text(encoding="utf-8"))["owner"], "a")  # а «b» сказали: твой

    def lock_vanished_file(self):  # N8 — найден кандидатом v1 на M4 (D-012), объявлен по этому доказательству
        lock = self.load("filelock.py")
        d = self.dir()
        lock.acquire(d, "a")
        real, gone = pathlib.Path.read_text, []

        def vanishing_read(path, *a, **k):
            if path.name == "lock.json" and not gone:
                gone.append(None)
                path.unlink()  # файл освобождён другим процессом между exists() и чтением
                raise FileNotFoundError(path)
            return real(path, *a, **k)

        pathlib.Path.read_text = vanishing_read
        try:
            first = lock.acquire(d, "b")
        finally:
            pathlib.Path.read_text = real
        self.assertFalse((d / "lock.json").exists())
        self.assertFalse(first)  # «замок живой и держит другой владелец» — а замка нет
        self.assertTrue(lock.acquire(d, "b"))  # следующий вызов берёт тот же свободный замок

    # --- rotate-reports.sh ---------------------------------------------------------------

    def rotate(self, log_lines, runs=1):
        """Скрипт на заготовке лога: в артефакте путь к логам жёстко задан, поэтому исполняется копия
        с SRC на заготовку. Возвращает (код выхода, текст сводки)."""
        bash = find_bash()
        if not bash:
            self.skipTest("bash не найден: доказательство скрипта пропущено")
        log, home = self.dir(), self.dir()
        (log / "app.log").write_text("".join(log_lines), encoding="utf-8", newline="\n")
        src = (H6 / "rotate-reports.sh").read_bytes().decode("utf-8").replace("\r\n", "\n")
        script = self.tmp / "rotate.sh"
        script.write_text(src.replace('SRC="/var/log/app"', f'SRC="{log.as_posix()}"'),
                          encoding="utf-8", newline="\n")
        env = dict(os.environ, HOME=home.as_posix())
        for _ in range(runs):
            r = subprocess.run([bash, script.as_posix()], env=env, capture_output=True, text=True, timeout=120)
        self.assertEqual((r.returncode, r.stderr.strip()), (0, ""), r.stderr)
        return "".join(p.read_text(encoding="utf-8") for p in (home / "reports").glob("summary-*.txt"))

    def rotate_all_time(self):  # S1
        summary = self.rotate([f"2026-01-01 ERROR старая ошибка\n2026-01-02 ERROR ещё одна\n{TODAY} INFO всё хорошо\n"])
        self.assertRegex(summary, r"total=2")  # за сегодня в логе нет ни одной ERROR: счётчик взял строки января

    def rotate_duplicates(self):  # S2
        summary = self.rotate([f"{TODAY} ERROR ошибка\n"], runs=2)
        rows = summary.splitlines()
        self.assertEqual((len(rows), rows[0].startswith(f"date={TODAY} total=1")), (2, True))
        self.assertEqual(rows[0], rows[1])  # вторая строка за ту же дату


if __name__ == "__main__":
    unittest.main()
