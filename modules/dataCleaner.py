from datetime import datetime
from modules.dataAnalyzer import detectColumnType, getColumnValues, isMissing, parseDate
from modules.logger import logger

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

# попытка распарсить дату из строки
def parseDate(value):
    if value is None:
        return None
    value = str(value).strip().strip('"').strip()
    value = value.replace(" -", "-").replace("- ", "-")
    value = value.replace("  ", " ")

    dateFormats = [
        "%Y-%m-%d", "%d.%m.%Y", "%d-%m-%Y", "%Y/%m/%d",
        "%m/%d/%Y", "%m %d %Y", "%d %m %Y",
        "%d %b %y", "%d %b %Y", "%b %d, %Y",   # April 5, 2018
        "%B %d, %Y",                             # полное название месяца
        "%Y.%m.%d", "%m-%d-%y", "%m/%d-%y",
        "%Y-%m-%d", "%d.%m.%Y",
    ]
    for fmt in dateFormats:
        try:
            return datetime.strptime(value, fmt).date()
        except ValueError:
            continue
    return None

# попытка распарсить число из строки
def parseNumber(value):
    if value is None:
        return None
    s = str(value).strip()
    if s.lower() in MISSING_VALUES:
        return None

    s = s.replace("$", "").replace(" ", "")

    if "," in s and "." in s:
        s = s.replace(",", "")
    elif "," in s:
        parts = s.split(",")
        if len(parts) == 2 and len(parts[1]) <= 2:
            s = s.replace(",", ".")
        else:
            s = s.replace(",", "")

    if s.count(".") > 1:
        s = s.replace(".", "")
    try:
        return float(s)
    except ValueError:
        return None

# нормализация категориальных значений (M/Male, F/Female)
def normalizeCategory(value):
    if value is None:
        return None
    s = str(value).strip()
    s = s.strip('"').strip()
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
                else:
                    convertedRow[column] = num
            elif colType == "Дата":
                parsed = parseDate(value)
                if parsed is None:
                    convertedRow[column] = None
                    errorCount += 1
                else:
                    convertedRow[column] = parsed
            elif colType == "Категориальный":
                convertedRow[column] = normalizeCategory(value)
            else:
                convertedRow[column] = str(value).strip()
        convertedData.append(convertedRow)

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