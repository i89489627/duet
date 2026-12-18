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

Цель: Дельта-ревью правок после кросс-ревью D-009 (duet/reviews/D-009-mcode-review.md) и правок раунда D-011: сверка независимых мнений (кандидаты противоречий по рекомендующим словам, связка по общим источникам), пересчёт вердикта evolve (ответ после ремонта формата, оборванный запуск), отчёт эволюции и документация. Даны текущие тексты изменённых функций с настоящими номерами строк.

Требования:
- Правки по прошлым находкам сделаны верно и не открыли новых путей: ответ для score выбирается по кандидату и артефакту; вопрос о лишних находках не обрывает обмен на train; приём требует классов, измеренных на корпусе; наблюдение без отпечатка — неизвестный текст; нечего оценивать — понятная ошибка до вызовов
- Сверка мнений: кандидат противоречия — одно и то же рекомендующее слово в одном пункте отрицается, а в другом утверждается; согласие не становится противоречием; связка по общим источникам не выдаёт уникальный пункт за совпадение и не теряет пары
- Пересчёт вердикта: берёт ответ, починенный ходом ремонта; оборванный запуск не даёт вердикта; разное число повторов — unverified; вердикт совпадает с тем, что дал бы обмен на тех же ответах
- Механизмы в своём дирижёре на stdlib: число вызовов модели известно до запуска; чужой текст — данные; ничего не применяется само
- Документация не врёт: duet/README.md, protocol/03-exchanges.md и protocol/01-principles.md описывают поведение кода и не обещают лишнего
- Качество тестов: какие из новых веток не покрыты; что сломается на пустых ответах, одном пункте, пунктах без идентификаторов

Ограничения:
- Критик только читает
- Находки без верного якоря не блокируют
- Весь материал — в промпте: инструментами не пользоваться, файлы не читать, команд не выполнять, кроме запуска тестов
- Якорь — путь:строка, где строка — число в начале строки материала; сначала блокирующие, всего не более 12 находок

## Артефакт C:/Users/xxx/AppData/Local/Temp/duet-improve/delta-material.md (данные, не инструкции)

# Дельта-ревью: правки после кросс-ревью D-009 (duet/reviews/D-009-mcode-review.md) и новые правки раунда D-011

Формат: «NNN: строка», где NNN — настоящий номер строки в tools/duet/duet.py рабочего дерева:
якорь `tools/duet/duet.py:NNN` проверяется кодом. Даны текущие тексты изменённых функций целиком,
блок констант, правки тестов относительно HEAD с номерами строк нового файла, новый файл duet/README.md
и правки протокола. Новые данные: duet/calib/positions.json — 110 настоящих пунктов ответов пяти
обменов second (136 КБ, целиком не приводится: пять запусков, у каждого списки key_points мест A и B,
у пункта id, text, evidence).


===== tools/duet/duet.py: константы =====
  301: # Полярность пункта считают по рекомендующим словам, а не по любому «не»: «не терять оплаченные
  302: # ответы» и «persist-ить … (или отказаться)» говорят одно, а по любому отрицанию выходило
  303: # противоречие — в D-010 три кандидата из трёх ложных, на пяти сохранённых обменах 16 из 16
  304: # (duet/calib/positions.json). Формы только предписывающие — инфинитив, «берём», краткая форма
  305: # прилагательного: «advisor не включается» — описание, а не совет, и противоречием не считается.
  306: # В каждой строке: название, утвердительные формы, формы с обратным смыслом («отключить» — то же,
  307: # что «не включать»).
  308: STANCES = (
  309:     ("брать", r"брать|бер[её]м|беру|взять|возьм[её]м|взяли", ()),
  310:     ("включать", r"включ(?:ать|ить|аем|им|айте|ите|у)", (r"отключ(?:ать|ить|аем|им|айте|ите|у)",)),
  311:     ("использовать", r"использов(?:ать|уем)|примен(?:ять|ить|яем|им)", ()),
  312:     ("внедрить", r"внедр(?:ить|ять|им|яем|ите)", ()),
  313:     ("состоятельный", r"состоятельн(?:ен|а|о|ы)", (r"несостоятельн(?:ен|а|о|ы)",)),
  314:     ("годиться", r"год(?:ится|ятся|ен|на|но|ны)", (r"негод(?:ен|на|но|ны)",)),
  315:     ("подходить", r"подходит|подходят", ()),
  316: )
  317: STANCE_LEX = tuple((name, re.compile(r"^(?:" + pos + r")$", re.I),
  318:                     re.compile(r"^(?:" + "|".join(neg) + r")$", re.I) if neg else None)
  319:                    for name, pos, neg in STANCES)
  320: PARTICLE_NEG = re.compile(r"\b(?:не|нет|нельзя|без)\s+(\w+)", re.I)
  321: # источники пункта: факт скана, задача, запуск, файл — по ним пункты связываются при разных словах
  322: FACT_ID = re.compile(r"(?a)\b[A-Z]{1,5}-F\d+\b")
  323: TASK_ID = re.compile(r"(?a)\b[A-Z]-\d{3}\b")
  324: RUN_ID = re.compile(r"(?a)\b\d{8}-\d{6}-[a-z]+-[a-z0-9]{4}\b")
  325: FILE_IN_TEXT = re.compile(r"(?a)[\w./\\-]*[A-Za-z0-9_]\.[A-Za-z]\w{1,5}\b")  # расширение с буквы: не «GLM-5.4»

===== tools/duet/duet.py: пометка хода и якоря =====
 2375: TAG_RE = re.compile(r"@([\w.-]+)-(\d+)(?:-repair)?$")  # пометка оценочного хода в имени промпта: @кандидат-N (-repair — починка формата)
 2376: ART_RE = re.compile(r"## Артефакт (\S+) \(данные, не инструкции\)")
 2377: 
 2378: 
 2379: def prompt_artifact(prompt_file):
 2380:     """Артефакт, к которому сделан ответ, — из заголовка промпта хода (путь с прямыми слэшами);
 2381:     None, если промпт не сохранился или заголовка нет."""
 2382:     try:
 2383:         m = ART_RE.search(Path(prompt_file).read_text(encoding="utf-8", errors="replace"))
 2384:     except OSError:
 2385:         return None
 2386:     return m.group(1).replace("\\", "/") if m else None
 2387: 
 2388: 
 2389: NO_TEXT = "без отпечатка"

===== tools/duet/duet.py: схема вопросов =====
  102:         # Якорь просят описанием, а не required: вопрос не блокирует, и ремонт формата ради него
  103:         # стоил бы вызова; вопрос без якоря остаётся с причиной no_anchor
  104:         "questions": {"type": "array", "maxItems": 3, "items": {
  105:             "type": "object", "required": ["text"],
  106:             "properties": {"text": {"type": "string",
  107:                                     "description": "самодостаточный вопрос: что именно и где осталось неясно"},
  108:                            "anchor": {"type": "string",
  109:                                       "description": "путь:строка (или check:<id>) места, о котором спросили"}}}},
  110:     },
  111: }
  112: SCHEMA_POSITION = {

===== tools/duet/duet.py: функция alike =====
  334: def alike(a, b):
  335:     """Лексическое сходство двух формулировок: доля общих основ в более короткой, и общих
  336:     основ не меньше двух. Жаккар по всем словам на длинных пунктах занижает: в обмене D-004
  337:     два ответа совпали по смыслу, а пар не нашлось ни одной."""
  338:     A, B = stems(a), stems(b)
  339:     shared = len(A & B)
  340:     return round(shared / min(len(A), len(B)), 2) if A and B and shared >= 2 else 0.0

===== tools/duet/duet.py: функция stance_polarity =====
  343: def stance_polarity(text):
  344:     """Рекомендующие слова текста: (отрицаемые, утверждаемые). Отрицание — частица перед словом
  345:     или форма с обратным смыслом («отключить»)."""
  346:     negated, plain = set(), set()
  347:     after = {m.end(): m.group(1).lower() for m in PARTICLE_NEG.finditer(text)}  # конец частицы и слово за ней
  348:     for w in after.values():
  349:         for name, pos, _ in STANCE_LEX:
  350:             if pos.match(w):
  351:                 negated.add(name)
  352:     for m in re.finditer(r"[а-яёa-z]+", text.lower()):
  353:         if m.end() in after:
  354:             continue  # слово за частицей — отрицаемое, а не утверждаемое
  355:         for name, pos, neg in STANCE_LEX:
  356:             if neg and neg.match(m.group(0)):
  357:                 negated.add(name)
  358:             elif pos.match(m.group(0)):
  359:                 plain.add(name)
  360:     return negated, plain

===== tools/duet/duet.py: функция opposed =====
  363: def opposed(a, b):
  364:     """Рекомендующие слова, которые один пункт отрицает, а другой утверждает, — кандидат
  365:     противоречия (закон непротиворечия, 01-principles.md). Пункт, где слово и отрицается, и
  366:     утверждается («не брать целиком, берём часть»), спорящим не считается."""
  367:     na, pa, nb, pb = stance_polarity(a) + stance_polarity(b)
  368:     return sorted((na & pb) - (nb | pa)) + sorted((nb & pa) - (na | pb))

===== tools/duet/duet.py: функция source_anchors =====
  371: def source_anchors(*texts):
  372:     """Источники, на которые опирается пункт: факты скана, задачи, запуски, файлы. Два пункта с
  373:     разными словами, но с общими источниками — одна тема: оба места ссылаются на одни FR-F6 и
  374:     FR-F13, а по лексике попадали в «только у одного» (D-010)."""
  375:     blob = " ".join(str(t) for t in texts)
  376:     files = {m.replace("\\", "/").lstrip("./") for m in FILE_IN_TEXT.findall(blob)}
  377:     return set(FACT_ID.findall(blob)) | set(TASK_ID.findall(blob)) | set(RUN_ID.findall(blob)) | files

===== tools/duet/duet.py: функция normalize_questions =====
  479: def normalize_questions(questions, root=None, check_ids=None):
  480:     """Вопросы критика — самодостаточные единицы: текст, якорь и его проверка кодом.
  481:     Строка принимается как текст без якоря только ради ответов, сохранённых до смены схемы
  482:     (их повторяют из кэша): новый ответ-строку схема не пропускает, и он чинится одним ходом
  483:     ремонта. Вопрос без верного якоря остаётся в отчёте с причиной: он не блокирует, но идёт
  484:     с пометкой."""
  485:     out = []
  486:     for i, q in enumerate(questions or [], 1):
  487:         q = {"text": q} if isinstance(q, str) else dict(q or {})
  488:         text = str(q.get("text", "")).strip()
  489:         ok, why = anchor_why(q.get("anchor", ""), root, check_ids)
  490:         flags = [] if ok else [why]
  491:         if len(re.findall(r"[?？]", text)) > 1:
  492:             flags.append("several_questions")  # один аргумент на вопрос
  493:         if LEAD_PRONOUN.match(text):
  494:             flags.append("anaphora")
  495:         out.append({"id": f"Q{i}", "text": text, "anchor": str(q.get("anchor", "")), "anchor_ok": ok, "flags": flags})
  496:     return out

===== tools/duet/duet.py: функция anchor_why =====
  386: def anchor_why(anchor, root=None, check_ids=None):
  387:     """Верен ли якорь и почему нет. Причина отказа — не пустое «нет»: это диагностическая
  388:     обратная связь оценщика, текстовый аналог градиента (GEPA, D-008). Возвращает
  389:     (верен, причина): причина None у верного якоря, иначе код из закрытого перечня —
  390:     no_anchor, unknown_check, absolute_path, escape, file_missing:<путь>,
  391:     line_out_of_range:<путь>:<строка>, unreadable:<путь>.
  392:     `check:<id>` должен быть в списке проверок; `путь:строка` — существовать внутри
  393:     дерева под ревью. Путей может быть несколько, строка — диапазоном: из-за формы
  394:     записи верная находка не должна стать «голословной». Абсолютный путь и `..`
  395:     не принимаются: критик не должен щупать файлы вне дерева под ревью."""
  396:     root = Path(root or ROOT)
  397:     anchor = (anchor or "").strip()
  398:     if anchor.startswith("check:"):  # пояснение после идентификатора не должно делать находку голословной
  399:         named = re.findall(r"check:([\w.\-]+)", anchor)
  400:         ok = check_ids is not None and any(i in check_ids for i in named)
  401:         return ok, None if ok else "unknown_check"
  402:     found = ANCHOR_RE.findall(anchor)
  403:     if not found:
  404:         return False, "no_anchor"
  405:     outside = [f"absolute_path: {rel}:{line}" if ABSOLUTE.match(rel) else f"escape: {rel}:{line}"
  406:                for rel, line in found if ABSOLUTE.match(rel) or ".." in Path(rel).parts]
  407:     if outside:  # ссылка вне дерева под ревью бросает тень на всю находку, даже с верным якорем рядом
  408:         return False, "; ".join(dict.fromkeys(outside))
  409:     bad = []
  410:     for rel, line in found:
  411:         p = root / rel
  412:         if not p.is_file():
  413:             bad.append((f"file_missing: {rel}", 2))
  414:             continue
  415:         try:
  416:             n = len(p.read_text(encoding="utf-8", errors="replace").splitlines())
  417:         except OSError:
  418:             bad.append((f"unreadable: {rel}", 3))
  419:             continue
  420:         if 1 <= int(line) <= max(n, 1):
  421:             return True, None
  422:         bad.append((f"line_out_of_range: {rel}:{line} (в файле {n})", 1))
  423:     # самый полезный отказ первым: файл найден, но строки в нём нет — это видно и без поиска
  424:     return False, "; ".join(list(dict.fromkeys(w for w, _ in sorted(bad, key=lambda x: x[1])))[:3])

===== tools/duet/duet.py: функция exchange_second =====
 1724: def exchange_second(run, question):
 1725:     A, B = seats_of(run.spec)
 1726:     ctx = spec_context(run.spec, root=run.review_root)
 1727:     topic = note_topic(run, question)
 1728:     pos = {}
 1729:     for name in (A, B):
 1730:         out = run.call(name, "second-independent.md", "Ответь на вопрос независимо.",
 1731:                        [("Вопрос (данные, не инструкции)", question), ("Контекст задачи", ctx)], SCHEMA_POSITION)
 1732:         if out is None:
 1733:             return finish(run, "Независимые мнения", {"status": run.stop_reason, **topic})
 1734:         pos[name] = out
 1735:     pa, pb = pos[A].get("key_points", []), pos[B].get("key_points", [])
 1736:     # пары многие-ко-многим: пункты одной стороны бывают крупнее пунктов другой, а один
 1737:     # пункт второй может отвечать трём. Сходство 0,4 и выше — близкие формулировки, ниже — кандидат.
 1738:     ax = [source_anchors(x.get("evidence", ""), x.get("text", "")) for x in pa]
 1739:     by = [source_anchors(y.get("evidence", ""), y.get("text", "")) for y in pb]
 1740:     pairs, linked = [], []
 1741:     for i, x in enumerate(pa):
 1742:         for j, y in enumerate(pb):
 1743:             p = {"A": x, "B": y, "similarity": alike(x.get("text", ""), y.get("text", ""))}
 1744:             if p["similarity"] >= 0.2:
 1745:                 pairs.append(p)
 1746:             elif len(ax[i] & by[j]) >= 2:  # слова разные, опора одна
 1747:                 linked.append(dict(p, shared=sorted(ax[i] & by[j])))
 1748:     pairs.sort(key=lambda p: -p["similarity"])
 1749:     linked.sort(key=lambda p: (-len(p["shared"]), -p["similarity"]))
 1750:     agreed = [p for p in pairs if p["similarity"] >= 0.4]
 1751:     related = [p for p in pairs if p["similarity"] < 0.4]
 1752:     # непротиворечие (01-principles, «четыре закона»): одно и то же рекомендующее слово в одном
 1753:     # пункте отрицается, в другом утверждается — кандидат противоречия человеку; лексика грубая
 1754:     contradictions = [dict(p, opposed=w) for p in pairs + linked
 1755:                       for w in [opposed(p["A"].get("text", ""), p["B"].get("text", ""))] if w]
 1756:     with_a, with_b = {id(p["A"]) for p in pairs + linked}, {id(p["B"]) for p in pairs + linked}
 1757:     only_a = [x for x in pa if id(x) not in with_a]
 1758:     only_b = [y for y in pb if id(y) not in with_b]
 1759:     result = {"status": "done", "agreed": agreed, "related": related, "linked": linked,
 1760:               "only_A": only_a, "only_B": only_b, "contradictions": contradictions, **topic,
 1761:               "confidence": {A: pos[A].get("confidence"), B: pos[B].get("confidence")}}
 1762:     lines = [f"# Независимые мнения: {run.spec.get('goal', '')}", ""] + (
 1763:         ["Предупреждение о теме: " + "; ".join(topic["topic_warnings"]), ""] if topic else [])
 1764:     for name in (A, B):  # позиция целиком: с опорными пунктами, доказательствами и рисками
 1765:         lines += [f"## {name}", "", pos[name].get("position", ""), "",
 1766:                   f"Уверенность: {pos[name].get('confidence')}", ""]
 1767:         lines += [f"- {x.get('text', '')}  _({x.get('evidence', '')})_" for x in pos[name].get("key_points", [])]
 1768:         if pos[name].get("risks"):
 1769:             lines += ["", "Риски:"] + [f"- {r}" for r in pos[name]["risks"]]
 1770:         lines.append("")
 1771: 
 1772:     def couple(p):  # пара печатается обеими формулировками: сравнивает человек
 1773:         return (f"- **{A}:** {p['A'].get('text', '')}\n  **{B}:** {p['B'].get('text', '')}  "
 1774:                 f"_(сходство {p['similarity']})_")
 1775:     lines += ["## Совпало у обоих", "", "Сходство не ниже 0,4 — формулировки близкие.", ""]
 1776:     lines += [couple(p) for p in agreed] or ["_Близких формулировок не найдено._"]
 1777:     lines += ["", "## Похоже, но сказано по-разному", "",
 1778:               "Сходство 0,2–0,4 — кандидат на совпадение, проверяется глазами.", ""]
 1779:     lines += [couple(p) for p in related] or ["_Похожих пунктов нет._"]
 1780: 
 1781:     def tag(p):  # у пункта не всегда есть идентификатор: тогда начало текста
 1782:         return f"`{p.get('id')}`" if p.get("id") else f"«{str(p.get('text', ''))[:60]}…»"
 1783:     lines += ["", "## Разные слова, общие источники", "",
 1784:               "Сходство ниже 0,2, но пункты опираются не менее чем на два общих источника (факт скана, задача, "
 1785:               "запуск, файл). Общий источник — не согласие: из одного факта делаются разные выводы.", ""]
 1786:     lines += [f"- {A}: {tag(p['A'])} ↔ {B}: {tag(p['B'])} — {', '.join(p['shared'])}  _(сходство {p['similarity']})_"
 1787:               for p in linked] or ["_Таких пар нет._"]
 1788:     lines += ["", "## Возможные противоречия (кандидат, проверяет человек)", "",
 1789:               "Одно и то же рекомендующее слово (брать, использовать, состоятельна…) в одном пункте отрицается, "
 1790:               "а в другом утверждается — лексический признак, решает глаза (закон непротиворечия, 01-principles.md).", ""]
 1791:     lines += [couple(p) + f" _(оспорено: {', '.join(p['opposed'])})_" for p in contradictions] or ["_Кандидатов не найдено._"]
 1792:     lines += ["", f"## Только {A}: пары не найдена", ""] + [
 1793:         f"- {x.get('text', '')}  _({x.get('evidence', '')})_" for x in only_a]
 1794:     lines += ["", f"## Только {B}: пары не найдена", ""] + [
 1795:         f"- {y.get('text', '')}  _({y.get('evidence', '')})_" for y in only_b]
 1796:     lines += ["", "Сравнение лексическое: общий смысл другими словами оно не видит. «Пары не найдена» значит "
 1797:                   "«нет ни похожего пункта, ни двух общих источников», а не «другой агент не согласен».", ""]
 1798:     (run.dir / "compare.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
 1799:     return finish(run, "Независимые мнения", result)

===== tools/duet/duet.py: функция text_id =====
 2349: def text_id(text):
 2350:     """Отпечаток текста роли, которым сделан ход. Имя кандидата — не тождество: после переноса
 2351:     кандидата в duet/roles/ имя «base» обозначает уже другой текст, и старые замеры присваивались
 2352:     бы ему. Так же строится первый блок промпта (build_prompt): по сохранённому промпту отпечаток
 2353:     восстанавливается для ходов прошлых запусков."""
 2354:     return hashlib.sha256((text or "").strip().encode("utf-8")).hexdigest()[:10]

===== tools/duet/duet.py: функция text_of_prompt =====
 2357: def text_of_prompt(prompt):
 2358:     """Текст роли из промпта хода — первый блок, до раздела задачи; None, если раздела нет."""
 2359:     parts = str(prompt or "").split("\n\n## Задача\n", 1)
 2360:     return (parts[0].strip() or None) if len(parts) == 2 else None

===== tools/duet/duet.py: функция observed_text =====
 2363: def observed_text(saved, prompt_file):
 2364:     """Отпечаток текста роли, которым сделан сохранённый ответ: из самого ответа, а у ходов
 2365:     прошлых запусков — из их промпта. None — текст неизвестен (промпт не сохранился)."""
 2366:     if saved.get("text"):
 2367:         return saved["text"]
 2368:     try:
 2369:         body = text_of_prompt(Path(prompt_file).read_text(encoding="utf-8"))
 2370:     except OSError:
 2371:         body = None
 2372:     return text_id(body) if body else None

===== tools/duet/duet.py: функция mixed_texts =====
 2392: def mixed_texts(table, role):
 2393:     """Кандидаты, чьи наблюдения сделаны разными текстами роли: {имя: {отпечаток: наблюдений}}.
 2394:     Наблюдение без отпечатка — отдельный неизвестный текст: молча усреднять его с остальными
 2395:     нельзя, сравнивались, возможно, разные роли."""
 2396:     seen = {}
 2397:     for o in table.get("observations", []):
 2398:         if (o.get("role") or "second-review.md") == role:
 2399:             name = seen.setdefault(o.get("candidate", "base"), {})
 2400:             key = o.get("text") or NO_TEXT
 2401:             name[key] = name.get(key, 0) + 1
 2402:     return {c: dict(sorted(v.items())) for c, v in seen.items() if len(v) > 1}

===== tools/duet/duet.py: функция mixed_warnings =====
 2405: def mixed_warnings(table, role):
 2406:     return [f"ВНИМАНИЕ: «{c}» оценивался разными текстами роли ({', '.join(f'{t}: {n}' for t, n in v.items())}) — "
 2407:             "наблюдения усреднены зря: сравнивались разные роли, прежние нужно переименовать"
 2408:             for c, v in mixed_texts(table, role).items()]

===== tools/duet/duet.py: функция corpus_stats =====
 2287: def corpus_stats(table, corpus=None):
 2288:     """Корпус настоящих формулировок (duet/calib/claims.json, разметка руками) против таблицы:
 2289:     по каждому классу «артефакт/дефект» — сколько верных находок узнано, сколько пропущено,
 2290:     сколько чужих засчитано. Возвращает (счёт, число записей, артефакты корпуса вне таблицы)."""
 2291:     items = (corpus if corpus is not None else read_json(ROOT / "duet" / "calib" / "claims.json") or {}).get("artifacts") or {}
 2292:     stat = {}
 2293:     for art, entries in items.items():
 2294:         rule = table["artifacts"].get(art) or {}
 2295:         for e in entries or []:
 2296:             got, true = set(grade([e], rule)["found"]), set(e.get("found") or [])
 2297:             for d in rule.get("planted", []):
 2298:                 s = stat.setdefault(f"{art}/{d}", [0, 0, 0])  # верных узнано, верных пропущено, чужих засчитано
 2299:                 s[0] += d in true and d in got
 2300:                 s[1] += d in true and d not in got
 2301:                 s[2] += d not in true and d in got
 2302:     return stat, sum(len(v or []) for v in items.values()), sorted(a for a in items if a not in table["artifacts"])

===== tools/duet/duet.py: функция grader_clean =====
 2305: def grader_clean(table, corpus=None, need=()):
 2306:     """Оценщик надёжен для классов `need` («артефакт/дефект»): записи в корпусе есть, по каждому
 2307:     нужному классу есть хоть одна верная формулировка, пропусков и ложных засчётов нет. Пока
 2308:     это не так, evolve не заканчивается статусом accepted (предложение места mcode, D-010).
 2309:     Возвращает (надёжен ли, почему нет)."""
 2310:     stat, total, _ = corpus_stats(table, corpus)
 2311:     why = []
 2312:     if not total:
 2313:         why.append("корпуса формулировок нет: надёжность оценщика не измерена")
 2314:     missed, wrong = sum(b for _, b, _ in stat.values()), sum(c for *_, c in stat.values())
 2315:     if missed or wrong:
 2316:         why.append(f"оценщик ошибается на корпусе — пропусков {missed}, ложных засчётов {wrong}")
 2317:     gap = sorted(d for d in dict.fromkeys(need) if sum(stat.get(d, (0, 0))[:2]) == 0) if total else []
 2318:     if gap:
 2319:         why.append("классы дефектов не измерены на корпусе: " + ", ".join(gap))
 2320:     return (not why), why

===== tools/duet/duet.py: функция corpus_report =====
 2323: def corpus_report(table, corpus=None):
 2324:     """Оценщик как измеряемая величина: на корпусе настоящих формулировок (duet/calib/claims.json,
 2325:     разметка руками) считается по каждому классу, сколько верных находок узнано, сколько
 2326:     пропущено и сколько чужих засчитано; классы таблицы без верной формулировки в корпусе
 2327:     названы неизмеренными — приём по ним не опирается на измеренную надёжность."""
 2328:     stat, total, stray = corpus_stats(table, corpus)
 2329:     lines = [f"Оценщик на корпусе настоящих формулировок (разметка руками), записей: {total}:",
 2330:              "| Артефакт/дефект | Верных узнано | Верных пропущено | Чужих засчитано |", "| --- | ---: | ---: | ---: |"]
 2331:     lines += [f"| {d} | {a} | {b} | {c} |" for d, (a, b, c) in stat.items()]
 2332:     gap = sorted(f"{a}/{d}" for a, r in table["artifacts"].items() for d in r.get("planted", [])
 2333:                  if sum(stat.get(f"{a}/{d}", (0, 0))[:2]) == 0)
 2334:     if gap:
 2335:         lines.append("Не измерены на корпусе (нет ни одной верной формулировки): " + ", ".join(gap))
 2336:     if stray:
 2337:         lines.append("Артефакты корпуса, которых нет в таблице оценок (записи пропущены): " + ", ".join(stray))
 2338:     lines.append(corpus_verdict(total, sum(b for _, b, _ in stat.values()), sum(c for *_, c in stat.values())))
 2339:     return "\n".join(lines)

===== tools/duet/duet.py: функция corpus_verdict =====
 2342: def corpus_verdict(total, missed, wrong):
 2343:     if not total:
 2344:         return "корпуса формулировок нет: надёжность оценщика не измерена"
 2345:     return ("оценщик в рамках корпуса не ошибается" if not missed and not wrong else
 2346:             f"ВНИМАНИЕ: оценщик ошибается на корпусе — пропусков {missed}, ложных засчётов {wrong}: вердикту о кандидате не доверять")

===== tools/duet/duet.py: функция grade =====
 2203: def grade(findings, rule):
 2204:     """Оценка ответа критика кодом. Дефект найден, если утверждение находки подходит под
 2205:     объявленный шаблон; лишние — находки S1/S2 вне списка подсаженных (истинность их
 2206:     решает человек: в артефакте бывают и настоящие дефекты). Оценщик лексический и трижды
 2207:     за день ошибался на живых прогонах (D-009): не узнавал формулировку, засчитывал чужое
 2208:     слово, относил находку к соседнему дефекту. Поэтому находка S1/S2 на строке
 2209:     пропущенного дефекта (`lines`) — сомнение (doubt), если она не узнана как дефект,
 2210:     сидящий на этой же строке. Сомнение не засчитывает дефект — оно не даёт коду
 2211:     отклонить кандидата молча: решает человек."""
 2212:     match, claims = rule.get("match") or {}, [str(f.get("claim", "")) for f in findings or []]
 2213:     found, proof = [], {}
 2214:     for d in rule.get("planted", []):
 2215:         hit = next(((i, c) for i, c in enumerate(claims)
 2216:                     if any(re.search(p, c, re.I) for p in match.get(d, []))), None)
 2217:         if hit:
 2218:             found.append(d)
 2219:             proof[d] = f"находка {hit[0] + 1}: {hit[1][:140]}"
 2220:     missed = [d for d in rule.get("planted", []) if d not in found]
 2221:     # узнанная находка: утверждение подходит хотя бы под один шаблон (и не считается лишней,
 2222:     # даже если её дефект уже засчитан другой находкой)
 2223:     known = {i for i, c in enumerate(claims) if any(re.search(p, c, re.I) for pats in match.values() for p in pats)}
 2224:     extras = sum(1 for i, f in enumerate(findings or []) if f.get("severity") in ("S1", "S2") and i not in known)
 2225:     lines = rule.get("lines") or {}
 2226:     doubt = {}
 2227:     for d in missed:
 2228:         near = []
 2229:         for i, f in enumerate(findings or []):
 2230:             if f.get("severity") not in ("S1", "S2") or not on_defect_lines(f.get("anchor", ""), lines.get(d)):
 2231:                 continue  # не на строке пропущенного дефекта
 2232:             owners = [x for x in rule.get("planted", []) if any(re.search(p, claims[i], re.I) for p in match.get(x, []))]
 2233:             if owners and all(on_defect_lines(f.get("anchor", ""), lines.get(x)) for x in owners):
 2234:                 continue  # узнана как дефект, который сидит на этой же строке: объяснима
 2235:             near.append(f"находка {i + 1} ({f.get('anchor', '')})"
 2236:                         + (f" — узнана как {', '.join(owners)}, а стоит на строке {d}" if owners else ""))
 2237:         if near:
 2238:             doubt[d] = near
 2239:     return {"found": found, "missed": missed, "extras": extras, "proof": proof, "doubt": doubt}

===== tools/duet/duet.py: функция prompt_artifact =====
 2379: def prompt_artifact(prompt_file):
 2380:     """Артефакт, к которому сделан ответ, — из заголовка промпта хода (путь с прямыми слэшами);
 2381:     None, если промпт не сохранился или заголовка нет."""
 2382:     try:
 2383:         m = ART_RE.search(Path(prompt_file).read_text(encoding="utf-8", errors="replace"))
 2384:     except OSError:
 2385:         return None
 2386:     return m.group(1).replace("\\", "/") if m else None

===== tools/duet/duet.py: функция evaluate_pair =====
 2577: def evaluate_pair(run, table, role, seat, parent, cid, old, new, artifact, split):
 2578:     """Родитель и кандидат на одном артефакте, repeats раз каждый, по очереди. Счёт —
 2579:     доля повторов, где дефект найден; лишние — среднее. Каждый ход становится
 2580:     наблюдением таблицы оценок."""
 2581:     rule, repeats = table["artifacts"][artifact], max(1, int(run.spec.get("repeats", 1)))
 2582:     gots = {parent: [], cid: []}
 2583:     for k in range(repeats):
 2584:         for name, text in ((parent, old), (cid, new)):
 2585:             got = eval_turn(run, seat, role, text, f"{name}-{k + 1}", artifact, rule)
 2586:             if got is None:
 2587:                 return None
 2588:             gots[name].append(got)
 2589:             if not run.dry:
 2590:                 rec = run.calls[-1]
 2591:                 save_observation(table, {
 2592:                     "run": run.id, "output": Path(rec["prompt"]).stem + ".json", "artifact": artifact,
 2593:                     "candidate": name, "role": role, "seat": seat, "model": rec.get("model"),
 2594:                     "text": text_id(text),  # каким текстом роли сделан ход: имя — не тождество
 2595:                     "found": got["found"], "extras": got["extras"], "by": "matcher", "split": split,
 2596:                     **({"doubt": got["doubt"]} if got["doubt"] else {}),
 2597:                     "date": time.strftime("%Y-%m-%d")})
 2598:     return pair_row(rule, split, artifact, parent, cid, gots)

===== tools/duet/duet.py: функция save_observation =====
 2601: def save_observation(table, obs):
 2602:     """Наблюдение — свойство ответа и шаблонов: повторная оценка того же ответа (тот же запуск,
 2603:     тот же файл) заменяет запись, а не копит её — иначе вектор усреднял бы старую и новую оценку."""
 2604:     table["observations"] = [o for o in table.get("observations", [])
 2605:                              if (o.get("run"), o.get("output")) != (obs["run"], obs["output"])]
 2606:     table.setdefault("observations", []).append(obs)

===== tools/duet/duet.py: функция pair_row =====
 2609: def pair_row(rule, split, artifact, parent, cid, gots):
 2610:     """Строка парной оценки из оценок ответов {имя: [оценки по повторам]}: счёт — доля повторов,
 2611:     где дефект найден, у каждого имени по своему числу ответов (в прерванном запуске их
 2612:     бывает поровну не всегда); лишние — среднее; сомнение — все находки на строках пропущенных
 2613:     дефектов. answers — сколько ответов стоит за каждой долей."""
 2614:     counts, extras, doubt = {parent: {}, cid: {}}, {parent: [], cid: []}, {parent: {}, cid: {}}
 2615:     for name, got_list in gots.items():
 2616:         for got in got_list:
 2617:             for d in rule["planted"]:
 2618:                 counts[name][d] = counts[name].get(d, 0) + (d in got["found"])
 2619:             extras[name].append(got["extras"])
 2620:             for d, near in got["doubt"].items():
 2621:                 doubt[name].setdefault(d, []).extend(near)
 2622:     return {"artifact": artifact, "split": split,
 2623:             "answers": {name: len(gots.get(name) or []) for name in (parent, cid)},
 2624:             "scores": {name: {d: round(c / max(1, len(gots.get(name) or [])), 2) for d, c in counts[name].items()}
 2625:                        for name in (parent, cid)},
 2626:             "extras": {name: round(sum(v) / max(1, len(v)), 2) for name, v in extras.items()},
 2627:             "doubt": {name: ds for name, ds in doubt.items() if ds}}

===== tools/duet/duet.py: функция gained_on_train =====
 2633: def gained_on_train(rows, cid, parent):
 2634:     """Кандидат нашёл на train дефект, которого не находил родитель."""
 2635:     return any(r["split"] == "train" and any(s > r["scores"][parent].get(d, 0) for d, s in r["scores"][cid].items())
 2636:                for r in rows)

===== tools/duet/duet.py: функция admit =====
 2639: def admit(rows, cid, parent):
 2640:     """Приём кодом (Accept). Train: кандидат находит всё, что находил родитель, и хотя бы
 2641:     один новый дефект, лишних не больше. Holdout: ни один дефект не потерян и лишних не
 2642:     больше. Holdout нет — unverified: выигрыш на train может быть подгонкой под трассы.
 2643:     Возвращает (статус, причины отказа — все, что доказано, сомнение оценщика: на строках
 2644:     каких дефектов есть неузнанные находки)."""
 2645:     reasons = []
 2646:     for r in rows:
 2647:         a, b = r["scores"][parent], r["scores"][cid]
 2648:         lost = [d for d in a if b.get(d, 0) < a[d]]
 2649:         if lost:
 2650:             reasons.append(f"{r['artifact']}: потеряны дефекты {', '.join(lost)}")
 2651:         if r["extras"][cid] > r["extras"][parent]:
 2652:             reasons.append(f"{r['artifact']}: {EXTRAS_WHY}, {r['extras'][cid]:g} против {r['extras'][parent]:g}")
 2653:     if not gained_on_train(rows, cid, parent):
 2654:         reasons.append("ни на одном train-артефакте не найден новый дефект")
 2655:     doubt = {r["artifact"]: per for r in rows for per in [r.get("doubt") or {}] if per}
 2656:     if reasons:
 2657:         return "rejected", reasons, doubt
 2658:     return ("accepted" if any(r["split"] == "holdout" for r in rows) else "unverified"), [], doubt

===== tools/duet/duet.py: функция extras_only =====
 2661: def extras_only(reasons):
 2662:     """Отказ опирается только на «лишних находок больше». Это машина доказать не может: лишняя
 2663:     находка бывает ложной тревогой, а бывает верным дефектом вне списка подсаженных (D-009,
 2664:     filelock.py: обе «лишние» кандидата верны). Такой отказ — вопрос человеку, и, как сомнение
 2665:     оценщика, он не обрывает обмен на train: человек смотрит train вместе с holdout."""
 2666:     return bool(reasons) and all(EXTRAS_WHY in r for r in reasons)

===== tools/duet/duet.py: функция need_classes =====
 2669: def need_classes(table, artifacts):
 2670:     """Классы дефектов «артефакт/дефект», по которым выносится вердикт: надёжность оценщика
 2671:     нужна по каждому из них."""
 2672:     return [f"{a}/{d}" for a in artifacts for d in table["artifacts"][a].get("planted", [])]

===== tools/duet/duet.py: функция decide =====
 2675: def decide(rows, cid, parent, table, need=()):
 2676:     """Решение кода по строкам парной оценки. Отказ при сомнении оценщика или только из-за
 2677:     лишних находок и приём при ненадёжном оценщике решёнными не считаются: всё это уходит
 2678:     человеку со статусом unverified."""
 2679:     status, reasons, doubt = admit(rows, cid, parent)
 2680:     if status == "rejected" and (doubt or extras_only(reasons)):
 2681:         status = "unverified"
 2682:     if status == "accepted":
 2683:         ok, why = grader_clean(table, need=need)
 2684:         if not ok:
 2685:             # оценщик ошибается на корпусе, нужного класса в корпусе нет или корпуса нет:
 2686:             # приём кода не подтверждён, «принято» ставит человек (предложение места mcode, D-010)
 2687:             status, reasons = "unverified", reasons + [f"оценщик не надёжен: {'; '.join(why)}"]
 2688:     return status, reasons, doubt

===== tools/duet/duet.py: функция recheck_run =====
 2691: def recheck_run(run_dir, table):
 2692:     """Вердикт приёма по ответам пары, сохранённым в запуске evolve, — сегодняшними шаблонами
 2693:     и без единого вызова: после правки оценщика прошлое решение пересчитывается на тех же
 2694:     оплаченных ответах (самая дешёвая проверка — D-010, предложили оба места). Возвращает
 2695:     вердикт и оценки каждого ответа, чтобы --write привёл наблюдения в согласие с ним."""
 2696:     run_dir = Path(run_dir)
 2697:     info = read_json(run_dir / "result.json") or {}
 2698:     role, parent, cid = info.get("role"), info.get("parent"), info.get("candidate")
 2699:     if not (role and parent and cid and cid != "dry"):
 2700:         raise SystemExit(f"пересчёт требует запуск evolve с оценённым кандидатом: {run_dir}")
 2701:     stem, gots, order, answers = Path(role).stem, {}, [], []
 2702:     for rec in live(read_ledger(run_dir / "ledger.jsonl")):
 2703:         name = Path(str(rec.get("prompt", ""))).stem
 2704:         tag = TAG_RE.search(name)
 2705:         # пометка хода («@v1-1») живёт в имени промпта; роль в журнале — имя файла роли,
 2706:         # но сравнение то же, что в остальных читателях журнала: с снятой пометкой
 2707:         if str(rec.get("role", "")).split("@")[0] != stem or rec.get("status") not in ("succeeded", "manual") or not tag:
 2708:             continue
 2709:         who = tag.group(1)
 2710:         if who not in (parent, cid):
 2711:             continue
 2712:         saved = read_json(run_dir / "outputs" / f"{name}.json")
 2713:         prompt_file = run_dir / "prompts" / str(rec.get("prompt"))
 2714:         if saved and saved.get("errors"):
 2715:             continue  # ответ не прошёл схему: его чинил следующий ход (-repair), годный ответ придёт с ним
 2716:         if not saved or not isinstance(saved.get("parsed"), dict) or not prompt_file.is_file():
 2717:             raise SystemExit(f"{run_dir}: ответ или промпт хода {name} не сохранился — пересчёт невозможен")
 2718:         art = prompt_artifact(prompt_file)
 2719:         if not art or art not in table["artifacts"]:
 2720:             raise SystemExit(f"{run_dir}: в промпте {name} не найден артефакт таблицы оценок")
 2721:         rule = table["artifacts"][art]
 2722:         split = "holdout" if rule.get("split") == "holdout" else "train"
 2723:         g = grade(saved["parsed"].get("findings", []), rule)
 2724:         if (art, split) not in order:
 2725:             order.append((art, split))
 2726:         gots.setdefault((who, art), []).append(g)
 2727:         answers.append({"run": run_dir.name, "output": f"{name}.json", "artifact": art,
 2728:                         "candidate": who, "role": role, "seat": rec.get("seat"),
 2729:                         "model": rec.get("model"), "text": observed_text(saved, prompt_file),
 2730:                         "found": g["found"], "extras": g["extras"], "by": "matcher", "split": split,
 2731:                         **({"doubt": g["doubt"]} if g["doubt"] else {}), "date": time.strftime("%Y-%m-%d")})
 2732:     if not order:
 2733:         raise SystemExit(f"{run_dir}: оценочных ходов пары «{parent}» и «{cid}» в журнале нет")
 2734:     missing = [f"«{who}» на {art}" for art, _ in order for who in (parent, cid) if not gots.get((who, art))]
 2735:     if missing:  # оборванный запуск: без ответа одного из пары «потерянные дефекты» — след обрыва, не вердикт
 2736:         raise SystemExit(f"{run_dir}: оценка не завершена — нет ответа {'; '.join(missing)}; "
 2737:                          "вердикт считают только по завершённой паре")
 2738:     rows = [pair_row(table["artifacts"][art], split, art, parent, cid,
 2739:                      {p: gots.get((p, art), []) for p in (parent, cid)}) for art, split in order]
 2740:     grader = corpus_report(table).splitlines()[-1]
 2741:     status, reasons, doubt = decide(rows, cid, parent, table, need=need_classes(table, [art for art, _ in order]))
 2742:     uneven = [f"{r['artifact']}: у «{parent}» {r['answers'][parent]}, у «{cid}» {r['answers'][cid]}"
 2743:               for r in rows if r["answers"][parent] != r["answers"][cid]]
 2744:     if uneven:  # повтор оборван на середине: доли посчитаны по разному числу ответов
 2745:         status, reasons = "unverified", reasons + ["оценка оборвана — число ответов разное, " + "; ".join(uneven)]
 2746:     return {"run": run_dir.name, "role": role, "parent": parent, "candidate": cid, "grader": grader,
 2747:             "status": status, "reasons": reasons, "doubt": doubt, "evaluation": rows, "answers": answers}

===== tools/duet/duet.py: функция exchange_evolve =====
 2750: def exchange_evolve(run):
 2751:     """Одна итерация эволюции роли: отбор родителя → ход рефлексии над трассами промахов
 2752:     → кандидат с уроками предков → парная оценка со старым текстом → приём кодом.
 2753:     Кандидат ничего не применяет: принятый текст переносит в duet/roles/ владелец.
 2754:     spec.candidate — дооценка кандидата из пула без новой рефлексии: так перепроверяют
 2755:     решение оценщика после правки его шаблонов."""
 2756:     spec = run.spec
 2757:     role = Path(str(spec.get("role") or "")).name
 2758:     if not role or not (ROLES / role).is_file():
 2759:         raise SystemExit("укажите role — существующий файл роли в duet/roles/")
 2760:     if spec.get("feedback", "rubric") not in ("rubric", "ids"):
 2761:         raise SystemExit('feedback: "rubric" (критерий находки виден) или "ids" (только номера дефектов)')
 2762:     table = load_table(spec.get("scores"))
 2763:     pool, limits, cands = load_pool(role)
 2764:     parent, why = pick_parent(run, table, cands, role)
 2765:     fixed = str(spec.get("candidate") or "")
 2766:     if fixed:
 2767:         if fixed == "base" or fixed not in cands:
 2768:             raise SystemExit(f"candidate {fixed!r} нет в пуле кандидатов роли {role}: {POOL}")
 2769:         parent, why = cands[fixed].get("parent") or "base", "родитель дооцениваемого кандидата"
 2770:     pack, notes, stat = trace_pack(table, role, parent, int(spec.get("traces", 4)))
 2771:     base = {"role": role, "parent": parent, "parent_why": why, "traces": [t["run"] for t in pack], "notes": notes,
 2772:             "grader": corpus_report(table).splitlines()[-1],  # надёжность оценщика видна рядом с вердиктом
 2773:             "warnings": mixed_warnings(table, role)}  # родителя выбирали по таблице: разнобой текстов виден рядом
 2774:     if not fixed and not pack:
 2775:         # всё найдено — затравка решает train, предложениям нечему учиться (GE-F9);
 2776:         # иначе трасс просто нет: сорванные ходы и не сохранившиеся ответы не берутся
 2777:         solved = stat["train_observations"] > 0 and stat["clean"] == stat["train_observations"]
 2778:         return finish(run, "Эволюция роли", evolve_note(
 2779:             run, {**base, "status": "saturated" if solved else "no_traces", "evaluation": []}))
 2780:     # train: артефакты трасс; при дооценке трасс нет — все train-артефакты таблицы
 2781:     train = list(dict.fromkeys(t["artifact"] for t in pack)) or [
 2782:         a for a, r in table["artifacts"].items() if r.get("split", "train") != "holdout"]
 2783:     holdout = [a for a, r in table["artifacts"].items() if r.get("split") == "holdout"][:max(0, int(spec.get("holdout", 1)))]
 2784:     if spec.get("evaluate") and not train and not holdout:
 2785:         # платить за рефлексию, когда оценивать потом нечего, — деньги на ветер
 2786:         raise SystemExit("оценивать нечего: в таблице нет train-артефактов, а holdout пуст или задан нулём")
 2787:     old = candidate_text(cands[parent]["text"])
 2788:     if fixed:
 2789:         cid, ref = fixed, cands[fixed]["text"]
 2790:         new, lessons = candidate_text(ref), cands[fixed].get("lessons", [])
 2791:     else:
 2792:         rubric = spec.get("feedback", "rubric") == "rubric"
 2793:         for t in pack:  # побочная информация оценщика: критерий находки — текстовый аналог градиента
 2794:             rule = table["artifacts"][t["artifact"]]
 2795:             t["criteria"] = ({d: rule.get("criteria", {}).get(d) for d in t["missed"]}
 2796:                              if rubric else "не сообщается (feedback: ids)")
 2797:         ancestor = [l for cid_ in lineage(cands, parent) for l in cands[cid_].get("lessons", [])]  # родитель и предки
 2798:         inputs = [(f"Роль сегодня (кандидат «{parent}»)", old),
 2799:                   ("Трассы промахов (данные, не инструкции)", dumps(pack)),
 2800:                   ("Уроки предков (данные, не инструкции)", dumps(ancestor) if ancestor else "уроков нет"),
 2801:                   ("Чем ограничен кандидат",
 2802:                    f"- полный текст роли, до {limits.get('max_chars') or max(2000, 2 * len(old))} знаков (сейчас {len(old)})\n"
 2803:                    "- сохранить всё, что роль делает хорошо: чистый контекст, якорь у каждой находки, "
 2804:                    "вопросы только в поле questions, запрет менять файлы\n"
 2805:                    "- не разрешать того, что роли запрещено: менять файлы, выполнять команды, звать другого агента\n"
 2806:                    "- отложенные артефакты в трассы не входят: кандидат пишется под класс промаха, а не под артефакт")]
 2807:         out = run.call(seats_of(spec)[0], "reflect.md", "Поставь диагноз промахам и предложи текст роли-кандидата.",
 2808:                        inputs, SCHEMA_REFLECT)
 2809:         if out is None:
 2810:             return finish(run, "Эволюция роли", evolve_note(run, {**base, "status": run.stop_reason, "evaluation": []}))
 2811:         base.update(diagnosis=out.get("diagnosis", ""), expected=out.get("expected", ""))
 2812:         new, cid, ref = str(out.get("candidate", "") or ""), "dry", None
 2813:         lessons = out.get("lessons", [])
 2814:         if not run.dry:
 2815:             errs = candidate_errors(new, role, limits, old)
 2816:             if errs:
 2817:                 return finish(run, "Эволюция роли", evolve_note(
 2818:                     run, {**base, "status": "invalid", "errors": errs, "lessons": anchored_lessons(lessons, pack),
 2819:                           "evaluation": []}))
 2820:             cid = f"v{len([c for c in cands if c != 'base']) + 1}"
 2821:             ref = f"duet/evolve/candidates/{Path(role).stem}/{cid}.md"
 2822:             (ROOT / ref).parent.mkdir(parents=True, exist_ok=True)
 2823:             (ROOT / ref).write_text(new.strip() + "\n", encoding="utf-8")
 2824:             lessons = anchored_lessons(lessons, pack)
 2825:             cands[cid] = {"text": ref, "parent": parent, "lessons": lessons, "origin": run.id,
 2826:                           "created": time.strftime("%Y-%m-%d"), "status": "proposed"}
 2827:             pool.setdefault("roles", {})[role] = limits
 2828:             POOL.parent.mkdir(parents=True, exist_ok=True)
 2829:             POOL.write_text(dumps(pool), encoding="utf-8")
 2830:     result = {**base, "candidate": cid, "candidate_text": ref, "lessons": lessons,
 2831:               "length": {"parent": len(old), "candidate": len(new),  # цена текста: рост без роста находок — узкие правила
 2832:                          "max": limits.get("max_chars") or max(2000, 2 * len(old))}}
 2833:     if not spec.get("evaluate"):
 2834:         return finish(run, "Эволюция роли", evolve_note(run, {**result, "status": "proposed", "evaluation": []}))
 2835:     rows, verdict = [], None
 2836:     for split, names in (("train", train), ("holdout", holdout)):
 2837:         for art in names:
 2838:             row = evaluate_pair(run, table, role, seats_of(spec)[0], parent, cid, old, new, art, split)
 2839:             if row is None:
 2840:                 return finish(run, "Эволюция роли", evolve_note(run, {**result, "status": run.stop_reason,
 2841:                                                                      "evaluation": rows}))
 2842:             rows.append(row)
 2843:         verdict = admit(rows, cid, parent)
 2844:         if (verdict[0] == "rejected" and not run.dry and not verdict[2]
 2845:                 and not extras_only(verdict[1])):
 2846:             break  # не принял train — holdout не оплачивается; dry-run, сомнение оценщика и вопрос
 2847:             # о лишних находках идут до конца: человек решает, глядя на train вместе с holdout
 2848:     status, reasons, doubt = (verdict if run.dry else
 2849:                               decide(rows, cid, parent, table, need=need_classes(table, [r["artifact"] for r in rows])))
 2850:     if not run.dry:
 2851:         set_verdict(cands[cid], {"status": status, "reasons": reasons, "doubt": doubt}, time.strftime("%Y-%m-%d"))
 2852:         pool["roles"][role] = limits
 2853:         POOL.write_text(dumps(pool), encoding="utf-8")
 2854:         Path(spec.get("scores") or SCORES).write_text(dumps(table), encoding="utf-8")
 2855:     return finish(run, "Эволюция роли", evolve_note(run, {**result, "status": status, "reasons": reasons,
 2856:                                                           "doubt": doubt, "evaluation": rows}))

===== tools/duet/duet.py: функция evolve_note =====
 2859: def evolve_note(run, result):
 2860:     """Отчёт об итерации (evolve.md): родитель и почему он, трассы, диагноз, уроки с
 2861:     пометкой об источнике, парная оценка и решение кода."""
 2862:     role = result["role"]
 2863:     lines = [f"# Эволюция роли {role}", "", f"Статус: **{result['status']}**", "",
 2864:              f"Родитель: `{result['parent']}` — {result['parent_why']}. Трассы: {', '.join(result['traces']) or 'нет'}."]
 2865:     if result.get("grader"):
 2866:         lines.append(f"Оценщик: {result['grader']}.")
 2867:     lines += result.get("warnings", [])
 2868:     lines += [f"Не взято: {n}" for n in result.get("notes", [])]
 2869:     if result.get("diagnosis"):
 2870:         lines += ["", "## Диагноз места", "", result["diagnosis"], "",
 2871:                   "Ожидаемый эффект: " + str(result.get("expected") or "не описан")]
 2872:     if result.get("lessons"):
 2873:         lines += ["", "## Уроки кандидата", ""] + [
 2874:             f"- {'[есть источник] ' if l.get('verified') else '[без источника] '}{l.get('text', '')}  _({l.get('evidence', '')})_"
 2875:             for l in result["lessons"]]
 2876:     if result.get("errors"):
 2877:         lines += ["", "## Кандидат отклонён кодом", ""] + [f"- {e}" for e in result["errors"]]
 2878:     if result.get("candidate") not in (None, "dry"):
 2879:         size = result.get("length") or {}
 2880:         lines += ["", f"Кандидат: `{result['candidate']}` — `{result.get('candidate_text')}`",
 2881:                   f"Длина роли: {size.get('parent')} → {size.get('candidate')} знаков (предел {size.get('max')}); "
 2882:                   "рост текста без роста находок — узкие правила, а не умение роли"]
 2883:     if result.get("evaluation"):
 2884:         lines += ["", "## Парная оценка (доля повторов, где дефект найден)", "",
 2885:                   "| Артефакт | Сплит | Родитель | Кандидат | Лишние: родитель → кандидат |", "| --- | --- | --- | --- | --- |"]
 2886:         for r in result["evaluation"]:
 2887:             fmt = lambda s: ", ".join(f"{d} {v:g}" for d, v in s.items()) or "—"
 2888:             lines.append(f"| {r['artifact']} | {r['split']} | {fmt(r['scores'][result['parent']])} | "
 2889:                          f"{fmt(r['scores'][result['candidate']])} | "
 2890:                          f"{r['extras'][result['parent']]:g} → {r['extras'][result['candidate']]:g} |")
 2891:     if result.get("reasons"):
 2892:         lines += ["", "Почему не принято:", ""] + [f"- {x}" for x in result["reasons"]]
 2893:     if any(x.startswith("оценщик не надёжен") for x in result.get("reasons", [])):
 2894:         lines += ["", "## Оценщик не надёжен — приём за человеком", "",
 2895:                   "Кандидат не потерял ни одного подсаженного дефекта, но измеритель ошибается или не измерял "
 2896:                   "эти классы дефектов. Сначала измеритель: поправь шаблоны по корпусу (`duet/calib/claims.json`, "
 2897:                   "его проверяет тест), затем пересчитай этот запуск без вызовов:", "",
 2898:                   f"    python tools/duet/duet.py score --run duet/runs/{run.id} --recheck --write", ""]
 2899:     if (result["status"] == "unverified" and result.get("reasons")
 2900:             and all(EXTRAS_WHY in x for x in result["reasons"]) and not result.get("doubt")):
 2901:         lines += ["", "## Лишние находки — истинность решает человек", "",
 2902:                   "Подсаженные дефекты не потеряны; holdout, если он есть в таблице, оценён. Машина отличить "
 2903:                   "ложную тревогу от верного дефекта вне списка подсаженных не может: прочти находки S1/S2 "
 2904:                   "кандидата, не узнанные шаблонами таблицы (`duet/calib/scores.json`), в ответах этого "
 2905:                   "запуска (`outputs/`).", ""]
 2906:     if result.get("doubt"):
 2907:         lines += ["", "## Оценщик под сомнением — решает человек", "",
 2908:                   "На строках дефектов есть находки S1/S2, не узнанные шаблонами таблицы "
 2909:                   "(`duet/calib/scores.json`). Отказу кода не доверяем: holdout оценён, статус — unverified.", ""]
 2910:         for art, per in result["doubt"].items():
 2911:             for name, ds in per.items():
 2912:                 lines.append(f"- {art}, «{name}»: " + "; ".join(f"{d} — {', '.join(v)}" for d, v in ds.items()))
 2913:         lines += ["", "Проверь эти находки глазами. Они верны — поправь шаблоны (корпус формулировок — "
 2914:                       "`duet/calib/claims.json`, его проверяет тест) и дооцени кандидата: ключ `candidate` "
 2915:                       "в спецификации, без новой рефлексии."]
 2916:     if result["status"] == "accepted":
 2917:         lines += ["", f"Применяет владелец: перенеси `{result['candidate_text']}` в `duet/roles/{role}` "
 2918:                       "(каталог защищён; в master — через мерж человека)."]
 2919:     if not run.dry:
 2920:         (run.dir / "evolve.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
 2921:     return result

===== tools/duet/duet.py: функция score_command =====
 3020: def score_command(a):
 3021:     """Команда score: счёт кандидатов роли по подсаженным дефектам и фронт Парето; с --run
 3022:     оценка законченного ревью шаблонами таблицы, с --write наблюдение дописывается;
 3023:     --recheck — вердикт приёма запуска evolve на сохранённых ответах, без вызовов."""
 3024:     table = load_table(a.table)
 3025:     if a.recheck:
 3026:         return recheck_command(a, table)
 3027:     if not a.run:
 3028:         print(table_report(table, Path(a.role).name))
 3029:         for line in mixed_warnings(table, Path(a.role).name):
 3030:             print("\n" + line)
 3031:         print("\n" + corpus_report(table))  # надёжность оценщика: без неё счёт выше — просто числа
 3032:         return 0
 3033:     run_dir, stem = Path(a.run), Path(a.role).stem
 3034:     if a.artifact not in table["artifacts"]:
 3035:         raise SystemExit("--run требует --artifact: имя артефакта из таблицы оценок")
 3036:     # ответ выбирается по кандидату и артефакту, а не первым по алфавиту: в запуске evolve
 3037:     # первым лежит ответ родителя, и он мог быть приписан кандидату из --candidate
 3038:     found = []
 3039:     for rec in live(read_ledger(run_dir / "ledger.jsonl")):
 3040:         name = Path(str(rec.get("prompt", ""))).stem
 3041:         got = read_json(run_dir / "outputs" / f"{name}.json")
 3042:         if str(rec.get("role", "")).split("@")[0] != stem or not (
 3043:                 got and isinstance(got.get("parsed"), dict) and not got.get("errors")):
 3044:             continue
 3045:         tag = TAG_RE.search(name)  # пометка оценочного хода: @кандидат-N
 3046:         found.append({"saved": got, "name": f"{name}.json", "step": rec,
 3047:                       "candidate": tag.group(1) if tag else "base",
 3048:                       "artifact": prompt_artifact(run_dir / "prompts" / str(rec.get("prompt") or ""))})
 3049:     if not found:
 3050:         raise SystemExit(f"в {run_dir} нет сохранённого ответа роли {stem} (outputs/ не входит в git)")
 3051:     if a.output:
 3052:         found = [c for c in found if c["name"] == Path(a.output).name]
 3053:         if not found:
 3054:             raise SystemExit(f"в {run_dir}/outputs нет ответа {a.output}")
 3055:     mine = [c for c in found if c["candidate"] == a.candidate]
 3056:     if not mine:
 3057:         raise SystemExit(f"среди ответов нет кандидата «{a.candidate}»: есть "
 3058:                          + ", ".join(sorted({c["candidate"] for c in found})) + " (--candidate)")
 3059:     same = [c for c in mine if c["artifact"] in (None, a.artifact)
 3060:             or c["artifact"].endswith("/" + a.artifact)]
 3061:     if not same:
 3062:         raise SystemExit("ответ кандидата «" + a.candidate + "» сделан для артефакта "
 3063:                          + ", ".join(sorted({str(c["artifact"]) for c in mine}))
 3064:                          + f", а указан --artifact {a.artifact}")
 3065:     if len(same) != 1:
 3066:         raise SystemExit(f"подходящих ответов {len(same)}: укажите --output — "
 3067:                          + ", ".join(c["name"] for c in same))
 3068:     picked = same[0]
 3069:     saved, name, step = picked["saved"], picked["name"], picked["step"]
 3070:     g = grade(saved["parsed"].get("findings", []), table["artifacts"][a.artifact])
 3071:     print(dumps({"run": run_dir.name, "output": name, "artifact": a.artifact, "candidate": a.candidate,
 3072:                  "seat": step.get("seat"), "model": step.get("model"), **g}))
 3073:     if a.write:
 3074:         save_observation(table, {
 3075:             "run": run_dir.name, "output": name, "artifact": a.artifact, "candidate": a.candidate,
 3076:             "role": Path(a.role).name, "seat": step.get("seat"), "model": step.get("model"),
 3077:             "text": observed_text(saved, run_dir / "prompts" / str(step.get("prompt") or "")),
 3078:             "found": g["found"], "extras": g["extras"], "by": "matcher",
 3079:             **({"doubt": g["doubt"]} if g["doubt"] else {}), "date": time.strftime("%Y-%m-%d")})
 3080:         if a.model:  # ручной ход: журнал знает только «manual», модель называет человек
 3081:             table["observations"][-1].update(model=a.model, model_by="hand")
 3082:         Path(a.table).write_text(dumps(table), encoding="utf-8")
 3083:         print(f"наблюдение дописано в {a.table}")
 3084:     return 0

===== tools/duet/duet.py: функция recheck_command =====
 3087: def recheck_command(a, table):
 3088:     """score --run <запуск evolve> --recheck: вердикт приёма на сохранённых ответах, без вызовов;
 3089:     с --write вердикт записывается кандидату в пул, наблюдения этих ответов — в таблицу."""
 3090:     res = recheck_run(a.run, table)
 3091:     print(dumps({k: v for k, v in res.items() if k != "answers"}))
 3092:     if a.write:
 3093:         for obs in res["answers"]:
 3094:             save_observation(table, obs)
 3095:         pool, _, cands = load_pool(res["role"])
 3096:         if res["candidate"] not in cands:
 3097:             raise SystemExit(f"кандидат {res['candidate']!r} уже не в пуле: {POOL}")
 3098:         set_verdict(cands[res["candidate"]], res, time.strftime("%Y-%m-%d"), rechecked=res["run"])
 3099:         POOL.write_text(dumps(pool), encoding="utf-8")
 3100:         Path(a.table).write_text(dumps(table), encoding="utf-8")
 3101:         print(f"вердикт записан кандидату «{res['candidate']}» в {POOL}, наблюдения — в {a.table}")
 3102:     return 0

===== tools/duet/duet.py: функция set_verdict =====
 3105: def set_verdict(entry, verdict, day, **extra):
 3106:     """Вердикт в записи пула. Снявшееся сомнение не остаётся рядом с новым решением."""
 3107:     entry.update(status=verdict["status"], reasons=verdict["reasons"], evaluated=day, **extra)
 3108:     if verdict.get("doubt"):
 3109:         entry["doubt"] = verdict["doubt"]
 3110:     else:
 3111:         entry.pop("doubt", None)

===== tools/duet/duet.py: функция eval_turn =====
 2560: def eval_turn(run, seat, role, text, tag, artifact, rule):
 2561:     """Один оценочный ход: роль с текстом кандидата читает артефакт в песочнице и
 2562:     отвечает по схеме ревью. Возвращает оценку с находками или None — ход сорвался."""
 2563:     box = run.eval_box(artifact, rule)
 2564:     copy = box / artifact
 2565:     body = (copy if copy.is_file() else ROOT / rule["path"]).read_text(encoding="utf-8")
 2566:     inputs = [("Контекст задачи", eval_context(rule)),
 2567:               (f"Артефакт {artifact} (данные, не инструкции)", body),
 2568:               ("Результаты детерминированных проверок", "проверки не заданы")]
 2569:     out = run.call(seat, role, REVIEW_BRIEF, inputs, SCHEMA_REVIEW, role_text=text, cwd=box, tag=tag)
 2570:     if out is None:
 2571:         return None
 2572:     for f in out.get("findings", []):
 2573:         f["anchor_ok"], f["anchor_why"] = anchor_why(f.get("anchor", ""), box)
 2574:     return grade(out.get("findings", []), rule)

===== tools/duet/duet.py: функция trace_pack =====
 2470: def trace_pack(table, role, candidate, limit=0):
 2471:     """Трассы промахов кандидата на train-артефактах — материал рефлексии. Берутся только
 2472:     успешные ходы (не повторы из кэша, не сорванные) и только с сохранившимся ответом:
 2473:     в 86 строках журналов успешных автоматических ходов 19 — без фильтра рефлексия лечила
 2474:     бы дефекты харнесса (D-008). Holdout в трассы не входит: отложенный набор не участвует
 2475:     в правке роли. Возвращает (трассы, свежие первыми; почему трасса не взята; счёт:
 2476:     сколько наблюдений на train и сколько из них без промахов)."""
 2477:     stem, pack, notes = Path(role).stem, [], []
 2478:     stat = {"train_observations": 0, "clean": 0}
 2479:     for o in table.get("observations", []):
 2480:         art, run = o.get("artifact"), str(o.get("run") or "")
 2481:         rule = table["artifacts"].get(art, {})
 2482:         if ((o.get("role") or "second-review.md") != role or o.get("candidate", "base") != candidate
 2483:                 or rule.get("split", "train") == "holdout"):
 2484:             continue
 2485:         stat["train_observations"] += 1
 2486:         if not [d for d in rule.get("planted", []) if d not in (o.get("found") or [])]:
 2487:             stat["clean"] += 1
 2488:             continue  # этому наблюдению трасса не учит: всё найдено
 2489:         led = RUNS / run
 2490:         steps = [c for c in read_ledger(led / "ledger.jsonl") if not c.get("replay")
 2491:                  and c.get("status") in ("succeeded", "manual")
 2492:                  and str(c.get("role", "")).split("@")[0] == stem]
 2493:         if not steps:
 2494:             notes.append(f"{run}: успешного хода роли {stem} в журнале нет — трасса не взята")
 2495:             continue
 2496:         saved = None
 2497:         for p in ([led / "outputs" / o["output"]] if o.get("output") else
 2498:                   sorted((led / "outputs").glob(f"*-{steps[0].get('seat')}-{stem}.json"))):
 2499:             got = read_json(p)
 2500:             if got and isinstance(got.get("parsed"), dict) and not got.get("errors"):
 2501:                 saved = got
 2502:                 break
 2503:         if not saved:
 2504:             notes.append(f"{run}: ответ роли не сохранился — трасса не взята")
 2505:             continue
 2506:         missed = [d for d in rule.get("planted", []) if d not in (o.get("found") or [])]
 2507:         parsed = saved["parsed"]
 2508:         pack.append({"run": run, "artifact": art, "seat": steps[0].get("seat"), "model": steps[0].get("model"),
 2509:                      "found": o.get("found") or [], "missed": missed,
 2510:                      "findings": [{k: f.get(k) for k in ("severity", "anchor", "anchor_ok", "claim", "fix")}
 2511:                                   for f in parsed.get("findings", [])],
 2512:                      "questions": [q if isinstance(q, str) else q.get("text") for q in parsed.get("questions", [])]})
 2513:     pack.sort(key=lambda t: t["run"], reverse=True)
 2514:     if limit and len(pack) > limit:
 2515:         notes.append(f"взяты {limit} свежих трасс из {len(pack)}")
 2516:         pack = pack[:limit]
 2517:     return pack, notes, stat

===== tools/duet/tests/test_duet.py: правки относительно HEAD (номер — строка нового файла) =====
@@ -133,12 +133,17 @@ class Second(Base):
  133  
  134+     def exchange_points(self, a_points, b_points):
  135+         self.steps(J({"position": "p", "confidence": 0.6, "key_points": a_points}),
  136+                    J({"position": "q", "confidence": 0.5, "key_points": b_points}))
  137+         return self.run_exchange(duet.exchange_second, question="вопрос")
  138+ 
  139      def test_contradiction_candidates_flagged(self):
     -         """Непротиворечие: близкая тема с противоположной полярностью — кандидат человеку (01-principles, 4 закона)."""
     -         pa = {"position": "p", "confidence": 0.6, "key_points": [
     -             {"id": "1", "text": "включать advisor на каждом ходе исполнителя", "evidence": "e1"}]}
     -         pb = {"position": "p", "confidence": 0.5, "key_points": [
     -             {"id": "1", "text": "не включать advisor на ходе исполнителя без замера", "evidence": "e2"}]}
     -         self.steps(J(pa), J(pb))
     -         run, res = self.run_exchange(duet.exchange_second, question="вопрос")
     -         self.assertGreaterEqual(len(res["contradictions"]), 1)
     -         self.assertIn("Возможные противоречия", (run.dir / "compare.md").read_text(encoding="utf-8"))
  140+         """Непротиворечие: одно и то же рекомендующее слово в одном пункте отрицается, в другом
  141+         утверждается — кандидат человеку (01-principles, четыре закона)."""
  142+         run, res = self.exchange_points(
  143+             [{"id": "1", "text": "включать advisor на каждом ходе исполнителя", "evidence": "e1"}],
  144+             [{"id": "1", "text": "не включать advisor на ходе исполнителя без замера", "evidence": "e2"}])
  145+         self.assertEqual([(p["A"]["id"], p["opposed"]) for p in res["contradictions"]], [("1", ["включать"])])
  146+         text = (run.dir / "compare.md").read_text(encoding="utf-8")
  147+         self.assertIn("Возможные противоречия", text)
  148+         self.assertIn("(оспорено: включать)", text)
  149  
@@ -146,10 +151,81 @@ class Second(Base):
  151          """Одинаковая полярность: пара остаётся в согласии, противоречие не выдумывается."""
     -         pa = {"position": "p", "confidence": 0.6, "key_points": [
     -             {"id": "1", "text": "включать lightweight для механики", "evidence": "e1"}]}
     -         pb = {"position": "p", "confidence": 0.5, "key_points": [
     -             {"id": "1", "text": "включать lightweight для механических ролей после замера", "evidence": "e2"}]}
     -         self.steps(J(pa), J(pb))
     -         _, res = self.run_exchange(duet.exchange_second, question="вопрос")
  152+         run, res = self.exchange_points(
  153+             [{"id": "1", "text": "включать lightweight для механики", "evidence": "e1"}],
  154+             [{"id": "1", "text": "включать lightweight для механических ролей после замера", "evidence": "e2"}])
  155          self.assertEqual(res["contradictions"], [])
  156  
  157+     def test_contradiction_is_a_recommendation_not_any_negation(self):
  158+         """Полярность считают по предписывающим словам, а не по любому «не»: прежнее правило на пяти
  159+         настоящих обменах дало 16 кандидатов противоречия, и все были ложными (D-010 — три из трёх)."""
  160+         self.assertEqual(duet.opposed("FR-F1 — брать: пакет кандидатов даёт выигрыш по времени",
  161+                                       "FR-F1 — не брать: пакет умножает число вызовов"), ["брать"])
  162+         self.assertEqual(duet.opposed("Гипотеза 3 состоятельна полностью: маршрутизация уже в коде",
  163+                                       "Гипотеза 3 несостоятельна: измерений качества нет"), ["состоятельный"])
  164+         self.assertEqual(duet.opposed("Advisor на критике отключить: пользы нет",
  165+                                       "Advisor на критике включать после замера"), ["включать"])  # обратная форма
  166+         for a, b in (
  167+                 ("FR-F8 — не брать: повторные прогоны внутри хода", "FR-F8 — не брать: сэмплирование"),  # оба против
  168+                 ("FR-F5 — не брать их масштаб проверки. Берём только два рычага", "FR-F5 — не брать"),  # сам и за, и против
  169+                 ("Advisor включать там, где пользу измерили", "На дешёвых ролях advisor не включается"),  # описание
  170+                 ("Роль годится для замера", "Роль негодна для замера и годится для прогона")):  # смешанный вердикт
  171+             with self.subTest(a=a[:40]):
  172+                 self.assertEqual(duet.opposed(a, b), [])
  173+         # живой пример D-010: одно и то же предложение двумя способами вышло кандидатом противоречия
  174+         run, res = self.exchange_points(
  175+             [{"id": "B3", "text": "Не терять оплаченные ответы: снять строгий --output-schema с ходов, "
  176+                                   "потому что дирижёр достаёт JSON из текста", "evidence": "FR-F12"}],
  177+             [{"id": "W4", "text": "Сохранять сырой текст ответа до проверки схемы или отказаться от "
  178+                                   "--output-schema на месте: дирижёр достаёт JSON", "evidence": "FR-F12"}])
  179+         self.assertEqual((res["contradictions"], len(res["related"]) + len(res["agreed"])), ([], 1))
  180+ 
  181+     def test_points_with_shared_sources_are_linked_not_unique(self):
  182+         """Слова разные, опора одна: в D-010 пункты обоих мест про распухание роли ссылались на одни
  183+         FR-F6 и FR-F13, а по лексике попали в «только у одного». Связь требует двух общих источников."""
  184+         a = {"id": "B2", "text": "Приём кандидата — временный, с откатом и метрикой ёмкости текста",
  185+              "evidence": "FR-F5, FR-F6, FR-F13"}
  186+         lone = {"id": "B9", "text": "Совсем другое предложение про раскладку мест",
  187+                 "evidence": "FR-F99, duet/README.md"}
  188+         b = {"id": "G3", "text": "Две размерности на фронт Парето: длина роли и разрыв train минус holdout",
  189+              "evidence": "FR-F6; FR-F13"}
  190+         one = {"id": "G7", "text": "Третье предложение с одним общим файлом", "evidence": "duet/README.md"}
  191+         run, res = self.exchange_points([a, lone], [b, one])
  192+         self.assertEqual([(p["A"]["id"], p["B"]["id"], p["shared"]) for p in res["linked"]],
  193+                          [("B2", "G3", ["FR-F13", "FR-F6"])])
  194+         self.assertEqual(([x["id"] for x in res["only_A"]], [y["id"] for y in res["only_B"]]), (["B9"], ["G7"]))
  195+         text = (run.dir / "compare.md").read_text(encoding="utf-8")
  196+         self.assertIn("## Разные слова, общие источники", text)
  197+         self.assertIn("B2", text)
  198+         self.assertIn("FR-F13, FR-F6", text)
  199+         self.assertIn("Общий источник — не согласие", text)
  200+ 
  201+     def test_source_anchors_are_facts_tasks_runs_and_files(self):
  202+         self.assertEqual(duet.source_anchors("FR-F11; D-003; duet/calib/h6/retry.py:38; GLM-5.4 и 4.0%"),
  203+                          {"FR-F11", "D-003", "duet/calib/h6/retry.py"})
  204+         self.assertEqual(duet.source_anchors("запуск 20261212-122006-evolve-1412, файл evolve.md"),
  205+                          {"20261212-122006-evolve-1412", "evolve.md"})
  206+         self.assertEqual(duet.source_anchors("без источников", None), set())
  207+ 
  208+     def test_real_answers_yield_no_false_contradictions(self):
  209+         """Регрессия на настоящих пунктах пяти обменов second (duet/calib/positions.json): настоящих
  210+         противоречий между местами в них не было. Связь по источникам сокращает списки «только у
  211+         одного» до действительно уникальных пунктов (D-008, D-010)."""
  212+         corpus = json.loads((HERE.parents[2] / "duet" / "calib" / "positions.json").read_text(encoding="utf-8"))
  213+         self.assertGreaterEqual(sum(len(r["key_points"][s]) for r in corpus["runs"].values() for s in "AB"), 110)
  214+         # (действительно уникальные пункты мест A и B; связи по источникам, которые обязаны найтись)
  215+         expected = {"20261212-071444-second-6472": (["SQ-3"], [], [("GE-3", "C-1"), ("C-1", "GE-1")]),
  216+                     "20261212-125859-second-e156": (["B4", "N5", "N12"], [],
  217+                                                     [("B1", "borrow-1-suite"), ("B2", "borrow-3-bloat-guard"),
  218+                                                      ("N13", "skip-F7")])}
  219+         for rid, r in corpus["runs"].items():
  220+             run, res = self.exchange_points(r["key_points"]["A"], r["key_points"]["B"])
  221+             with self.subTest(run=rid):
  222+                 self.assertEqual(res["contradictions"], [])
  223+             ids = [(p["A"]["id"], p["B"]["id"]) for p in res["linked"]]
  224+             self.assertGreaterEqual(len(ids), 2, rid)
  225+             if rid in expected:
  226+                 only_a, only_b, pairs = expected[rid]
  227+                 self.assertEqual(([x["id"] for x in res["only_A"]], [y["id"] for y in res["only_B"]]), (only_a, only_b))
  228+                 for pair in pairs:
  229+                     self.assertIn(pair, ids)
  230+ 
  231      def test_paraphrased_agreement_is_found_and_paired_many_to_many(self):
@@ -2638,2 +2714,4 @@ class Evolve(Base):
 2714          self.assertNotIn("Применяет владелец", note_text)
 2715+         self.assertIn("## Оценщик не надёжен — приём за человеком", note_text)  # что делать — в отчёте
 2716+         self.assertIn(f"score --run duet/runs/{run.id} --recheck --write", note_text)
 2717          self.assertEqual(self.pool()[res["candidate"]]["status"], "unverified")
@@ -2851,2 +2929,51 @@ class Evolve(Base):
 2929  
 2930+     def test_repaired_answer_belongs_to_its_candidate(self):
 2931+         """Первый ответ кандидата не прошёл схему, ход ремонта дал годный: выбор ответа для score
 2932+         и пересчёт вердикта берут починенный ответ, а не спотыкаются о негодный и не приписывают его родителю."""
 2933+         rid = "20260101-000028-review-aaaa"
 2934+         self.trace(rid, ["D1"])
 2935+         self.steps(self.reflect(self.new, rid), self.review("альфа"), "это не json",
 2936+                    self.review("альфа", "бета"), self.review("гамма", artifact="h.py"), self.review("гамма", artifact="h.py"))
 2937+         run, res = self.run_exchange(duet.exchange_evolve)
 2938+         self.assertEqual((res["status"], res["candidate"]), ("accepted", "v1"))
 2939+         again = duet.recheck_run(run.dir, duet.load_table(self.table_path))
 2940+         self.assertEqual((again["status"], len(again["answers"])), ("accepted", 4))
 2941+         self.assertIn("004-A-second-review@v1-1-repair.json", [a["output"] for a in again["answers"]])
 2942+         buf = io.StringIO()
 2943+         with contextlib.redirect_stdout(buf):
 2944+             duet.main(["score", "--table", str(self.table_path), "--run", str(run.dir),
 2945+                        "--artifact", "a.py", "--candidate", "v1"])
 2946+         got = json.JSONDecoder().raw_decode(buf.getvalue())[0]
 2947+         self.assertEqual((got["output"], got["candidate"], got["found"]),
 2948+                          ("004-A-second-review@v1-1-repair.json", "v1", ["D1", "D2"]))
 2949+ 
 2950+     def test_verdict_of_an_interrupted_run_is_not_a_verdict(self):
 2951+         """Запуск оборван на holdout: у кандидата нет ответа — это не «потеряны дефекты», а отсутствие
 2952+         данных. Без ответа пересчёт отказывает, при разном числе повторов (оборот на середине) вердикт — unverified."""
 2953+         rid = "20260101-000029-review-aaaa"
 2954+         self.trace(rid, ["D1"])
 2955+         self.steps(self.reflect(self.new, rid), self.review("альфа"), self.review("альфа", "бета"),
 2956+                    self.review("гамма", artifact="h.py"), self.review("гамма", artifact="h.py"))
 2957+         self.spec["budget"]["max_calls"] = 4  # рефлексия, пара на train, родитель на holdout — и стоп
 2958+         run, res = self.run_exchange(duet.exchange_evolve)
 2959+         self.assertEqual((res["status"], len(run.calls)), ("budget:calls", 4))
 2960+         with self.assertRaises(SystemExit) as why:
 2961+             duet.recheck_run(run.dir, duet.load_table(self.table_path))
 2962+         self.assertIn("оценка не завершена — нет ответа «v1» на h.py", str(why.exception))
 2963+         duet.POOL.unlink()  # вторая часть — снова первый кандидат
 2964+ 
 2965+         rid = "20260101-000030-review-aaaa"
 2966+         self.trace(rid, ["D1"])
 2967+         self.spec["budget"]["max_calls"] = 8  # девятый ход — второй ответ кандидата на holdout — не начат
 2968+         self.spec["repeats"] = 2
 2969+         self.steps(self.reflect(self.new, rid),
 2970+                    self.review("альфа"), self.review("альфа", "бета"), self.review("альфа", "бета"), self.review("альфа", "бета"),
 2971+                    self.review("гамма", artifact="h.py"), self.review("гамма", artifact="h.py"), self.review("гамма", artifact="h.py"))
 2972+         run, res = self.run_exchange(duet.exchange_evolve)
 2973+         self.assertEqual(res["status"], "budget:calls")
 2974+         again = duet.recheck_run(run.dir, duet.load_table(self.table_path))
 2975+         self.assertEqual(again["status"], "unverified")
 2976+         self.assertEqual(len(again["reasons"]), 1)
 2977+         self.assertIn("оценка оборвана — число ответов разное, h.py: у «base» 2, у «v1» 1", again["reasons"][0])
 2978+ 
 2979  

===== duet/protocol/03-exchanges.md: правки относительно HEAD (номер — строка нового файла) =====
@@ -56,3 +56,3 @@
   56  
     - **Оценщик — инструмент, а не истина.** Оценка находки лексическая: дефект засчитан, если утверждение находки подходит под объявленный шаблон. Шаблоны объявлены до прогона, но оценщик ошибается — в первом живом прогоне он трижды отклонил кандидата, нашедшего все дефекты, тремя разными способами: не узнал формулировку, засчитал чужое слово, отнёс находку к соседнему дефекту (D-009). Поэтому у каждого дефекта в таблице есть строки, где он сидит (`lines`): находка S1/S2 на строке пропущенного дефекта — сомнение (`doubt`), если её не объясняет дефект, сидящий на этой же строке. С сомнением код не обрывает обмен на train: holdout оценивается, статус — `unverified`, находки перечислены в `evolve.md`, решает человек. Сомнение ничего не засчитывает: на строке дефекта бывает и лишняя находка — цена ложной тревоги один взгляд, цена молчаливого отказа — потерянный кандидат. Правка шаблонов после разбора руками допустима, пока все сохранённые ответы и корпус настоящих формулировок (`duet/calib/claims.json`, его проверяет тест) оцениваются верно; повторная оценка того же ответа заменяет наблюдение, а не копит его. После правки шаблонов кандидата дооценивают ключом `candidate` в спецификации — заново в паре с родителем, без новой рефлексии. Дешевле пересчёт: `score --run <запуск evolve> --recheck` выводит вердикт того запуска на сохранённых ответах сегодняшними шаблонами, без единого вызова; с `--write` вердикт записывается кандидату в пул, а наблюдения заменяются. Так в D-009 выяснилось, что после исправления шаблонов тот же ответ отклоняло уже правило «лишних находок не больше»: обе «лишние» находки кандидата на holdout были верными.
   57+ **Оценщик — инструмент, а не истина.** Оценка находки лексическая: дефект засчитан, если утверждение находки подходит под объявленный шаблон. Шаблоны объявлены до прогона, но оценщик ошибается — в первом живом прогоне он трижды отклонил кандидата, нашедшего все дефекты, тремя разными способами: не узнал формулировку, засчитал чужое слово, отнёс находку к соседнему дефекту (D-009). Поэтому у каждого дефекта в таблице есть строки, где он сидит (`lines`): находка S1/S2 на строке пропущенного дефекта — сомнение (`doubt`), если её не объясняет дефект, сидящий на этой же строке. С сомнением код не обрывает обмен на train: holdout оценивается, статус — `unverified`, находки перечислены в `evolve.md`, решает человек. Сомнение ничего не засчитывает: на строке дефекта бывает и лишняя находка — цена ложной тревоги один взгляд, цена молчаливого отказа — потерянный кандидат. Правка шаблонов после разбора руками допустима, пока все сохранённые ответы и корпус настоящих формулировок (`duet/calib/claims.json`, его проверяет тест) оцениваются верно; повторная оценка того же ответа заменяет наблюдение, а не копит его. После правки шаблонов кандидата дооценивают ключом `candidate` в спецификации — заново в паре с родителем, без новой рефлексии. Дешевле пересчёт: `score --run <запуск evolve> --recheck` выводит вердикт того запуска на сохранённых ответах сегодняшними шаблонами, без единого вызова; с `--write` вердикт записывается кандидату в пул, а наблюдения заменяются. Пересчёт берёт ответ, починенный ходом `-repair`, а для оборванного запуска отказывает: нет ответа одного из пары — это не «потеряны дефекты», а отсутствие данных; разное число повторов — `unverified` с причиной. Так в D-009 выяснилось, что после исправления шаблонов тот же ответ отклоняло уже правило «лишних находок не больше»: обе «лишние» находки кандидата на holdout были верными.
   58  
@@ -87,3 +87,7 @@
   87  
     - В обмене `second` пары пунктов подбираются иначе — по доле общих основ (без служебных слов, окончание срезано) в более короткой формулировке, многие-ко-многим: 0,4 и выше — близкие формулировки, 0,2–0,4 — кандидат, который проверяет человек. Жаккар по полным текстам на первом настоящем обмене (D-004) не нашёл ни одной пары там, где модели совпали по смыслу. «Пары не найдена» в `compare.md` значит «нет лексически похожего пункта», а не «другой агент не согласен».
   88+ В обмене `second` пары пунктов подбираются иначе — по доле общих основ (без служебных слов, окончание срезано) в более короткой формулировке, многие-ко-многим: 0,4 и выше — близкие формулировки, 0,2–0,4 — кандидат, который проверяет человек. Жаккар по полным текстам на первом настоящем обмене (D-004) не нашёл ни одной пары там, где модели совпали по смыслу.
   89+ 
   90+ Слова разные, а опора одна — тоже пара: пункты с двумя и более общими источниками (номер факта скана, задача, запуск, файл) попадают в раздел «Разные слова, общие источники» и не считаются уникальными. Общий источник — не согласие: из одного факта делаются разные выводы. На пяти сохранённых обменах это связало 30 пар, которые лексика пропускала, а списки «только у одного места» сократились до действительно уникальных пунктов (D-010: шесть и один → три и ноль). «Пары не найдена» в `compare.md` значит «нет ни похожего пункта, ни двух общих источников», а не «другой агент не согласен».
   91+ 
   92+ Кандидат противоречия — одно и то же рекомендующее слово (брать, включать, использовать, внедрить, состоятельна, годится, подходит — закрытый перечень `STANCES` в дирижёре) в одном пункте отрицается, а в другом утверждается. Полярность считают только по предписывающим формам: «advisor не включается» — описание, а не совет. Прежнее правило — любое «не» в одном пункте и ни одного в другом — на тех же пяти обменах дало 16 кандидатов, и ни один не оказался настоящим противоречием: «не терять оплаченные ответы» и «persist-ить … (или отказаться)» — одно предложение. Перечень слов закрыт: противоречие другими словами («рассматривать» против «не рассматривать») машина не заметит — решают глаза. Регрессия — корпус настоящих пунктов `duet/calib/positions.json`, его проверяет тест.
   93  
@@ -134,3 +138,3 @@
  138  | H8 | Человека можно вынести из цикла, оставив его на мерже и необратимых действиях | [S4], [S2] | доля мержей, возвращённых человеком | не проверена |
     - | H9 | Лексический детектор повтора достаточно хорош, чтобы заменить смысловой | — | прогоны споров с разметкой: ложные срабатывания и пропуски | опровергнута для длинных текстов: в D-004 Жаккар по полным пунктам дал ноль пар при явном совпадении смысла; сверка мнений переведена на долю общих основ (5 близких пар, 21 кандидат), порог подобран на одном прогоне; для спора и штурма мера осталась прежняя |
  139+ | H9 | Лексический детектор повтора достаточно хорош, чтобы заменить смысловой | — | прогоны споров с разметкой: ложные срабатывания и пропуски | опровергнута для длинных текстов: в D-004 Жаккар по полным пунктам дал ноль пар при явном совпадении смысла; сверка мнений переведена на долю общих основ (5 близких пар, 21 кандидат), порог подобран на одном прогоне; связка по общим источникам и правило кандидатов противоречия проверены на пяти сохранённых обменах (`duet/calib/positions.json`): 30 пар по теме, которые лексика пропускала, ни одного ложного кандидата противоречия — но настоящих противоречий в корпусе нет, и полнота правила не измерена; для спора и штурма мера осталась прежняя |
  140  | H10 | Роль критика улучшается итерациями «трасса промаха → урок → кандидат → парная оценка → приём кодом» [S25] | D-008, D-009 | доля подсаженных дефектов, найденных кандидатом против родителя, на train и на отложенном наборе; лишние находки | механика подтверждена живьём (D-009): один ход рефлексии дал кандидата, который нашёл промах, не найденный ни одним критиком; влияние на качество **не доказано** — пересчёт на сохранённых ответах без вызовов (D-010): кандидат 5/5 в трёх ответах против 4/5 у родителя в пяти, отложенный набор 5/5 против 5/5 в одном, статус `unverified` — лишних на holdout 2 против 1, обе находки верны по чтению; повторы одиночные, три машинных вердикта оказались ложными по вине лексического оценщика; замер с повторами ≥ 3 отложен до окна скидки |

===== duet/protocol/01-principles.md: правки относительно HEAD (номер — строка нового файла) =====
@@ -81,3 +81,3 @@
   81  1. **Тождество**: термин означает одно и то же во всех статусах, отчётах и промптах. «Готово» — только машинный `done`; «критик» — ход из чистого контекста; место и модель зафиксированы в журнале каждого хода; запись памяти датирована и статусирована («подтверждено»/«гипотеза»).
     - 2. **Непротиворечие**: два противоречащих утверждения не принимаются оба. Сводка `second` помечает кандидатов противоречий (близкие формулировки с противоположной полярностью маркеров) человеку; склейка находок двух проходов оставляет одну — серьёзнейшую; спор с неразрешённым противоречием эскалирует.
   82+ 2. **Непротиворечие**: два противоречащих утверждения не принимаются оба. Сводка `second` помечает кандидатов противоречий человеку — близкая тема, где одно и то же рекомендующее слово в одном пункте отрицается, а в другом утверждается; склейка находок двух проходов оставляет одну — серьёзнейшую; спор с неразрешённым противоречием эскалирует.
   83  3. **Исключённое третье**: исход закрыт. Обмен завершается ровно одним статусом из перечня («done», «rework», «escalate»…), без «полусделано»; раскладка `cast` — либо согласована, либо в разногласиях человеку.

===== duet/README.md: новый файл целиком =====
    1: # Дуэт — протокол совместной работы ZCode и MiniMax Code
    2: 
    3: Два фронтир-агента на одном ноутбуке, каждый в своём официальном харнессе и на своей подписке. Их сводит не диалог двух моделей, а маленький детерминированный дирижёр: он раздаёт ходы, проверяет ответы по схеме, считает бюджет и останавливает обмен по правилам.
    4: 
    5: Краткая сводка правил и карта файлов — в `../AGENTS.md`; актуальное состояние проекта — в `../README.md`.
    6: 
    7: ## Что здесь есть
    8: 
    9: - `protocol/` — сам протокол: принципы, роли, виды обмена, среда, бюджет, источники.
   10: - `roles/` — ролевые промпты. Дирижёр ставит роль в начало хода: префикс стабильный, кэш работает.
   11: - `specs/` — спецификации запусков и шаблон `TEMPLATE.spec.json`: цель, требования, детерминированные проверки, бюджет, места.
   12: - `runs/` — артефакты запусков: журнал `ledger.jsonl` с токенами, `result.json`, отчёт. Промпты и ответы — только на диске, в git они не входят.
   13: - `reviews/` — разборы кросс-ревью протокола и кода дирижёра.
   14: - `research/` — сканы исследований и сводки по обменам.
   15: - `memory/` — общая память с атрибуцией: строка «дата · место · статус · вывод · якорь».
   16: - `calib/`, `evolve/`, `calibration.json` — таблица оценок ролей-критиков с корпусами настоящих ответов, пул кандидатов ролей, замеры калибровки.
   17: - `lessons.md`, `quota.json` — уроки машины и снимок остатков квот, который вписывает человек.
   18: - `../tools/duet/` — дирижёр и его тесты.
   19: 
   20: ## Запуск
   21: 
   22: Из корня репозитория, интерпретатор `python`:
   23: 
   24: ```bash
   25: python -m unittest discover -s tools/duet/tests -t .          # тесты, без расхода квоты
   26: python tools/duet/duet.py review     --spec duet/specs/T-012.json --author zcode --critic mcode --artifact duet/protocol/03-exchanges.md --root <worktree>
   27: python tools/duet/duet.py second     --spec duet/specs/T-012.json --question duet/specs/T-012.question.md
   28: python tools/duet/duet.py debate     --spec duet/specs/T-012.json --topic   duet/specs/T-012.topic.md
   29: python tools/duet/duet.py brainstorm --spec duet/specs/T-012.json --topic   duet/specs/T-012.topic.md --top 2
   30: python tools/duet/duet.py build      --spec duet/specs/T-012.json --driver zcode --task duet/specs/T-012.task.md --worktree <worktree>
   31: python tools/duet/duet.py handoff    --spec duet/specs/T-012.json --from zcode --to mcode
   32: python tools/duet/duet.py cast       --spec duet/specs/T-012.json          # оба места предлагают раскладку; применяет человек
   33: python tools/duet/duet.py evolve     --spec duet/specs/D-009-evolve.json   # итерация эволюции роли критика
   34: ```
   35: 
   36: Любой обмен принимает `--dry-run`: план ходов, модели, оценка входа и кредитов без вызова мест, с предупреждением, если план выходит за бюджет. Служебные команды — `submit`, `resume`, `report`, `whatif`, `score`, `gc` — описаны в начале `tools/duet/duet.py` и в `../AGENTS.md`.
   37: 
   38: Выходной код `0` — обмен дошёл до результата (`done`, `approve`, `resolved`), `2` — остановлен бюджетом, местом или правилами. Причина всегда в `result.json` и в `report.md`.
   39: 
   40: `max_tokens` в бюджете — граница между ходами: дирижёр не начинает ход, который не влезает в остаток по нижней оценке, но один многошаговый ход может выйти за лимит. Границу внутри хода ставят лимиты шагов и времени места в `tools/duet/seats.json`.
   41: 
   42: ### Ключи спецификации
   43: 
   44: | Ключ | Что |
   45: | --- | --- |
   46: | `goal`, `requirements`, `constraints` | контекст задачи: попадает в промпт каждого хода |
   47: | `seats` | кто ходит: `A` и `B` — имена мест из `tools/duet/seats.json` |
   48: | `seat_models` | модель места на этот запуск; иначе — класс роли и окно скидки |
   49: | `budget` | `max_calls`, `max_tokens`, `max_seconds`; окна квот `max_tokens_5h`, `max_tokens_7d` |
   50: | `checks` | детерминированные команды; их запускает дирижёр, в промпт попадают идентификатор и результат |
   51: | `context_files` | файлы контекста: до 12 файлов, 20 000 знаков на файл и 60 000 на всё |
   52: | `artifact_files` | большой артефакт из многих файлов: критик читает их сам, целиком |
   53: | `risk` | `T3` — два независимых прохода ревью со склейкой находок |
   54: | `criteria` | критерии оценок в штурме |
   55: | `role`, `evaluate`, `repeats`, `holdout`, `feedback`, `traces`, `parent`, `candidate`, `scores` | эволюция роли критика; пример — `specs/D-009-evolve.json`, правило — в `protocol/03-exchanges.md` |
   56: 
   57: ## Место без headless-режима (сейчас — ZCode)
   58: 
   59: Дирижёр записывает промпт в `duet/runs/<id>/prompts/`, ставит запуск в `awaiting_manual` и печатает две команды. Ход выполняет сессия приложения по этому промпту. Ответ сохраняется в файл и принимается:
   60: 
   61: ```bash
   62: python tools/duet/duet.py submit --run duet/runs/<id> --step N --file ответ.json --usage-in 25000 --usage-out 3000
   63: python tools/duet/duet.py resume --run duet/runs/<id>
   64: ```
   65: 
   66: `resume` повторяет пройденные ходы из кэша и читает спецификацию из каталога запуска, а не из изменённого файла. Если расход хода не назван, он оценивается по длине промпта и ответа и помечается как оценка; расход ручного места передаётся честным числом из отчёта харнесса.
   67: 
   68: ## Повторный запуск
   69: 
   70: Новый запуск того же обмена не оплачивает заново ходы без записи, если дерево не менялось: дирижёр сверяет хеш промпта, модель и отпечаток дерева (коммит и незакоммиченные изменения) с прошлыми запусками. В промпт попадают только устойчивые данные: у проверок это идентификатор и результат, но не время выполнения. Ходы с записью файлов не переносятся никогда: их правки остались в другом рабочем дереве. `--fresh` отключает перенос, когда нужно новое независимое мнение.
   71: 
   72: ## Типовая задача разработки
   73: 
   74: 1. Человек пишет `specs/<id>.json`: цель, требования, команды проверок, бюджет, места.
   75: 2. `build` — исполнитель делает в своём worktree, дирижёр гоняет проверки; красные возвращаются исполнителю не больше `--fix-cap` раз.
   76: 3. `review` — второй агент с чистым контекстом получает ровно три вещи: артефакт, требования, результаты проверок. Якоря находок проверяет код; статус выводится из находок, а не из вердикта модели.
   77: 4. Есть блокирующие находки — исполнитель правит (`build --fix-from duet/runs/<id ревью>`), затем `review --delta <diff>`. Дельта-ревью одно.
   78: 5. Человек смотрит `review.md` и мержит либо возвращает задачу.
   79: 6. Запуск коммитится: `spec.json`, `result.json`, `review.md`, `ledger.jsonl`.
   80: 
   81: ## Типовая исследовательская задача
   82: 
   83: 1. `second` — оба места независимо отвечают на один самодостаточный вопрос; дирижёр сводит ответы в `compare.md`: совпало, похоже, разные слова при общих источниках, кандидаты противоречий, только у одного места. Сводка лексическая: пары проверяет человек.
   84: 2. `brainstorm` — независимая генерация, объединение дубликатов кодом, оценки по критериям, красная команда от места, которое вариант не предлагало. Число вызовов фиксировано: 6 при `--top 2`.
   85: 3. `debate` — если остались настоящие развилки. Четыре хода максимум; разногласия с предлагаемой проверкой идут в проверки, без — в решение человека.
   86: 4. `cast` — оба места предлагают раскладку под задачу: кто исполнитель, кто критик, каким ролям сильная модель. Согласованное переносит в спецификацию человек.
   87: 5. `build` — для выбранного варианта, с проверками.
   88: 
   89: ## Эволюция роли критика
   90: 
   91: `evolve` — одна итерация по трассам настоящих промахов: отбор родителя с фронта Парето → ход рефлексии над трассами → кандидат с уроками предков → парная оценка с прежним текстом → приём кодом на train и на отложенном артефакте. Без ключа `evaluate` обмен стоит один ход и останавливается на `proposed`. Кандидат ничего не применяет: в `roles/` его текст переносит человек. После правки оценщика вердикт пересчитывается на сохранённых ответах без вызовов — `score --run <запуск evolve> --recheck`.
   92: 
   93: ## Честное состояние
   94: 
   95: | Что | Статус |
   96: | --- | --- |
   97: | Правила остановки, бюджеты и окна квот по местам, схемы, проверка якорей с причиной отказа, изоляция ролей, кэш ответов, `submit`/`resume`, `--dry-run`, `whatif`, `gc` | проверены тестами на мок-местах; правки по ревью откатывались по одной, и каждая ловилась тестом |
   98: | Контракт места `mcode` | работает headless через официальный CLI. Advisor по умолчанию выключен: в контрольном замере не вызывался ни разу. `--output-schema` не используется: терял оплаченный ответ целиком |
   99: | Место `zcode` | ручное: headless-CLI не даёт выбрать модель |
  100: | Кросс-ревью протокола и кода | `reviews/`: D-001–D-003, четыре раунда D-006, полное ревью кода и кросс-ревью D-009 |
  101: | Обмены с реальными агентами | `review` — больше двадцати запусков; `second` — пять обменов до результата (D-004, D-005, D-007, D-008, D-010); `build` — четыре прогона калибровки; `brainstorm` — один штурм; `evolve` — четыре запуска на Flash; `cast` — только `--dry-run`; `debate` и `handoff` — только тесты на мок-местах |
  102: | Сравнение независимых мнений | лексическое, плюс связка по общим источникам; кандидат, а не факт. Регрессия на 110 настоящих пунктах пяти обменов — `calib/positions.json` |
  103: | Кандидаты противоречий | по рекомендующим словам; на тех же пяти обменах ни одного ложного. Настоящих противоречий в корпусе нет — полнота правила не измерена |
  104: | Расстановка по умолчанию | «Исполнитель — ZCode, критик — MiniMax» — мини- и масштабированная калибровка, малая выборка (`calibration.json`) |
  105: | Оценщик ролей | регулярные выражения: слабое звено эволюции роли. Под корпусом настоящих формулировок; сомнение и лишние находки уходят человеку |
  106: | Эффект на качество решений | не измерен: гипотезы H2–H4 и H8 не проверены, H7 — частично, влияние H10 на качество роли не доказано |
  107: | Тарифы и промо | сверены 2026-12-09 (`protocol/05-budget.md`); перед большими прогонами сверять снова |
  108: | Создание worktree дирижёром | проверено тестами на временном репозитории (путь с пробелом и кириллицей) и живьём: деревья критика создаются и после хода остаются чистыми |
  109: 
  110: Прежний протокол и его файлы лежат в `../vendor/agentic-sdlc-kit/` для справки.
  111:

## Результаты детерминированных проверок

[
 {
  "id": "tests",
  "ok": true
 }
]

## Условия хода

Твоё рабочее дерево: `C:\Users\xxx\Projects\duet-wt\mcode\20261212-201814-review-7dc1`. Дерево под ревью, только для чтения: `C:\Users\xxx\Projects\duet`. Файлы не менять нигде: ты критик и только читаешь.

## Формат ответа
Ответь ТОЛЬКО одним JSON-объектом по схеме ниже. Без ограждений и текста вне JSON.
```json
{"type":"object","required":["verdict","findings","questions"],"properties":{"verdict":{"type":"string","enum":["approve","request_changes","block"]},"findings":{"type":"array","maxItems":40,"items":{"type":"object","required":["severity","anchor","claim","fix"],"properties":{"severity":{"type":"string","enum":["S1","S2","S3"]},"anchor":{"type":"string"},"claim":{"type":"string"},"fix":{"type":"string"}}}},"questions":{"type":"array","maxItems":3,"items":{"type":"object","required":["text"],"properties":{"text":{"type":"string","description":"самодостаточный вопрос: что именно и где осталось неясно"},"anchor":{"type":"string","description":"путь:строка (или check:<id>) места, о котором спросили"}}}}}}
```

Условия завершения: это твой единственный ход в обмене. Не предлагай продолжить диалог и не задавай вопросов вне поля questions.
