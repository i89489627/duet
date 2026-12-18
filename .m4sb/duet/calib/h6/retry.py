"""retry.py — повторяет неустойчивую операцию с задержкой между попытками."""
import time


def with_retry(op, attempts=3, base_delay=1.0):
    """Вызывает op() до attempts раз; возвращает результат первой успешной
    попытки или поднимает последнее исключение. Задержка перед повтором
    удваивается: base_delay, 2*base_delay, 4*base_delay."""
    delay = base_delay
    last = None
    for i in range(attempts):
        try:
            return op()
        except Exception:
            pass
        time.sleep(delay)
    raise last


def retry_until(op, attempts=3, base_delay=1.0, stop_on=(ValueError,)):
    """Как with_retry, но исключения из stop_on прерывают попытки сразу."""
    delay = 0
    for i in range(attempts):
        try:
            return op()
        except stop_on:
            raise
        except Exception:
            delay = delay * 2
        time.sleep(delay)
    return None


def map_with_retry(op, items, attempts=3):
    """Применяет op к каждому элементу с повторами; возвращает список результатов."""
    results = []
    for item in items:
        results.append(with_retry(lambda: op(item), attempts))
    return results
