from dataclasses import dataclass
from datetime import date


@dataclass(frozen=True)
class ProgressUpdate:
    """A manual progress note for a goal (FR-06). Frozen: a saved update is never changed.

    It belongs to its goal (composition) and is deleted with it.
    """
    update_id: str
    goal_id: str
    description: str
    update_date: date

    def __post_init__(self):
        if not self.description or not self.description.strip():
            raise ValueError("Progress description is required.")
