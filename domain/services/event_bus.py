from abc import ABC, abstractmethod

from domain.entities.event import SecurityEvent


class EventBus(ABC):
    @abstractmethod
    async def publish(self, event: SecurityEvent) -> None:
        raise NotImplementedError
