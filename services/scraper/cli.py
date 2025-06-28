"""
This module uses python's builtin package argparse to implement
 a CLI command for running the scraper

How to run:
$    python -m services.scraper
"""

import logging
import argparse

from datetime import datetime

from services.scraper.messaging import messaging_connection
from services.scraper.scraper import check_latest_courses

logging.basicConfig(level=logging.INFO, handlers=[logging.StreamHandler()])
logger = logging.getLogger(__name__)


def pull_latest_courses():
    start_time = datetime.now()
    logger.info(
        f"Starting sync operation at {start_time.strftime('%l:%M%p %Z on %b %d, %Y')}"
    )
    check_latest_courses()
    end_time = datetime.now()
    duration = end_time - start_time
    logger.info(
        f"Sync operation completed at {start_time.strftime('%l:%M%p %Z on %b %d, %Y')}"
    )
    logger.info(f"Total time: {duration}")


def main():
    parser = argparse.ArgumentParser(description="")
    parser.set_defaults(handler=pull_latest_courses)
    namespace = parser.parse_args()

    messaging_connection.connect()
    namespace.handler()
    messaging_connection.disconnect()
