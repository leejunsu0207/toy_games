from abc import ABC, abstractmethod
import pygame


class BaseGame(ABC):
    @abstractmethod
    def handle_event(self, event: pygame.event.Event) -> str | None:
        """None | 'back' | 'quit'"""

    @abstractmethod
    def update(self) -> str | None:
        """None | 'back' | 'quit'"""

    @abstractmethod
    def draw(self, screen: pygame.Surface) -> None:
        pass

    def on_enter(self) -> None:
        """게임 진입 시 호출 (초기화/리셋)."""

    def on_exit(self) -> None:
        """게임 복귀 시 호출 (정리)."""
