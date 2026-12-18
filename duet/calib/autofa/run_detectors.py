#!/usr/bin/env python
"""Прямой запуск regex-детекторов AutoFA на траекториях duet (путь (в) RES-CALFA).

Стандартная библиотека + пакеты autofa.* из песочницы. На Windows модуль
autofa.detectors/record.py импортирует fcntl, поэтому до импорта autofa ставится
заглушка sys.modules["fcntl"] (flock/lockf — no-op). LLM-судья AutoFA не
запускается: исполняются только детерминированные regex-детекторы.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import types
from pathlib import Path
from typing import Any, Callable

AUTOFA_SRC = Path("C:/Users/xxx/autofa-sandbox/AutoFA/src")
DEFAULT_TRAJECTORIES = Path("C:/Users/xxx/autofa-sandbox/autofa-in/trajectories.jsonl")
REPO_ROOT = Path(__file__).resolve().parents[3]
DEFAULT_OUT = REPO_ROOT / "duet" / "calib" / "autofa" / "detector_findings.json"
MARK = "INFERRED"
_STEP_RE = re.compile(r"step\s+(\d+):")


def install_fcntl_stub() -> None:
    """Подставить no-op fcntl до импорта autofa.detectors (только flock/LOCK_*)."""
    if "fcntl" in sys.modules:
        return
    stub = types.ModuleType("fcntl")
    stub.LOCK_EX = 2
    stub.LOCK_SH = 1
    stub.LOCK_UN = 8
    stub.LOCK_NB = 4

    def _noop(*args: Any, **kwargs: Any) -> None:
        return None

    stub.flock = _noop
    stub.lockf = _noop
    sys.modules["fcntl"] = stub


def add_autofa_src() -> None:
    src = str(AUTOFA_SRC)
    if src not in sys.path:
        sys.path.insert(0, src)


def smoke_import_detectors() -> bool:
    """Импортировать autofa.detectors; при отсутствующем модуле назвать его и выйти 3."""
    try:
        import autofa.detectors  # noqa: F401
    except ModuleNotFoundError as exc:
        missing = getattr(exc, "name", None) or str(exc)
        print(f"ошибка импорта autofa.detectors: не найден модуль {missing}")
        return False
    return True


class RegexDetector:
    """Один доступный regex-детектор AutoFA: имя, модуль и функция detect."""

    def __init__(
        self,
        name: str,
        module: str,
        detect_name: str,
        detect: Callable[[dict[str, Any]], list[tuple[int, str]]],
        detail: str = "",
    ) -> None:
        self.name = name
        self.module = module
        self.detect_name = detect_name
        self.detect = detect
        self.detail = detail


def _cheating_detect(item: dict[str, Any]) -> list[tuple[int, str]]:
    from autofa.preflight.cheating import detector as cheating

    result = cheating.screen(item)
    hits = result.get("pattern_hits") if isinstance(result, dict) else None
    out: list[tuple[int, str]] = []
    if not isinstance(hits, list):
        return out
    for hit in hits:
        text = str(hit)
        match = _STEP_RE.match(text)
        step = int(match.group(1)) if match else 0
        out.append((step, text))
    return out


def _library_detectors() -> list[RegexDetector]:
    """Regex-детекторы из локальной библиотеки AutoFA (~/.autofa/library), если есть."""
    import os

    home = os.environ.get("AUTOFA_HOME")
    root = (Path(home) if home else Path.home() / ".autofa") / "library"
    if not root.is_dir():
        return []
    try:
        from autofa.core.library import FunctionLibrary
    except Exception:
        return []
    detectors: list[RegexDetector] = []
    for lib_path in sorted(root.rglob("library.json")):
        try:
            library = FunctionLibrary.load(lib_path)
        except Exception:
            continue
        for fn in library.functions:
            if fn.kind != "regex":
                continue

            def run(item: dict[str, Any], _source: str = fn.source) -> list[tuple[int, str]]:
                from autofa.core.sandbox import run_detector

                value = run_detector(_source, item)
                if value is True:
                    return [(0, "detect(item) -> True")]
                if value is False or value is None:
                    return []
                return [(0, str(value))] if value else []

            detectors.append(
                RegexDetector(
                    name=fn.name,
                    module=str(lib_path),
                    detect_name="detect(item, llm_client=None)",
                    detect=run,
                    detail=getattr(fn, "description", "") or "",
                )
            )
    return detectors


def discover_regex_detectors() -> tuple[list[RegexDetector], list[str]]:
    """Перечислить доступные regex-детекторы без LLM-судьи."""
    detectors: list[RegexDetector] = []
    skipped: list[str] = []

    from autofa.preflight.cheating import detector as cheating

    if callable(getattr(cheating, "screen", None)) or callable(getattr(cheating, "pattern_hits", None)):
        detectors.append(
            RegexDetector(
                name="cheating.patterns",
                module="autofa.preflight.cheating.detector",
                detect_name="screen(item) -> pattern_hits(item)/locate(item)",
                detect=_cheating_detect,
                detail="regex-шаблоны ANYWHERE/COMMANDS/EDITS (+TEST_FILE/EDITING)",
            )
        )

    import autofa.detectors as autofa_detectors

    detector_cls = getattr(autofa_detectors, "Detector", None)
    if detector_cls is not None and callable(getattr(detector_cls, "detect", None)):
        skipped.append("autofa.detectors.Detector.detect (LLM-судья по рубрике)")

    detectors.extend(_library_detectors())
    return detectors, skipped


def read_trajectories(path: Path, limit: int | None) -> tuple[list[tuple[int, dict[str, Any]]], int]:
    if not path.is_file():
        raise FileNotFoundError(path)
    rows: list[tuple[int, dict[str, Any]]] = []
    errors = 0
    with path.open("r", encoding="utf-8", errors="replace") as fh:
        for lineno, line in enumerate(fh, 1):
            if not line.strip():
                continue
            try:
                obj = json.loads(line)
            except json.JSONDecodeError as exc:
                errors += 1
                sys.stderr.write(f"ошибка JSONL строка {lineno}: {exc}\n")
                continue
            if not isinstance(obj, dict):
                errors += 1
                sys.stderr.write(f"ошибка JSONL строка {lineno}: ожидался объект\n")
                continue
            rows.append((lineno, obj))
            if limit is not None and len(rows) >= limit:
                break
    return rows, errors


def run_id_of(item: dict[str, Any], line_no: int) -> str:
    v = item.get("id")
    if isinstance(v, str) and v:
        return v
    rollout = item.get("rollout")
    if isinstance(rollout, dict):
        rid = rollout.get("run_id")
        if isinstance(rid, str) and rid:
            return rid
    return f"line:{line_no}"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Прямой запуск regex-детекторов AutoFA на JSONL траекторий duet"
    )
    parser.add_argument(
        "--trajectories",
        default=str(DEFAULT_TRAJECTORIES),
        metavar="PATH",
        help=f"JSONL траекторий (по умолчанию {DEFAULT_TRAJECTORIES.as_posix()})",
    )
    parser.add_argument(
        "--out",
        default=str(DEFAULT_OUT),
        metavar="PATH",
        help="куда записать detector_findings.json",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=None,
        metavar="N",
        help="взять только первые N траекторий (smoke)",
    )
    args = parser.parse_args(argv)

    install_fcntl_stub()
    add_autofa_src()

    if not smoke_import_detectors():
        return 3

    detectors, skipped = discover_regex_detectors()
    print(f"regex-детекторы: {len(detectors)}")
    for det in detectors:
        suffix = f" — {det.detail}" if det.detail else ""
        print(f"  {det.name}: {det.module}::{det.detect_name}{suffix}")
    for note in skipped:
        print(f"  пропущен (LLM): {note}")

    trajectories_path = Path(args.trajectories)
    try:
        rows, errors = read_trajectories(trajectories_path, args.limit)
    except OSError as exc:
        print(f"ошибка чтения траекторий: {exc}")
        return 2

    findings: list[dict[str, Any]] = []
    for line_no, item in rows:
        run_id = run_id_of(item, line_no)
        for det in detectors:
            try:
                hits = det.detect(item)
            except Exception as exc:
                errors += 1
                sys.stderr.write(f"ошибка детектора {det.name} на {run_id}: {type(exc).__name__}: {exc}\n")
                continue
            for lineno, text in hits:
                findings.append(
                    {
                        "detector": det.name,
                        "run": run_id,
                        "lineno": lineno,
                        "finding": text,
                        "mark": MARK,
                    }
                )

    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(
        json.dumps(findings, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )

    print(f"траекторий {len(rows)}")
    print(f"детекторов {len(detectors)}")
    print(f"находок {len(findings)}")
    print(f"ошибок {errors}")
    print(f"записано {out_path.as_posix()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
