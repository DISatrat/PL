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

#ИИ
def is_ambiguous_time(dt, timezone):
    """
    Проверяет, встречается ли местное время дважды
    из-за перевода часов назад.
    """

    time_fold_0 = dt.replace(tzinfo=timezone, fold=0)
    time_fold_1 = dt.replace(tzinfo=timezone, fold=1)

    return time_fold_0.utcoffset() != time_fold_1.utcoffset()


def attach_timezone(dt, timezone, fold):
    """
    Добавляет часовой пояс к местному времени
    с учётом fold.
    """

    return dt.replace(tzinfo=timezone, fold=fold)


def process_file(file_path, server_timezone):
    """
    Обрабатывает все строки одного файла.

    Возвращает:
        parsed_logs - разобранные записи;
        bad_lines   - некорректные строки.
    """

    encoding = detect_encoding(file_path, server_timezone)

    print(
        f"Файл {file_path.name}: "
        f"определена кодировка {encoding}"
    )

    content = file_path.read_bytes().decode(encoding)

    parsed_logs = []
    bad_lines = []

    previous_wall_time = None
    second_pass = False

    for line_no, line in enumerate(content.splitlines(), start=1):

        if not line.strip():
            continue

        try:
            log_time, level, message = parse_line(
                line,
                server_timezone
            )

            time_text = line.strip().split(" | ", maxsplit=2)[0]
            original_time = datetime.fromisoformat(time_text)

            if original_time.tzinfo is None:
                wall_time = original_time

                ambiguous = is_ambiguous_time(
                    wall_time,
                    server_timezone
                )

                if (
                    previous_wall_time is not None
                    and wall_time < previous_wall_time
                    and ambiguous
                ):
                    second_pass = True

                if second_pass and not ambiguous:
                    second_pass = False

                fold = 1 if second_pass else 0

                log_time = attach_timezone(
                    original_time,
                    server_timezone,
                    fold
                )

                previous_wall_time = wall_time

            else:
                log_time = original_time.astimezone(
                    server_timezone
                )

            msk_time = log_time.astimezone(MSK)

            parsed_logs.append({
                "time": msk_time,
                "level": level,
                "message": message
            })

        except ValueError as error:

            bad_lines.append({
                "file": file_path.name,
                "line_no": line_no,
                "reason": str(error)
            })

            print(
                f"[BAD] {file_path.name}:{line_no} - {error}"
            )

    return parsed_logs, bad_lines


def analyze_logs():

    all_logs = []
    bad_lines = []

    for server, timezone_name in SERVER_TIMEZONES.items():

        file_path = LOGS_DIR / f"{server}.log"
        server_timezone = ZoneInfo(timezone_name)

        if not file_path.exists():
            print(f"Файл {file_path.name} не найден")
            continue

        parsed_logs, file_bad_lines = process_file(
            file_path,
            server_timezone
        )

        all_logs.extend(parsed_logs)
        bad_lines.extend(file_bad_lines)

    return all_logs, bad_lines


def calculate_levels(logs):

    levels = {
        level: 0
        for level in LEVELS
    }

    for log in logs:
        levels[log["level"]] += 1

    return levels


def calculate_errors_by_hour(logs):
    """
    Ошибки по часам московского времени
    """

    errors_by_hour = {
        f"{hour:02d}": 0
        for hour in range(24)
    }

    for log in logs:

        if log["level"] == "ERROR":
            hour = log["time"].strftime("%H")
            errors_by_hour[hour] += 1

    return errors_by_hour


def calculate_top_errors(logs):

    error_counter = Counter()

    for log in logs:

        if log["level"] == "ERROR":

            message = log["message"]

            template = re.sub(r"\d+", "<N>", message)

            error_counter[template] += 1

    sorted_errors = sorted(
        error_counter.items(),
        key=lambda item: (-item[1], item[0])
    )

    return [
        [message, count]
        for message, count in sorted_errors[:5]
    ]


def calculate_longest_gap(logs):

    if len(logs) < 2:
        return None

    # Сортируем все записи по абсолютному времени.
    sorted_logs = sorted(
        logs,
        key=lambda log: log["time"]
    )

    longest_gap = None

    for i in range(1, len(sorted_logs)):

        start = sorted_logs[i - 1]["time"]
        end = sorted_logs[i]["time"]

        seconds = int((end - start).total_seconds())

        if longest_gap is None or seconds > longest_gap["seconds"]:

            longest_gap = {
                "start": start.isoformat(),
                "end": end.isoformat(),
                "seconds": seconds
            }

    return longest_gap


def create_json_report(logs, bad_lines):

    # Сортировка нераспознанных строк
    bad_lines.sort(
        key=lambda item: (item["file"], item["line_no"])
    )

    report = {
        "levels": calculate_levels(logs),

        "errors_by_hour_msk": calculate_errors_by_hour(logs),

        "top_errors": calculate_top_errors(logs),

        "longest_gap": calculate_longest_gap(logs),

        "bad_lines": bad_lines
    }

    with open(JSON_REPORT, "w", encoding="utf-8") as file:
        json.dump(
            report,
            file,
            ensure_ascii=False,
            indent=4
        )

    print(f"\nJSON-отчёт сохранён: {JSON_REPORT.name}")

    return report


def create_text_report(report):

    lines = []

    lines.append("=" * 55)
    lines.append("ОТЧЁТ О СОСТОЯНИИ СЕРВИСА")
    lines.append("=" * 55)

    lines.append("")
    lines.append("1. КОЛИЧЕСТВО ЗАПИСЕЙ ПО УРОВНЯМ")

    for level, count in report["levels"].items():
        lines.append(f"   {level:<10} {count}")

    lines.append("")
    lines.append("2. ОШИБКИ ПО ЧАСАМ (МОСКВА)")

    for hour, count in report["errors_by_hour_msk"].items():
        if count > 0:
            lines.append(f"   {hour}:00 - {count} ошибок")

    lines.append("")
    lines.append("3. ТОП-5 НАИБОЛЕЕ ЧАСТЫХ ОШИБОК")

    if report["top_errors"]:
        for message, count in report["top_errors"]:
            lines.append(f"   {count} раз: {message}")
    else:
        lines.append("   Ошибок ERROR не обнаружено.")

    lines.append("")
    lines.append("4. САМЫЙ ДЛИННЫЙ ПРОМЕЖУТОК БЕЗ ЗАПИСЕЙ")

    gap = report["longest_gap"]

    if gap is not None:
        hours = gap["seconds"] // 3600
        minutes = (gap["seconds"] % 3600) // 60
        seconds = gap["seconds"] % 60

        lines.append(f"   Начало: {gap['start']}")
        lines.append(f"   Конец:  {gap['end']}")
        lines.append(
            f"   Длительность: {hours} ч. {minutes} мин. {seconds} сек."
        )
    else:
        lines.append("   Недостаточно записей для определения простоя.")

    lines.append("")
    lines.append("5. НЕРАСПОЗНАННЫЕ СТРОКИ")

    if report["bad_lines"]:
        for item in report["bad_lines"]:
            lines.append(
                f"   {item['file']}:{item['line_no']} - {item['reason']}"
            )
    else:
        lines.append("   Некорректных строк не обнаружено.")

    lines.append("")
    lines.append("=" * 55)
    lines.append("КОНЕЦ ОТЧЁТА")
    lines.append("=" * 55)

    with open(TEXT_REPORT, "w", encoding="utf-8") as file:
        file.write("\n".join(lines))

    print(f"Текстовый отчёт сохранён: {TEXT_REPORT.name}")


def main():

    logs, bad_lines = analyze_logs()

    print(f"\nВсего разобрано строк: {len(logs)}")
    print(f"Некорректных строк: {len(bad_lines)}")

    report = create_json_report(logs, bad_lines)

    create_text_report(report)

    print("\nАнализ завершён.")


if __name__ == "__main__":
    main()
