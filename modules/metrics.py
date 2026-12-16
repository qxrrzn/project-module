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

# расчет медианы
def _median(sortedValues):
    n = len(sortedValues)
    if n == 0:
        return None
    mid = n // 2
    if n % 2 == 1:
        return sortedValues[mid]
    return (sortedValues[mid - 1] + sortedValues[mid]) / 2.0

# расчет квантиля
def _quantile(sortedValues, q):
    n = len(sortedValues)
    if n == 0:
        return None
    if n == 1:
        return sortedValues[0]
    pos = q * (n - 1)
    lo = int(math.floor(pos))
    hi = int(math.ceil(pos))
    if lo == hi:
        return sortedValues[lo]
    frac = pos - lo
    return sortedValues[lo] * (1 - frac) + sortedValues[hi] * frac

# расчет моды
def _mode(numbers):
    freq = {}
    for x in numbers:
        freq[x] = freq.get(x, 0) + 1
    maxFreq = max(freq.values())
    modes = sorted([k for k, v in freq.items() if v == maxFreq])
    return modes, maxFreq

# подсчет всех 12 метрик
def computeStatistics(data, columnName):
    numbers = _extractNumbers(data, columnName)
    n = len(numbers)
    if n == 0:
        raise ValueError(f"Столбец '{columnName}' не содержит числовых значений.")

    sortedVals = sorted(numbers)
    mean = sum(numbers) / n
    median = _median(sortedVals)
    modes, modeFreq = _mode(numbers)

    q1 = _quantile(sortedVals, 0.25)
    q2 = median
    q3 = _quantile(sortedVals, 0.75)
    iqr = q3 - q1

    minVal = sortedVals[0]
    maxVal = sortedVals[-1]

    # среднее абсолютное отклонение
    madMean = sum(abs(x - mean) for x in numbers) / n

    # медианное абсолютное отклонение
    deviations = [abs(x - median) for x in numbers]
    madMedian = _median(sorted(deviations))

    # дисперсия, среднеквадратичное отклонение
    if n > 1:
        variance = sum((x - mean) ** 2 for x in numbers) / (n - 1)
    else:
        variance = 0.0
    std = math.sqrt(variance)

    # ассиметрия, эксцесс
    if std > 0 and n > 1:
        skewness = (n / ((n - 1) * (n - 2))) * sum(
            ((x - mean) / std) ** 3 for x in numbers
        )
    else:
        skewness = 0.0

    if std > 0 and n > 3:
        kurtosis = (n * (n + 1) / ((n - 1) * (n - 2) * (n - 3))) * sum(
            ((x - mean) / std) ** 4 for x in numbers
        ) - (3 * (n - 1) ** 2 / ((n - 2) * (n - 3)))
    else:
        kurtosis = 0.0

    result = {
        "column": columnName,
        "count": n,
        "mean": mean,
        "median": median,
        "modes": modes,
        "mode_frequency": modeFreq,
        "min": minVal,
        "max": maxVal,
        "q1": q1,
        "q2": q2,
        "q3": q3,
        "iqr": iqr,
        "mad_mean": madMean,
        "mad_median": madMedian,
        "variance": variance,
        "std": std,
        "skewness": skewness,
        "kurtosis": kurtosis,
    }
    logger.info(f"Статистика по '{columnName}': n={n}, mean={mean:.2f}, std={std:.2f}")
    return result

# формирование статистики для .txt
def formatStatistics(result):
    lines = []
    lines.append("=" * 60)
    lines.append(f"СТАТИСТИКА ПО СТОЛБЦУ: {result['column']}")
    lines.append("=" * 60)
    lines.append(f"Количество элементов:                {result['count']}")
    modesStr = ", ".join(f"{m:g}" for m in result["modes"])
    lines.append(f"Мода:                                {modesStr} (частота: {result['mode_frequency']})")
    lines.append(f"Медиана:                             {result['median']:.6g}")
    lines.append(f"Среднее:                             {result['mean']:.6g}")
    lines.append(f"Минимум:                             {result['min']:.6g}")
    lines.append(f"Q1 (0.25):                           {result['q1']:.6g}")
    lines.append(f"Q2 (медиана):                        {result['q2']:.6g}")
    lines.append(f"Q3 (0.75):                           {result['q3']:.6g}")
    lines.append(f"IQR (Q3 - Q1):                       {result['iqr']:.6g}")
    lines.append(f"Максимум:                            {result['max']:.6g}")
    lines.append(f"Среднее абсолютное отклонение:       {result['mad_mean']:.6g}")
    lines.append(f"Медианное абсолютное отклонение:     {result['mad_median']:.6g}")
    lines.append(f"Дисперсия (выборочная):              {result['variance']:.6g}")
    lines.append(f"СКО (стандартное отклонение):        {result['std']:.6g}")
    lines.append(f"Асимметрия:                          {result['skewness']:.6g}")
    lines.append(f"Эксцесс:                             {result['kurtosis']:.6g}")
    lines.append("")
    return "\n".join(lines)

def printStatistics(result):
    print(formatStatistics(result))