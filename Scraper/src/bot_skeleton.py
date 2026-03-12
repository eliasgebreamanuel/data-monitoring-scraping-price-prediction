"""
Base class for all scraper bots. Subclasses implement execute() and use start/stop/schedule.
"""

import logging
from abc import ABC, abstractmethod
from typing import Any

logger = logging.getLogger(__name__)


class BotSkeleton(ABC):
    """
    Reusable bot skeleton. Standardizes start, stop, schedule, and execute.
    Concrete bots inherit and implement execute().
    """

    def __init__(self) -> None:
        self._running = False

    def start(self) -> None:
        """One-time setup before running (e.g. load config, init resources)."""
        if self._running:
            logger.warning("Bot already started, skipping start()")
            return
        self._running = True
        logger.info("Bot started: %s", self.__class__.__name__)

    def stop(self) -> None:
        """Teardown after running (e.g. release resources)."""
        if not self._running:
            logger.warning("Bot not running, skipping stop()")
            return
        self._running = False
        logger.info("Bot stopped: %s", self.__class__.__name__)

    def schedule(self) -> dict[str, Any]:
        """
        When to run. Returns a small dict describing schedule (e.g. cron or run_once).
        Subclasses may override to add supplier-specific schedule.
        """
        return {"mode": "run_once", "description": "Execute once per invocation"}

    @abstractmethod
    def execute(self) -> list[Any]:
        """
        Perform the scrape. Returns a list of product-like items (e.g. Product instances).
        Must be implemented by each bot.
        """
        pass

    @property
    def is_running(self) -> bool:
        """True if start() was called and stop() was not."""
        return self._running
