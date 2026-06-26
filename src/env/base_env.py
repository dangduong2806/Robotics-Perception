from abc import ABC, abstractmethod

from src.core import ControlCommand, EnvironmentStatus, Observation, StepResult


class BaseSimEnvironment(ABC):
    """Common simulator contract used by the autonomy workflow."""

    @abstractmethod
    def reset(self) -> Observation:
        pass

    @abstractmethod
    def observe(self) -> Observation:
        pass

    @abstractmethod
    def execute(self, command: ControlCommand) -> StepResult:
        pass

    @abstractmethod
    def status(self) -> EnvironmentStatus:
        pass

    @abstractmethod
    def close(self) -> None:
        pass
