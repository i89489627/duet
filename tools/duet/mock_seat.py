#!/usr/bin/env python3
"""Мок-место для тестов дирижёра.

Читает промпт из stdin и выдаёт заранее заготовленные ответы по порядку.
План ответов — JSON-файл в DUET_MOCK_PLAN; счётчик вызовов хранится рядом (<план>.idx).
Формат ответа повторяет mcode exec --output-format json.
"""
import json
import os
import sys
from pathlib import Path


def main():
    sys.stdin.buffer.read()
    args = sys.argv[1:]
    if "--diagnostics-dir" in args:  # как настоящий CLI 0.8.5: три файла пошаговой диагностики в свежий каталог
        box = Path(args[args.index("--diagnostics-dir") + 1])
        box.mkdir(parents=True, exist_ok=True)
        for name, text in (("diagnostics-status.json", '{"modelSteps": 2, "toolCalls": 1, "diagnosticsComplete": true}\n'),
                           ("execution.json", '{"status": "succeeded", "durationMs": 1500}\n'),
                           ("progress.jsonl", '{"kind": "model_phase_started"}\n{"kind": "tool_started", "toolName": "read"}\n{"kind": "tool_finished", "toolName": "read"}\n')):
            (box / name).write_bytes(text.encode("utf-8"))  # байты: на Windows текстовый режим дал бы CRLF
    plan = Path(os.environ["DUET_MOCK_PLAN"])
    idx = Path(str(plan) + ".idx")
    steps = json.loads(plan.read_text(encoding="utf-8"))
    i = int(idx.read_text()) if idx.exists() else 0
    idx.write_text(str(i + 1))
    step = steps[i] if i < len(steps) else {"status": "failed", "output": "план ответов исчерпан"}
    if isinstance(step, str):
        step = {"output": step}
    if step.get("touch"):  # имитация исполнителя, который меняет файл в своём рабочем каталоге
        target = Path(step["touch"])
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text("сделано\n", encoding="utf-8")
    res = {
        "schemaVersion": 1, "type": "exec.result",
        "sessionId": step.get("sessionId", "mvs_mock"),
        "status": step.get("status", "succeeded"),
        # output — строка, как без схемы; output_obj — готовый объект, как возвращает mcode с --output-schema
        "output": step["output_obj"] if "output_obj" in step else step.get("output", ""),
        "model": {"providerId": "mock", "modelId": step.get("model", "Mock-1")},
        "usage": step.get("usage", {"inputTokens": 100, "outputTokens": 20,
                                    "cacheReadTokens": 0, "totalTokens": 120}),
    }
    sys.stdout.buffer.write((json.dumps(res, ensure_ascii=False) + "\n").encode("utf-8"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
