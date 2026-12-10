 # === ВАРИАНТ ===
# ДЗ3 · вариант для: DISatrat
# Логи — в папке hw3/logs/ (их создал hw_variant.py). Файл <сервер>.log пишет сервер <сервер>.
# SERVER_TIMEZONES: сервер -> часовой пояс, где он стоит (имя для zoneinfo.ZoneInfo).
# Время в строке без пояса (без Z и без +03:00) — местное время сервера в этом поясе.
SERVER_TIMEZONES = {
    "db": "Europe/Paris",
    "metrics": "Asia/Novosibirsk",
    "orders": "Europe/London",
    "queue": "Asia/Tokyo",
}
# === КОНЕЦ ВАРИАНТА ===

import json
import re
from pathlib import Path
from datetime import datetime
from collections import Counter
from zoneinfo import ZoneInfo


BASE_DIR = Path(__file__).resolve().parent
LOGS_DIR = BASE_DIR / "logs"

JSON_REPORT = BASE_DIR / "report.json"
TEXT_REPORT = BASE_DIR / "report.txt"

LEVELS = ("DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL")

MSK = ZoneInfo("Europe/Moscow")


def parse_line(line, server_timezone):
    """
    Разбирает одну строку лога.

    Возвращает:
        datetime - время события;
        str      - уровень сообщения;
        str      - текст сообщения.

    Если строка некорректна, вызывает ValueError.
    """

    line = line.strip()

    if not line:
        raise ValueError("пустая строка")

    parts = line.split(" | ", maxsplit=2)

    if len(parts) != 3:
        raise ValueError("неверное количество частей или отсутствует разделитель")

    time_text, level, message = parts

    if level not in LEVELS:
        raise ValueError(f"неизвестный уровень '{level}'")

    if not message.strip():
        raise ValueError("отсутствует сообщение")

    try:
        log_time = datetime.fromisoformat(time_text)
    except ValueError as error:
        raise ValueError(f"некорректное время: {error}")

    # Если часовой пояс отсутствует,
    # считаем время местным временем сервера.
    if log_time.tzinfo is None:
        log_time = log_time.replace(tzinfo=server_timezone)

    return log_time, level, message


def detect_encoding(file_path, server_timezone):
    """
    Определяет кодировку файла.

    Возможные кодировки:
        utf-8
        utf-8-sig
        cp1251

    Проверяем, в какой кодировке получается
    разобрать наибольшее количество строк.
    """

    raw_data = file_path.read_bytes()

    encodings = ("utf-8-sig", "utf-8", "cp1251")

    best_encoding = None
    best_score = -1

    for encoding in encodings:
        try:
            content = raw_data.decode(encoding)
        except UnicodeDecodeError:
            continue

        score = 0

        for line in content.splitlines():
            if not line.strip():
                continue

            try:
                parse_line(line, server_timezone)
                score += 1
            except ValueError:
                pass

        if score > best_score:
            best_score = score
            best_encoding = encoding

    if best_encoding is None:
        raise ValueError(
            f"Не удалось определить кодировку файла {file_path.name}"
        )

    return best_encoding


def main():
    print('main')

if __name__ == "__main__":
    main()
