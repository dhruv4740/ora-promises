"""Abstract base class for promise extractors."""

from abc import ABC, abstractmethod

from src.schema import Message, Promise


class Extractor(ABC):
    @abstractmethod
    def extract(self, msg: Message, history: list[Message]) -> list[Promise]:
        """Extract promises made in msg, given prior messages in the same thread."""
