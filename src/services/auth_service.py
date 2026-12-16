from uuid import uuid4

from ..models.user import User
from ..repositories.interfaces import UserRepository


class AuthService:
    """UC-01..03: register, log in, profile and password (FR-01, FR-02)."""

    DUPLICATE_EMAIL = "This email is already registered. Please log in or use another email."

    def __init__(self, users: UserRepository):
        self._users = users

    def register(self, email: str, password: str) -> User:
        """UC-01. Email unique ignoring case (5a); the password is stored as a salted hash."""
        if self._users.get_by_email(User.normalize_email(email or "")) is not None:
            raise ValueError(self.DUPLICATE_EMAIL)
        user = User.create(uuid4().hex, email, password)   # validates email and password
        self._users.save(user)
        return user

    def login(self, email: str, password: str) -> User | None:
        """UC-02. None means 'Email or password is incorrect' (one message for both, 4a)."""
        if not email or not password:
            return None
        user = self._users.get_by_email(User.normalize_email(email))
        if user is None or not user.check_password(password):
            return None
        return user

    def get_user(self, user_id: str) -> User | None:
        return self._users.get_by_id(user_id)

    def update_profile(self, user_id: str, email: str, notifications_enabled: bool) -> None:
        """UC-03 steps 3-4. Nothing changes if any value is invalid (4a, 4b)."""
        user = self._users.get_by_id(user_id)
        if user is None:
            raise ValueError("User not found.")
        if not isinstance(notifications_enabled, bool):
            raise ValueError("Notification setting must be on or off.")
        other = self._users.get_by_email(User.normalize_email(email or ""))
        if other is not None and other.user_id != user_id:
            raise ValueError(self.DUPLICATE_EMAIL)
        user.email = email                                  # validates before changing
        user.notifications_enabled = notifications_enabled
        self._users.save(user)

    def change_password(self, user_id: str, current: str, new: str) -> bool:
        """UC-03 steps 5-6. False if the current password is wrong (6a);
        ValueError if the new one is too short (6b)."""
        user = self._users.get_by_id(user_id)
        if user is None or not user.check_password(current):
            return False
        user.set_password(new)
        self._users.save(user)
        return True
