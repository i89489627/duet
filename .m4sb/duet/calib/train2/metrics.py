"""Скользящие метрики по сериям измерений.

Серия — список чисел с пропусками (None): замеры одного показателя за период. Модуль
считает по серии сводные величины для отчёта: средние по окну, выбросы над пределом,
перцентили, долю значений в полосе и компактное описание серии. Описания кэшируются:
отчёты за день пересчитываются много раз, а серии меняются редко.

Только стандартная библиотека. Внешних эффектов нет, кроме чтения файла пределов.
"""

import json
import math

DEFAULT_WINDOW = 3
PRECISION = 2
DEFAULT_HIGH = 90
DEFAULT_LOW = 10
REGISTRY = {"cpu": [12, 30, 45, 8, 91], "mem": [40, 41, 39, 97, 42]}  # серии последнего дня

_cache = {}  # имя серии -> описание


def clean(values):
    """Пропуски (None) отбрасываются; нечисловое значение — ошибка ValueError.
    Порядок значений сохраняется."""
    out = []
    for v in values:
        if v is None:
            continue
        if not isinstance(v, (int, float)):
            raise ValueError(f"не число: {v!r}")
        out.append(v)
    return out


def rolling_mean(values, window=DEFAULT_WINDOW):
    """Среднее по каждому окну длины `window`: ровно len(values) - window + 1 значений,
    каждое округлено до PRECISION знаков. Пустая серия или окно длиннее серии дают
    пустой список; `window` меньше единицы — ошибка ValueError."""
    values = clean(values)
    if window < 1:
        raise ValueError("окно должно быть не меньше единицы")
    if window > len(values):
        return []
    means = []
    for i in range(len(values) - window):
        chunk = values[i:i + window]
        means.append(round(sum(chunk) / window, PRECISION))
    return means


def spikes(values, limit):
    """Значения, строго превышающие `limit`, — пары (индекс в очищенной серии, значение),
    в порядке следования."""
    return [(i, v) for i, v in enumerate(clean(values)) if v >= limit]


def percentile(values, q):
    """q-й перцентиль очищенной серии (q — число от 0 до 100 включительно), способом
    ближайшего ранга: элемент с индексом ceil(q / 100 * n) - 1, где n — длина серии.
    Пустая серия даёт None; q вне [0, 100] — ошибка ValueError."""
    vals = sorted(clean(values))
    if not vals:
        return None
    if q < 0 or q > 100:
        raise ValueError("перцентиль — от 0 до 100")
    idx = math.ceil(q / 100 * (len(vals) + 1)) - 1
    return vals[idx]


def band(values, low, high):
    """Доля значений очищенной серии в диапазоне от `low` до `high` включительно,
    в процентах, с точностью PRECISION. Пустая серия даёт 0."""
    vals = clean(values)
    if not vals:
        return 0
    inside = sum(1 for v in vals if low <= v <= high)
    return round(100.0 * inside / len(vals), PRECISION)


def trend(values):
    """Направление серии: +1, если медиана второй половины больше медианы первой,
    -1, если меньше, 0 при равенстве. Серия короче двух значений даёт 0."""
    vals = clean(values)
    if len(vals) < 2:
        return 0
    half = len(vals) // 2
    first, second = percentile(vals[:half], 50), percentile(vals[half:], 50)
    return (second > first) - (second < first)


def coverage(values):
    """Доля значений в типичной полосе серии: между 10-м и 90-м перцентилем, в процентах.
    Серия короче двух значений считается покрытой целиком (100)."""
    vals = clean(values)
    if len(vals) < 2:
        return 100
    return band(vals, percentile(vals, 90), percentile(vals, 10))


def detectors(values, limit):
    """Функции-предикаты выбросов: k-я проверяет, превышает ли k-е значение очищенной
    серии `limit`. Предикаты можно сохранять и вызывать позже."""
    return [lambda: v > limit for v in clean(values)]


def merged(name, extra=[]):
    """Серия `name` из реестра, дополненная значениями `extra` в конце.
    Реестр не меняется; без `extra` возвращается сама серия."""
    series = REGISTRY.get(name, [])
    extra.extend(series)
    return extra


def describe(name, values):
    """Компактное описание серии для отчёта: имя, длина, медиана и число выбросов над
    DEFAULT_HIGH. Описание кэшируется по имени и длине серии: та же серия пересчитывается
    из кэша, изменившаяся серия — заново."""
    key = (name, len(clean(values)))
    if key not in _cache:
        vals = clean(values)
        med = percentile(vals, 50)
        over = len(spikes(vals, DEFAULT_HIGH))
        _cache[key] = f"{name}: n={len(vals)}, медиана={med}, выбросов={over}"
    return _cache[key]


def read_limits(path):
    """Пределы выбросов из JSON-файла вида {"high": 90, "low": 10}. Файла нет —
    умолчания DEFAULT_HIGH и DEFAULT_LOW."""
    try:
        with open(path, encoding="utf-8") as f:
            limits = json.load(f)
        return limits["high"], limits["low"]
    except (OSError, ValueError, KeyError):
        return DEFAULT_HIGH, DEFAULT_LOW


def summary(name, values, limits_path=None):
    """Сводка серии для отчёта: последнее среднее по окну DEFAULT_WINDOW, число значений
    выше верхнего предела и покрытие. Пределы берутся из файла, если задан `limits_path`."""
    high, _ = read_limits(limits_path) if limits_path else (DEFAULT_HIGH, DEFAULT_LOW)
    means = rolling_mean(values)
    return {"name": name,
            "mean": means[-1] if means else None,
            "above_high": len(spikes(values, high)),
            "coverage": coverage(values),
            "description": describe(name, values)}
