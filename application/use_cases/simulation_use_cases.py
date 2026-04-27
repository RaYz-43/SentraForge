from application.use_cases.security_orchestrator import SecurityOrchestrator
from domain.entities.incident import Severity
from infrastructure.repositories.memory_repository import MemoryRepository


class SimulationService:
    def __init__(self, orchestrator: SecurityOrchestrator) -> None:
        self._orchestrator = orchestrator

    async def trigger(self, scenario: str | None, severity: Severity, rounds: int = 3, memory_repo: MemoryRepository | None = None):
        return await self._orchestrator.run_simulation_cycle(scenario=scenario, severity=severity, rounds=rounds, memory_repo=memory_repo)
