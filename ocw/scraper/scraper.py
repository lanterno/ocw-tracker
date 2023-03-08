import http

import requests
import pika
import json
import logging

from pathlib import Path

from ocw.scraper.messaging import messaging_connection

logging.basicConfig(level=logging.DEBUG, handlers=[logging.StreamHandler()])
logger = logging.getLogger(__name__)

CURRENT_DIR = Path(__file__).resolve().parent


def check_latest_courses():
    """
    Issues a query request to OCW API and retrieves a list of 10 most recent courses

    Each course is then send to the messaging broker
    """
    with open(f"{CURRENT_DIR}/course_query.json") as f:
        query = json.loads(f.read())
    response = requests.post(
        "https://open.mit.edu/api/v0/search/",
        json=query
    )

    if response.status_code != http.HTTPStatus.OK:
        logger.error("[Scraper] API call to OCW failed!")
        return

    courses = response.json()["hits"]["hits"]
    logger.info(f"[Scraper] Scraping got {len(courses)} courses")

    for course in courses:
        course_data = course["_source"]
        logger.info(f"Sending Course with Number: {course_data['coursenum']}")
        messaging_connection.send_message(course_data)

