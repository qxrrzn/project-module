import os
from modules.dataLoader import readCsv
from modules.dataAnalyzer import generateReport, printReport
from modules.dataCleaner import normalizeValues, removeDuplicates, convertDataTypes, validateColumns
from modules.logger import logger
from modules.metrics import computeStatistics, printStatistics, formatStatistics

DATA_FILES = [
    "automobile_dataset.csv",
    "customer_dataset.csv",
    "HR_dataset.csv",
    "IMDB_dataset.csv",
    "sales_dataset.csv",
    "jobs_dataset.csv",
]

REPORTS_DIR = "reports"

# обработка файла: загрузка, отчет до очистки, очистка, преобразование типов, снова отчет
def processFile(filePath):
    logger.info("=" * 70)
    logger.info(f"ОБРАБОТКА ФАЙЛА: {os.path.basename(filePath)}")
    logger.info("=" * 70)

    data, columns, skippedRows = readCsv(filePath)
    columns = validateColumns(columns)

    print(f"\n{'=' * 70}")
    print(f"ФАЙЛ: {os.path.basename(filePath)}")
    print(f"{'=' * 70}")
    print(f"Загружено строк:      {len(data)}")
    print(f"Пропущено битых:      {skippedRows}")
    print(f"Столбцов:             {len(columns)}")

    report = generateReport(data, columns)
    printReport(report, len(data))

    data = normalizeValues(data)
    data, removedCount = removeDuplicates(data)
    print(f"\nУдалено дубликатов:   {removedCount}")
    print(f"Осталось строк:       {len(data)}")

    data, errorCount, columnTypes = convertDataTypes(data, columns)
    print(f"Ошибок преобразования: {errorCount}")

    print("\nТипы столбцов после преобразования:")
    for col in columns:
        print(f"  {col}: {columnTypes.get(col, '?')}")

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

# меню действий по выбранному файлу
def fileMenu(fileName):
    while True:
        print(f"\n{'=' * 60}")
        print(f"ФАЙЛ: {fileName}")
        print(f"{'=' * 60}")
        print("  1. Отчёт по файлу (п. 2)")
        print("  2. Статистика по столбцу (п. 6)")
        print("  0. Назад к выбору файла")

        choice = input("\nВаш выбор: ").strip()
        if choice == "0":
            return
        if choice not in {"1", "2"}:
            print("Некорректный ввод.")
            continue

        try:
            data, columns, columnTypes = processFile(os.path.join("data", fileName))
        except (FileNotFoundError, PermissionError, ValueError) as error:
            print(f"Ошибка загрузки: {error}")
            logger.error(f"Ошибка загрузки {fileName}: {error}")
            continue

        if choice == "1":
            # отчёт уже напечатан в processFile
            fileNameOut = input("\nИмя для сохранения отчёта (без расширения, Enter — не сохранять): ").strip()
            if fileNameOut:
                if not fileNameOut.endswith(".txt"):
                    fileNameOut += ".txt"
                os.makedirs(REPORTS_DIR, exist_ok=True)
                path = os.path.join(REPORTS_DIR, fileNameOut)
                with open(path, "w", encoding="utf-8") as f:
                    from modules.dataAnalyzer import formatReport
                    report = generateReport(data, columns)
                    f.write(formatReport(report, len(data)))
                print(f"Отчёт сохранён: {path}")
        elif choice == "2":
            actionStatistics(data, columns, columnTypes)


def main():
    dataDir = "data"

    if not os.path.isdir(dataDir):
        print(f"Ошибка: папка '{dataDir}' не найдена.")
        return

    while True:
        print("\n" + "=" * 60)
        print("АНАЛИЗАТОР ДАННЫХ — ГЛАВНОЕ МЕНЮ")
        print("=" * 60)
        print("Доступные файлы:")
        for i, f in enumerate(DATA_FILES, start=1):
            print(f"  {i}. {f}")
        print("  0. Выход")

        raw = input("\nВыберите файл: ").strip()
        if raw == "0":
            logger.info("Выход из программы")
            print("До свидания!")
            return
        if raw.isdigit():
            idx = int(raw)
            if 1 <= idx <= len(DATA_FILES):
                fileMenu(DATA_FILES[idx - 1])
                continue
        print("Некорректный ввод. Введите номер файла или 0.")

if __name__ == "__main__":
    main()