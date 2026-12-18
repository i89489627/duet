#!/usr/bin/env python
"""Convert duet exchanges (runs) to AutoFA TraceRecord JSONL.

Standard library only. Reads the corpus manifest (duet/calib/autofa/corpus.json)
and writes one JSON object per exchange in the dictionary shape of
autofa.trace_types.TraceRecord.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


def repo_root() -> Path:
    return Path(__file__).resolve().parents[3]


def default_manifest() -> Path:
    return repo_root() / "duet" / "calib" / "autofa" / "corpus.json"


def default_runs_dir() -> Path:
    return repo_root() / "duet" / "runs"


def read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8", errors="replace")


def read_ledger(run_dir: Path) -> list[dict]:
    ledger = run_dir / "ledger.jsonl"
    if not ledger.is_file():
        return []
    entries: list[dict] = []
    with ledger.open("r", encoding="utf-8", errors="replace") as fh:
        for lineno, line in enumerate(fh, 1):
            if not line.strip():
                continue
            try:
                rec = json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError(f"ledger.jsonl:{lineno}: {exc}") from exc
            if isinstance(rec, dict):
                entries.append(rec)
    return entries


def step_metadata(entry: dict | None) -> dict:
    if not entry:
        return {
            "n": None,
            "seat": None,
            "role": None,
            "model": None,
            "model_cfg": None,
            "status": None,
            "seconds": None,
            "usage": None,
        }
    return {
        "n": entry.get("n"),
        "seat": entry.get("seat"),
        "role": entry.get("role"),
        "model": entry.get("model"),
        "model_cfg": entry.get("model_cfg"),
        "status": entry.get("status"),
        "seconds": entry.get("seconds"),
        "usage": entry.get("usage"),
    }


def choose_entry(entries: list[dict], prompt_name: str) -> dict | None:
    for e in entries:
        if e.get("prompt") == prompt_name:
            return e
    # Fallback by case-insensitive prompt name, then by numeric prefix.
    low = prompt_name.lower()
    for e in entries:
        p = e.get("prompt")
        if isinstance(p, str) and p.lower() == low:
            return e
    prefix = prompt_name.split("-", 1)[0]
    for e in entries:
        if str(e.get("n", "")).zfill(3) == prefix:
            return e
    return None


def collect_steps(run_dir: Path, entries: list[dict]) -> list[tuple[str, str, dict | None]]:
    """Return (prompt_name, prompt_text, ledger_entry) for each prompt step."""
    prompts_dir = run_dir / "prompts"
    prompt_names: list[str] = []
    seen: set[str] = set()

    for e in entries:
        p = e.get("prompt")
        if isinstance(p, str) and p and p not in seen:
            seen.add(p)
            prompt_names.append(p)

    if prompts_dir.is_dir():
        for path in sorted(prompts_dir.glob("*.md")):
            if path.name not in seen:
                seen.add(path.name)
                prompt_names.append(path.name)

    steps: list[tuple[str, str, dict | None]] = []
    for name in prompt_names:
        prompt_path = prompts_dir / name
        if not prompt_path.is_file():
            # Try a basename-only lookup if ledger stored a path fragment.
            candidate = prompts_dir / Path(name).name
            if candidate.is_file():
                prompt_path = candidate
            else:
                raise FileNotFoundError(f"нет файла промпта: prompts/{name}")
        text = read_text(prompt_path)
        entry = choose_entry(entries, prompt_path.name)
        steps.append((prompt_path.name, text, entry))
    return steps


def read_output(run_dir: Path, prompt_name: str) -> tuple[str, dict | None]:
    stem = Path(prompt_name).stem
    out_path = run_dir / "outputs" / (stem + ".json")
    if not out_path.is_file():
        return "", None
    try:
        obj = json.loads(read_text(out_path))
    except json.JSONDecodeError as exc:
        raise ValueError(f"outputs/{stem}.json: {exc}") from exc
    if not isinstance(obj, dict):
        raise ValueError(f"outputs/{stem}.json: ожидался объект")
    raw = obj.get("raw")
    if raw is None:
        raw = obj.get("text")
    if raw is None:
        raw_text = ""
    elif isinstance(raw, str):
        raw_text = raw
    else:
        raw_text = json.dumps(raw, ensure_ascii=False)
    return raw_text, obj


def collect_tool_calls(run_dir: Path, prompt_names: list[str]) -> list[dict]:
    diag_root = run_dir / "diagnostics"
    if not diag_root.is_dir():
        return []

    stem_to_step: dict[str, int] = {}
    for idx, name in enumerate(prompt_names, 1):
        stem_to_step[Path(name).stem] = idx

    dirs = [d for d in sorted(diag_root.iterdir()) if d.is_dir()]
    # Diagnostics matching known prompt steps first, then any extra dirs.
    dirs.sort(key=lambda d: (0 if d.name in stem_to_step else 1, d.name))

    calls: list[dict] = []
    by_op: dict[str, dict] = {}

    for diag_dir in dirs:
        progress = diag_dir / "progress.jsonl"
        if not progress.is_file():
            continue
        step = stem_to_step.get(diag_dir.name)
        with progress.open("r", encoding="utf-8", errors="replace") as fh:
            for line in fh:
                if not line.strip():
                    continue
                try:
                    ev = json.loads(line)
                except json.JSONDecodeError:
                    continue
                if not isinstance(ev, dict):
                    continue
                kind = ev.get("kind")
                if kind not in ("tool_started", "tool_finished", "tool_failed"):
                    continue
                name = ev.get("toolName") or ev.get("name") or "unknown"
                op = ev.get("operationId")
                key = str(op) if op is not None else f"{diag_dir.name}:{len(calls)}"
                if kind == "tool_started":
                    if key in by_op:
                        call = by_op[key]
                        if call.get("name") == "unknown" and name != "unknown":
                            call["name"] = name
                        continue
                    call = {
                        "name": str(name),
                        "arguments": None,
                        "call_id": op if op is not None else key,
                        "type": "tool_call",
                        "status": "started",
                    }
                    if step is not None:
                        call["step"] = step
                    if ev.get("timestampMs") is not None:
                        call["started_ms"] = ev.get("timestampMs")
                    by_op[key] = call
                    calls.append(call)
                else:
                    status = "finished" if kind == "tool_finished" else "failed"
                    call = by_op.get(key)
                    if call is None:
                        call = {
                            "name": str(name),
                            "arguments": None,
                            "call_id": op if op is not None else key,
                            "type": "tool_call",
                            "status": status,
                        }
                        if step is not None:
                            call["step"] = step
                        by_op[key] = call
                        calls.append(call)
                    else:
                        call["status"] = status
                    if ev.get("durationMs") is not None:
                        call["duration_ms"] = ev.get("durationMs")
                    if ev.get("timestampMs") is not None:
                        call["finished_ms"] = ev.get("timestampMs")
    return calls


def sum_usage(entries: list[dict]) -> dict:
    total: dict = {}
    for e in entries:
        usage = e.get("usage")
        if not isinstance(usage, dict):
            continue
        for k, v in usage.items():
            if isinstance(v, (int, float)) and not isinstance(v, bool):
                total[k] = total.get(k, 0) + v
    return total


def total_seconds(entries: list[dict]) -> float | int | None:
    seen = False
    total: float = 0.0
    for e in entries:
        v = e.get("seconds")
        if isinstance(v, (int, float)) and not isinstance(v, bool):
            total += v
            seen = True
    if not seen:
        return None
    return round(total, 3)


def read_result(run_dir: Path) -> dict:
    result_path = run_dir / "result.json"
    if not result_path.is_file():
        return {}
    try:
        obj = json.loads(read_text(result_path))
    except json.JSONDecodeError:
        return {}
    return obj if isinstance(obj, dict) else {}


def build_record(run_id: str, run_dir: Path, manifest_status: str | None) -> dict:
    if not run_dir.is_dir():
        raise FileNotFoundError(f"нет каталога обмена: duet/runs/{run_id}")
    entries = read_ledger(run_dir)
    steps = collect_steps(run_dir, entries)
    result = read_result(run_dir)

    messages: list[dict] = []
    events: list[dict] = []
    step_metas: list[dict] = []
    used_entries: list[dict] = []

    step_index = 0
    for prompt_name, prompt_text, entry in steps:
        step_index += 1
        raw_text, out_obj = read_output(run_dir, prompt_name)
        meta = step_metadata(entry)
        if entry is None and out_obj:
            meta["model"] = out_obj.get("model")
            meta["model_cfg"] = out_obj.get("model_cfg")
            meta["seat"] = out_obj.get("seat")
            meta["role"] = out_obj.get("role")
            if out_obj.get("usage") is not None:
                meta["usage"] = out_obj.get("usage")
        if out_obj and not meta.get("model"):
            meta["model"] = out_obj.get("model")
        if out_obj and not meta.get("model_cfg"):
            meta["model_cfg"] = out_obj.get("model_cfg")
        if entry is not None:
            used_entries.append(entry)

        messages.append({"role": "user", "content": prompt_text})
        user_event = {
            "step_index": step_index,
            "source": "user",
            "role": "user",
            "kind": "prompt",
            "message": prompt_text,
            "metadata": {"prompt": prompt_name},
        }
        events.append(user_event)

        formeta = dict(meta)
        formeta["prompt"] = prompt_name
        step_metas.append(formeta)

        if out_obj is not None or raw_text:
            messages.append({"role": "assistant", "content": raw_text})
            events.append(
                {
                    "step_index": step_index,
                    "source": "assistant",
                    "role": "assistant",
                    "kind": "response",
                    "message": raw_text,
                    "metadata": dict(formeta),
                }
            )

    tool_calls = collect_tool_calls(run_dir, [s[0] for s in steps])

    result_status = result.get("status")
    status = result_status
    if not status:
        status = manifest_status
    if not status and used_entries:
        status = used_entries[-1].get("status")

    model = None
    model_cfg = None
    for m in step_metas:
        if model is None and m.get("model") is not None:
            model = m.get("model")
        if model_cfg is None and m.get("model_cfg") is not None:
            model_cfg = m.get("model_cfg")
        if model is not None and model_cfg is not None:
            break

    seconds = total_seconds(used_entries)
    if seconds is None:
        seconds = total_seconds([m for m in step_metas if m.get("seconds") is not None])
    usage = sum_usage(used_entries)
    if not usage:
        usage = sum_usage(
            [{"usage": m["usage"]} for m in step_metas if isinstance(m.get("usage"), dict)]
        )

    started = None
    for e in used_entries:
        t = e.get("t")
        if isinstance(t, (int, float)) and not isinstance(t, bool):
            started = t
            break

    rollout = {
        "run_id": run_id,
        "status": status,
        "model": model,
        "model_cfg": model_cfg,
        "seconds": seconds,
        "usage": usage or None,
        "n_steps": len(steps),
        "steps": step_metas,
    }
    if started is not None:
        rollout["started_at"] = started
    if result_status is not None:
        rollout["result_status"] = result_status

    return {
        "id": run_id,
        "rollout": rollout,
        "messages": messages,
        "events": events,
        "tool_calls": tool_calls,
        "attempts": [],
        "artifacts": [],
        "tool_definitions": [],
        "provenance": [
            {
                "path": f"duet/runs/{run_id}",
                "producer": "duet/calib/autofa/adapter.py",
                "reader": "duet-adapter",
            }
        ],
        "relations": [],
        "availability": {
            "messages": {"status": "available"},
            "events": {"status": "available"},
            "tool_calls": {"status": "available"},
            "attempts": {"status": "unavailable", "reason": "not recorded by duet"},
            "artifacts": {"status": "unavailable", "reason": "not recorded by duet"},
            "tool_definitions": {"status": "unavailable", "reason": "not recorded by duet"},
        },
    }


def load_manifest(path: Path) -> list[tuple[str, str | None]]:
    obj = json.loads(read_text(path))
    if not isinstance(obj, dict) or not isinstance(obj.get("runs"), list):
        raise ValueError("manifest: ожидался объект с ключом runs (список)")
    out: list[tuple[str, str | None]] = []
    for item in obj["runs"]:
        if isinstance(item, str):
            out.append((item, None))
        elif isinstance(item, dict) and isinstance(item.get("run"), str):
            out.append((item["run"], item.get("status")))
        else:
            raise ValueError(f"manifest: неизвестная запись обмена: {item!r}")
    return out


def build_lines(
    manifest_path: Path, runs_dir: Path, report_errors: bool = True
) -> tuple[list[bytes], int, int, int]:
    entries = load_manifest(manifest_path)
    lines: list[bytes] = []
    errors = 0
    for run_id, manifest_status in entries:
        run_dir = runs_dir / run_id
        try:
            record = build_record(run_id, run_dir, manifest_status)
            line = json.dumps(record, ensure_ascii=False, separators=(",", ":"))
            lines.append((line + "\n").encode("utf-8"))
        except Exception as exc:  # one bad exchange must not stop the batch
            errors += 1
            sys.stderr.write(f"ошибка {run_id}: {exc}\n")
    total_bytes = sum(len(b) for b in lines)
    return lines, len(entries), total_bytes, errors


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Конвертер обменов duet в JSONL траекторий формы AutoFA TraceRecord"
    )
    parser.add_argument("--dry-run", action="store_true", help="печатать план, ничего не писать")
    parser.add_argument("--out", metavar="DIR", help="записать DIR/trajectories.jsonl")
    parser.add_argument(
        "--manifest",
        metavar="PATH",
        default=None,
        help="манифест корпуса (по умолчанию duet/calib/autofa/corpus.json)",
    )
    parser.add_argument(
        "--runs-dir",
        metavar="DIR",
        default=None,
        help="каталог обменов (по умолчанию duet/runs)",
    )
    args = parser.parse_args(argv)

    manifest_path = Path(args.manifest) if args.manifest else default_manifest()
    runs_dir = Path(args.runs_dir) if args.runs_dir else default_runs_dir()

    if not manifest_path.is_file():
        sys.stderr.write(f"ошибка: манифест не найден: {manifest_path}\n")
        return 2

    if not args.dry_run and not args.out:
        args.dry_run = True

    if args.dry_run:
        try:
            lines, n_exchanges, total_bytes, errors = build_lines(
                manifest_path, runs_dir, report_errors=True
            )
        except Exception as exc:
            sys.stderr.write(f"ошибка манифеста: {exc}\n")
            return 2
        print(f"обменов {n_exchanges}")
        print(f"строк траектории {len(lines)}")
        print(f"байт ≈{total_bytes}")
        if errors:
            print(f"ошибок {errors}")
        return 0

    try:
        lines, n_exchanges, total_bytes, errors = build_lines(
            manifest_path, runs_dir, report_errors=True
        )
    except Exception as exc:
        sys.stderr.write(f"ошибка манифеста: {exc}\n")
        return 2

    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    out_file = out_dir / "trajectories.jsonl"
    with out_file.open("wb") as fh:
        for line in lines:
            fh.write(line)

    print(f"обменов {n_exchanges}")
    print(f"строк траектории {len(lines)}")
    print(f"байт ≈{total_bytes}")
    print(f"ошибок {errors}")
    print(f"записано {out_file.as_posix()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
