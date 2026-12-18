from datetime import datetime

MISSING_VALUES = ["", "n/a", "na", "nan", "null", "none", "#n/a", "inf", "-"]

# возвращение значение столбца
def getColumnValues(data, columnName):
    return [row.get(columnName) for row in data]

# проверка - является ли значение пропуском
def isMissing(value):
    if value is None:
        return True
    return str(value).strip().lower() in MISSING_VALUES

# считает количество пропусков в списке значений
def countMissingValues(values):
    return sum(1 for v in values if isMissing(v))

# попытка распарсить число из строки
def parseNumber(value):
    if value is None:
        return None
    s = str(value).strip()
    if s.lower() in MISSING_VALUES:
        return None
    s = s.replace("$", "").replace(" ", "")
    if ".." in s:
        return None
    s = s.rstrip(".")

    # Экспоненциальная запись с запятой: "8,7e-0" → "8.7e-0"
    if ("," in s) and (("e" in s.lower()) or ("E" in s)):
        s = s.replace(",", ".")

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

# нахождение минимума и максимума среди значений столбца. для чисел
def getNumericRange(values):
    numericValues = []
    for value in values:
        if isMissing(value):
            continue
        num = parseNumber(value)
        if num is not None:
            numericValues.append(num)
    if not numericValues:
        return None
    return min(numericValues), max(numericValues)

# попытка распарсить строку в дату
def parseDate(value):
    if value is None:
        return None
    value = str(value).strip().strip('"').strip()
    value = value.replace(" -", "-").replace("- ", "-")
    value = value.replace("  ", " ")

    dateFormats = [
        "%Y-%m-%d", "%d.%m.%Y", "%d-%m-%Y", "%Y/%m/%d",
        "%m/%d/%Y", "%m %d %Y", "%d %m %Y", "%m-%d-%Y",
        "%d %b %y", "%d %b %Y", "%b %d, %Y", "%B %d, %Y",
        "%Y.%m.%d", "%m-%d-%y", "%m/%d-%y", "%B %d, %Y", "%d/%m/%Y"
    ]
    for fmt in dateFormats:
        try:
            return datetime.strptime(value, fmt).date()
        except ValueError:
            continue
    return None

# нахождение минимума и максимума среди значений столбца. для дат
def getDateRange(values):
    dateValues = []
    for value in values:
        if isMissing(value):
            continue
        parsed = parseDate(value)
        if parsed is not None:
            dateValues.append(parsed)
    if not dateValues:
        return None
    return min(dateValues), max(dateValues)

# подсчет кол-ва уникальных непустых значений
def countUniqueValues(values):
    uniqueValues = set()
    for value in values:
        if not isMissing(value):
            uniqueValues.add(str(value).strip())
    return len(uniqueValues)

# определяет наиболее вероятный тип столбца
'''
Алгоритм:
1. Берём непустые значения (str + strip).
2. Считаем, сколько из них парсится как float (numericCount) и сколько как дата (dateCount).
3. Если numericRatio >= 0.8 и >= dateRatio → "Числовой".
4. Если dateRatio >= 0.5 → "Дата".
5. Иначе: если уникальных <= 20 → "Категориальный", иначе "Текстовый".
6. Если непустых нет → "Пустой столбец".
Возвращает строку с типом.
'''
def detectColumnType(values):
    nonEmptyValues = [str(v).strip() for v in values if not isMissing(v)]
    if not nonEmptyValues:
        return "Пустой столбец"

    numericCount = 0
    dateCount = 0
    for value in nonEmptyValues:
        if parseNumber(value) is not None:
            numericCount += 1
            continue
        if parseDate(value) is not None:
            dateCount += 1

    total = len(nonEmptyValues)
    numericRatio = numericCount / total
    dateRatio = dateCount / total

    if numericRatio >= 0.8 and numericRatio >= dateRatio:
        return "Числовой"
    if dateRatio >= 0.5:
        return "Дата"

    uniqueCount = len(set(nonEmptyValues))
    if uniqueCount <= 20:
        return "Категориальный"
    return "Текстовый"

# анализ столбца: тип, кол-во пропусков, кол-во уникальных значений, дипазон
def analyzeColumn(data, columnName):
    values = getColumnValues(data, columnName)
    columnType = detectColumnType(values)
    missingCount = countMissingValues(values)
    uniqueCount = countUniqueValues(values)

    valueRange = None
    if columnType == "Числовой":
        valueRange = getNumericRange(values)
    elif columnType == "Дата":
        valueRange = getDateRange(values)

    return {
        "name": columnName,
        "type": columnType,
        "missing": missingCount,
        "unique": uniqueCount,
        "range": valueRange,
    }

# формирование отчета
def generateReport(data, columns):
    return [analyzeColumn(data, c) for c in columns]

# формирование отчета для .txt
def formatReport(report, totalRows):
    lines = []
    lines.append("=" * 60)
    lines.append("ОТЧЁТ ПО ФАЙЛУ")
    lines.append("=" * 60)
    lines.append(f"Всего строк: {totalRows}")
    lines.append(f"Всего столбцов: {len(report)}")
    lines.append("")

    for column in report:
        lines.append(f"Столбец: {column['name']}")
        lines.append(f"  Тип данных:          {column['type']}")
        lines.append(f"  Пропущенных:         {column['missing']}")
        lines.append(f"  Уникальных:          {column['unique']}")
        if column["range"] is not None:
            minValue, maxValue = column["range"]
            lines.append(f"  Минимум:             {minValue}")
            lines.append(f"  Максимум:            {maxValue}")
        else:
            lines.append(f"  Диапазон:            неприменим")
        lines.append("")
    return "\n".join(lines)

# печать отчета в консоль
def printReport(report, totalRows):
    print(formatReport(report, totalRows))