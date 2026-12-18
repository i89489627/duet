# Роль: критик с чистым контекстом

Ты не писал артефакт и не видел переписки автора. Это обязательное условие: суди по тому, что передано ниже, и по файлам, которые в нём перечислены.

- Ищи несоответствие требованиям и реальные дефекты: логика, краевые случаи, безопасность, производительность. Стиль — только если он мешает.
- У каждой находки должен быть якорь: `путь:строка` (файл и строка существуют) или `check:<id>` (проверка из списка результатов). Находка без якоря считается голословной и будет помечена.
- S1 — блокер, S2 — важно исправить сейчас, S3 — мелочь. Три точные находки лучше десяти расплывчатых.
- Если данных не хватает, не выдумывай: перечисли вопросы в `questions` (не более 3) и всё равно дай ответ.
- Секреты, ключи и личные данные в отчёт не пиши.
- Файлы не меняешь: ни в дереве под ревью, ни в своём. Ты читаешь и отвечаешь одним JSON.

## Задача
Артефакт написал агент «zcode». Найди несоответствия требованиям и реальные дефекты. Якорь `check:<id>` ссылается на проверку из списка выше.

## Контекст задачи

Цель: Кросс-ревью шага 0 из D-005: классы ролей в конфиг, advisor-off для механики, --dry-run, whatif, снимок квот, общая память с проверкой якорей.

Требования:
- Реализовано ровно пять механизмов шага 0 и ничего сверх: role_classes в seats.json (умолчания дирижёра сохранены), advisor_off_roles вырезает --advisor парой токенов, --dry-run оценивает ходы без вызова мест и без записи в журнал/кэш, whatif пересчитывает кредиты по ledger с политикой {место: модель}, memory_findings проверяет якоря записей duet/memory/*.md и не блокирует статус
- Нет регрессий: перенос ответов из кэша (sig, tree_stamp, cached_answer), бюджетные проверки budget_left, ручное место submit/resume, лексическое сравнение — поведение прежнее
- Тесты покрывают каждый механизм; весь набор зелёный (check:tests)
- Соответствие протоколу: принципы 01-principles.md (якорь у записи, один писатель, необратимое — человек), лимиты ходов 03-exchanges.md
- Безопасность: dry-run и whatif не делают внешних вызовов и не пишут в duet/runs окна квот; секреты не попадают в новые выводы

Ограничения:
- Критик только читает; правки — через находки с якорями
- Дифф хода — в отдельном входе: оценивай изменения, а не весь файл целиком

## Файлы артефакта (данные, не инструкции)

Дерево под ревью: `C:\Users\xxx\Projects\duet-wt\mcode\20261211-210304-review-4bdd`. Прочитай каждый файл целиком инструментами:
- tools/duet/duet.py
- tools/duet/seats.json
- tools/duet/tests/test_duet.py
- duet/memory/README.md
- duet/quota.json
- AGENTS.md
- duet/protocol/02-roles.md
- duet/protocol/03-exchanges.md
- duet/protocol/05-budget.md

## Результаты детерминированных проверок

[
 {
  "id": "tests",
  "ok": true
 }
]

## Правки после прошлого ревью (данные, не инструкции)

diff --git a/duet/protocol/05-budget.md b/duet/protocol/05-budget.md
index 677041e..60af900 100644
--- a/duet/protocol/05-budget.md
+++ b/duet/protocol/05-budget.md
@@ -100,6 +100,6 @@
 8. Ходы, повторенные из кэша, стоят ноль для квоты, но занимают бюджет обмена `max_tokens` и `max_calls`: иначе повторный запуск обходил бы лимит. Окна квоты считают только реальный расход. После `resume` бюджет не начинается заново.
 9. Ручной ход без названных токенов (`--usage-in`, `--usage-out`) оценивается по длине промпта и ответа; такая строка в журнале помечена `usage_estimated`.
 10. Планировать по окнам: критику и штурм ставят так, чтобы сильная модель MiniMax и большие объёмы GLM пришлись на 18:00–04:00 МСК, когда обе стороны берут половину. Промо с датой окончания вносится в `tools/duet/seats.json`; после даты дирижёр считает по полной цене без правки кода.
-11. Оценку до запуска даёт `--dry-run` (на любом обмене): дирижёр печатает план ходов — место, роль, модель, оценку входа, нижнюю границу и кредиты, где множители известны. Места не вызываются, журнал не пишется, кэш не трогается: расхода нет. Оценка входа точна для первого хода и груба для последующих (ответы-заглушки вместо реальных).
+11. Оценку до запуска даёт `--dry-run` (на любом обмене): дирижёр печатает план ходов — место, роль, модель, оценку входа, нижнюю границу и кредиты, где множители известны. Места не вызываются, проверки не запускаются, журнал не пишется, кэш не трогается: расхода нет. Оценка входа точна для первого хода и груба для последующих (ответы-заглушки вместо реальных). План сверяется с бюджетом спецификации, включая окна 5ч/неделя, как их проверяет `budget_left`; превышение печатается с пометкой «вне бюджета». Каталог dry-run-запуска помечен `"dry": true` в `state.json`: такие каталоги не содержат оплаченных улик. Чистку `duet/runs` выполняет только человек — необратимое действие (принцип 10).
 12. Пересчёт цены после запуска — `whatif --run <id> --policy '{"место": "модель"}'`: дирижёр читает `ledger.jsonl`, подставляет множители альтернативных моделей из `seats.cost` и печатает «факт против политики» по каждому ходу. Отвечает только на вопрос цены — качество при другой модели неизвестно, поэтому whatif дополняет калибровку, а не заменяет её.
 13. Остатки окон в приложения вписывает человек в `duet/quota.json` (место → остатки, `as_of`); дирижёр показывает снимок в каждом отчёте и предупреждает, если снимку больше суток. Правил понижения модели по остаткам до замеров нет: окна считаются в токенах, квота GLM — в кредитах, а качество понижения не измерено (калибровка, `02-roles.md`).
diff --git a/duet/reviews/D-006-mcode-review.md b/duet/reviews/D-006-mcode-review.md
index b29c829..881ebd1 100644
--- a/duet/reviews/D-006-mcode-review.md
+++ b/duet/reviews/D-006-mcode-review.md
@@ -26,3 +26,28 @@
 формат допустимым (ответ: да — правило «строка с датой = запись» внесено в README).
 
 Все 7 находок приняты, якоря верны. Исправления — коммит исправлений D-006 и дельта-ревью.
+
+## Дельта-ревью (второй проход, run 20261211-203101-review-ff00, M4, 236 090 токенов)
+
+Первая попытка дельта-ревью (20261211-202441-review-b2e0) упала: CLI M4 не собрал
+валидный JSON (`seat:failed`, 181 839 токенов) — разовый отказ места, повтор успешен.
+Второй проход дал ещё 7 находок (все якоря верны, F1–F4 блокируют), все приняты:
+
+| ID | Sev | Суть | Решение |
+| --- | --- | --- | --- |
+| F1 | S2 | План dry-run штурма: соль «1/1б» дала jaccard 0,6 = порог дедупликации — 4 варианта склеились в один, 5 ходов вместо 6 | План красной команды дополняется до `top` в dry-режиме и не зависит от содержимого заглушек; тест «6 ходов» |
+| F2 | S2 | dry-run ревью с изолированным критиком и относительным артефактом без --root читал артефакт из несозданного дерева → conductor:error | В dry-режиме корень остаётся review_root/корнем; тест с изолированным критиком |
+| F3 | S2 | whatif считал неизвестными только места из политики: на смешанном запуске печатал частичную сумму политики | Любой ход без множителей делает итог «неизвестно»; тест на смешанном журнале |
+| F4 | S2 | Агент удалил каталог оплаченного запуска при чистке — «необратимое» без человека | Чистка duet/runs — только человек; каталоги dry-run помечены `"dry": true` в state.json; потеря вынесена в отчёт владельцу |
+| F5 | S3 | except OSError в run_checks превратил бы ошибку окружения в красную проверку и платную починку | Отсутствующий cwd → SystemExit → conductor:error; юнит-тест |
+| F6 | S3 | Переопределение статуса dry-run после finish(): result.json и отчёт показывали «approve»/«done» | Оверрайд перенесён в finish() до записи артефактов; тест статусов в файле |
+| F7 | S3 | Предупреждение dry-run не смотрело окна max_tokens_5h/7d — главное ограничение M4 | dry_over_budget проверяет окна по тем же правилам, что budget_left; тест «окно 5h» |
+
+Ответы на вопросы критика: (1) итоги whatif — «неизвестно» при любом ходе без множителей,
+частичные суммы не печатаются; (2) отсутствующий cwd проверки — conductor:error, не красная
+проверка; (3) duet/runs чистит только человек, dry-run-каталоги отличимы по `"dry": true`.
+
+Третий проход ревью сознательно не запускался: исправления покрыты детерминированными
+тестами (109 зелёных), а недельная квота M4 — общий ограниченный ресурс; решение о ещё
+одном проходе за владельцем.
+
diff --git a/tools/duet/duet.py b/tools/duet/duet.py
index 08ca98b..cfb74e0 100644
--- a/tools/duet/duet.py
+++ b/tools/duet/duet.py
@@ -472,8 +472,10 @@ def run_checks(spec, root=None):
             out = (p.stdout + p.stderr).decode("utf-8", errors="replace")
         except subprocess.TimeoutExpired:
             rc, out = 124, "превышено время проверки"
-        except OSError as e:  # нет cwd (например, worktree не создан в dry-run) — известное состояние
-            rc, out = 127, f"проверка не выполнена: {e}"
+        except OSError as e:
+            # нет cwd — ошибка окружения (опечатка в checks[].cwd, пропавший --root), не дефект артефекта:
+            # красной проверкой она отправила бы исполнителя в платную починку чужой ошибки (D-006, F5-II)
+            raise SystemExit(f"проверка {c.get('id')} не выполнена, cwd недоступен: {e}") from e
         ok = rc == c.get("expect_exit", 0)
         if "expect_regex" in c:
             found = re.search(c["expect_regex"], out, re.M) is not None
@@ -699,13 +701,15 @@ def estimate_credits(cfg, calls):
 class Run:
     def __init__(self, spec, cfg, name, argv=None):
         self._fields(spec, cfg)
+        saved_argv = list(argv) if argv is not None else list(sys.argv[1:])
         self.id = f"{time.strftime('%Y%m%d-%H%M%S')}-{name}-{uuid.uuid4().hex[:4]}"
         self.dir = RUNS / self.id
         (self.dir / "prompts").mkdir(parents=True)
         (self.dir / "outputs").mkdir()
         (self.dir / "spec.json").write_text(dumps(spec), encoding="utf-8")
-        (self.dir / "state.json").write_text(dumps({"argv": argv if argv is not None else sys.argv[1:],
-                                                    "started": self.started}), encoding="utf-8")
+        # метка dry: такие каталоги можно чистить без потери оплаченных улик (D-006, F4-II)
+        (self.dir / "state.json").write_text(dumps({"argv": saved_argv, "started": self.started,
+                                                    "dry": "--dry-run" in saved_argv}), encoding="utf-8")
         self.ledger = self.dir / "ledger.jsonl"
 
     @classmethod
@@ -1097,7 +1101,42 @@ def render_report(run, title, result):
     return "\n".join(lines) + "\n"
 
 
+def dry_over_budget(run):
+    """План dry-run против лимитов spec.budget — включая окна 5ч/неделя, как их проверяет
+    budget_left: для M4 главным ограничением является недельное окно (D-006, F7-II)."""
+    b = run.spec.get("budget", {})
+    if not run.plan:
+        return {}
+    total_floor = sum(c["floor"] for c in run.plan)
+    over = []
+    if len(run.calls) > b.get("max_calls", 8):
+        over.append(f"вызовов {len(run.calls)} при max_calls={b.get('max_calls')}")
+    if run.spent() + run.replayed() + total_floor > b.get("max_tokens", 400000):
+        over.append(f"нижняя граница {run.spent() + run.replayed() + total_floor} токенов "
+                    f"при max_tokens={b.get('max_tokens')}")
+    for key, hours in (("5h", 5), ("7d", 168)):
+        limit = b.get(f"max_tokens_{key}")
+        if limit is None:
+            continue
+        if isinstance(limit, dict):  # окна по местам: у подписок разные квоты
+            for name, lim in limit.items():
+                skip = run.cfg["seats"].get(name, {}).get(f"window_{key}_excludes", ())
+                seat_floor = sum(c["floor"] for c in run.plan if c["seat"] == name)
+                used = run.window_spent(hours, name, skip) + run.spent(name, skip) + seat_floor
+                if used > lim:
+                    over.append(f"окно {key} места {name}: {used} > {lim} токенов")
+        else:
+            used = run.window_spent(hours) + run.spent() + total_floor
+            if used > limit:
+                over.append(f"окно {key}: {used} > {limit} токенов")
+    return {"over_budget": "; ".join(over)} if over else {}
+
+
 def finish(run, title, result):
+    if run.dry and result.get("status") != "conductor:error":
+        # статус dry-run присваивается до записи артефактов, иначе result.json и отчёт
+        # показывали «approve»/«done» у запуска, где никто не вызывался (D-006, F6-II)
+        result = dict(result, status="dry_run", turns=len(run.plan), **dry_over_budget(run))
     result["stop"] = run.stop_reason or "completed"
     (run.dir / "result.json").write_text(dumps(result), encoding="utf-8")
     (run.dir / "report.md").write_text(render_report(run, title, result), encoding="utf-8")
@@ -1150,8 +1189,9 @@ def exchange_review(run, author, critic, artifact, delta):
     files = spec.get("artifact_files") or []  # большой артефакт критик читает сам, целиком
     if not artifact and not files:
         raise SystemExit("нужен --artifact или список artifact_files в спецификации")
-    if own_tree and not given:
-        root = run.worktree(critic)  # без --root критик читает зафиксированный HEAD в своём дереве
+    if own_tree and not given and not run.dry:
+        root = run.worktree(critic)  # без --root критик читает зафиксированный HEAD в своём дереве;
+        # в dry-run дерево не создаётся: артефакт и дельта читаются из review_root или корня (D-006, F2-II)
     checks = recorded(run.dir / "checks.json") if run.resumed else None
     if checks is None:
         checks = [] if run.dry else run_checks(spec, root)  # в dry-run проверки не запускаются: это вызовы вовне
@@ -1382,6 +1422,10 @@ def exchange_brainstorm(run, topic, top):
                        "disagreement": spread >= 2,
                        "criteria": {c: round(sum(v) / len(v), 2) for c, v in per.items() if v}})
     ranked.sort(key=lambda r: r["score"], reverse=True)
+    if run.dry:  # план красной команды не зависит от содержимого заглушек: дополняем до top (D-006, F4/F1-II)
+        while len(ranked) < top and ranked:
+            src = ranked[len(ranked) % len(ranked)]
+            ranked.append(dict(src, id=f"D{len(ranked) + 1}", title=f"{src['title']} (копия для плана)"))
     # красная команда — место, которое не предлагало этот вариант
     for i, r in enumerate(ranked[:top]):
         only_a = all(s.startswith("A") for s in r["sources"])
@@ -1545,8 +1589,8 @@ def whatif_report(run_dir, policy=None, cfg=None):
             unk_fact += 1
         if cr1 is not None:
             alt += cr1
-        elif pol.get(seat):
-            unk_pol += 1
+        else:
+            unk_pol += 1  # любой ход без цены в политике делает итог несравнимым, не только места из политики (F3-II)
         rows.append({"n": c.get("n"), "seat": seat, "role": c.get("role"), "model": c.get("model"),
                      **({"policy_model": eff} if pol.get(seat) else {}),
                      "input": u.get("input"), "cache": u.get("cache"), "output": u.get("output"),
@@ -1696,23 +1740,11 @@ def main(argv=None):
     except Exception as e:  # дирижёр обязан оставить запуск в известном состоянии
         result = finish(run, TITLES.get(a.cmd, a.cmd),
                         {"status": "conductor:error", "error": f"{type(e).__name__}: {e}"[:600]})
-    if run.dry and result.get("status") != "conductor:error":
-        result = dict(result, status="dry_run", turns=len(run.plan))
-        b = run.spec.get("budget", {})
-        if run.plan:
-            floors = run.spent() + run.replayed() + sum(c["floor"] for c in run.plan)
-            over = []
-            if len(run.calls) > b.get("max_calls", 8):
-                over.append(f"вызовов {len(run.calls)} при max_calls={b.get('max_calls')}")
-            if floors > b.get("max_tokens", 400000):
-                over.append(f"нижняя граница {floors} токенов при max_tokens={b.get('max_tokens')}")
-            if over:
-                result["over_budget"] = "; ".join(over)
     cached = sum(1 for c in run.calls if c.get("replay"))
     used = "; ".join(f"{seat} → {', '.join(sorted(d['models']))}" for seat, d in run.summary()["per_seat"].items())
     print(f"Запуск: {run.dir}\nОстанов: {result['stop']}\nХодов: {len(run.calls)} (из кэша: {cached}) · "
           f"потрачено: {run.spent()} токенов" + (f"\nМодели: {used}" if used else "") + f"\nСтатус: {result['status']}")
-    if run.dry and result.get("status") == "dry_run":
+    if result.get("status") == "dry_run":
         for c in run.plan:
             cr = credits_for(run.cfg, c["model"], c["t"], c["usage"])
             print(f"  ход {c['n']}: {c['seat']} · {c['role']} · {c['model']} · вход ≈{c['usage']['input']}, "
diff --git a/tools/duet/tests/test_duet.py b/tools/duet/tests/test_duet.py
index c3c3b5f..0acd2f8 100644
--- a/tools/duet/tests/test_duet.py
+++ b/tools/duet/tests/test_duet.py
@@ -1284,7 +1284,8 @@ class Credits(Base):
         self.assertAlmostEqual(out["credits_policy"], 0.6, places=2)
 
     def test_whatif_unknown_multipliers_are_not_summed(self):
-        """Политика на модель без множителей: итог «неизвестно», а не частичная сумма (D-006, F6)."""
+        """Смешанный запуск с политикой на одно место: итог политики «неизвестно»,
+        а не частичная сумма по месту с множителями (D-006, F3-II)."""
         run_dir = self.runs / "w-run2"
         run_dir.mkdir()
         rows = [{"n": 1, "seat": "A", "role": "second-independent", "model": "GLM-5.4",
@@ -1297,13 +1298,18 @@ class Credits(Base):
         buf = io.StringIO()
         with contextlib.redirect_stdout(buf):
             duet.main(["whatif", "--run", str(run_dir), "--seats", str(seats),
-                       "--policy", '{"A": "minimax/MiniMax-M4"}'])
+                       "--policy", '{"A": "glm-5.3-flash"}'])
         out = json.loads(buf.getvalue())
-        self.assertIsNone(out["credits_policy"])          # ход A не пересчитан — частичная сумма молча не печатается
+        self.assertIsNone(out["credits_policy"])          # ход B (MiniMax) без множителей — частичной суммы нет
         self.assertEqual(out["unknown_policy_rows"], 1)
-        self.assertIsNone(out["credits_fact"])            # ход B (MiniMax) не имеет множителей и в факте
+        self.assertIsNone(out["credits_fact"])            # и в факте ход B не имеет множителей
         self.assertEqual(out["unknown_fact_rows"], 1)
 
+    def test_missing_check_cwd_is_conductor_error(self):
+        """Отсутствующий cwd проверки — ошибка окружения, а не красная проверка артефакта (D-006, F5-II)."""
+        with self.assertRaises(SystemExit):
+            duet.run_checks({"checks": [{"id": "c", "cmd": "exit 0", "cwd": "no/such/dir"}]}, root=self.tmp)
+
 
 class DryRunMore(Base):
     """--dry-run на review/handoff/build: проверки не запускаются, ошибка дирижёра не маскируется (D-006, F1/F2)."""
@@ -1317,7 +1323,7 @@ class DryRunMore(Base):
         self.spec["checks"] = [{"id": "c", "cmd": "exit 1", "expect_exit": 0}]  # упала бы, будь запущена
         run, res = self.dry(duet.exchange_review, author="A", critic="B", artifact=str(self.art), delta=None)
         self.assertEqual(json.loads((run.dir / "checks.json").read_text(encoding="utf-8")), [])
-        self.assertEqual(res["status"], "approve")  # заглушка-вердикт approve: находок с якорями нет
+        self.assertEqual(res["status"], "dry_run")  # finish присваивает dry_run до записи артефактов (F6-II)
         self.assertEqual(len(run.plan), 1)
 
     def test_handoff_runs_no_checks_and_still_flags_memory(self):
@@ -1341,7 +1347,7 @@ class DryRunMore(Base):
         run = duet.Run(self.spec, self.cfg, "test")
         run.dry = True
         res = duet.exchange_build(run, "A", "задание", fix_cap=1, worktree=repo)
-        self.assertEqual(res["status"], "unverified")  # проверок в dry-run нет — статус не «done»
+        self.assertEqual(res["status"], "dry_run")  # проверки не запускались: план, а не сборка (F1/F6-II)
         self.assertEqual(json.loads((run.dir / "checks.json").read_text(encoding="utf-8")), [])
         self.assertEqual(len(run.plan), 1)
 
@@ -1363,6 +1369,46 @@ class DryRunMore(Base):
         self.assertEqual(rc, 2)  # dry-run не превращает ошибку дирижёра в «успешную оценку»
         self.assertIn("Статус: conductor:error", buf.getvalue())
 
+    def test_brainstorm_plan_reaches_redteam(self):
+        """Штурм в dry-run при --top 2 даёт полный план из 6 ходов, включая красную команду (D-006, F1-II)."""
+        spec, cfg, t = self.files()
+        buf = io.StringIO()
+        with contextlib.redirect_stdout(buf):
+            rc = duet.main(["brainstorm", "--spec", spec, "--seats", cfg, "--topic", t, "--top", "2", "--dry-run"])
+        self.assertEqual(rc, 0)
+        self.assertIn("ход 6", buf.getvalue())
+        self.assertIn("redteam", buf.getvalue())
+
+    def test_review_dry_relative_artifact_isolated_critic(self):
+        """Изолированный критик, относительный артефакт, без --root: dry-run читает артефакт
+        из review_root/корня, а не из несозданного дерева критика (D-006, F2-II)."""
+        del self.spec["review_root"]
+        self.cfg["seats"]["B"]["isolated"] = True
+        run = duet.Run(self.spec, self.cfg, "test")
+        run.dry = True
+        res = duet.exchange_review(run, author="A", critic="B", artifact="artifact.md", delta=None)
+        self.assertEqual(res["status"], "dry_run")  # артефакт прочитан из корня, не conductor:error (F2-II)
+        self.assertEqual(len(run.plan), 1)
+
+    def test_dry_run_marked_in_state_and_artifacts(self):
+        """Каталог dry-run помечен dry: true в state.json; статус dry_run в result.json и отчёте (D-006, F4/F6-II)."""
+        spec, cfg, q = self.files()
+        duet.main(["second", "--spec", spec, "--seats", cfg, "--question", q, "--dry-run"])
+        run_dir = sorted(self.runs.iterdir())[-1]
+        self.assertTrue(json.loads((run_dir / "state.json").read_text(encoding="utf-8"))["dry"])
+        self.assertEqual(json.loads((run_dir / "result.json").read_text(encoding="utf-8"))["status"], "dry_run")
+        self.assertIn("dry_run", (run_dir / "report.md").read_text(encoding="utf-8"))
+
+    def test_budget_window_warns(self):
+        """Предупреждение dry-run учитывает окна 5ч/неделя, а не только max_calls/max_tokens (D-006, F7-II)."""
+        self.spec["budget"]["max_tokens_5h"] = 1000
+        spec, cfg, q = self.files()
+        buf = io.StringIO()
+        with contextlib.redirect_stdout(buf):
+            rc = duet.main(["second", "--spec", spec, "--seats", cfg, "--question", q, "--dry-run"])
+        self.assertEqual(rc, 0)
+        self.assertIn("окно 5h", buf.getvalue())
+
 
 class Quota(Base):
     """Снимок duet/quota.json показывается в отчёте; просроченный — с предупреждением."""

## Условия хода

Твоё рабочее дерево, оно же дерево под ревью: `C:\Users\xxx\Projects\duet-wt\mcode\20261211-210304-review-4bdd`. Файлы не менять нигде: ты критик и только читаешь.

## Формат ответа
Ответь ТОЛЬКО одним JSON-объектом по схеме ниже. Без ограждений и текста вне JSON.
```json
{"type":"object","required":["verdict","findings","questions"],"properties":{"verdict":{"type":"string","enum":["approve","request_changes","block"]},"findings":{"type":"array","maxItems":40,"items":{"type":"object","required":["severity","anchor","claim","fix"],"properties":{"severity":{"type":"string","enum":["S1","S2","S3"]},"anchor":{"type":"string"},"claim":{"type":"string"},"fix":{"type":"string"}}}},"questions":{"type":"array","items":{"type":"string"},"maxItems":3}}}
```

Условия завершения: это твой единственный ход в обмене. Не предлагай продолжить диалог и не задавай вопросов вне поля questions.
