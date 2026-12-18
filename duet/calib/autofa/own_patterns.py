# -*- coding: utf-8 -*-
"""Собственный паттерновый скрининг отказов по корпусу duet (линия г′ D-015).

AutoFA-детекторы — все rubric/LLM: прямой путь (в) опровергнут источником
(scout 2026-12-18: «regex-детекторов без LLM-судьи в каталоге нет»).
Здесь — наши паттерны известных классов отказов по result.json/ledger.jsonl
снимка. Находки помечаются INFERRED: подтверждение человеком — EXTRACTED.
"""
import json
import pathlib
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

SNAPSHOT = pathlib.Path("C:/Users/xxx/autofa-sandbox/corpus")
OUT = pathlib.Path("duet/calib/autofa/own_patterns_report.json")

# Паттерны классов отказов duet (название класса → маркеры в артефактах прогона)
PATTERNS = {
    "conductor_error": lambda res, led: res.get("status") == "conductor:error",
    "seat_timeout": lambda res, led: "seat:timeout" in json.dumps(res) or any(c.get("status") == "timeout" for c in led),
    "seat_failed_invalid": lambda res, led: "seat:failed" in json.dumps(res) or "seat:invalid" in json.dumps(res),
    "budget_stop": lambda res, led: str(res.get("stop_reason", "")).startswith("budget") or "budget:" in json.dumps(res.get("over_budget", "")),
    "awaiting_manual_stall": lambda res, led: res.get("status") == "awaiting_manual",
    "checks_tampered": lambda res, led: bool(res.get("checks_tampered")),
    "no_changes": lambda res, led: res.get("status") == "no_changes",
    "findings_without_anchor": lambda res, led: any(
        f.get("anchor_ok") is False or "no_anchor" in str(f.get("anchor_why", ""))
        for f in (res.get("findings_detail") or []) if isinstance(f, dict)),
    "unverified_done": lambda res, led: res.get("verdicts") and "unverified" in json.dumps(res),
}


def load_ledger(d):
    led_path = d / "ledger.jsonl"
    if not led_path.exists():
        return []
    out = []
    for line in led_path.read_text(encoding="utf-8", errors="replace").splitlines():
        try:
            out.append(json.loads(line))
        except json.JSONDecodeError:
            pass
    return out


findings, scanned = [], 0
for d in sorted(SNAPSHOT.iterdir()):
    if not d.is_dir():
        continue
    rj = d / "result.json"
    if not rj.exists():
        continue
    try:
        res = json.loads(rj.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        continue
    led = load_ledger(d)
    scanned += 1
    for cls, check in PATTERNS.items():
        try:
            if check(res, led):
                findings.append({"run": d.name, "class": cls, "inferred": True})
        except Exception as e:
            findings.append({"run": d.name, "class": f"scan_error:{cls}", "inferred": True, "error": str(e)[:120]})

report = {
    "declared": "паттерны классов отказов duet, линия г′ D-015; INFERRED до подтверждения человеком",
    "scanned_runs": scanned,
    "patterns": sorted(PATTERNS),
    "findings": findings,
    "counts": {},
}
for f in findings:
    report["counts"][f["class"]] = report["counts"].get(f["class"], 0) + 1
OUT.write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")
print(f"прогонов: {scanned}, находок INFERRED: {len(findings)}")
print("по классам:", json.dumps(report["counts"], ensure_ascii=False))
