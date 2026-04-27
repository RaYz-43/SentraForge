from abc import ABC, abstractmethod

from domain.entities.event import SecurityEvent


class AttackAgent(ABC):
    @abstractmethod
    async def simulate(self, scenario: str) -> SecurityEvent:
        raise NotImplementedError


class DetectionAgent(ABC):
    @abstractmethod
    async def detect(self, event: SecurityEvent) -> bool:
        raise NotImplementedError


class ReasoningAgent(ABC):
    @abstractmethod
    async def analyze(self, event: SecurityEvent) -> str:
        raise NotImplementedError


class ResponseAgent(ABC):
    @abstractmethod
    async def respond(self, event: SecurityEvent, analysis: str) -> str:
        raise NotImplementedError


class LearningAgent(ABC):
    @abstractmethod
    async def learn(self, event: SecurityEvent, outcome: str) -> None:
        raise NotImplementedError
