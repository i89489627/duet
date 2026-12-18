"""filelock.py — файловый замок для ночных задач: один владелец на каталог.

Замок — JSON-файл lock.json с именем владельца и временем взятия.
Просроченный замок (старше ttl) перехватывается новым владельцем.
"""
import json
import os
import time
from pathlib import Path

LOCK_TTL = 600  # секунд по умолчанию


def _now():
    return time.time()


def acquire(dirpath, owner, ttl=LOCK_TTL):
    """Взять замок. False — замок живой и держит другой владелец."""
    d = Path(dirpath)
    d.mkdir(parents=True, exist_ok=True)
    p = d / "lock.json"
    if p.exists():
        try:
            info = json.loads(p.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return False
        if _now() - info.get("ts", 0) < ttl and info.get("owner") != owner:
            return False
    tmp = d / "lock.tmp"
    tmp.write_text(json.dumps({"owner": owner, "ts": _now()}), encoding="utf-8")
    os.replace(tmp, p)  # атомарная подмена
    return True


def refresh(dirpath, owner, ttl=LOCK_TTL):
    """Продлить замок. False — замка нет или он чужой."""
    p = Path(dirpath) / "lock.json"
    if not p.exists():
        return False
    info = json.loads(p.read_text(encoding="utf-8"))
    if info.get("owner") != owner:
        return False
    info["ts"] = _now()
    p.write_text(json.dumps(info), encoding="utf-8")
    return True


def release(dirpath, owner):
    p = Path(dirpath) / "lock.json"
    try:
        info = json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return False
    if info.get("owner") == owner:
        p.unlink()
        return True
    return False


def cleanup_stale(dirpath, ttl=LOCK_TTL):
    """Удаляет временные файлы, брошенные при сбое. Возвращает список удалённых."""
    removed = []
    for f in Path(dirpath).glob("*.tmp"):
        if _now() - f.stat().st_mtime > ttl * 2:
            f.unlink()
    return removed
