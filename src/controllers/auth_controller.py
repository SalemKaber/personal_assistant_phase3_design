from ..models.user import User
from ..services.auth_service import AuthService


class AuthController:
    """Receives the login, registration and profile requests and passes them to AuthService."""

    def __init__(self, service: AuthService):
        self._service = service

    def register(self, email: str, password: str) -> User:
        return self._service.register(email, password)

    def login(self, email: str, password: str) -> User | None:
        return self._service.login(email, password)

    def get_user(self, user_id: str) -> User | None:
        return self._service.get_user(user_id)

    def update_profile(self, user_id: str, email: str, notifications_enabled: bool) -> None:
        return self._service.update_profile(user_id, email, notifications_enabled)

    def change_password(self, user_id: str, current: str, new: str) -> bool:
        return self._service.change_password(user_id, current, new)
