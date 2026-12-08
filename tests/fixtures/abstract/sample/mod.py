# python-kind: library
"""Sample code for the fixture for an abstract method."""

__all__ = ["Base", "Child"]

import abc


class Base(abc.ABC):
    """A base with an abstract method."""
    @abc.abstractmethod
    def run(self) -> int:
        """Be overridden by a subclass."""


class Child(Base):
    """A subclass that fills in the hook."""
    def run(self) -> int:
        """Give the number one.

        Returns:
            The number 1.
        """
        return 1
