
from dataclasses import dataclass


@dataclass(frozen=True)
class Detection:
    """
    Represents a detected sensitive span without storing its value.
    """

    category: str
    start: int
    end: int
    replacement: str

    def __post_init__(self):
        if not self.category:
            raise ValueError("Category cannot be empty")

        if self.start < 0:
            raise ValueError("Start position cannot be negative")

        if self.end <= self.start:
            raise ValueError("End position must be greater than start")

        if not self.replacement:
            raise ValueError("Replacement cannot be empty")
