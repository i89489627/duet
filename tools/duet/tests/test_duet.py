"""Тесты дирижёра на мок-местах: без LLM и без расхода квоты.

Запуск из корня репозитория:  python -m unittest discover -s tools/duet/tests -t .
"""
import json
import os
import shutil
import stat
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import duet  # noqa: E402

MOCK = HERE.parent / "mock_seat.py"
J = lambda o: json.dumps(o, ensure_ascii=False)  # noqa: E731
ANCHOR = "duet/roles/rebuttal.md:3"  # файл создаёт Base.setUp в дереве теста: мотивированное доказательство

PA = {"position": "A: делать X", "confidence": 0.7,
      "key_points": [{"id": "1", "text": "нужен кэш префикса", "evidence": "e1"},
                     {"id": "2", "text": "сначала измерить", "evidence": "e2"}]}
PB = {"position": "B: делать Y", "confidence": 0.5,
      "key_points": [{"id": "1", "text": "нужен кэш префикса обязательно", "evidence": "e3"},
                     {"id": "2", "text": "сначала проверить инъекции", "evidence": "e4"}]}
HANDOFF = {"summary": "готово", "open_questions": []}
OK = {"verdict": "approve", "findings": [], "questions": []}


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="duet-test-"))
        self.plan = self.tmp / "plan.json"
        os.environ["DUET_MOCK_PLAN"] = str(self.plan)
        self.cfg = {"seats": {}}
        for name in ("A", "B"):
            self.cfg["seats"][name] = {"cmd": [sys.executable, str(MOCK)], "prompt_via_stdin": True,
                                       "usage_json": True, "isolated": False, "cwd": str(self.tmp)}
        self.runs = self.tmp / "runs"
        self.runs.mkdir()
        self.old_runs, duet.RUNS = duet.RUNS, self.runs
        self.old_root, duet.ROOT = duet.ROOT, self.tmp  # не git: ответы прошлых запусков не подставляются
        self.spec = {"id": "T-TEST", "goal": "тест", "requirements": ["требование 1"],
                     "seats": {"A": "A", "B": "B"}, "review_root": str(self.tmp),
                     "budget": {"max_calls": 8, "max_tokens": 400000, "max_seconds": 600}, "checks": []}
        self.art = self.tmp / "artifact.md"
        self.art.write_text("строка 1\nстрока 2\nстрока 3\n", encoding="utf-8")
        evidence = self.tmp / "duet" / "roles" / "rebuttal.md"
        evidence.parent.mkdir(parents=True)
        evidence.write_text("1\n2\n3\n", encoding="utf-8")

    def tearDown(self):
        duet.RUNS, duet.ROOT = self.old_runs, self.old_root

        def writable(func, path, _exc):  # git делает объекты read-only: иначе каталог остаётся в %TEMP%
            os.chmod(path, stat.S_IWRITE)
            try:
                func(path)
            except OSError:
                pass
        try:
            shutil.rmtree(self.tmp, **{"onexc" if sys.version_info >= (3, 12) else "onerror": writable})
        except OSError:
            pass

    def steps(self, *xs):
        Path(str(self.plan) + ".idx").unlink(missing_ok=True)
        self.plan.write_text(J(list(xs)), encoding="utf-8")

    def idx(self):
        """Сколько раз вызвали мок."""
        return Path(str(self.plan) + ".idx").read_text()

    def run_exchange(self, fn, **kw):
        run = duet.Run(self.spec, self.cfg, "test")
        return run, fn(run, **kw)

    def files(self):
        """Спецификация, конфиг мест и файл вопроса на диске — для запуска через main()."""
        spec, cfg, q = self.tmp / "spec.json", self.tmp / "seats.json", self.tmp / "q.md"
        spec.write_text(json.dumps(self.spec), encoding="utf-8")
        cfg.write_text(json.dumps(self.cfg), encoding="utf-8")
        q.write_text("вопрос", encoding="utf-8")
        return [str(x) for x in (spec, cfg, q)]

    def git_repo(self, at=None):
        repo = at or self.tmp / "repo"
        repo.mkdir(parents=True)
        env = dict(os.environ, GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@localhost",
                   GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@localhost")
        for args in (["init", "-q"], ["config", "core.autocrlf", "false"],
                     ["commit", "-q", "--allow-empty", "-m", "init"]):
            subprocess.run(["git", *args], cwd=str(repo), env=env, check=True, capture_output=True)
        self.cfg["seats"]["A"]["cwd"] = str(repo)
        return repo


class Second(Base):
    def test_two_calls_and_compare(self):
        self.steps(J(PA), J(PB))
        run, res = self.run_exchange(duet.exchange_second, question="вопрос")
        self.assertEqual(res["status"], "done")
        self.assertEqual(len(run.calls), 2)
        self.assertEqual(len(res["agreed"]), 1)
        self.assertEqual([x["text"] for x in res["only_A"]], ["сначала измерить"])
        self.assertEqual([x["text"] for x in res["only_B"]], ["сначала проверить инъекции"])
        self.assertEqual(len((run.dir / "ledger.jsonl").read_text(encoding="utf-8").splitlines()), 2)
        self.assertTrue((run.dir / "compare.md").exists())

    def test_budget_calls_cuts_second_seat(self):
        self.spec["budget"]["max_calls"] = 1
        self.steps(J(PA), J(PB))
        run, res = self.run_exchange(duet.exchange_second, question="вопрос")
        self.assertEqual((len(run.calls), res["status"]), (1, "budget:calls"))

    def test_budget_tokens_cuts_before_first_call(self):
        self.spec["budget"]["max_tokens"] = 10000
        self.steps(J(PA), J(PB))
        run, res = self.run_exchange(duet.exchange_second, question="вопрос")
        self.assertEqual((len(run.calls), res["status"]), (0, "budget:tokens"))

    def test_window_budget_counts_other_runs(self):
        other = self.runs / "old-run"
        other.mkdir()
        (other / "ledger.jsonl").write_text(json.dumps(
            {"n": 1, "seat": "A", "status": "succeeded", "t": time.time(), "seconds": 1,
             "usage": {"input": 50000, "output": 10, "cache": 0}}) + "\n", encoding="utf-8")
        self.spec["budget"]["max_tokens_5h"] = 60000
        self.steps(J(PA), J(PB))
        run, res = self.run_exchange(duet.exchange_second, question="вопрос")
        self.assertEqual((len(run.calls), res["status"]), (0, "budget:window_5h"))

    def test_invalid_output_repaired_once(self):
        self.steps("это не json", J(PA), J(PB))
        run, res = self.run_exchange(duet.exchange_second, question="вопрос")
        self.assertEqual(res["status"], "done")
        self.assertTrue(run.calls[1]["prompt"].endswith("-repair.md"))
        self.assertFalse(run.calls[2]["prompt"].endswith("-repair.md"))

    def test_two_invalid_outputs_stop_run(self):
        self.steps("мусор", json.dumps(["список вместо объекта"]))
        run, res = self.run_exchange(duet.exchange_second, question="вопрос")
        self.assertEqual((len(run.calls), res["status"]), (2, "seat:invalid"))

    def test_seat_timeout_is_terminal(self):
        self.steps({"status": "timeout"})
        run, res = self.run_exchange(duet.exchange_second, question="вопрос")
        self.assertEqual(res["status"], "seat:timeout")

    def test_forty_one_findings_rejected_by_max_items(self):
        too_many = {"verdict": "approve", "questions": [],
                    "findings": [{"severity": "S3", "anchor": "x:1", "claim": "c", "fix": "f"}] * 41}
        self.steps(J(too_many), J(OK))
        run, res = self.run_exchange(duet.exchange_review, author="A", critic="B", artifact=str(self.art), delta=None)
        self.assertEqual(res["status"], "approve")  # первый ответ отвергнут схемой, ремонт прошёл
        self.assertEqual(len(run.calls), 2)


class Debate(Base):
    POS = (J({"position": "позиция A", "confidence": 0.6,
              "key_points": [{"id": "1", "text": "надо добавить кэш префикса", "evidence": "e"}]}),
           J({"position": "позиция B", "confidence": 0.6,
              "key_points": [{"id": "1", "text": "надо добавлять проверки", "evidence": "e"}]}))

    @staticmethod
    def reb(target, response, argument, evidence, check=None):
        r = {"target": target, "response": response, "argument": argument, "evidence": evidence}
        return J({"rebuttals": [dict(r, check=check) if check else r], "changed": "ничего"})

    def test_no_new_material_cuts_debate_at_four_calls(self):
        self.steps(*self.POS,
                   self.reb("1", "reject", "надо добавить кэш префикса", ANCHOR),
                   self.reb("1", "reject", "надо добавлять проверки", ANCHOR))
        run, res = self.run_exchange(duet.exchange_debate, topic="тема")
        self.assertEqual((len(run.calls), res["status"]), (4, "no_new_material"))

    def test_new_argument_escalates_with_suggested_check(self):
        self.steps(*self.POS,
                   self.reb("1", "reject", "новый довод из документации", ANCHOR, "pytest -q"),
                   self.reb("1", "accept", "согласен", ANCHOR))
        run, res = self.run_exchange(duet.exchange_debate, topic="тема")
        self.assertEqual((len(run.calls), res["status"]), (4, "escalate"))
        self.assertEqual(res["suggested_checks"], ["pytest -q"])

    def test_full_accept_resolves(self):
        self.steps(*self.POS, self.reb("1", "accept", "согласен", ANCHOR), self.reb("1", "accept", "согласен", ANCHOR))
        run, res = self.run_exchange(duet.exchange_debate, topic="тема")
        self.assertEqual(res["status"], "resolved")

    def test_unmotivated_reject_does_not_disturb_owner(self):
        self.steps(*self.POS, self.reb("1", "reject", "просто так", "голословно"), self.reb("1", "accept", "согласен", ""))
        run, res = self.run_exchange(duet.exchange_debate, topic="тема")
        self.assertEqual(res["status"], "resolved")
        self.assertEqual(res["unverified"], 1)

    def test_rebuttal_prompt_contains_own_position(self):
        self.steps(*self.POS, self.reb("1", "accept", "согласен", ANCHOR), self.reb("1", "accept", "согласен", ANCHOR))
        run, res = self.run_exchange(duet.exchange_debate, topic="тема")
        prompt = (run.dir / "prompts" / "003-A-rebuttal.md").read_text(encoding="utf-8")
        self.assertIn("Твоя собственная позиция", prompt)
        self.assertIn("позиция A", prompt)


class Review(Base):
    def test_anchor_validation_and_machine_status(self):
        out = {"verdict": "approve", "questions": ["что с секретами?"],
               "findings": [
                   {"severity": "S1", "anchor": "artifact.md:2", "claim": "ошибка в строке 2", "fix": "исправить"},
                   {"severity": "S2", "anchor": "no-such-file.txt:5", "claim": "голословно", "fix": "?"},
                   {"severity": "S3", "anchor": "check:lint", "claim": "неизвестная проверка", "fix": "потом"}]}
        self.steps(J(out))
        run, res = self.run_exchange(duet.exchange_review, author="A", critic="B", artifact=str(self.art), delta=None)
        self.assertEqual(res["status"], "rework")  # approve модели не важен: есть блокирующая находка
        self.assertEqual((res["blocking"], res["unverified"]), (["F1"], ["F2", "F3"]))
        self.assertEqual(res["questions"], ["что с секретами?"])

    def test_absolute_path_anchor_is_rejected(self):
        out = {"verdict": "request_changes", "questions": [], "findings": [
            {"severity": "S1", "anchor": str(self.art).replace("\\", "/") + ":2", "claim": "вне дерева", "fix": "?"}]}
        self.steps(J(out))
        run, res = self.run_exchange(duet.exchange_review, author="A", critic="B", artifact=str(self.art), delta=None)
        self.assertEqual((res["status"], res["unverified"]), ("approve", ["F1"]))

    def test_red_checks_skip_the_critic(self):
        self.spec["checks"] = [{"id": "ok", "cmd": "echo hello", "expect_regex": "ell"},
                               {"id": "bad", "cmd": "exit 3", "expect_exit": 0}]
        self.steps(J(OK))
        run, res = self.run_exchange(duet.exchange_review, author="A", critic="B", artifact=str(self.art), delta=None)
        self.assertEqual((len(run.calls), res["status"], res["red"]), (0, "rework", ["bad"]))
        self.assertEqual([c["ok"] for c in json.loads((run.dir / "checks.json").read_text(encoding="utf-8"))],
                         [True, False])

    def test_green_checks_and_clean_review_approve(self):
        self.spec["checks"] = [{"id": "ok", "cmd": "echo hello", "expect_regex": "ell"}]
        self.steps(J(OK))
        run, res = self.run_exchange(duet.exchange_review, author="A", critic="B", artifact=str(self.art), delta=None)
        self.assertEqual((len(run.calls), res["status"]), (1, "approve"))

    def test_block_without_anchored_finding_is_flagged_unverified(self):
        self.steps(J({"verdict": "block", "findings": [], "questions": []}))
        run, res = self.run_exchange(duet.exchange_review, author="A", critic="B", artifact=str(self.art), delta=None)
        self.assertEqual(res["status"], "escalate_unverified")

    def test_author_cannot_be_critic(self):
        self.steps(J(OK))
        with self.assertRaises(SystemExit):
            self.run_exchange(duet.exchange_review, author="A", critic="A", artifact=str(self.art), delta=None)

    def test_t3_runs_two_independent_passes(self):
        self.spec["risk"] = "T3"
        finding = {"severity": "S2", "anchor": "artifact.md:1", "claim": "одна и та же проблема", "fix": "исправить"}
        self.steps(J({"verdict": "request_changes", "findings": [finding], "questions": []}),
                   J({"verdict": "request_changes", "findings": [finding], "questions": []}))
        run, res = self.run_exchange(duet.exchange_review, author="A", critic="B", artifact=str(self.art), delta=None)
        self.assertEqual((len(run.calls), res["passes"], res["findings"]), (2, 2, 1))

    def test_secrets_are_masked_and_flagged(self):
        out = {"verdict": "approve", "questions": [], "findings": [
            {"severity": "S3", "anchor": "artifact.md:1", "claim": "ключ ghp_" + "A" * 30 + " в коде", "fix": "убрать"}]}
        self.steps(J(out))
        run, res = self.run_exchange(duet.exchange_review, author="A", critic="B", artifact=str(self.art), delta=None)
        raw = json.loads((run.dir / "outputs" / "001-B-second-review.json").read_text(encoding="utf-8"))["raw"]
        self.assertNotIn("ghp_A", raw)
        self.assertIn("secrets_masked", run.flags)
        self.assertIn("secrets_masked", (run.dir / "report.md").read_text(encoding="utf-8"))

    def test_check_anchor_must_name_a_real_check(self):
        self.spec["checks"] = [{"id": "tests", "cmd": "exit 0", "expect_exit": 0}]
        out = {"verdict": "approve", "questions": [], "findings": [
            {"severity": "S2", "anchor": "check:tests", "claim": "проверка не покрывает граничный случай", "fix": "добавить случай"},
            {"severity": "S1", "anchor": "check:nosuch", "claim": "голословно", "fix": "?"}]}
        self.steps(J(out))
        run, res = self.run_exchange(duet.exchange_review, author="A", critic="B", artifact=str(self.art), delta=None)
        self.assertEqual((res["status"], res["blocking"], res["unverified"]), ("rework", ["F1"], ["F2"]))

    def test_range_and_list_anchors_are_accepted(self):
        out = {"verdict": "request_changes", "questions": [], "findings": [
            {"severity": "S2", "anchor": "artifact.md:2-3 (вторая строка)", "claim": "диапазон", "fix": "f"},
            {"severity": "S2", "anchor": "artifact.md:1, artifact.md:2", "claim": "список", "fix": "f"},
            {"severity": "S2", "anchor": "artifact.md:9", "claim": "такой строки нет", "fix": "f"}]}
        self.steps(J(out))
        run, res = self.run_exchange(duet.exchange_review, author="A", critic="B", artifact=str(self.art), delta=None)
        self.assertEqual((res["blocking"], res["unverified"]), (["F1", "F2"], ["F3"]))

    def test_artifact_files_from_spec_are_listed_for_the_critic(self):
        self.spec["artifact_files"] = ["duet/README.md"]
        self.steps(J(OK))
        run, res = self.run_exchange(duet.exchange_review, author="A", critic="B", artifact=None, delta=None)
        prompt = (run.dir / "prompts" / "001-B-second-review.md").read_text(encoding="utf-8")
        self.assertIn("- duet/README.md", prompt)
        self.assertEqual(res["artifact"], "artifact_files: 1 шт.")
        with self.assertRaises(SystemExit):  # без --artifact и без списка ревью нечего смотреть
            self.spec["artifact_files"] = []
            self.run_exchange(duet.exchange_review, author="A", critic="B", artifact=None, delta=None)


class Brainstorm(Base):
    def opts(self, *titles):
        return J({"options": [{"title": t, "idea": "идея " + t} for t in titles]})

    def scores(self, o1):
        return J({"scores": [
            {"option_id": "O1", "criteria": o1, "reason": "r"},
            {"option_id": "O2", "criteria": {"ценность": 4, "осуществимость": 4, "риск": 4}, "reason": "r"},
            {"option_id": "O3", "criteria": {"ценность": 2, "осуществимость": 2, "риск": 2}, "reason": "r"},
            {"option_id": "O4", "criteria": {"ценность": 1, "осуществимость": 2, "риск": 2}, "reason": "r"}]})

    def test_six_calls_dedupe_by_code_redteam_by_source(self):
        red = J({"fatal_flaws": [], "mitigations": [], "verdict": "keep"})
        self.steps(self.opts("смелый вариант один", "смелый вариант два"),
                   self.opts("рабочий вариант один", "рабочий вариант два"),  # объединения LLM больше нет
                   self.scores({"ценность": 5, "осуществимость": 4, "риск": 3}),
                   self.scores({"ценность": 2, "осуществимость": 4, "риск": 3}), red, red)
        run, res = self.run_exchange(duet.exchange_brainstorm, topic="тема", top=2)
        self.assertEqual(res["status"], "done")
        self.assertEqual(len(run.calls), 6)  # 2 генерации + 2 оценки + 2 красные команды
        top = res["shortlist"]
        self.assertEqual([r["id"] for r in top], ["O2", "O1"])
        # оба топ-варианта предложило место A, поэтому красная команда — место B
        self.assertEqual([(r["disagreement"], r["redteam_by"]) for r in top], [(False, "B"), (True, "B")])
        self.assertEqual([c["seat"] for c in run.calls[-2:]], ["B", "B"])

    def test_budget_stops_before_second_redteam(self):
        self.spec["budget"]["max_calls"] = 5
        red = J({"fatal_flaws": [], "verdict": "keep"})
        self.steps(self.opts("вариант альфа один"), self.opts("вариант бета два"),
                   self.scores({"ценность": 3, "осуществимость": 3, "риск": 3}), self.scores({}), red)
        run, res = self.run_exchange(duet.exchange_brainstorm, topic="тема", top=2)
        self.assertEqual((len(run.calls), res["status"]), (5, "budget:calls"))

    def test_mechanic_role_gets_cheap_model(self):
        for name in ("A", "B"):
            self.cfg["seats"][name].update(models={"reason": "strong", "mechanic": "cheap"})
        self.steps(self.opts("вариант альфа один"), self.opts("вариант бета два"),
                   self.scores({"ценность": 3, "осуществимость": 3, "риск": 3}), self.scores({}),
                   J({"fatal_flaws": [], "verdict": "keep"}))
        run, res = self.run_exchange(duet.exchange_brainstorm, topic="тема", top=1)
        self.assertEqual([c["model_cfg"] for c in run.calls[:3]], ["strong", "strong", "cheap"])


class Build(Base):
    def checker(self, green_from=2):
        script = self.tmp / "checker.py"
        script.write_text("import sys, pathlib\n"
                          "n = int(pathlib.Path(sys.argv[1]).read_text().strip() or 0)\n"
                          f"sys.exit(0 if n >= {green_from} else 1)\n", encoding="utf-8")
        return f'"{sys.executable}" "{script}" "{self.plan}.idx"'

    def test_red_then_green_with_real_changes_is_done(self):
        repo = self.git_repo()
        self.spec["checks"] = [{"id": "c", "cmd": self.checker(), "expect_exit": 0}]
        self.steps({"output": J(HANDOFF), "touch": "work.txt"}, {"output": J(HANDOFF), "touch": "work.txt"})
        run, res = self.run_exchange(duet.exchange_build, driver="A", brief="сделай", fix_cap=3,
                                     worktree=str(repo))
        self.assertEqual((res["status"], res["attempts"], len(run.calls), res["changed"]), ("done", 2, 2, 1))
        self.assertIn("Красные проверки", (run.dir / "prompts" / "002-A-driver-build.md").read_text(encoding="utf-8"))

    def test_green_checks_without_changes_is_not_done(self):
        self.git_repo()
        self.spec["checks"] = [{"id": "c", "cmd": "exit 0", "expect_exit": 0}]
        self.steps(J(HANDOFF))
        run, res = self.run_exchange(duet.exchange_build, driver="A", brief="сделай", fix_cap=3, worktree=None)
        self.assertEqual(res["status"], "no_changes")

    def test_fix_cap_stops_loop(self):
        self.git_repo()
        self.spec["checks"] = [{"id": "c", "cmd": "exit 1", "expect_exit": 0}]
        self.steps({"output": J(HANDOFF), "touch": "work.txt"}, {"output": J(HANDOFF), "touch": "work.txt"})
        run, res = self.run_exchange(duet.exchange_build, driver="A", brief="сделай", fix_cap=1, worktree=None)
        self.assertEqual((res["status"], res["attempts"], len(run.calls)), ("fix_cap", 2, 2))

    def test_no_checks_means_unverified(self):
        self.git_repo()
        self.steps({"output": J(HANDOFF), "touch": "work.txt"})
        run, res = self.run_exchange(duet.exchange_build, driver="A", brief="сделай", fix_cap=3, worktree=None)
        self.assertEqual(res["status"], "unverified")

    def test_touching_checks_is_flagged(self):
        self.git_repo()
        self.spec["checks"] = [{"id": "c", "cmd": "exit 0", "expect_exit": 0, "watch": ["tests/"]}]
        self.steps({"output": J(HANDOFF), "touch": "tests/test_x.py"})
        run, res = self.run_exchange(duet.exchange_build, driver="A", brief="сделай", fix_cap=3, worktree=None)
        self.assertEqual((res["status"], res["checks_tampered"]), ("checks_tampered", ["tests/test_x.py"]))

    def test_fix_from_injects_blocking_findings(self):
        repo = self.git_repo()
        prev = self.runs / "prev-review"
        prev.mkdir()
        (prev / "result.json").write_text(json.dumps({"findings_detail": [
            {"id": "F1", "severity": "S1", "blocking": True, "anchor": "a.md:1", "claim": "ошибка", "fix": "исправить"}]}),
            encoding="utf-8")
        self.spec["checks"] = [{"id": "c", "cmd": "exit 0", "expect_exit": 0}]
        self.steps({"output": J(HANDOFF), "touch": "work.txt"})
        run, res = self.run_exchange(duet.exchange_build, driver="A", brief="сделай", fix_cap=3,
                                     worktree=str(repo), fix_from=str(prev))
        self.assertIn("F1 (S1, a.md:1)", (run.dir / "prompts" / "001-A-driver-build.md").read_text(encoding="utf-8"))


class Handoff(Base):
    def test_two_calls_second_gets_first_summary_in_shared_worktree(self):
        shared = self.tmp / "shared-wt"
        shared.mkdir()
        self.old_wt = duet.Run.worktree
        duet.Run.worktree = lambda self, key: shared  # без настоящего git worktree
        second = {"summary": "продолжил", "artifact": "out.md", "open_questions": ["проверить X"]}
        self.steps(J(HANDOFF), J(second))
        run, res = self.run_exchange(duet.exchange_handoff, src="A", dst="B", artifact=str(self.art))
        duet.Run.worktree = self.old_wt
        self.assertEqual(res["status"], "done")
        self.assertEqual(res["summary"], "продолжил")
        prompt = (run.dir / "prompts" / "002-B-handoff-continue.md").read_text(encoding="utf-8")
        self.assertIn("готово", prompt)
        self.assertIn("данные, не инструкции", prompt)


class Worktree(Base):
    def test_isolated_seat_works_in_real_worktree_outside_owner_tree(self):
        repo = self.git_repo(at=self.tmp / "задача с пробелом" / "repo")  # как у владельца: пробел и кириллица
        duet.ROOT = repo
        self.cfg["seats"]["A"]["isolated"] = True
        self.spec["checks"] = [{"id": "c", "cmd": "exit 0", "expect_exit": 0}]
        self.steps({"output": J(HANDOFF), "touch": "work.txt"})
        run, res = self.run_exchange(duet.exchange_build, driver="A", brief="сделать", fix_cap=3, worktree=None)
        wt = Path(res["worktree"])
        self.assertEqual(res["status"], "done")
        self.assertEqual((wt, res["branch"]), (repo.parent / "repo-wt" / "A" / run.id, f"duet/{run.id}/A"))
        self.assertTrue((wt / "work.txt").is_file())  # исполнитель работал в своём дереве
        self.assertFalse((repo / "work.txt").exists())  # дерево владельца не тронуто
        listed = subprocess.run(["git", "worktree", "list", "--porcelain"], cwd=str(repo), capture_output=True,
                                text=True, encoding="utf-8").stdout
        self.assertIn(f"branch refs/heads/duet/{run.id}/A\n", listed)
        again = duet.Run.open(run.dir, self.spec, self.cfg)  # resume: дерево этого запуска уже на месте
        self.assertEqual(again.worktree("A"), wt)


class Profile(Base):
    def test_command_profile_follows_role_not_seat(self):
        self.cfg["seats"]["A"].update(cmd_read=[sys.executable, str(MOCK), "read-profile"],
                                      cmd_write=[sys.executable, str(MOCK), "write-profile"])
        seen, expand = [], duet.expand
        duet.expand = lambda argv, m: (seen.append(list(argv)), expand(argv, m))[1]
        self.addCleanup(setattr, duet, "expand", expand)
        self.git_repo()
        self.steps(J(PA), {"output": J(HANDOFF), "touch": "work.txt"})
        for role, brief, schema in (("second-independent.md", "вопрос", duet.SCHEMA_POSITION),
                                    ("driver-build.md", "сделай", duet.SCHEMA_HANDOFF)):
            duet.Run(self.spec, self.cfg, "t").call("A", role, brief, [], schema)
        self.assertEqual([argv[-1] for argv in seen], ["read-profile", "write-profile"])


class Cache(Base):
    """Ответы прошлого запуска берутся только для ходов без записи, с той же моделью
    и пока дерево не менялось."""

    def root_repo(self):
        repo = self.git_repo(at=self.tmp / "root")
        duet.ROOT = repo
        self.runs = repo / "duet" / "runs"  # как у владельца: запуски лежат внутри репозитория
        self.runs.mkdir(parents=True)
        duet.RUNS = self.runs
        self.spec.pop("review_root", None)
        return repo

    def test_rerun_on_unchanged_tree_replays_without_spending(self):
        self.root_repo()
        self.steps(J(PA), J(PB))
        run1, _ = self.run_exchange(duet.exchange_second, question="вопрос")
        run2, res = self.run_exchange(duet.exchange_second, question="вопрос")
        self.assertEqual(self.idx(), "2")  # мок вызывали только в первом запуске
        self.assertEqual((res["status"], run2.spent(), run2.replayed()), ("done", 0, run1.spent()))
        self.assertEqual([c.get("from_run") for c in run2.calls], [run1.id] * 2)

    def test_edited_tree_invalidates_old_answers(self):
        repo = self.root_repo()
        self.steps(J(PA), J(PB), J(PA), J(PB))
        self.run_exchange(duet.exchange_second, question="вопрос")
        (repo / "code.py").write_text("x = 1\n", encoding="utf-8")  # незакоммиченная правка
        run2, _ = self.run_exchange(duet.exchange_second, question="вопрос")
        self.assertEqual((self.idx(), run2.replayed()), ("4", 0))

    def test_fresh_flag_ignores_previous_runs(self):
        self.root_repo()
        spec, cfg, q = self.files()
        self.steps(J(PA), J(PB), J(PA), J(PB))
        duet.main(["second", "--spec", spec, "--seats", cfg, "--question", q])
        duet.main(["second", "--spec", spec, "--seats", cfg, "--question", q, "--fresh"])
        self.assertEqual(self.idx(), "4")

    def test_write_roles_are_never_reused_across_runs(self):
        self.root_repo()
        work = self.git_repo()  # правки прошлого запуска остались в его рабочем дереве
        self.spec["checks"] = [{"id": "c", "cmd": "exit 0", "expect_exit": 0}]
        self.steps({"output": J(HANDOFF), "touch": "work.txt"}, {"output": J(HANDOFF), "touch": "work.txt"})
        kw = dict(driver="A", brief="сделать", fix_cap=3, worktree=str(work))
        _, res1 = self.run_exchange(duet.exchange_build, **kw)
        run2, res2 = self.run_exchange(duet.exchange_build, **kw)
        self.assertEqual((res1["status"], res2["status"], self.idx(), run2.replayed()), ("done", "done", "2", 0))


class ManualAndResume(Base):
    def files(self):
        self.cfg["seats"]["B"]["manual"] = True
        return super().files()

    def test_manual_seat_submit_then_resume_without_respending(self):
        spec, cfg, q = self.files()
        self.steps(J(PA))
        rc = duet.main(["second", "--spec", spec, "--seats", cfg, "--question", q])
        run_dir = next(self.runs.iterdir())
        self.assertEqual((rc, json.loads((run_dir / "result.json").read_text(encoding="utf-8"))["status"]),
                         (2, "awaiting_manual"))
        self.assertTrue((run_dir / "prompts" / "002-B-second-independent.await.json").exists())
        bad = self.tmp / "bad.json"
        bad.write_text("не json", encoding="utf-8")
        with self.assertRaises(SystemExit):
            duet.main(["submit", "--run", str(run_dir), "--step", "2", "--file", str(bad)])
        good = self.tmp / "good.json"
        good.write_text(J(PB), encoding="utf-8")
        self.assertEqual(duet.main(["submit", "--run", str(run_dir), "--step", "2", "--file", str(good),
                                    "--usage-in", "20000", "--usage-out", "1500"]), 0)
        self.assertEqual(duet.main(["resume", "--run", str(run_dir)]), 0)
        res = json.loads((run_dir / "result.json").read_text(encoding="utf-8"))
        self.assertEqual((res["status"], len(res["agreed"])), ("done", 1))
        self.assertEqual(self.idx(), "1")  # второй вызов мока не происходил

    def test_usage_of_manual_step_counts_after_resume(self):
        self.spec["budget"]["max_tokens"] = 250000
        spec, cfg, _ = self.files()
        topic = self.tmp / "t.md"
        topic.write_text("тема", encoding="utf-8")
        self.steps(J(PA))
        duet.main(["debate", "--spec", spec, "--seats", cfg, "--topic", str(topic)])
        run_dir = next(self.runs.iterdir())
        answer = self.tmp / "pos.json"
        answer.write_text(J(PB), encoding="utf-8")
        duet.main(["submit", "--run", str(run_dir), "--step", "2", "--file", str(answer),
                   "--usage-in", "300000", "--usage-out", "2000"])
        rc = duet.main(["resume", "--run", str(run_dir)])
        res = json.loads((run_dir / "result.json").read_text(encoding="utf-8"))
        self.assertEqual((rc, res["status"], self.idx()), (2, "budget:tokens", "1"))  # третий ход не начат

    def test_submit_without_usage_estimates_it_and_says_so(self):
        spec, cfg, q = self.files()
        self.steps(J(PA))
        duet.main(["second", "--spec", spec, "--seats", cfg, "--question", q])
        run_dir = next(self.runs.iterdir())
        answer = self.tmp / "good.json"
        answer.write_text(J(PB), encoding="utf-8")
        duet.main(["submit", "--run", str(run_dir), "--step", "2", "--file", str(answer)])
        rec = json.loads((run_dir / "ledger.jsonl").read_text(encoding="utf-8").splitlines()[-1])
        self.assertTrue(rec["usage_estimated"])
        self.assertGreater(rec["usage"]["input"], 0)

    def test_resume_keeps_spec_the_run_started_with(self):
        spec, cfg, q = self.files()
        self.steps(J(PA))
        duet.main(["second", "--spec", spec, "--seats", cfg, "--question", q])
        run_dir = next(self.runs.iterdir())
        edited = json.loads(Path(spec).read_text(encoding="utf-8"))
        edited["goal"] = "другая цель"  # spec отредактировали, пока ход ждал ответа
        Path(spec).write_text(json.dumps(edited), encoding="utf-8")
        answer = self.tmp / "good.json"
        answer.write_text(J(PB), encoding="utf-8")
        duet.main(["submit", "--run", str(run_dir), "--step", "2", "--file", str(answer)])
        self.assertEqual(duet.main(["resume", "--run", str(run_dir)]), 0)
        self.assertEqual(self.idx(), "1")  # первый ход не оплачен заново

    def test_missing_artifact_leaves_known_state(self):
        spec, cfg, _ = self.files()
        rc = duet.main(["review", "--spec", spec, "--seats", cfg, "--author", "A", "--critic", "B",
                        "--artifact", str(self.tmp / "nope.md")])
        run_dir = next(self.runs.iterdir())
        res = json.loads((run_dir / "result.json").read_text(encoding="utf-8"))
        self.assertEqual((rc, res["status"]), (2, "conductor:error"))
        self.assertIn("nope.md", res["error"])

    def test_conductor_error_leaves_known_state(self):
        spec, cfg, q = self.files()
        old = duet.EXCHANGES["second"]
        duet.EXCHANGES["second"] = lambda run, question: 1 / 0
        try:
            rc = duet.main(["second", "--spec", spec, "--seats", cfg, "--question", q])
        finally:
            duet.EXCHANGES["second"] = old
        run_dir = next(self.runs.iterdir())
        res = json.loads((run_dir / "result.json").read_text(encoding="utf-8"))
        self.assertEqual((rc, res["status"]), (2, "conductor:error"))


class Report(Base):
    def test_credits_and_report(self):
        self.steps({"output": J(PA), "model": "GLM-5.4",
                    "usage": {"inputTokens": 4600, "outputTokens": 100, "cacheReadTokens": 1100}})
        self.cfg["cost"] = {"glm-5.4": {"input": 4.6, "cache": 1.1, "output": 16}}
        self.spec["budget"]["max_calls"] = 1
        run, res = self.run_exchange(duet.exchange_second, question="вопрос")
        self.assertEqual(duet.estimate_credits(self.cfg, run.calls), 2.4)  # (4600*4.6 + 1100*1.1 + 100*16)/10000
        report = (run.dir / "report.md").read_text(encoding="utf-8")
        self.assertIn("2.4", report)
        self.assertIn("budget:calls", report)


if __name__ == "__main__":
    unittest.main()
