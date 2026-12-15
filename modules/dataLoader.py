import csv
import io
from modules.logger import logger

# удаление артефактов, нормализация кавычек
def _precleanContent(content):
    content = content.replace("]]>", "")
    return content

# проверка запись на необходимое число полей
def _isRecordComplete(fields, expectedCount):
    return len(fields) == expectedCount

# чтение CSV
def readCsv(filePath):
    try:
        with open(filePath, "rb") as file:
            fileContent = file.read()
    except FileNotFoundError:
        raise FileNotFoundError(f"Указанный файл не найден: {filePath}")
    except PermissionError:
        raise PermissionError(f"Нет доступа к файлу: {filePath}")

    encodings = ["utf-8-sig", "cp1251", "windows-1252", "latin-1"]
    content = None
    usedEncoding = None
    for encoding in encodings:
        try:
            content = fileContent.decode(encoding)
            usedEncoding = encoding
            break
        except UnicodeDecodeError:
            continue

    if content is None:
        raise ValueError("Не удалось определить кодировку файла.")

    logger.info(f"Файл {filePath} прочитан, кодировка: {usedEncoding}")

    content = _precleanContent(content)

    sample = content[:8192]
    try:
        dialect = csv.Sniffer().sniff(sample, delimiters=",;\t|")
        delimiter = dialect.delimiter
    except csv.Error:
        delimiter = ","
        logger.warning("Не удалось определить разделитель, используем ','")

    logger.info(f"Разделитель: '{delimiter}'")

    reader = csv.reader(io.StringIO(content), delimiter=delimiter)

    try:
        header = next(reader)
    except StopIteration:
        raise ValueError("CSV-файл пуст.")

    columns = [c.strip() for c in header]
    expectedCount = len(columns)
    logger.info(f"Столбцов: {expectedCount} — {columns}")

    data = []
    skippedRows = 0
    rowIndex = 1

    buffer = []

    for rawRow in reader:
        rowIndex += 1
        if not rawRow or all((v is None or str(v).strip() == "") for v in rawRow):
            if buffer:
                logger.warning(f"Строка {rowIndex}: битая запись (пустая строка в буфере), пропущена")
                skippedRows += 1
                buffer = []
            continue

        if buffer:
            buffer.extend(rawRow)
            if len(buffer) == expectedCount:
                data.append(dict(zip(columns, buffer)))
                buffer = []
            elif len(buffer) > expectedCount:
                logger.warning(f"Строка {rowIndex}: переполнение полей ({len(buffer)} > {expectedCount}), пропущена")
                skippedRows += 1
                buffer = []
            continue

        if len(rawRow) == expectedCount:
            data.append(dict(zip(columns, rawRow)))
        elif len(rawRow) < expectedCount:
            buffer = list(rawRow)
        else:
            logger.warning(f"Строка {rowIndex}: лишние поля ({len(rawRow)} > {expectedCount}), пропущена")
            skippedRows += 1

    if buffer:
        logger.warning(f"Конец файла: незавершённая запись (обрыв), пропущена")
        skippedRows += 1

    if not data:
        raise ValueError("CSV-файл не содержит валидных записей.")

    logger.info(f"Загружено строк: {len(data)}, пропущено битых: {skippedRows}")
    return data, columns, skippedRows