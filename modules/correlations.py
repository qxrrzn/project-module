import math
from modules.dataAnalyzer import getColumnValues, isMissing
from modules.logger import logger

# достаёт пары (x, y), где оба значения числовые и не пропуск
def _extractPairs(data, col1, col2):
    v1 = getColumnValues(data, col1)
    v2 = getColumnValues(data, col2)
    pairs = []
    for a, b in zip(v1, v2):
        if isMissing(a) or isMissing(b):
            continue
        try:
            pairs.append((float(a), float(b)))
        except (ValueError, TypeError):
            continue
    return pairs

# присваивает ранги (1-based), учитывая связи (средний ранг)
def _ranks(values):
    n = len(values)
    order = sorted(range(n), key=lambda i: values[i])
    ranks = [0.0] * n
    i = 0
    while i < n:
        j = i
        while j + 1 < n and values[order[j + 1]] == values[order[i]]:
            j += 1
        avgRank = (i + j) / 2.0 + 1.0
        for k in range(i, j + 1):
            ranks[order[k]] = avgRank
        i = j + 1
    return ranks

# коэффициент корреляции Пирсона
def pearson(xs, ys):
    n = len(xs)
    if n < 2:
        return None
    mx = sum(xs) / n
    my = sum(ys) / n
    num = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    dx = math.sqrt(sum((x - mx) ** 2 for x in xs))
    dy = math.sqrt(sum((y - my) ** 2 for y in ys))
    if dx == 0 or dy == 0:
        return None
    return num / (dx * dy)

# коэффициент корреляции Спирмена (через ранги)
def spearman(xs, ys):
    if len(xs) < 2:
        return None
    rx = _ranks(xs)
    ry = _ranks(ys)
    return pearson(rx, ry)

# коэффициент корреляции Кендалла (тау-b)
def kendall(xs, ys):
    n = len(xs)
    if n < 2:
        return None
    concordant = 0
    discordant = 0
    for i in range(n):
        for j in range(i + 1, n):
            dx = xs[i] - xs[j]
            dy = ys[i] - ys[j]
            if dx == 0 or dy == 0:
                continue
            if (dx > 0 and dy > 0) or (dx < 0 and dy < 0):
                concordant += 1
            else:
                discordant += 1
    total = n * (n - 1) / 2
    if total == 0:
        return None
    return (concordant - discordant) / total

# считает все три корреляции по двум столбцам
def computeCorrelations(data, col1, col2):
    pairs = _extractPairs(data, col1, col2)
    n = len(pairs)
    if n < 2:
        raise ValueError(f"Недостаточно пар значений для '{col1}' и '{col2}'.")

    xs = [p[0] for p in pairs]
    ys = [p[1] for p in pairs]

    result = {
        "column1": col1,
        "column2": col2,
        "n": n,
        "pearson": pearson(xs, ys),
        "spearman": spearman(xs, ys),
        "kendall": kendall(xs, ys),
    }
    logger.info(
        f"Корреляции {col1}–{col2}: n={n}, "
        f"Pearson={result['pearson']}, Spearman={result['spearman']}, Kendall={result['kendall']}"
    )
    return result

# форматирует результат в строку для .txt
def formatCorrelations(result):
    lines = []
    lines.append("=" * 60)
    lines.append(f"КОРРЕЛЯЦИИ: {result['column1']}  ↔  {result['column2']}")
    lines.append("=" * 60)
    lines.append(f"Количество пар:      {result['n']}")
    for key, label in [("pearson", "Пирсон"), ("spearman", "Спирмен"), ("kendall", "Кендалл")]:
        val = result[key]
        lines.append(f"{label:20s} {val:.6f}" if val is not None else f"{label:20s} неприменимо")
    lines.append("")
    return "\n".join(lines)

# печатает результат в консоль
def printCorrelations(result):
    print(formatCorrelations(result))