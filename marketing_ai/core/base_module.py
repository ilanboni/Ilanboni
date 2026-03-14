"""
Classe base per tutti i moduli del sistema.
Ogni modulo eredita da BaseModule e ottiene: logger, event_bus, db, config.
"""
import logging
from abc import ABC, abstractmethod
from typing import Any, Dict, Optional
from datetime import datetime


class BaseModule(ABC):
    """
    Classe base per tutti i moduli.
    Garantisce interfaccia uniforme, logging strutturato, event publishing.
    """

    def __init__(self, db, event_bus, settings):
        self.db = db
        self.event_bus = event_bus
        self.settings = settings
        self.logger = logging.getLogger(self.__class__.__name__)
        self._initialized = False

    async def initialize(self) -> None:
        """Setup del modulo (connessioni, warmup, ecc.). Override se necessario."""
        self._initialized = True
        self.logger.info(f"Module {self.__class__.__name__} initialized")

    async def shutdown(self) -> None:
        """Cleanup del modulo. Override se necessario."""
        self.logger.info(f"Module {self.__class__.__name__} shutting down")

    def emit(self, event_type: str, payload: Dict[str, Any]) -> None:
        """Pubblica un evento sul bus interno."""
        self.event_bus.publish(event_type, {
            "module": self.__class__.__name__,
            "timestamp": datetime.utcnow().isoformat(),
            "payload": payload,
        })

    def log_execution(self, action: str, metadata: Optional[Dict] = None) -> None:
        self.logger.info(f"[{self.__class__.__name__}] {action}", extra=metadata or {})

    def log_error(self, action: str, error: Exception, metadata: Optional[Dict] = None) -> None:
        self.logger.error(
            f"[{self.__class__.__name__}] FAILED: {action} — {str(error)}",
            exc_info=True,
            extra=metadata or {}
        )
