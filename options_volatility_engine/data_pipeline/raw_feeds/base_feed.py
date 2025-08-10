import asyncio
from abc import ABC, abstractmethod
from typing import AsyncGenerator, Dict
import structlog
from datetime import datetime, timezone
from ..core.data_structures import OptionsQuote

logger = structlog.get_logger()

class BaseDataFeed(ABC):
    """Base class for all data feeds"""
    
    def __init__(self, config: Dict):
        self.config = config
        self.is_connected = False
        self._shutdown = False
        self._last_heartbeat = datetime.now(timezone.utc)
        
    @abstractmethod
    async def connect(self) -> None:
        """Establish connection to data source"""
        pass
    
    @abstractmethod
    async def disconnect(self) -> None:
        """Clean shutdown"""
        pass
    
    @abstractmethod
    async def subscribe_options(self, symbols: list) -> None:
        """Subscribe to options chains"""
        pass
    
    @abstractmethod
    async def stream_quotes(self) -> AsyncGenerator[OptionsQuote, None]:
        """Yield validated quotes"""
        pass
    
    async def heartbeat_monitor(self) -> None:
        """Monitor connection health"""
        while not self._shutdown:
            if (datetime.now(timezone.utc) - self._last_heartbeat).seconds > 30:
                logger.error("Data feed heartbeat failed", 
                           feed=self.__class__.__name__)
                await self.reconnect()
            await asyncio.sleep(10)
    
    async def reconnect(self) -> None:
        """Handle reconnection logic"""
        logger.info("Attempting reconnection", feed=self.__class__.__name__)
        await self.disconnect()
        await asyncio.sleep(5)
        await self.connect()
