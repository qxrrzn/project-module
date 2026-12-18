import logging
import os

class Logger:
    def __init__(self, logDir="logs", logFile="app.log"):
        os.makedirs(logDir, exist_ok=True)
        self.logPath = os.path.join(logDir, logFile)

        self.logger = logging.getLogger("dataAnalyzer")
        self.logger.setLevel(logging.INFO)
        self.logger.handlers.clear()

        formatter = logging.Formatter(
            "%(asctime)s | %(levelname)-8s | %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S"
        )

        consoleHandler = logging.StreamHandler()
        consoleHandler.setLevel(logging.WARNING)
        consoleHandler.setFormatter(formatter)
        self.logger.addHandler(consoleHandler)

        fileHandler = logging.FileHandler(self.logPath, encoding="utf-8")
        fileHandler.setLevel(logging.INFO)
        fileHandler.setFormatter(formatter)
        self.logger.addHandler(fileHandler)

    def info(self, message):
        self.logger.info(message)

    def warning(self, message):
        self.logger.warning(message)

    def error(self, message):
        self.logger.error(message)

    def debug(self, message):
        self.logger.debug(message)

logger = Logger()