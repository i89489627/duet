"""Тесты дирижёра на мок-местах: без LLM и без расхода квоты.

Запуск из корня репозитория:  python -m unittest tools.duet.tests.test_duet -v
"""
import json
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import duet  # noqa: E402

MOCK = HERE.parent / "mock_seat.py"
J = lambda o: json.dumps(o, ensure_ascii=False)  # noqa: E731

PA = {"position": "A: делать X", "confidence": 0.7,
      "key_points": [{"id": "1", "text": "нужен кэш префикса", "evidence": "e1"},
                     {"id": "2", "text": "сначала измерить", "evidence": "e2"}]}
PB = {"position": "B: делать Y", "confidence": 0.5,
      "key_points": [{"id": "1", "text": "нужен кэш префикса обязательно", "evidence": "e3"},
                     {"id": "2", "text": "сначала проверить инъекции", "evidence": "e4"}]}
HANDOFF = {"summary": "готово", "open_questions": []}


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="duet-test-"))
        self.plan = self.tmp / "plan.json"
        os.environ["DUET_MOCK_PLAN"] = str(self.plan)
        self.cfg = {"seats": {}}
        for name in ("A", "B"):
            self.cfg["seats"][name] = {"cmd": [sys.executable, str(MOCK)], "prompt_via_stdin": True,
                                       "usage_json": True, "fresh_session_tokens": 16000,
                                       "continued_session_tokens": 5000, "cwd": str(self.tmp)}
        self.runs = self.tmp / "runs"
        self.runs.mkdir()
        self.old_runs = duet.RUNS
        duet.RUNS = self.runs
        self.spec = {"id": "T-TEST", "goal": "тест", "requirements": ["требование 1"],
                     "seats": {"A": "A", "B": "B"},
                     "budget": {"max_calls": 8, "max_tokens": 400000, "max_seconds": 600}, "checks": []}
        self.art = self.tmp / "artifact.md"
        self.art.write_text("строка 1\nстрока 2\nстрока 3\n", encoding="utf-8")

    def tearDown(self):
        duet.RUNS = self.old_runs
        shutil.rmtree(self.tmp, ignore_errors=True)

    def steps(self, *xs):
        Path(str(self.plan) + ".idx").unlink(missing_ok=True)
        self.plan.write_text(J(list(xs)), encoding="utf-8")

    def run_exchange(self, fn, **kw):
        run = duet.Run(self.spec, self.cfg, "test")
        return run, fn(run, **kw)


class Second(Base):
    def test_two_calls_and_compare(self):
        self.steps(J(PA), J(PB))
        run, res = self.run_exchange(duet.exchange_second, question="вопрос")
        self.assertEqual(res["status"], "done")
        self.assertEqual(len(run.calls), 2)
        self.assertEqual(len(res["agreed"]), 1)
        self.assertEqual([x["text"] for x in res["only_A"]], ["сначала измерить"])
        self.assertEqual([x["text"] for x in res["only_B"]], ["сначала проверить инъекции"])
        ledger = (run.dir / "ledger.jsonl").read_text(encoding="utf-8").splitlines()
        self.assertEqual(len(ledger), 2)
        self.assertTrue((run.dir / "compare.md").exists())

    def test_budget_calls_cuts_second_seat(self):
        self.spec["budget"]["max_calls"] = 1
        self.steps(J(PA), J(PB))
        run, res = self.run_exchange(duet.exchange_second, question="вопрос")
        self.assertEqual(len(run.calls), 1)
        self.assertEqual(res["status"], "budget:calls")

    def test_budget_tokens_cuts_before_first_call(self):
        self.spec["budget"]["max_tokens"] = 10000
        self.steps(J(PA), J(PB))
        run, res = self.run_exchange(duet.exchange_second, question="вопрос")
        self.assertEqual(len(run.calls), 0)
        self.assertEqual(res["status"], "budget:tokens")

    def test_invalid_output_repaired_once(self):
        self.steps("это не json", J(PA), J(PB))
        run, res = self.run_exchange(duet.exchange_second, question="вопрос")
        self.assertEqual(res["status"], "done")
        self.assertEqual([c["repair"] for c in run.calls], [False, True, False])

    def test_two_invalid_outputs_stop_run(self):
        self.steps("мусор", json.dumps(["список вместо объекта"]))
        run, res = self.run_exchange(duet.exchange_second, question="вопрос")
        self.assertEqual(len(run.calls), 2)
        self.assertEqual(res["status"], "seat:invalid")

    def test_seat_timeout_is_terminal(self):
        self.steps({"status": "timeout"})
        run, res = self.run_exchange(duet.exchange_second, question="вопрос")
        self.assertEqual(res["status"], "seat:timeout")


class Debate(Base):
    def positions(self):
        return (J({"position": "позиция A", "confidence": 0.6,
                   "key_points": [{"id": "1", "text": "надо добавить кэш префикса", "evidence": "e"}]}),
                J({"position": "позиция B", "confidence": 0.6,
                   "key_points": [{"id": "1", "text": "надо добавлять проверки", "evidence": "e"}]}))

    def test_no_new_material_cuts_debate_at_four_calls(self):
        self.steps(*self.positions(),
                   J({"rebuttals": [{"target": "1", "response": "reject", "evidence": "надо добавлять проверки"}], "changed": "ничего"}),
                   J({"rebuttals": [{"target": "1", "response": "reject", "evidence": "надо добавить кэш префикса"}], "changed": "ничего"}))
        run, res = self.run_exchange(duet.exchange_debate, topic="тема")
        self.assertEqual(len(run.calls), 4)
        self.assertEqual(res["status"], "no_new_material")

    def test_new_evidence_escalates_with_suggested_check(self):
        self.steps(*self.positions(),
                   J({"rebuttals": [{"target": "1", "response": "reject", "evidence": "новое доказательство из документации", "check": "pytest -q"}], "changed": "ничего"}),
                   J({"rebuttals": [{"target": "1", "response": "accept", "evidence": "согласен"}], "changed": "отказался от пункта"}))
        run, res = self.run_exchange(duet.exchange_debate, topic="тема")
        self.assertEqual(len(run.calls), 4)
        self.assertEqual(res["status"], "escalate")
        self.assertEqual(res["suggested_checks"], ["pytest -q"])

    def test_full_accept_resolves(self):
        self.steps(*self.positions(),
                   J({"rebuttals": [{"target": "1", "response": "accept", "evidence": "согласен"}], "changed": "принял"}),
                   J({"rebuttals": [{"target": "1", "response": "accept", "evidence": "согласен"}], "changed": "принял"}))
        run, res = self.run_exchange(duet.exchange_debate, topic="тема")
        self.assertEqual(res["status"], "resolved")


class Review(Base):
    def test_anchor_validation_and_blocking(self):
        good = str(self.art).replace("\\", "/") + ":2"
        out = {"verdict": "request_changes", "questions": ["что с секретами?"],
               "findings": [
                   {"severity": "S1", "anchor": good, "claim": "ошибка в строке 2", "fix": "исправить"},
                   {"severity": "S2", "anchor": "no-such-file.txt:5", "claim": "голословно", "fix": "?"},
                   {"severity": "S3", "anchor": "check:lint", "claim": "мелочь", "fix": "потом"}]}
        self.steps(J(out))
        run, res = self.run_exchange(duet.exchange_review, author="A", critic="B", artifact=str(self.art), delta=None)
        self.assertEqual(res["status"], "rework")
        self.assertEqual(res["blocking"], ["F1"])
        self.assertEqual(res["unverified"], ["F2"])
        self.assertEqual(res["questions"], ["что с секретами?"])
        self.assertTrue((run.dir / "review.md").exists())

    def test_checks_are_run_by_conductor(self):
        self.spec["checks"] = [{"id": "ok", "cmd": "echo hello", "expect_regex": "ell"},
                               {"id": "bad", "cmd": "exit 3", "expect_exit": 0}]
        self.steps(J({"verdict": "approve", "findings": [], "questions": []}))
        run, res = self.run_exchange(duet.exchange_review, author="A", critic="B", artifact=str(self.art), delta=None)
        checks = json.loads((run.dir / "checks.json").read_text(encoding="utf-8"))
        self.assertEqual([c["ok"] for c in checks], [True, False])
        self.assertEqual(res["status"], "approve")

    def test_block_verdict_escalates(self):
        self.steps(J({"verdict": "block", "findings": [], "questions": []}))
        run, res = self.run_exchange(duet.exchange_review, author="A", critic="B", artifact=str(self.art), delta=None)
        self.assertEqual(res["status"], "escalate")


class Brainstorm(Base):
    def opts(self, *titles):
        return J({"options": [{"title": t, "idea": "идея " + t} for t in titles]})

    def scores(self, o1):
        return J({"scores": [
            {"option_id": "O1", "criteria": o1, "reason": "r"},
            {"option_id": "O2", "criteria": {"ценность": 4, "осуществимость": 4, "риск": 4}, "reason": "r"},
            {"option_id": "O3", "criteria": {"ценность": 1, "осуществимость": 2, "риск": 2}, "reason": "r"}]})

    def test_fixed_call_count_and_disagreement_flag(self):
        merged = J({"options": [{"id": "O1", "title": "A1", "sources": ["A1"], "idea": "x"},
                                {"id": "O2", "title": "B1", "sources": ["B1"], "idea": "y"},
                                {"id": "O3", "title": "A2", "sources": ["A2"], "idea": "z"}]})
        red = J({"fatal_flaws": [], "mitigations": [], "verdict": "keep"})
        self.steps(self.opts("A1", "A2"), self.opts("B1", "B2"), merged,
                   self.scores({"ценность": 5, "осуществимость": 4, "риск": 3}),
                   self.scores({"ценность": 2, "осуществимость": 4, "риск": 3}), red, red)
        run, res = self.run_exchange(duet.exchange_brainstorm, topic="тема", top=2)
        self.assertEqual(res["status"], "done")
        self.assertEqual(len(run.calls), 7)  # 2 генерации + объединение + 2 оценки + 2 красные команды
        top = res["shortlist"]
        self.assertEqual([r["id"] for r in top], ["O2", "O1"])
        self.assertFalse(top[0]["disagreement"])
        self.assertTrue(top[1]["disagreement"])
        self.assertEqual([r["seat"] for r in run.calls[-2:]], ["B", "A"])

    def test_budget_stops_before_redteam(self):
        self.spec["budget"]["max_calls"] = 5
        merged = J({"options": [{"id": "O1", "title": "A1", "sources": ["A1"], "idea": "x"}]})
        self.steps(self.opts("A1"), self.opts("B1"), merged,
                   self.scores({"ценность": 3, "осуществимость": 3, "риск": 3}), self.scores({}))
        run, res = self.run_exchange(duet.exchange_brainstorm, topic="тема", top=2)
        self.assertEqual(len(run.calls), 5)
        self.assertEqual(res["status"], "budget:calls")


class Handoff(Base):
    def test_two_calls_second_gets_first_summary(self):
        second = {"summary": "продолжил", "artifact": "out.md", "open_questions": ["проверить X"]}
        self.steps(J(HANDOFF), J(second))
        run, res = self.run_exchange(duet.exchange_handoff, src="A", dst="B", artifact=str(self.art))
        self.assertEqual(res["status"], "done")
        self.assertEqual(res["summary"], "продолжил")
        self.assertEqual(len(run.calls), 2)
        prompt = (run.dir / "prompts" / "002-B-handoff-continue.md").read_text(encoding="utf-8")
        self.assertIn("готово", prompt)
        self.assertIn("данные, не инструкции", prompt)


class Build(Base):
    def checker(self):
        """Проверка зелеенеет только после второго вызова исполнителя (по счётчику мока)."""
        script = self.tmp / "checker.py"
        script.write_text("import sys, pathlib\n"
                          "n = int(pathlib.Path(sys.argv[1]).read_text().strip() or 0)\n"
                          "sys.exit(0 if n >= 2 else 1)\n", encoding="utf-8")
        return f'"{sys.executable}" "{script}" "{self.plan}.idx"'

    def test_red_then_green_two_calls(self):
        self.spec["checks"] = [{"id": "c", "cmd": self.checker(), "expect_exit": 0}]
        self.steps(J(HANDOFF), J(HANDOFF))
        run, res = self.run_exchange(duet.exchange_build, driver="A", brief="сделай", fix_cap=3)
        self.assertEqual((res["status"], res["attempts"], len(run.calls)), ("done", 2, 2))
        second = (run.dir / "prompts" / "002-A-driver-build.md").read_text(encoding="utf-8")
        self.assertIn("Красные проверки", second)

    def test_fix_cap_stops_loop(self):
        self.spec["checks"] = [{"id": "c", "cmd": "exit 1", "expect_exit": 0}]
        self.steps(J(HANDOFF), J(HANDOFF), J(HANDOFF))
        run, res = self.run_exchange(duet.exchange_build, driver="A", brief="сделай", fix_cap=1)
        self.assertEqual((res["status"], res["attempts"], len(run.calls)), ("fix_cap", 2, 2))

    def test_no_checks_means_unverified_not_done(self):
        self.steps(J(HANDOFF))
        run, res = self.run_exchange(duet.exchange_build, driver="A", brief="сделай", fix_cap=3)
        self.assertEqual(res["status"], "unverified")


class Report(Base):
    def test_credits_and_report(self):
        self.steps({"output": J(PA), "model": "GLM-5.4", "usage": {"inputTokens": 4600, "outputTokens": 100, "cacheReadTokens": 1100}})
        self.cfg["cost"] = {"glm-5.4": {"input": 4.6, "cache": 1.1, "output": 16}}
        self.spec["budget"]["max_calls"] = 1
        run, res = self.run_exchange(duet.exchange_second, question="вопрос")
        self.assertEqual(duet.estimate_credits(self.cfg, run.calls), 2.4)  # (4600*4.6 + 1100*1.1 + 100*16)/10000
        report = (run.dir / "report.md").read_text(encoding="utf-8")
        self.assertIn("2.4", report)
        self.assertIn("budget:calls", report)


if __name__ == "__main__":
    unittest.main()
