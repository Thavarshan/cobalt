"""Base seeder abstraction."""

from abc import ABC, abstractmethod


class Seeder(ABC):
    """Base class for database seeders."""

    @abstractmethod
    async def run(self) -> None:
        """Execute the seeder."""
