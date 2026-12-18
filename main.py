import os
from modules.dataLoader import readCsv
from modules.dataAnalyzer import generateReport, printReport
from modules.dataCleaner import normalizeValues, removeDuplicates, convertDataTypes, validateColumns, saveCsv
from modules.logger import logger
from modules.metrics import computeStatistics, printStatistics, formatStatistics
from modules.correlations import computeCorrelations, printCorrelations, formatCorrelations
from modules.outliers import detectOutliers, printOutliers, formatOutliers, detectAllOutliers, formatAllOutliers, removeOutlierRows
from modules.plotting import plotDensity, plotHistogram, plotBoxIQR, plotBoxMeanStd, plotScatter
from modules.ml import trainAndEvaluate, printComparisonTable, formatComparisonTable, plotPredictions, plotResiduals

def listDataFiles():
    if not os.path.isdir("data"):
        return []
    return sorted(
        f for f in os.listdir("data") if f.lower().endswith(".csv")
    )

REPORTS_DIR = "reports"

# загрузка и подготовка файла (без печати отчёта)
def loadFile(filePath):
    logger.info("=" * 70)
    logger.info(f"ОБРАБОТКА ФАЙЛА: {os.path.basename(filePath)}")
    logger.info("=" * 70)

    data, columns, skippedRows = readCsv(filePath)
    columns = validateColumns(columns)

    print(f"\nФАЙЛ: {os.path.basename(filePath)}")
    print(f"Загружено строк:      {len(data)}")
    print(f"Пропущено битых:      {skippedRows}")
    print(f"Столбцов:             {len(columns)}")

    data = normalizeValues(data)
    data, removedCount = removeDuplicates(data)
    print(f"Удалено дубликатов:   {removedCount}")

    data, errorCount, columnTypes = convertDataTypes(data, columns)
    print(f"Ошибок преобразования: {errorCount}")

    return data, columns, columnTypes

# выбор из списка
def askChoice(prompt, options):
    if not options:
        print("Нет доступных вариантов.")
        return None
    print(f"\n{prompt}")
    for i, opt in enumerate(options, start=1):
        print(f"  {i}. {opt}")
    print("  0. Назад")
    while True:
        raw = input("Ваш выбор: ").strip()
        if raw == "0":
            return None
        if raw.isdigit():
            idx = int(raw)
            if 1 <= idx <= len(options):
                return options[idx - 1]
        print("Некорректный ввод. Введите номер из списка или 0.")

# выбор числового столбца
def askNumericColumn(columns, columnTypes, prompt="Выберите числовой столбец"):
    numericCols = [c for c in columns if columnTypes.get(c) == "Числовой"]
    if not numericCols:
        print("В этом файле нет числовых столбцов.")
        return None
    return askChoice(prompt, numericCols)

# статистика по выбранному столбцу
def actionStatistics(data, columns, columnTypes):
    col = askNumericColumn(columns, columnTypes, "Выберите столбец для статистики")
    if col is None:
        return

    try:
        result = computeStatistics(data, col)
    except ValueError as error:
        print(f"Ошибка: {error}")
        logger.error(f"Ошибка статистики: {error}")
        return

    printStatistics(result)

    fileName = input("\nИмя для сохранения отчёта (без расширения, Enter — не сохранять): ").strip()
    if fileName:
        if not fileName.endswith(".txt"):
            fileName += ".txt"
        os.makedirs(REPORTS_DIR, exist_ok=True)
        path = os.path.join(REPORTS_DIR, fileName)
        with open(path, "w", encoding="utf-8") as f:
            f.write(formatStatistics(result))
        print(f"Статистика сохранена: {path}")

# корреляции по двум выбранным столбцам
def actionCorrelations(data, columns, columnTypes):
    numericCols = [c for c in columns if columnTypes.get(c) == "Числовой"]
    if len(numericCols) < 2:
        print("Нужно минимум 2 числовых столбца.")
        return

    col1 = askChoice("Выберите первый столбец", numericCols)
    if col1 is None:
        return
    col2 = askChoice("Выберите второй столбец", [c for c in numericCols if c != col1])
    if col2 is None:
        return

    try:
        result = computeCorrelations(data, col1, col2)
    except ValueError as error:
        print(f"Ошибка: {error}")
        logger.error(f"Ошибка корреляций: {error}")
        return

    printCorrelations(result)

    fileName = input("\nИмя для сохранения отчёта (без расширения, Enter — не сохранять): ").strip()
    if fileName:
        if not fileName.endswith(".txt"):
            fileName += ".txt"
        os.makedirs(REPORTS_DIR, exist_ok=True)
        path = os.path.join(REPORTS_DIR, fileName)
        with open(path, "w", encoding="utf-8") as f:
            f.write(formatCorrelations(result))
        print(f"Корреляции сохранены: {path}")

# выбросы по выбранному столбцу (z-score)
def actionOutliers(data, columns, columnTypes):
    col = askNumericColumn(columns, columnTypes, "Выберите столбец для z-score")
    if col is None:
        return

    try:
        result = detectOutliers(data, col)
    except ValueError as error:
        print(f"Ошибка: {error}")
        logger.error(f"Ошибка выбросов: {error}")
        return

    printOutliers(result)

    fileName = input("\nИмя для сохранения отчёта (без расширения, Enter — не сохранять): ").strip()
    if fileName:
        if not fileName.endswith(".txt"):
            fileName += ".txt"
        os.makedirs(REPORTS_DIR, exist_ok=True)
        path = os.path.join(REPORTS_DIR, fileName)
        with open(path, "w", encoding="utf-8") as f:
            f.write(formatOutliers(result))
        print(f"Выбросы сохранены: {path}")

def actionAllOutliers(data, columns, columnTypes, fileName):
    print("\n" + "=" * 60)
    print("Z-SCORE ПО ВСЕМ ЧИСЛОВЫМ СТОЛБЦАМ")
    print("=" * 60)

    results = detectAllOutliers(data, columns, columnTypes)
    if not results:
        print("В этом файле нет числовых столбцов.")
        return None

    print(formatAllOutliers(results))

    fileNameOut = input("\nИмя для сохранения сводки (без расширения, Enter — не сохранять): ").strip()
    if fileNameOut:
        if not fileNameOut.endswith(".txt"):
            fileNameOut += ".txt"
        os.makedirs(REPORTS_DIR, exist_ok=True)
        path = os.path.join(REPORTS_DIR, fileNameOut)
        with open(path, "w", encoding="utf-8") as f:
            f.write(formatAllOutliers(results))
        print(f"Сводка сохранена: {path}")

    answer = input("\nУдалить строки с выбросами? (y/n): ").strip().lower()
    if answer in ("y", "yes", "д", "да"):
        cleaned, removed = removeOutlierRows(data, columns, columnTypes)
        print(f"Удалено строк с выбросами: {removed}")
        print(f"Осталось строк:            {len(cleaned)}")

        baseName = os.path.splitext(fileName)[0]
        cleanedFileName = f"cleaned_{baseName}.csv"
        cleanedPath = os.path.join("data", cleanedFileName)
        saveCsv(cleaned, columns, cleanedPath)
        print(f"Очищенные данные сохранены: {cleanedPath}")
        print(f"Теперь можно выбрать '{cleanedFileName}' в главном меню.")
        return cleaned
    else:
        print("Выбросы не удалены.")
        return data

def actionPlotting(data, columns, columnTypes):
    while True:
        print("\n" + "=" * 60)
        print("ДИАГРАММЫ (п. 8)")
        print("=" * 60)
        print("  1. Диаграмма плотности (с mean/median/mode, bandwidth)")
        print("  2. Гистограмма")
        print("  3. Boxplot на основе IQR")
        print("  4. Boxplot на основе mean ± std")
        print("  5. Диаграмма рассеяния (два столбца)")
        print("  0. Назад")

        choice = input("\nВаш выбор: ").strip()
        if choice == "0":
            return
        if choice not in {"1", "2", "3", "4", "5"}:
            print("Некорректный ввод.")
            continue

        if choice == "5":
            numericCols = [c for c in columns if columnTypes.get(c) == "Числовой"]
            if len(numericCols) < 2:
                print("Нужно минимум 2 числовых столбца.")
                continue
            col1 = askChoice("Выберите первый столбец", numericCols)
            if col1 is None:
                continue
            col2 = askChoice("Выберите второй столбец", [c for c in numericCols if c != col1])
            if col2 is None:
                continue
            try:
                plotScatter(data, col1, col2)
            except ValueError as error:
                print(f"Ошибка: {error}")
                logger.error(f"Ошибка scatter: {error}")
            continue

        col = askNumericColumn(columns, columnTypes, "Выберите столбец для диаграммы")
        if col is None:
            continue

        if choice == "1":
            bwRaw = input("Введите bandwidth (Enter — авто по Сильверману): ").strip()
            try:
                bw = float(bwRaw) if bwRaw else None
            except ValueError:
                print("Некорректный bandwidth, используем авто.")
                bw = None
            try:
                plotDensity(data, col, bandwidth=bw)
            except ValueError as error:
                print(f"Ошибка: {error}")
                logger.error(f"Ошибка density: {error}")
        elif choice == "2":
            binsRaw = input("Введите количество bins (Enter — 30): ").strip()
            try:
                bins = int(binsRaw) if binsRaw else 30
            except ValueError:
                print("Некорректное число bins, используем 30.")
                bins = 30
            try:
                plotHistogram(data, col, bins=bins)
            except ValueError as error:
                print(f"Ошибка: {error}")
                logger.error(f"Ошибка histogram: {error}")
        elif choice == "3":
            try:
                plotBoxIQR(data, col)
            except ValueError as error:
                print(f"Ошибка: {error}")
                logger.error(f"Ошибка boxplot IQR: {error}")
        elif choice == "4":
            try:
                plotBoxMeanStd(data, col)
            except ValueError as error:
                print(f"Ошибка: {error}")
                logger.error(f"Ошибка boxplot mean±std: {error}")

def actionML(data, columns, columnTypes):
    numericCols = [c for c in columns if columnTypes.get(c) == "Числовой"]
    if len(numericCols) < 2:
        print("Нужно минимум 2 числовых столбца (цель + признаки).")
        return

    target = askChoice("Выберите целевой столбец (что прогнозируем)", numericCols)
    if target is None:
        return

    features = [c for c in numericCols if c != target]
    print(f"\nПризнаки (авто): {features}")
    print("Можно исключить признаки (введите номера через запятую, Enter — оставить все):")
    for i, f in enumerate(features, start=1):
        print(f"  {i}. {f}")
    raw = input("Исключить: ").strip()
    if raw:
        try:
            idxs = {int(x.strip()) for x in raw.split(",") if x.strip().isdigit()}
            features = [f for i, f in enumerate(features, start=1) if i not in idxs]
        except ValueError:
            print("Некорректный ввод, оставляем все признаки.")
    if not features:
        print("Нет признаков — ML невозможен.")
        return

    try:
        results = trainAndEvaluate(data, features, target)
    except ValueError as error:
        print(f"Ошибка: {error}")
        logger.error(f"Ошибка ML: {error}")
        return

    printComparisonTable(results)

    fileNameOut = input("\nИмя для сохранения таблицы (без расширения, Enter — не сохранять): ").strip()
    if fileNameOut:
        if not fileNameOut.endswith(".txt"):
            fileNameOut += ".txt"
        os.makedirs(REPORTS_DIR, exist_ok=True)
        path = os.path.join(REPORTS_DIR, fileNameOut)
        with open(path, "w", encoding="utf-8") as f:
            f.write(formatComparisonTable(results))
        print(f"Таблица сохранена: {path}")

    ans = input("\nПоказать графики предсказаний и остатков? (y/n): ").strip().lower()
    if ans in ("y", "yes", "д", "да"):
        plotPredictions(results, target)
        plotResiduals(results, target)

# меню действий по выбранному файлу
def fileMenu(fileName):
    while True:
        print(f"\n{'=' * 60}")
        print(f"ФАЙЛ: {fileName}")
        print(f"{'=' * 60}")
        print("  1. Отчёт по файлу (п. 2)")
        print("  2. Статистика по столбцу (п. 6)")
        print("  3. Корреляции двух столбцов (п. 7)")
        print("  4. Выбросы z-score (п. 5)")
        print("  5. Z-score по всем числовым столбцам + очистка (п. 5)")
        print("  6. Диаграммы (п. 8)")
        print("  7. ML-прогноз (п. 9–11)")
        print("  0. Назад к выбору файла")

        choice = input("\nВаш выбор: ").strip()
        if choice == "0":
            return
        if choice not in {"1", "2", "3", "4", "5", "6", "7"}:
            print("Некорректный ввод.")
            continue

        try:
            data, columns, columnTypes = loadFile(os.path.join("data", fileName))
        except (FileNotFoundError, PermissionError, ValueError) as error:
            print(f"Ошибка загрузки: {error}")
            logger.error(f"Ошибка загрузки {fileName}: {error}")
            continue

        if choice == "1":
            report = generateReport(data, columns)
            printReport(report, len(data))
            print("\nТипы столбцов после преобразования:")
            for col in columns:
                print(f"  {col}: {columnTypes.get(col, '?')}")

            fileNameOut = input("\nИмя для сохранения отчёта (без расширения, Enter — не сохранять): ").strip()
            if fileNameOut:
                if not fileNameOut.endswith(".txt"):
                    fileNameOut += ".txt"
                os.makedirs(REPORTS_DIR, exist_ok=True)
                path = os.path.join(REPORTS_DIR, fileNameOut)
                with open(path, "w", encoding="utf-8") as f:
                    from modules.dataAnalyzer import formatReport
                    f.write(formatReport(report, len(data)))
                print(f"Отчёт сохранён: {path}")
        elif choice == "2":
            actionStatistics(data, columns, columnTypes)
        elif choice == "3":
            actionCorrelations(data, columns, columnTypes)
        elif choice == "4":
            actionOutliers(data, columns, columnTypes)
        elif choice == "5":
            actionAllOutliers(data, columns, columnTypes, fileName)
        elif choice == "6":
            actionPlotting(data, columns, columnTypes)
        elif choice == "7":
            actionML(data, columns, columnTypes)

def main():
    dataDir = "data"

    if not os.path.isdir(dataDir):
        print(f"Ошибка: папка '{dataDir}' не найдена.")
        return

    while True:
        files = listDataFiles()
        print("\n" + "=" * 60)
        print("АНАЛИЗАТОР ДАННЫХ — ГЛАВНОЕ МЕНЮ")
        print("=" * 60)
        print("Доступные файлы:")
        for i, f in enumerate(files, start=1):
            print(f"  {i}. {f}")
        print("  0. Выход")

        raw = input("\nВыберите файл: ").strip()
        if raw == "0":
            logger.info("Выход из программы")
            print("До свидания!")
            return
        if raw.isdigit():
            idx = int(raw)
            if 1 <= idx <= len(files):
                fileMenu(files[idx - 1])
                continue
        print("Некорректный ввод. Введите номер файла или 0.")

if __name__ == "__main__":
    main()