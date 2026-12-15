import os
from modules.dataLoader import readCsv
from modules.dataAnalyzer import generateReport, printReport
from modules.dataCleaner import normalizeValues, removeDuplicates, convertDataTypes, validateColumns
from modules.logger import logger

DATA_FILES = [
    "automobile_dataset.csv",
    "customer_dataset.csv",
    "HR_dataset.csv",
    "IMDB_dataset.csv",
    "sales_dataset.csv",
]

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


def main():
    dataDir = "data"

    if not os.path.isdir(dataDir):
        print(f"Ошибка: папка '{dataDir}' не найдена.")
        return

    found = 0
    for fileName in DATA_FILES:
        filePath = os.path.join(dataDir, fileName)
        if not os.path.isfile(filePath):
            logger.warning(f"Файл не найден, пропущен: {fileName}")
            continue

        found += 1
        try:
            processFile(filePath)
        except (FileNotFoundError, PermissionError, ValueError) as error:
            logger.error(f"Ошибка при обработке {fileName}: {error}")
        except Exception as error:
            logger.error(f"Неожиданная ошибка при обработке {fileName}: {error}")

    if found == 0:
        print(f"В папке '{dataDir}' не найдено ни одного из ожидаемых файлов:")
        for fileName in DATA_FILES:
            print(f"  - {fileName}")
    else:
        logger.info(f"Обработано файлов: {found} из {len(DATA_FILES)}")


if __name__ == "__main__":
    main()