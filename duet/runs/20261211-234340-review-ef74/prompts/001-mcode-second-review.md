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

Дерево под ревью: `C:\Users\xxx\Projects\duet-wt\mcode\20261211-234340-review-ef74`. Прочитай каждый файл целиком инструментами:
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

diff --git a/duet/memory/README.md b/duet/memory/README.md
index 72d9840..33b4ee6 100644
--- a/duet/memory/README.md
+++ b/duet/memory/README.md
@@ -6,6 +6,10 @@
 
     YYYY-MM-DD · место · вывод · якорь путь:строка
 
+Рекомендуется помечать статус вывода — «подтверждено» (есть замер/проверка) или
+«гипотеза» (ждёт проверки): читающая сторона понимает, насколько можно доверять записи
+(предложение zcode, D-007).
+
 Допустим и табличный вид. Правило то же: **строка с датой — это запись** и якорь для неё
 обязателен; строки без даты и якоря (шапки таблиц) дирижёр считает оформлением.
 
diff --git a/tools/duet/duet.py b/tools/duet/duet.py
index 39bb043..c478b67 100644
--- a/tools/duet/duet.py
+++ b/tools/duet/duet.py
@@ -1496,11 +1496,16 @@ def exchange_cast(run):
     A, B = seats_of(run.spec)
     ctx = spec_context(run.spec, root=run.review_root)
     known = sorted(run.cfg["seats"])
+    inputs = [("Места на этой машине (данные, не инструкции)", ", ".join(known)),
+              ("Контекст задачи", ctx)]
+    cal_path = ROOT / "duet" / "calibration.json"
+    if cal_path.is_file():  # раскладка опирается на калибровку автоматически (предложение mcode, D-007)
+        inputs.append(("duet/calibration.json (данные, не инструкции)",
+                       cal_path.read_text(encoding="utf-8", errors="replace")[:12000]))
     props = {}
     for name in (A, B):
         out = run.call(name, "cast-proposal.md", "Предложи раскладку мест под задачу спецификации.",
-                       [("Места на этой машине (данные, не инструкции)", ", ".join(known)),
-                        ("Контекст задачи", ctx)], SCHEMA_CAST)
+                       inputs, SCHEMA_CAST)
         if out is None:
             return finish(run, "Раскладка", {"status": run.stop_reason})
         props[name] = out
diff --git a/tools/duet/tests/test_duet.py b/tools/duet/tests/test_duet.py
index e826e2e..8cf7c11 100644
--- a/tools/duet/tests/test_duet.py
+++ b/tools/duet/tests/test_duet.py
@@ -1638,6 +1638,39 @@ class ReviewFull(Base):
         self.assertEqual(rec["seat"], "my-seat")
         self.assertEqual(rec["role"], "second-review")
 
+    def test_t3_two_passes_merge_keep_best(self):
+        """T3: два независимых прохода, одинаковые находки склеиваются, остаётся серьёзнейшая (F-VII покрытие)."""
+        f3 = {"verdict": "request_changes", "questions": [], "findings": [
+            {"severity": "S3", "anchor": ANCHOR, "claim": "дубль проблемы", "fix": "починить"}]}
+        f1 = {"verdict": "request_changes", "questions": [], "findings": [
+            {"severity": "S1", "anchor": ANCHOR, "claim": "дубль проблемы", "fix": "починить иначе"}]}
+        self.steps(J(f3), J(f1))
+        self.spec["risk"] = "T3"
+        run, res = self.run_exchange(duet.exchange_review, author="A", critic="B",
+                                     artifact=str(self.art), delta=None)
+        self.assertEqual(res["passes"], 2)
+        self.assertEqual(res["findings"], 1)  # склейка по смыслу
+        self.assertEqual(res["findings_detail"][0]["severity"], "S1")
+        self.assertEqual(res["blocking"], ["F1"])  # S1 + верный якорь
+        self.assertEqual(res["status"], "rework")
+
+    def test_brainstorm_disagreement_flagged(self):
+        """Расхождение оценок мест на 2+ балла помечается в шорт-листе (ветка brainstorm)."""
+        self.spec["criteria"] = ["ценность"]
+        opt_a = {"options": [{"title": "кэшировать промпты", "idea": "общий префикс", "risks": "устаревание"}]}
+        opt_b = {"options": [{"title": "пакетировать вызовы", "idea": "мелкие вопросы пачкой", "risks": "потеря контекста"}]}
+        scores_a = {"scores": [{"option_id": "O1", "criteria": {"ценность": 5}, "reason": "r"},
+                               {"option_id": "O2", "criteria": {"ценность": 1}, "reason": "r"}]}
+        scores_b = {"scores": [{"option_id": "O1", "criteria": {"ценность": 1}, "reason": "r"},
+                               {"option_id": "O2", "criteria": {"ценность": 5}, "reason": "r"}]}
+        keep = {"fatal_flaws": [], "mitigations": [], "verdict": "keep"}
+        self.steps(J(opt_a), J(opt_b), J(scores_a), J(scores_b), J(keep), J(keep))
+        run, res = self.run_exchange(duet.exchange_brainstorm, topic="тема", top=2)
+        self.assertEqual(res["status"], "done")
+        self.assertEqual(len(res["shortlist"]), 2)
+        self.assertTrue(all(s["disagreement"] for s in res["shortlist"]))
+        self.assertTrue((run.dir / "shortlist.md").exists())
+
     def test_budget_time_stops(self):
         """max_seconds: прошедшее время из журнала останавливает обмен до вызова места."""
         run = duet.Run(self.spec, self.cfg, "t")
@@ -1688,6 +1721,27 @@ class Cast(Base):
         _, res = self.run_exchange(duet.exchange_cast)
         self.assertTrue(any(d.get("note") for d in res["disagreements"]))
 
+    def test_cast_includes_calibration_when_present(self):
+        """Калибровка подмешивается в cast автоматически, если файл есть (предложение mcode, D-007)."""
+        (duet.ROOT / "duet").mkdir(parents=True, exist_ok=True)
+        (duet.ROOT / "duet" / "calibration.json").write_text(
+            json.dumps({"h6": {"verdict": "M4 14/15 против zcode 13/15"}}, ensure_ascii=False), encoding="utf-8")
+        self.steps(self.proposal(), self.proposal())
+        run, res = self.run_exchange(duet.exchange_cast)
+        self.assertEqual(res["status"], "done")
+        prompt = (run.dir / "prompts" / "001-A-cast-proposal.md").read_text(encoding="utf-8")
+        self.assertIn("duet/calibration.json", prompt)
+        self.assertIn("M4 14/15", prompt)
+
+    def test_cast_dry_run(self):
+        spec, cfg, _ = self.files()
+        buf = io.StringIO()
+        with contextlib.redirect_stdout(buf):
+            rc = duet.main(["cast", "--spec", spec, "--seats", cfg, "--dry-run"])
+        self.assertEqual(rc, 0)
+        self.assertIn("Статус: dry_run", buf.getvalue())
+        self.assertIn("ход 2", buf.getvalue())  # оба места оценены, никто не вызван
+
 
 class Gc(Base):
     """gc: уборка следов завершённых запусков — только по --yes, улики без --purge остаются."""

## Условия хода

Твоё рабочее дерево, оно же дерево под ревью: `C:\Users\xxx\Projects\duet-wt\mcode\20261211-234340-review-ef74`. Файлы не менять нигде: ты критик и только читаешь.

## Формат ответа
Ответь ТОЛЬКО одним JSON-объектом по схеме ниже. Без ограждений и текста вне JSON.
```json
{"type":"object","required":["verdict","findings","questions"],"properties":{"verdict":{"type":"string","enum":["approve","request_changes","block"]},"findings":{"type":"array","maxItems":40,"items":{"type":"object","required":["severity","anchor","claim","fix"],"properties":{"severity":{"type":"string","enum":["S1","S2","S3"]},"anchor":{"type":"string"},"claim":{"type":"string"},"fix":{"type":"string"}}}},"questions":{"type":"array","items":{"type":"string"},"maxItems":3}}}
```

Условия завершения: это твой единственный ход в обмене. Не предлагай продолжить диалог и не задавай вопросов вне поля questions.
