from modules.dataAnalyzer import detectColumnType, getColumnValues, isMissing, parseDate, parseNumber
from modules.logger import logger
import csv

MISSING_VALUES = ["", "n/a", "na", "nan", "null", "none", "#n/a", "inf", "-"]

# приведение пропусков к None и удаление пробелов
def normalizeValues(data):
    cleanedData = []
    for row in data:
        cleanedRow = {}
        for column, value in row.items():
            if value is None:
                cleanedRow[column] = None
                continue
            value = str(value).strip()
            if value.lower() in MISSING_VALUES:
                cleanedRow[column] = None
            else:
                cleanedRow[column] = value
        cleanedData.append(cleanedRow)
    return cleanedData

# удаление полностью одинаковых строк
def removeDuplicates(data):
    uniqueRows = []
    seenRows = set()
    for row in data:
        rowKey = tuple(sorted(row.items(), key=lambda x: x[0]))
        if rowKey not in seenRows:
            seenRows.add(rowKey)
            uniqueRows.append(row)
    removedCount = len(data) - len(uniqueRows)
    if removedCount:
        logger.info(f"Удалено дубликатов: {removedCount}")
    return uniqueRows, removedCount

# нормализация категориальных значений (M/Male, F/Female)
def normalizeCategory(value):
    if value is None:
        return None
    s = str(value).strip().strip('"').strip()
    if not s:
        return None
    low = s.lower()
    if low in ("m", "male"):
        return "Male"
    if low in ("f", "female"):
        return "Female"
    return s

# приведение значений к корректным типам
def convertDataTypes(data, columns):
    convertedData = []
    errorCount = 0
    columnTypes = {}
    columnErrors = {}

    for column in columns:
        values = getColumnValues(data, column)
        columnTypes[column] = detectColumnType(values)

    for row in data:
        convertedRow = {}
        for column in columns:
            value = row.get(column)
            colType = columnTypes[column]

            if isMissing(value):
                convertedRow[column] = None
                continue

            if colType == "Числовой":
                num = parseNumber(value)
                if num is None:
                    convertedRow[column] = None
                    errorCount += 1
                    columnErrors[column] = columnErrors.get(column, 0) + 1
                    logger.warning(f"Не распарсено число: {repr(value)}")  # ← добавить
                else:
                    convertedRow[column] = num
                    if num > 50 and column == "Score":  # ← временно, для отладки
                        logger.warning(f"Score > 50: {repr(value)} → {num}")
            elif colType == "Дата":
                parsed = parseDate(value)
                if parsed is None:
                    convertedRow[column] = None
                    errorCount += 1
                    columnErrors[column] = columnErrors.get(column, 0) + 1
                    logger.warning(f"Не распарсена дата: {repr(value)}")  # ← добавить
                else:
                    convertedRow[column] = parsed
            elif colType == "Категориальный":
                convertedRow[column] = normalizeCategory(value)
            else:
                convertedRow[column] = str(value).strip()
        convertedData.append(convertedRow)

    for col, cnt in columnErrors.items():
        logger.warning(f"Столбец '{col}': {cnt} ошибок преобразования")

    logger.info(f"Ошибок преобразования типов: {errorCount}")
    return convertedData, errorCount, columnTypes

# проверка и исправление списка имен столбцов
def validateColumns(columns):
    if not columns:
        raise ValueError("CSV-файл не содержит столбцов.")
    fixed = []
    for i, c in enumerate(columns):
        if not c.strip():
            fixed.append(f"Unnamed_{i}")
        else:
            fixed.append(c.strip())
    if len(fixed) != len(set(fixed)):
        raise ValueError("Обнаружены повторяющиеся названия столбцов.")
    return fixed

# сохраняет данные в новый csv файл
def saveCsv(data, columns, filePath):
    with open(filePath, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=columns)
        writer.writeheader()
        for row in data:
            writer.writerow(row)
    logger.info(f"Сохранено строк: {len(data)} → {filePath}")