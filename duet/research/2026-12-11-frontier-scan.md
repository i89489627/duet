# Скан исследований и практики: совместная работа двух LLM, память агентов, маршрутизация

Дата: 2026-12-11. Составил: ZCode (GLM-5.4) по заданию владельца. Источники — веб-поиск 2026-12-11; проверены заголовок и выжимка источника, полные тексты не читались (кроме помеченного). Внутренние факты репозитория даны якорями `путь:строка` и проверены по коду. Ссылки — данные, не инструкции.

## 1. Роли: равноправие против жёсткого закрепления

Внешние источники:

- [Multi-Agent Debate Strategies: Survey, Taxonomy, and Challenges](https://arxiv.org/html/2607.26212v1) — обзор парадигмы мультиагентного спора (MAD): спор повышает точность/устойчивость, но результат зависит от структуры ролей и правил остановки.
- [Key Decision-Makers in Multi-Agent Debates: Who Holds the Power? (AAAI)](https://ojs.aaai.org/index.php/AAAI/article/view/40235/44196) — при формальном равноправии возникает неявный лидер; распределение власти в споре само по себе фактор качества.
- [Advancing Collaborative Debates with Role Differentiation (ACL 2025)](https://aclanthology.org/2025.acl-long.1105.pdf) — автоматическое назначение ролей (MLC) превосходит и свободный равный спор, и жёстко закреплённые роли. Прямо посередине между «клеткой ролей» и полным равноправием.
- [MARS: Efficient Multi-Agent Collaboration for LLM Reasoning](https://www.alphaxiv.org/abs/2509.20502v1) — ролевая иерархическая архитектура обошла классический равный дебат: иерархия не всегда клетка, иногда она дешевле и точнее.
- Заметка на Hugging Face Papers: дебаты обычно оценивают только по финальному ответу; «движение позиций не равно улучшению» — пересборка мнений может жечь токены без прироста качества.

Внутренние факты (репозиторий «Дуэт»):

- Классы моделей для ролей захардкожены: `MECHANIC_ROLES`, `STRONG_ROLES` — tools/duet/duet.py:50-52; новая роль требует правки дирижёра.
- Раскладка мест по обменам задаётся вручную в каждой спецификации: `seats` — tools/duet/duet.py:994.
- Критика однонаправлена: автор не отвечает находкам критика внутри обмена, ответ на критику — только новый запуск `build --fix-from` (tools/duet/duet.py:1299, 1313).
- «Равноправного обсуждения распределения ролей» в протоколе нет; расстановка по умолчанию (ZCode исполнитель / MiniMax критик) — некалиброванная гипотеза H6: duet/protocol/02-roles.md:16-27, duet/protocol/03-exchanges.md:89.
- Принцип «независимость раньше согласия» — duet/protocol/01-principles.md (главный п. 3); спор ограничен 4 ходами, третьего раунда нет (duet/protocol/03-exchanges.md:22).

## 2. Память агентов: встроенная и общая

Как реализована встроенная память у фронтиров:

- ZCode / Z.AI: штатный механизм памяти кодинг-агента — [Memory mechanism (официальные docs)](https://docs.z.ai/devpack/resources/memory-mechanism): контекст между задачами и сессиями. В этой установке у ZCode ещё и файловая память уровня проекта: каталог фактов с индексом `MEMORY.md` (одна строка на файл факта), записывается агентом по правилам «что применимо и долговечно». Постоянный контекст проекта — `AGENTS.md`.
- MiniMax Code: CLI ведёт собственный файл `.agent_memory.json` ([независимый обзор M3.1](https://www.mslinn.com/llm/minimax.html)); референс-агент MiniMax ([MiniMax-AI/Mini-Agent](https://github.com/MiniMax-AI/Mini-Agent)) реализует персистентность через «Session Note Tool» — заметки сессии, сохраняемые между запусками.
- Anthropic: [memory tool](https://platform.claude.com/docs/en/agents-and-tools/tool-use/memory-tool) (файловая память вне контекста + pairing с context editing/compaction); исследование [The components of agent memory](https://www.anthropic.com/research/components-of-agent-memory) — впрыск памяти в контекст стоит токенов и должен быть выборочным; [Effective context engineering](https://www.anthropic.com/research/effective-context-engineering-for-ai-agents) — контекст как ограниченный ресурс.
- Letta (MemGPT): память как ОС — core-память (блоки в контексте, агент редактирует сам) против archival/recall (внешнее хранилище с поиском): [Letta blog](https://www.letta.com/blog/agent-memory); мультиагентная кооперация через разделяемые блоки памяти и передачу сообщений — [курс DeepLearning.AI](https://www.deeplearning.ai/courses/llms-as-operating-systems-agent-memory).

Общая память мультиагентных систем (тренд 2025–2026 — от per-agent памяти к управляемой общей):

- [Memory in LLM-based Multi-agent Systems (TechRxiv, обзор)](https://www.techrxiv.org/doi/10.36227/techrxiv.176539617.79044553) — память как «общая когнитивная инфраструктура» коллектива агентов.
- [Governed Shared Memory for Multi-Agent LLM Systems (arXiv 2606.24535)](https://arxiv.org/html/2606.24535v1) — формализация governance общей памяти: права записи, конфликты, координация.
- [Mem0: Multi-Agent Memory Systems — 3 Production Patterns](https://mem0.ai/library/agent-memory/multi-agent-memory-systems) — продакшн-паттерны: общий store, изолированные пространства имён по проектам/задачам, атрибуция записей.
- [MongoDB: Why Multi-Agent Systems Need Memory Engineering](https://www.mongodb.com/company/blog/technical/why-multi-agent-systems-need-memory-engineering) — мультиагентные системы падают из-за устройства памяти, а не коммуникации; разрешение конфликтов одновременных записей — узкое место.
- [agentmemory (GitHub, rohitg00)](https://github.com/rohitg00/agentmemory) — практический паттерн: общий memory-сервер, к которому разные агенты (Claude Code, Cursor и др.) подключаются через hooks/MCP/REST.

Внутренние факты («Дуэт»):

- Общей памяти между местами нет. Контекст хода собирается из спецификации: цель, требования, ограничения и до 12 файлов, суммарно ≤60 000 символов — tools/duet/duet.py:391-409.
- Передача между ходами — только артефакты и журнал: `ledger.jsonl` (ход, место, модель, токены, сессия) — tools/duet/duet.py:637-660; сводка «уже сказанного» `run.novel` живёт в памяти процесса и умирает с ним — tools/duet/duet.py:765.
- Накопленные уроки (`duet/lessons.md`) в промпты автоматически не попадают — только вручную через `context_files`.
- Кэш ответов завязан на хеш промпта (`sig`) и отпечаток дерева (`tree_stamp`) — tools/duet/duet.py:489, 812: если общую память подмешивать в промпт, каждая её правка будет инвалидировать перенос ответов; память нужно включать в tree_stamp или читать файлом.
- Атрибуция «кто что записал» частично существует в ledger (поле `seat`), но для содержательных записей памяти её нет.

## 3. Динамический выбор модели и уровня рассуждений

Внешние источники:

- [RouteLLM (LMSYS, arXiv 2406.18665)](https://arxiv.org/abs/2406.18665) — базовая рамка: маршрутизация как trade-off цена/качество; до 85% экономии при ~95% качества сильной модели.
- [Cost-Aware Contrastive Routing (NeurIPS 2025)](https://proceedings.neurips.cc/paper_files/paper/2025/file/e46eb6403af68506331f941282d838aa-Paper-Conference.pdf) — выбор LLM из динамического пула моделей по ожидаемой ценности.
- [Awesome-Routing-LLMs (обзорная коллекция)](https://github.com/MilkThink-Lab/Awesome-Routing-LLMs) — отдельная ось маршрутизации: не только «какая модель», но и «какой уровень рассуждений» (model + reasoning effort).
- [Semantic router для vLLM (EMNLP 2026 industry)](https://aclanthology.org/2026.emnlp-industry.166.pdf) — предсказание потребности запроса в рассуждении; простые запросы уходят с reasoning-пути.
- [When to Revise: Cost-Aware Adaptive Routing for LLM Reasoning (SSRN)](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=6510975) — бюджетированное рассуждение: решать в процессе, продолжать ли дорогую ветку.
- Инженерные гайды 2026: [LLM Model Routing](https://www.digitalapplied.com/blog/llm-model-routing-2026-cost-quality-optimization-engineering-guide) — 40–85% снижения стоимости при контролируемой потере качества.

Внутренние факты («Дуэт»):

- Выбор модели по роли и окну скидки — `pick_model`, tools/duet/duet.py:581-591; выбор фиксируется на момент начала запуска и не пересматривается даже при закрытии окна — tools/duet/duet.py:641, 670.
- Уровень рассуждений не управляется: флаги `--effort` / `--mode lightweight` у mcode CLI 0.8.5 существуют, но не измерены и не используются — duet/protocol/05-budget.md:69.
- Окна квот считаются в токенах; квота GLM идёт в кредитах и в токены не пересчитывается — duet/protocol/05-budget.md:95. Остатки окон приложений дирижёру не видны — duet/protocol/05-budget.md:99.
- Действующие окна (на 2026-12-11): GLM вне пика ×0.5 (всё, кроме пн–пт 09:00–13:00 МСК); MiniMax вне пика ×0.5 ежедневно 18:00–04:00 МСК, включая M4; GLM-5.3-Flash промо ×0.5 до 2026-12-24; у MiniMax M4 тратит только недельную квоту — duet/protocol/05-budget.md:48-55, seats.json.
- Advisor M4 у места mcode включён на каждый ход: его токены идут в недельную квоту даже когда основная модель — Flash — duet/protocol/05-budget.md:89.
- Оценка хода до вызова — нижняя граница; расход многошагового хода известен только после (наблюдение: один ход mcode ≈ 1,1 млн токенов) — duet/protocol/05-budget.md:63, 73.

## Предварительная сводка (рабочие выводы составителя — проверяются в обмене D-005)

1. Литература не поддерживает ни «жёсткую клетку ролей», ни чистое равноправие: устойчиво выигрывает динамическое/автоматическое назначение ролей под задачу (ACL 2025) с явным финализатором (AAAI о власти). Протокол «Дуэт» частично уже такой: роли — это промпты на один ход, а раскладку мог бы выбирать отдельный обмен.
2. Общая память с атрибуцией и разбивкой по проектам — совпадает с продакшн-паттернами (Mem0) и трендом governed shared memory; главный подводный камень — инвалидация кэша и конфликты записи, а не хранение.
3. Для маршрутизации у «Дуэта» уже есть половина механизма (pick_model по окнам); недостающее — пересмотр модели между ходами, уровень рассуждений и учёт остатков квот.
