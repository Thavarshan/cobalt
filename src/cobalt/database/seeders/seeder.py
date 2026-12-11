"""Base database seeder.

This module implements the base database seeder.
"""

from abc import ABC, abstractmethod


class Seeder(ABC):
    """Base class for database seeders.

    This class is the base class for database seeders.
    """

    @abstractmethod
    async def run(self) -> None:
        """Execute the seeder.

        The seeder is executed.
        """
