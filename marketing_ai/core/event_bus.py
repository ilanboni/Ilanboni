"""
Event Bus interno asincrono — pub/sub tra moduli.
Disaccoppia i moduli: nessuno chiama direttamente un altro modulo.
"""
import asyncio
import logging
from collections import defaultdict
from typing import Any, Callable, Dict, List

logger = logging.getLogger(__name__)


class EventBus:
    """
    Pub/sub asincrono in-process.
    Per produzione si può sostituire con Redis Pub/Sub o pg_notify.
    """

    def __init__(self):
        self._subscribers: Dict[str, List[Callable]] = defaultdict(list)
        self._queue: asyncio.Queue = asyncio.Queue()
        self._running = False

    def subscribe(self, event_type: str, handler: Callable) -> None:
        """Registra un handler per un tipo di evento."""
        self._subscribers[event_type].append(handler)
        logger.debug(f"Subscribed {handler.__name__} to '{event_type}'")

    def publish(self, event_type: str, data: Dict[str, Any]) -> None:
        """Pubblica un evento (non bloccante)."""
        event = {"type": event_type, "data": data}
        self._queue.put_nowait(event)
        logger.debug(f"Published event: {event_type}")

    async def start(self) -> None:
        """Avvia il loop di dispatch degli eventi."""
        self._running = True
        logger.info("EventBus started")
        while self._running:
            try:
                event = await asyncio.wait_for(self._queue.get(), timeout=1.0)
                await self._dispatch(event)
            except asyncio.TimeoutError:
                continue
            except Exception as e:
                logger.error(f"EventBus dispatch error: {e}", exc_info=True)

    async def _dispatch(self, event: Dict[str, Any]) -> None:
        event_type = event["type"]
        handlers = self._subscribers.get(event_type, [])
        if not handlers:
            logger.debug(f"No handlers for event: {event_type}")
            return
        tasks = [asyncio.create_task(handler(event["data"])) for handler in handlers]
        results = await asyncio.gather(*tasks, return_exceptions=True)
        for i, result in enumerate(results):
            if isinstance(result, Exception):
                logger.error(f"Handler {handlers[i].__name__} failed: {result}", exc_info=result)

    async def stop(self) -> None:
        self._running = False
        logger.info("EventBus stopped")


# Singleton
event_bus = EventBus()
