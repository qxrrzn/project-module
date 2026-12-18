import math
from modules.dataAnalyzer import getColumnValues, isMissing
from modules.logger import logger

# получение числовых значений столбца (без пропусков и нечисловых данных)
def _extractNumbers(data, columnName):
    values = getColumnValues(data, columnName)
    numbers = []
    for v in values:
        if isMissing(v):
            continue
        try:
            numbers.append(float(v))
        except (ValueError, TypeError):
            continue
    return numbers

""" нахождение выбросыов по z-score: считает mean, std, для каждого значения z = (x − mean)/std, 
если |z| > threshold — выброс. 
возвращает словарь с результатами
"""
def detectOutliers(data, columnName, threshold=3.0):
    numbers = _extractNumbers(data, columnName)
    n = len(numbers)
    if n == 0:
        raise ValueError(f"Столбец '{columnName}' не содержит числовых значений.")

    mean = sum(numbers) / n
    variance = sum((x - mean) ** 2 for x in numbers) / (n - 1) if n > 1 else 0.0
    std = math.sqrt(variance)

    outliers = []
    if std > 0:
        for x in numbers:
            z = (x - mean) / std
            if abs(z) > threshold:
                outliers.append((x, z))

    result = {
        "column": columnName,
        "count": n,
        "mean": mean,
        "std": std,
        "threshold": threshold,
        "outliers": outliers,
        "outlier_count": len(outliers),
    }
    logger.info(
        f"z-score '{columnName}': n={n}, mean={mean:.2f}, std={std:.2f}, "
        f"выбросов={len(outliers)} (|z|>{threshold})"
    )
    return result

# нахождение выбросов по всем столбцам 
def detectAllOutliers(data, columns, columnTypes, threshold=3.0):
    results = {}
    for column in columns:
        if columnTypes.get(column) != "Числовой":
            continue
        numbers = _extractNumbers(data, column)
        n = len(numbers)
        if n == 0:
            continue

        mean = sum(numbers) / n
        variance = sum((x - mean) ** 2 for x in numbers) / (n - 1) if n > 1 else 0.0
        std = math.sqrt(variance)

        outliers = []
        if std > 0:
            for x in numbers:
                z = (x - mean) / std
                if abs(z) > threshold:
                    outliers.append((x, z))

        results[column] = {
            "count": n,
            "mean": mean,
            "std": std,
            "threshold": threshold,
            "outliers": outliers,
            "outlier_count": len(outliers),
        }
        logger.info(
            f"z-score '{column}': n={n}, mean={mean:.2f}, std={std:.2f}, "
            f"выбросов={len(outliers)} (|z|>{threshold})"
        )
    return results

# фоорматирование сводки по всем файлам в .txt
def formatAllOutliers(results):
    lines = []
    lines.append("=" * 60)
    lines.append("ВЫБРОСЫ (z-score) ПО ВСЕМ ЧИСЛОВЫМ СТОЛБЦАМ")
    lines.append("=" * 60)
    lines.append(f"Порог |z|: 3.0")
    lines.append("")
    lines.append(f"{'Столбец':30s} {'N':>6s} {'Mean':>12s} {'Std':>12s} {'Выбросов':>10s}")
    lines.append("-" * 75)
    totalOutliers = 0
    for col, r in results.items():
        totalOutliers += r["outlier_count"]
        lines.append(
            f"{col:30s} {r['count']:6d} {r['mean']:12.2f} {r['std']:12.2f} {r['outlier_count']:10d}"
        )
    lines.append("-" * 75)
    lines.append(f"{'ИТОГО':30s} {'':>6s} {'':>12s} {'':>12s} {totalOutliers:10d}")
    lines.append("")
    return "\n".join(lines)

"""удаляет строки, где хотя бы один числовой столбец - выброс (|z| > threshold).
возвращает (cleanedData, removedCount).
"""
def removeOutlierRows(data, columns, columnTypes, threshold=3.0):
    stats = {}
    for column in columns:
        if columnTypes.get(column) != "Числовой":
            continue
        numbers = _extractNumbers(data, column)
        n = len(numbers)
        if n == 0:
            continue
        mean = sum(numbers) / n
        variance = sum((x - mean) ** 2 for x in numbers) / (n - 1) if n > 1 else 0.0
        std = math.sqrt(variance)
        if std > 0:
            stats[column] = (mean, std)

    cleanedData = []
    removedCount = 0
    for row in data:
        isOutlier = False
        for column in columns:
            if column not in stats:
                continue
            value = row.get(column)
            if isMissing(value):
                continue
            try:
                x = float(value)
            except (ValueError, TypeError):
                continue
            mean, std = stats[column]
            z = (x - mean) / std
            if abs(z) > threshold:
                isOutlier = True
                break
        if isOutlier:
            removedCount += 1
        else:
            cleanedData.append(row)

    logger.info(f"Удалено строк с выбросами: {removedCount} (порог |z|>{threshold})")
    return cleanedData, removedCount

# форматирование результатов в строку для .txt
def formatOutliers(result):
    lines = []
    lines.append("=" * 60)
    lines.append(f"ВЫБРОСЫ (z-score) ПО СТОЛБЦУ: {result['column']}")
    lines.append("=" * 60)
    lines.append(f"Количество элементов:  {result['count']}")
    lines.append(f"Среднее:               {result['mean']:.6g}")
    lines.append(f"СКО:                   {result['std']:.6g}")
    lines.append(f"Порог |z|:             {result['threshold']}")
    lines.append(f"Найдено выбросов:      {result['outlier_count']}")
    if result["outliers"]:
        lines.append("")
        lines.append("Выбросы (значение, z-score):")
        for val, z in result["outliers"][:50]:
            lines.append(f"  {val:.6g}  (z = {z:.4f})")
        if result["outlier_count"] > 50:
            lines.append(f"  ... и ещё {result['outlier_count'] - 50}")
    lines.append("")
    return "\n".join(lines)

# печать в консоль
def printOutliers(result):
    print(formatOutliers(result))