"""
Application Logger
"""

import logging


def setup_logger():

    logger = logging.getLogger("RAG")

    logger.setLevel(logging.INFO)

    formatter = logging.Formatter(

        "%(asctime)s | %(levelname)s | %(message)s"

    )

    console = logging.StreamHandler()

    console.setFormatter(formatter)

    logger.addHandler(console)

    file_handler = logging.FileHandler(

        "rag.log",

        encoding="utf-8"

    )

    file_handler.setFormatter(formatter)

    logger.addHandler(file_handler)

    return logger


logger = setup_logger()