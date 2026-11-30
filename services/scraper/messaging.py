"""
This module handles connections to the RabbitMQ messaging broker
two main functions:
- setting up the connection
- sending a message
"""
import json
import logging

import pika

# otherwise pika prints too much information
logging.getLogger("pika").setLevel(logging.WARNING)


class MessagingConnection:
    def __init__(self):
        self.connection = None
        self.channel = None

    def connect(self):
        # ToDo: replace localhost with an environment variable
        self.connection = pika.BlockingConnection(pika.ConnectionParameters('rabbitmq'))
        channel = self.connection.channel()
        # durable, because RabbitMQ 4 refuses transient non-exclusive queues
        channel.queue_declare(queue='courses', durable=True)
        self.channel = channel

    def send_message(self, message: dict):
        if isinstance(message, dict):
            message = json.dumps(message)

        self.channel.basic_publish(
            exchange='',
            routing_key='courses',
            body=message
        )

    def disconnect(self):
        self.connection.close()


messaging_connection = MessagingConnection()
