from typing import Protocol, TypeVar

from ..models.owned_entity import OwnedEntity

E = TypeVar("E", bound=OwnedEntity)


class _Readable(Protocol[E]):
    def get_by_id(self, entity_id: str | int) -> E | None: ...


def get_owned(repository: _Readable[E], user_id: str, entity_id: str | int) -> E | None:
    """The record if it exists and belongs to user_id, otherwise None (NFR-03).

    Every service uses this before reading, changing or deleting a user's record,
    so another user's record looks exactly like a missing one.
    """
    record = repository.get_by_id(entity_id)
    if record is None or not record.is_owned_by(user_id):
        return None
    return record
