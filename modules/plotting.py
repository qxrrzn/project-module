import math
import matplotlib.pyplot as plt
from modules.dataAnalyzer import getColumnValues, isMissing, parseNumber
from modules.metrics import computeStatistics
from modules.logger import logger

# получение числовых значений столбца (без пропусков и нечисловых данных)
def _extractNumbers(data, columnName):
    values = getColumnValues(data, columnName)
    numbers = []
    for v in values:
        if isMissing(v):
            continue
        num = parseNumber(v)
        if num is not None:
            numbers.append(num)
    return numbers

# гауссово ядро: K(x) = (1/(n*h*sqrt(2π))) * Σ exp(-((x-xi)/h)²/2)
def _kde(values, bandwidth, gridSize=200):
    n = len(values)
    minVal, maxVal = min(values), max(values)
    if minVal == maxVal:
        return [minVal], [1.0]

    lo = minVal - 3 * bandwidth
    hi = maxVal + 3 * bandwidth
    step = (hi - lo) / (gridSize - 1)
    grid = [lo + i * step for i in range(gridSize)]
    density = []
    for x in grid:
        s = 0.0
        for xi in values:
            z = (x - xi) / bandwidth
            s += math.exp(-0.5 * z * z)
        density.append(s / (n * bandwidth * math.sqrt(2 * math.pi)))
    return grid, density

# правило Сильвермана: h = 1.06 * std * n^(-1/5)
def _silvermanBandwidth(values):
    n = len(values)
    if n < 2:
        return 1.0
    mean = sum(values) / n
    variance = sum((x - mean) ** 2 for x in values) / (n - 1)
    std = math.sqrt(variance)
    if std == 0:
        return 1.0
    return 1.06 * std * (n ** (-0.2))

# диаграмма плотности с отметками mean, median, mode
def plotDensity(data, columnName, bandwidth=None):
    numbers = _extractNumbers(data, columnName)
    if len(numbers) < 2:
        raise ValueError(f"Столбец '{columnName}' содержит меньше 2 числовых значений.")

    if bandwidth is None:
        bandwidth = _silvermanBandwidth(numbers)
    if bandwidth <= 0:
        raise ValueError("bandwidth должен быть > 0.")

    grid, density = _kde(numbers, bandwidth)
    stats = computeStatistics(data, columnName)

    fig, ax = plt.subplots(figsize=(10, 6))
    ax.plot(grid, density, color="blue", label="Плотность (KDE)")

    mean = stats["mean"]
    median = stats["median"]
    mode = stats["modes"][0]

    ax.axvline(mean, color="red", linestyle="--", label=f"Среднее = {mean:.2f}")
    ax.axvline(median, color="green", linestyle="--", label=f"Медиана = {median:.2f}")
    ax.axvline(mode, color="orange", linestyle=":", label=f"Мода = {mode:.2f}")

    ax.set_title(f"Диаграмма плотности: {columnName} (bandwidth={bandwidth:.4f})")
    ax.set_xlabel(columnName)
    ax.set_ylabel("Плотность")
    ax.legend()
    ax.grid(True, alpha=0.3)

    logger.info(f"Построена диаграмма плотности: {columnName}, bandwidth={bandwidth:.4f}")
    plt.show()

# гистограмма
def plotHistogram(data, columnName, bins=30):
    numbers = _extractNumbers(data, columnName)
    if not numbers:
        raise ValueError(f"Столбец '{columnName}' не содержит числовых значений.")

    fig, ax = plt.subplots(figsize=(10, 6))
    ax.hist(numbers, bins=bins, color="steelblue", edgecolor="black", alpha=0.7)
    ax.set_title(f"Гистограмма: {columnName} (bins={bins})")
    ax.set_xlabel(columnName)
    ax.set_ylabel("Частота")
    ax.grid(True, alpha=0.3)

    logger.info(f"Построена гистограмма: {columnName}, bins={bins}")
    plt.show()

# диаграмма размаха на основе IQR (boxplot с усами Q1−1.5·IQR, Q3+1.5·IQR)
def plotBoxIQR(data, columnName):
    numbers = _extractNumbers(data, columnName)
    if not numbers:
        raise ValueError(f"Столбец '{columnName}' не содержит числовых значений.")

    stats = computeStatistics(data, columnName)
    q1, q3, iqr = stats["q1"], stats["q3"], stats["iqr"]
    lowWhisker = q1 - 1.5 * iqr
    highWhisker = q3 + 1.5 * iqr

    fig, ax = plt.subplots(figsize=(8, 6))
    ax.boxplot(numbers, vert=True, patch_artist=True,
               boxprops=dict(facecolor="lightblue"),
               medianprops=dict(color="red"),
               whiskerprops=dict(color="black"),
               capprops=dict(color="black"))

    ax.axhline(q1, color="green", linestyle="--", label=f"Q1 = {q1:.2f}")
    ax.axhline(stats["q2"], color="red", linestyle="-", label=f"Q2 (медиана) = {stats['q2']:.2f}")
    ax.axhline(q3, color="green", linestyle="--", label=f"Q3 = {q3:.2f}")
    ax.axhline(lowWhisker, color="orange", linestyle=":", label=f"Q1 − 1.5·IQR = {lowWhisker:.2f}")
    ax.axhline(highWhisker, color="orange", linestyle=":", label=f"Q3 + 1.5·IQR = {highWhisker:.2f}")

    ax.set_title(f"Boxplot (IQR): {columnName}")
    ax.set_ylabel(columnName)
    ax.legend(loc="best", fontsize=8)
    ax.grid(True, alpha=0.3)

    logger.info(f"Построен boxplot (IQR): {columnName}")
    plt.show()

# диаграмма размаха на основе mean +- std
def plotBoxMeanStd(data, columnName):
    numbers = _extractNumbers(data, columnName)
    if not numbers:
        raise ValueError(f"Столбец '{columnName}' не содержит числовых значений.")

    stats = computeStatistics(data, columnName)
    mean, std = stats["mean"], stats["std"]

    fig, ax = plt.subplots(figsize=(8, 6))
    ax.boxplot(numbers, vert=True, patch_artist=True,
               boxprops=dict(facecolor="lightyellow"),
               medianprops=dict(color="red"))

    ax.axhline(mean, color="blue", linestyle="-", label=f"Среднее = {mean:.2f}")
    ax.axhline(mean + std, color="purple", linestyle="--", label=f"Mean + Std = {mean + std:.2f}")
    ax.axhline(mean - std, color="purple", linestyle="--", label=f"Mean − Std = {mean - std:.2f}")
    ax.axhline(mean + 2 * std, color="orange", linestyle=":", label=f"Mean + 2·Std = {mean + 2 * std:.2f}")
    ax.axhline(mean - 2 * std, color="orange", linestyle=":", label=f"Mean − 2·Std = {mean - 2 * std:.2f}")

    ax.set_title(f"Boxplot (mean ± std): {columnName}")
    ax.set_ylabel(columnName)
    ax.legend(loc="best", fontsize=8)
    ax.grid(True, alpha=0.3)

    logger.info(f"Построен boxplot (mean ± std): {columnName}")
    plt.show()

# диаграмма рассеяния по двум числовым столбцам
def plotScatter(data, col1, col2):
    v1 = getColumnValues(data, col1)
    v2 = getColumnValues(data, col2)
    xs, ys = [], []
    for a, b in zip(v1, v2):
        if isMissing(a) or isMissing(b):
            continue
        na = parseNumber(a)
        nb = parseNumber(b)
        if na is not None and nb is not None:
            xs.append(na)
            ys.append(nb)

    if len(xs) < 2:
        raise ValueError(f"Недостаточно пар значений для '{col1}' и '{col2}'.")

    fig, ax = plt.subplots(figsize=(10, 6))
    ax.scatter(xs, ys, alpha=0.5, color="steelblue", edgecolors="black")
    ax.set_title(f"Диаграмма рассеяния: {col1} ↔ {col2}")
    ax.set_xlabel(col1)
    ax.set_ylabel(col2)
    ax.grid(True, alpha=0.3)

    logger.info(f"Построена диаграмма рассеяния: {col1} ↔ {col2}")
    plt.show()