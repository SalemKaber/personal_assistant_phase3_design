import re

from ..utils.password_hasher import PasswordHasher


class User:
    """A registered user (FR-01, FR-02). The email is the sign-in name (A-15).

    The password is never stored: only its salted hash, which can be checked or
    replaced but not read back as a password.
    """

    MIN_PASSWORD_LENGTH = 8
    _EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")

    def __init__(self, user_id: str, email: str, password_hash: str,
                 notifications_enabled: bool = True, currency: str = "USD"):
        """Rebuilds a user from stored data. Use User.create() for a new account."""
        if not password_hash:
            raise ValueError("A user needs a password hash.")
        self._user_id = user_id
        self.email = email                          # validated by the setter
        self._password_hash = password_hash
        self.notifications_enabled = notifications_enabled
        self._currency = currency

    @classmethod
    def create(cls, user_id: str, email: str, password: str) -> "User":
        """A new account: checks the password and stores only its salted hash."""
        cls._validate_password(password)
        return cls(user_id, email, PasswordHasher.hash(password))

    # ---- Email (unique ignoring case; uniqueness is checked by the service) ----
    @staticmethod
    def normalize_email(email: str) -> str:
        """Sara@Mail.com and sara@mail.com are the same email (FR-01)."""
        return email.strip().lower()

    @property
    def email(self) -> str:
        return self._email

    @email.setter
    def email(self, value: str) -> None:
        normalized = self.normalize_email(value or "")
        if not self._EMAIL_PATTERN.match(normalized):
            raise ValueError("Please enter a valid email address.")
        self._email = normalized

    # ---- Password ----
    @property
    def password_hash(self) -> str:
        """Read-only; for the repository to store. No setter on purpose."""
        return self._password_hash

    def check_password(self, password: str) -> bool:
        return PasswordHasher.verify(password, self._password_hash)

    def set_password(self, new_password: str) -> None:
        self._validate_password(new_password)
        self._password_hash = PasswordHasher.hash(new_password)

    @classmethod
    def _validate_password(cls, password: str) -> None:
        if not password or len(password) < cls.MIN_PASSWORD_LENGTH:
            raise ValueError(
                f"Password must be at least {cls.MIN_PASSWORD_LENGTH} characters.")

    # ---- Other fields ----
    @property
    def user_id(self) -> str:
        return self._user_id

    @property
    def currency(self) -> str:
        """One currency for budgets and expenses (A-04, C-06)."""
        return self._currency

    @property
    def notifications_enabled(self) -> bool:
        return self._notifications_enabled

    @notifications_enabled.setter
    def notifications_enabled(self, value: bool) -> None:
        if not isinstance(value, bool):
            raise TypeError("notifications_enabled must be True or False.")
        self._notifications_enabled = value

    def __repr__(self) -> str:
        # The password hash is left out on purpose so it never appears in logs.
        return f"User(id={self._user_id!r}, email={self._email!r})"
