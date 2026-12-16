import tkinter as tk
from tkinter import ttk

from ...controllers.auth_controller import AuthController
from .base_tab import BaseTab


class ProfileTab(BaseTab):
    """UC-03: profile details and password change."""

    title = "Profile"

    def __init__(self, master, user_id, dialogs, controller: AuthController):
        super().__init__(master, user_id, dialogs)
        self._controller = controller
        self.email = tk.StringVar()
        self.notifications = tk.BooleanVar()
        self.current_password, self.new_password = tk.StringVar(), tk.StringVar()

        profile = ttk.LabelFrame(self, text="Profile", padding=10)
        profile.pack(fill="x")
        ttk.Label(profile, text="Email").grid(row=0, column=0, sticky="w", padx=(0, 10))
        ttk.Entry(profile, textvariable=self.email, width=36).grid(row=0, column=1, sticky="w")
        ttk.Checkbutton(profile, text="Show in-app notifications", variable=self.notifications
                        ).grid(row=1, column=1, sticky="w", pady=6)
        self.currency = ttk.Label(profile, text="")
        self.currency.grid(row=2, column=1, sticky="w")
        ttk.Button(profile, text="Save changes", command=self.save_profile
                   ).grid(row=3, column=1, sticky="w", pady=(8, 0))

        password = ttk.LabelFrame(self, text="Change password", padding=10)
        password.pack(fill="x", pady=(12, 0))
        for row, (label, var) in enumerate((("Current password", self.current_password),
                                            ("New password", self.new_password))):
            ttk.Label(password, text=label).grid(row=row, column=0, sticky="w", padx=(0, 10), pady=2)
            ttk.Entry(password, textvariable=var, show="*", width=30).grid(row=row, column=1, sticky="w")
        ttk.Button(password, text="Update password", command=self.change_password
                   ).grid(row=2, column=1, sticky="w", pady=(8, 0))

    def refresh(self) -> None:
        user = self._controller.get_user(self.user_id)
        self.email.set(user.email)
        self.notifications.set(user.notifications_enabled)
        self.currency.configure(text=f"Currency: {user.currency}")

    def save_profile(self) -> None:
        try:
            self._controller.update_profile(self.user_id, self.email.get(),
                                            bool(self.notifications.get()))
        except ValueError as exc:
            self.dialogs.error(str(exc))
            return
        self.dialogs.info("Profile saved.")
        self.refresh()

    def change_password(self) -> None:
        try:
            changed = self._controller.change_password(self.user_id, self.current_password.get(),
                                                       self.new_password.get())
        except ValueError as exc:
            self.dialogs.error(str(exc))
            return
        if changed:
            self.current_password.set("")
            self.new_password.set("")
            self.dialogs.info("Password changed.")
        else:
            self.dialogs.error("Current password is incorrect.")
