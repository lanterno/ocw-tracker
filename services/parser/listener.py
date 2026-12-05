"""
This module uses python's builtin package argparse to implement
 a CLI command for running the scraper

How to run:
$    python -m services.parser
"""

import json
import logging
import argparse
import time

import pika

from services.parser.course_parser import parse_course
from services.parser.database import create_tables, get_db_session

logging.basicConfig(level=logging.INFO, handlers=[logging.StreamHandler()])
logger = logging.getLogger(__name__)

# The parser is the only writer, so it owns making the tables on a fresh database.
create_tables()
session = get_db_session()


def handle_message(ch, method, properties, body):
    course_data = json.loads(body)
    logger.info("We got a new message")
    try:
        parse_course(session, course_data)
    except Exception:
        # Without the rollback one failed insert left the shared session in
        # PendingRollbackError and every later course failed with it.
        session.rollback()
        logger.exception(f"Failed to parse course data -> {course_data}")


def message_listener():
    # wait 10 seconds for rabbitMQ to load
    # ToDo: add fancy retry mechanism
    logger.info("Waiting 10 seconds before initialization connection to RabbitMQ")
    time.sleep(10)
    connection = pika.BlockingConnection(pika.ConnectionParameters("rabbitmq"))
    channel = connection.channel()
    # durable, because RabbitMQ 4 refuses transient non-exclusive queues
    channel.queue_declare(queue="courses", durable=True)
    channel.basic_consume(
        queue="courses", auto_ack=True, on_message_callback=handle_message
    )
    channel.start_consuming()


def main():
    parser = argparse.ArgumentParser(description="")
    parser.set_defaults(handler=message_listener)
    namespace = parser.parse_args()
    namespace.handler()
