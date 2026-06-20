import os
import logging

# Centralized logging setup
BaseDir = os.path.dirname(os.path.abspath(__file__))
LogFilePath = os.path.join(BaseDir, "crazyhorses.log")

# Configure root logger
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] [%(name)s] %(message)s",
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler(LogFilePath, encoding="utf-8")
    ]
)

def get_logger(name):
    return logging.getLogger(name)
