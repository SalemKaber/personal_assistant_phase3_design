from abc import ABC, abstractmethod


class OwnedEntity(ABC):
    """Base class for every record that belongs to one user (A-03, NFR-03).

    Holds the owner (read-only after creation) and the ownership check that every
    service uses before reading or changing a record. Each subclass says which of its
    fields is its ID by implementing entity_id.
    """

    def __init__(self, user_id: str):
        if not user_id:
            raise ValueError("A record must belong to a user.")
        self._user_id = user_id

    @property
    def user_id(self) -> str:
        return self._user_id

    @property
    @abstractmethod
    def entity_id(self) -> str | int:
        """The record's own ID (task_id, budget_id, ...)."""

    def is_owned_by(self, user_id: str) -> bool:
        return self._user_id == user_id

    # Two objects are the same record when they have the same type and ID.
    def __eq__(self, other: object) -> bool:
        return type(self) is type(other) and self.entity_id == other.entity_id

    def __hash__(self) -> int:
        return hash((type(self).__name__, self.entity_id))
