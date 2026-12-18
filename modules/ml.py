import time
import math
import numpy as np
import matplotlib.pyplot as plt
from sklearn.model_selection import train_test_split
from sklearn.linear_model import LinearRegression
from sklearn.ensemble import GradientBoostingRegressor, RandomForestRegressor
from sklearn.svm import SVR
from sklearn.tree import DecisionTreeRegressor
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from modules.dataAnalyzer import getColumnValues, isMissing, parseNumber
from modules.logger import logger

SEED = 42

# строит матрицу X (признаки) и вектор y (цель)
def _extractNumericMatrix(data, featureCols, targetCol):
    X, y = [], []
    for row in data:
        target = row.get(targetCol)
        if isMissing(target):
            continue
        yVal = parseNumber(target)
        if yVal is None:
            continue
        features = []
        ok = True
        for col in featureCols:
            v = row.get(col)
            if isMissing(v):
                ok = False
                break
            num = parseNumber(v)
            if num is None:
                ok = False
                break
            features.append(num)
        if not ok:
            continue
        X.append(features)
        y.append(yVal)
    return np.array(X, dtype=float), np.array(y, dtype=float), len(y)

# MAPE: mean(|(yTrue - yPred) / yTrue|) * 100
def _mape(yTrue, yPred):
    mask = yTrue != 0
    if not np.any(mask):
        return None
    return float(np.mean(np.abs((yTrue[mask] - yPred[mask]) / yTrue[mask])) * 100)

# sMAPE: mean(2*|yTrue - yPred| / (|yTrue| + |yPred|)) * 100
def _smape(yTrue, yPred):
    denom = np.abs(yTrue) + np.abs(yPred)
    mask = denom != 0
    if not np.any(mask):
        return None
    return float(np.mean(2.0 * np.abs(yTrue[mask] - yPred[mask]) / denom[mask]) * 100)

def _computeMetrics(yTrue, yPred):
    mae = float(mean_absolute_error(yTrue, yPred))
    rmse = float(math.sqrt(mean_squared_error(yTrue, yPred)))
    r2 = float(r2_score(yTrue, yPred))
    mape = _mape(yTrue, yPred)
    smape = _smape(yTrue, yPred)
    return {"MAE": mae, "RMSE": rmse, "MAPE": mape, "sMAPE": smape, "R2": r2}

# возвращает список (name, model) — 5 алгоритмов
def _getModels():
    return [
        ("Linear Regression", LinearRegression()),
        ("Gradient Boosting", GradientBoostingRegressor(random_state=SEED)),
        ("SVR", make_pipeline(StandardScaler(), SVR())),
        ("Random Forest", RandomForestRegressor(random_state=SEED, n_estimators=100)),
        ("Decision Tree", DecisionTreeRegressor(random_state=SEED)),
    ]

# обучает 5 моделей
def trainAndEvaluate(data, featureCols, targetCol, testSize=0.2):
    X, y, n = _extractNumericMatrix(data, featureCols, targetCol)
    if n < 10:
        raise ValueError(f"Недостаточно данных для ML: {n} строк (нужно ≥10).")

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=testSize, random_state=SEED
    )
    logger.info(
        f"ML: target='{targetCol}', features={featureCols}, "
        f"n={n}, train={len(X_train)}, test={len(X_test)}"
    )

    results = []
    for name, model in _getModels():
        t0 = time.perf_counter()
        model.fit(X_train, y_train)
        trainTime = time.perf_counter() - t0

        yPred = model.predict(X_test)
        metrics = _computeMetrics(y_test, yPred)

        results.append({
            "name": name,
            "model": model,
            "params": model.get_params() if hasattr(model, "get_params") else {},
            "train_time": trainTime,
            "metrics": metrics,
            "y_test": y_test,
            "y_pred": yPred,
        })
        logger.info(
            f"ML '{name}': time={trainTime:.4f}s, "
            f"MAE={metrics['MAE']:.4f}, RMSE={metrics['RMSE']:.4f}, "
            f"R2={metrics['R2']:.4f}"
        )
    return results

# форматирует сравнительную таблицу в строку для .txt
def formatComparisonTable(results):
    lines = []
    lines.append("=" * 100)
    lines.append("СРАВНИТЕЛЬНАЯ ТАБЛИЦА МОДЕЛЕЙ")
    lines.append("=" * 100)
    lines.append(
        f"{'Модель':20s} {'Время (с)':>10s} {'MAE':>12s} {'RMSE':>12s} "
        f"{'MAPE %':>10s} {'sMAPE %':>10s} {'R²':>10s}"
    )
    lines.append("-" * 100)
    for r in results:
        m = r["metrics"]
        mape = f"{m['MAPE']:.2f}" if m["MAPE"] is not None else "—"
        smape = f"{m['sMAPE']:.2f}" if m["sMAPE"] is not None else "—"
        lines.append(
            f"{r['name']:20s} {r['train_time']:10.4f} {m['MAE']:12.4f} "
            f"{m['RMSE']:12.4f} {mape:>10s} {smape:>10s} {m['R2']:10.4f}"
        )
    lines.append("-" * 100)
    lines.append("")
    lines.append("Параметры моделей:")
    for r in results:
        lines.append(f"\n{r['name']}:")
        for k, v in r["params"].items():
            lines.append(f"  {k} = {v}")
    lines.append("")
    return "\n".join(lines)


def printComparisonTable(results):
    print(formatComparisonTable(results))

# график предсказания vs фактические для каждой модели (сетка)
def plotPredictions(results, targetCol):
    n = len(results)
    cols = 2
    rows = (n + cols - 1) // cols
    fig, axes = plt.subplots(rows, cols, figsize=(14, 5 * rows))
    axes = axes.flatten() if n > 1 else [axes]

    for ax, r in zip(axes, results):
        yTrue = r["y_test"]
        yPred = r["y_pred"]
        ax.scatter(yTrue, yPred, alpha=0.5, color="steelblue", edgecolors="black")
        lo = min(yTrue.min(), yPred.min())
        hi = max(yTrue.max(), yPred.max())
        ax.plot([lo, hi], [lo, hi], "r--", label="Идеальное совпадение")
        ax.set_title(f"{r['name']}\nR² = {r['metrics']['R2']:.4f}")
        ax.set_xlabel(f"Фактические {targetCol}")
        ax.set_ylabel("Предсказанные")
        ax.legend(fontsize=8)
        ax.grid(True, alpha=0.3)

    for ax in axes[len(results):]:
        ax.axis("off")

    plt.tight_layout()
    plt.subplots_adjust(hspace=0.5)
    plt.show()

# график остатков (yTrue - yPred) для каждой модели
def plotResiduals(results, targetCol):
    n = len(results)
    cols = 2
    rows = (n + cols - 1) // cols
    fig, axes = plt.subplots(rows, cols, figsize=(14, 5 * rows))
    axes = axes.flatten() if n > 1 else [axes]

    for ax, r in zip(axes, results):
        residuals = r["y_test"] - r["y_pred"]
        ax.scatter(r["y_pred"], residuals, alpha=0.5, color="darkorange", edgecolors="black")
        ax.axhline(0, color="red", linestyle="--")
        ax.set_title(f"{r['name']}\nОстатки")
        ax.set_xlabel("Предсказанные")
        ax.set_ylabel("Остатки (y_true − y_pred)")
        ax.grid(True, alpha=0.3)

    for ax in axes[len(results):]:
        ax.axis("off")

    plt.tight_layout()
    plt.subplots_adjust(hspace=0.5)
    plt.show()