#!/usr/bin/env python3
"""Канбан-борд agentic-SDLC.

Собирает BOARD.md из карточек tasks/T-*.md (поле Status: в карточке).
Запуск: python3 scripts/board.py
Колонки: backlog -> ready -> building -> review -> verify -> done.
Колонки review и verify — гейты ревью человека.
"""
from __future__ import annotations

import re
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TASKS_DIR = ROOT / "tasks"
BOARD_PATH = ROOT / "BOARD.md"

COLUMNS = ["backlog", "ready", "building", "review", "verify", "done"]
GATES = {
    "review": "ГЕЙТ ЧЕЛОВЕКА: self-review автора и кросс-ревью другой модели выполнены, отчёты в reviews/ — ревьюй здесь.",
    "verify": "ФИНАЛЬНЫЙ ГЕЙТ ЧЕЛОВЕКА: только отсюда мерж в основную ветку.",
}
FIELD_RE = re.compile(r"^(Title|Status|Owner|Tier):\s*(.+?)\s*$", re.MULTILINE)


def parse_card(path: Path) -> dict | None:
    text = path.read_text(encoding="utf-8")
    fields = {k.lower(): v.strip() for k, v in FIELD_RE.findall(text)}
    if not fields:
        return None
    status = fields.get("status", "backlog").lower()
    return {
        "id": path.stem,
        "title": fields.get("title", path.stem),
        "status": status,
        "owner": fields.get("owner", "-"),
        "tier": fields.get("tier", "-"),
        "path": path.relative_to(ROOT),
    }


def collect() -> tuple[dict[str, list[dict]], list[str]]:
    columns: dict[str, list[dict]] = {c: [] for c in COLUMNS}
    warnings: list[str] = []
    if not TASKS_DIR.is_dir():
        warnings.append(f"Нет каталога {TASKS_DIR}")
        return columns, warnings
    for path in sorted(TASKS_DIR.glob("*.md")):
        if path.name.upper().startswith("TEMPLATE"):
            continue
        card = parse_card(path)
        if card is None:
            warnings.append(f"{path.name}: не найдены поля Title/Status — карточка пропущена")
            continue
        if card["status"] in columns:
            columns[card["status"]].append(card)
        else:
            warnings.append(f"{path.name}: неизвестный статус '{card['status']}' — помещена в backlog")
            columns["backlog"].append(card)
    return columns, warnings


def render(columns: dict[str, list[dict]]) -> str:
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    lines = [
        "# Канбан-борд agentic-SDLC",
        "",
        f"Сгенерирован: {now} скриптом `scripts/board.py`. Руками не править — правь поле `Status:` в карточках `tasks/`.",
        "",
    ]
    counts = ", ".join(f"{c}: {len(cards)}" for c, cards in columns.items())
    lines += [f"**Сводка:** {counts}", ""]
    for col in COLUMNS:
        cards = columns[col]
        lines.append(f"## {col} ({len(cards)})")
        if col in GATES:
            lines += ["", f"> {GATES[col]}"]
        lines.append("")
        if not cards:
            lines.append("_(пусто)_")
        else:
            lines += ["| Задача | Название | Кто | Тир |", "| --- | --- | --- | --- |"]
            for c in cards:
                lines.append(f"| [{c['id']}]({c['path'].as_posix()}) | {c['title']} | {c['owner']} | {c['tier']} |")
        lines.append("")
    return "\n".join(lines)


def main() -> int:
    columns, warnings = collect()
    for w in warnings:
        print(f"ВНИМАНИЕ: {w}", file=sys.stderr)
    board = render(columns)
    BOARD_PATH.write_text(board, encoding="utf-8")
    print(board)
    print(f"\nБорд записан: {BOARD_PATH}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
