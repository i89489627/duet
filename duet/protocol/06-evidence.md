# 06. Источники

Что изучено при разработке протокола и что взято из каждого источника. Пометка «по вторичным источникам» — первоисточник не открывался.

## Anthropic

- **[S1] How we built our multi-agent research system.** https://www.anthropic.com/engineering/multi-agent-research-system
  Токены объясняют 80% разброса качества; мультиагентная система тратит около 15× токенов чата. Для кода параллелизма меньше, и агенты плохо координируются в реальном времени. Субагентам нужны цель, формат выхода, границы. Сбои накапливаются: нужны возобновимость и контрольные точки. Результаты — в файлы, назад — лёгкие ссылки.
- **[S2] Effective harnesses for long-running agents.** https://www.anthropic.com/engineering/effective-harnesses-for-long-running-agents
  Агент объявляет победу рано и отмечает сделанное без проверки. Лечатся списком фич с флагами, ритуалом начала сессии, коммитом и прогресс-файлом в конце, обязательной сквозной проверкой.
- **[S3] Claude Code: agent teams.** https://code.claude.com/docs/en/agent-teams
  Команды — когда участникам нужно делиться находками и оспаривать друг друга; для последовательных задач и правок одних файлов лучше одна сессия. Разные файлы разным участникам. Токены растут с числом участников.

## OpenAI

- **[S4] Harness engineering.** https://openai.com/index/harness-engineering/
  `AGENTS.md` — оглавление примерно на 100 строк, а не инструкция на тысячу. Планы и решения — артефакты в репозитории. Границы enforcing централизованно, автономия локально. Человек не обязан ревьюить каждый PR.

## Google

- **[S15] What is A2A.** https://a2a-protocol.org/latest/topics/what-is-a2a/
  Открытый стандарт общения агентов разных вендоров: карточка агента, задача, артефакты, непрозрачное исполнение. MCP соединяет модель с данными, A2A — агентов между собой.
- **[S16] Google ADK: workflow agents.** https://google.github.io/adk-docs/agents/workflow-agents/ (по вторичным источникам)
  `LoopAgent` ограничен `max_iterations`; параллельные ветки могут принять «локально разумные, но вместе небезопасные» решения.
- **[S11] Towards an AI co-scientist.** https://arxiv.org/abs/2502.18864
  Непрерывная генерация, критика и улучшение гипотез; ранжирование турниром; масштабирование тестовых вычислений.
- **[S12] AlphaEvolve.** https://arxiv.org/abs/2506.13131
  LLM в связке с автоматическими оценщиками: непрерывная обратная связь от проверяемых критериев.

## Научные статьи

- **[S5] Why Do Multi-Agent LLM Systems Fail? (MAST).** https://arxiv.org/abs/2503.13657
  14 видов отказов в трёх группах. Частые: повтор шагов 15,7%, расхождение рассуждения и действия 13,2%, неумение остановиться 12,4%, нарушение спецификации 11,8%, неверная проверка 9,1%. Лечение: ясные роли и условия завершения, проверка, простые агенты, стандартный протокол общения.
- **[S6] tap: A File-Based Protocol for Heterogeneous LLM Agent Collaboration.** https://arxiv.org/html/2606.14445v1
  27 дней, 37 поколений агентов, 209 влитых PR. Файловая система как хранилище сообщений, worktree на агента, перечитывание файла вместо доверия уведомлению. Гетерогенное ревью находило дефекты в 69,8% случаев, гомогенное — в 53,1%; авторы предупреждают о смешанных факторах.
- **[S7] When Can LLMs Actually Correct Their Own Mistakes?** https://arxiv.org/abs/2406.01297
  Самокоррекция по внутреннему сигналу не работает. Работает коррекция по надёжной внешней обратной связи — например, по выполнению кода.
- **[S8] Are we going MAD? Benchmarking Multi-Agent Debate.** https://arxiv.org/abs/2311.17371
  Дебатирование в текущем виде не надёжно превосходит другие стратегии промптинга и чувствительно к настройкам.
- **[S9] When Does a Second Model Help? Cross-Model Review in LLM Verification.** https://arxiv.org/abs/2610.01471
  30 артефактов, 150 подсаженных ошибок. Одинокое кросс-ревью топ-модели значимо не отличалось от self-ревью в свежей сессии; находки разных подходов пересекаются на 41,2%; пара «self + кросс» при двух вызовах дала 56,7% против 42,7% у двух self-ревью.
- **[S13] Can LLMs Generate Novel Research Ideas?** https://arxiv.org/abs/2409.04109
  Идеи LLM оцениваются как более новые (p < 0,05), но чуть слабее по осуществимости. Открытые проблемы: сбой самооценки и мало разнообразия.
- **[S14] Design Patterns for Securing LLM Agents against Prompt Injections.** https://arxiv.org/abs/2506.08837
  Паттерны с доказуемой устойчивостью к инъекциям и их компромиссы (полный список паттернов — в тексте статьи, здесь не пересказывается).
- **[S10] Freehand: The Bitter Lesson Comes to Agent Harnesses.** https://arxiv.org/abs/2612.02442
  По аннотации: сильным моделям жёсткие пресеты харнесса скорее мешают. Протокол учитывает это минимальным числом ролей и правил.
- **[S25] GEPA: Reflective Prompt Evolution Can Outperform Reinforcement Learning.** https://arxiv.org/abs/2507.19457 · код: https://github.com/gepa-ai/gepa
  Цикл «Select → Execute → Reflect → Mutate → Accept»; счёт кандидата — вектор по примерам, отбор с фронта Парето (абляция: +12,44% против +6,05% при выборе одного лучшего); диагностическая обратная связь оценщика — «текстовый аналог градиента». Ограничения: budget уходит на валидацию, reward hacking на слабой метрике, насыщенный сигнал, шум стохастичных моделей. Разбор с якорями — `duet/research/2026-12-12-socratic-gepa-scan.md` (GE-F1…GE-F10). Взяты механизмы, а не цикл и не код (D-008).
- **[S26] SOCRATIC QUESTIONING: A Cross-Domain Approach to the Self-Correction of LLMs.** https://arxiv.org/abs/2305.14999 (EMNLP 2023) · код: https://github.com/PLUM-Lab/SOCRATIC-QUESTIONING
  Рекурсивный вопрос-ответ с уверенностью как воротами; подвопрос самодостаточен, без местоимений, один аргумент на вопрос; пара «подвопрос + ответ» переписывается в самодостаточную подсказку. Цена: 9,22–18,7 вызова на пример против 1 у CoT. Разбор — тот же скан (SQ-F1…SQ-F7). Рекурсия внутри хода не взята: она ломает известное число вызовов.

## MiniMax Code

- **[S17] Документация CLI: headless, конфигурация, security; Model pairing.** https://code.minimax.io/docs/cli/automation.md · https://code.minimax.io/docs/cli/security.md · https://code.minimax.io/docs/code/get-started/model-pairing.md
  `exec` с `--max-steps`, `--timeout`, `--output-schema`, продолжением сессии, JSON с расходом токенов. Headless не управляет компьютером. Кэш привязан к модели и уровню рассуждений: модель меняют раз на этап, ревью делают в чистой сессии, рассуждение повышают раньше модели.
- **[S18] Techblog: заметки о субагентах, prefix cache, harness.** https://code.minimax.io/docs/techblog/mcode-notes-01-subagent.md · https://code.minimax.io/docs/techblog/mcode-notes-05-prefix-cache.md · https://code.minimax.io/docs/techblog/minimax-code-harness.md
  Субагент — изоляция контекста, а не разделение труда; передача теряет информацию. Ревьюеру дают ровно diff, требования и результаты тестов. Сначала измерить, менять одно. Один байт в начале промпта обнуляет кэш.
- **[S21] Agent Team.** https://code.minimax.io/docs/code/agents/team.md
  Единственная рекомендация страницы: ясная цель, критерии приёмки, ограничения.

## Тарифы и промо

- **[S19] MiniMax M Plan: usage rules.** https://platform.minimax.io/docs/m-plan/usage-rules
  M4, изображения и видео на Go, Explore, Build тратят только недельную квоту; остальные модели — оба окна. Окна начинаются с первого использования и сбрасываются по времени, а не по остатку. «MiniMax CLI: `mmx quota`» — в установленном `mcode` 0.8.5 такой команды нет.
- **[S20] GLM Coding Plan: overview.** https://docs.z.ai/devpack/overview (обновлена 2026-12-09, 10:25 UTC)
  Формула кредитов, множители моделей, окна Lite/Pro/Max, пик пн–пт 14:00–18:00 UTC+8, промо: GLM-5.3-Flash за полцены с 24.11 по 24.12.2026. Скидки на GLM-5.4 на странице нет.
- **[S22] MiniMax M Plan: Off-Peak Usage 50% Off.** https://platform.minimax.io/docs/m-plan/off-peak-offer
  «50% off token usage», счёт по 0,5 ставки; ежедневно 23:00–09:00 UTC+8; все языковые модели текущего плана; M Plan и Token Plan; «available only in MiniMax Code»; конец обещают объявить отдельно.
- **[S23] MiniMax M Plan: FAQ и страница M4.** https://platform.minimax.io/docs/m-plan/faq · https://code.minimax.io/tools/minimax-m4
  Множители моделей не опубликованы: «M4 uses up your quota faster». «M4 Launch Offer» — цена плана от $22 в месяц, без размера скидки и дат.
- **[S24] Трекеры промо (сторонние, не первоисточник).** https://aipromonow.com/en/deals/zcode · https://aipromonow.com/en/deals/minimax
  Раздачи токенов стартового плана ZCode (Flash, выходные раздачи GLM-5.4 — закончились); подтверждают внепиковую половину MiniMax Code. Акции сторонних площадок (Qoder, OpenRouter) к нашим подпискам не относятся.

## Что осталось непроверенным

- Страница OpenAI о дизайне харнесса для долгой разработки приложения не открылась; взята статья про harness engineering.
- Полные тексты [S11], [S12], [S14] не читались, только аннотации; выводы из них — на уровне устройства, а не цифр.
- Цифры tap — из одного репозитория и двух моделей на реальном времени; авторы не считают их причинным эффектом модели.
- Скидка на GLM-5.4, о которой сказал владелец 2026-12-09, на официальной странице не найдена.
- Внепиковая половина MiniMax: страница не уточняет, считается ли она для CLI `mcode exec`. Проверить по остатку квоты в приложении до и после ночного хода.
