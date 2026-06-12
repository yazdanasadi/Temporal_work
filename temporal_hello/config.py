from __future__ import annotations

import logging
import os

from temporalio.client import Client

DEFAULT_TEMPORAL_ADDRESS = "localhost:7233"
LOGGER_NAME = "temporal_hello"


def configure_logging() -> None:
    logging.basicConfig(
        level=os.getenv("LOG_LEVEL", "INFO").upper(),
        format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
        datefmt="%H:%M:%S",
    )


def get_logger(name: str) -> logging.Logger:
    return logging.getLogger(f"{LOGGER_NAME}.{name}")


async def connect_client() -> Client:
    address = os.getenv("TEMPORAL_ADDRESS", DEFAULT_TEMPORAL_ADDRESS)
    get_logger("client").info("Connecting to Temporal at %s", address)
    client = await Client.connect(address)
    get_logger("client").info("Connected to Temporal")
    return client
