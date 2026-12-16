# Refined Design — Personal Assistant (Phase 3)

## 1. MVC and layers
View → Controller → Service → Repository interface; services use the Model.
`src/main.py` (`build_app`) is the composition root: the only place that chooses concrete
classes and connects the layers (dependency injection).

| Layer | Package | Responsibility |
|---|---|---|
| View | `views/` | Two interchangeable user interfaces on the same controllers: the desktop window (`views/gui`, Tkinter, default) and the console (`ConsoleApp`). They read input, show data and turn `ValueError` into a message. No business logic. |
| Controller | `controllers/` | Receives a screen's request and calls one service method. No business logic. |
| Service | `services/` | Business rules, ownership checks, use-case steps. |
| Repository | `repositories/` | `interfaces.py`: 13 Protocols. `memory.py`: in memory. `json_repositories.py` + `serializers.py`: JSON files in `data/`. |
| Model | `models/` | Entities with validation and their own small behaviour (e.g. `overlaps`). |

The 14 Phase 2 classes and AlertType are kept. Diagrams: `mvc_overview` and the `*_detail`
files (`python docs/generate_diagrams.py` rebuilds them from the code).

## 2. Changes from Phase 2 and why
- Use-case operations (createTask, register, ...) moved from entities to services (SRP).
  Entities keep validation and their own behaviour: `Appointment.overlaps` (checkOverlap),
  `Budget.covers`, `User.check_password`, `Task.update_status`, `PersonalGoal.complete`.
- Views send form values; services create the entities and their IDs, so a view never
  needs a repository and the owner always comes from the logged-in user.
- Budget calculation is separated (BudgetCalculator, BudgetCalculationService).
- Budget has a period and/or a category (FR-08). Budget-Expense is many-to-many
  (Phase 2: one budget to many): one expense counts toward both a period budget and a
  category budget. Deleting a budget keeps its expenses (aggregation).
- `BudgetCalculator.lastAlert` is not kept: one shared value would mix the alerts of
  different budgets. Duplicates are prevented per budget by `BudgetAlert.dedup_key`.
- `BudgetAlert` (new) is the "alert created as a notification" from Phase 2 11.2.
- `OwnedEntity` (new) holds the owner and ownership check shared by all user records.
- `Dashboard` is a read-only snapshot built on each visit (not stored, no dashboard_id).
- `EventDetails` (never defined in Phase 2) is replaced by Event fields.
- `EventReminder.reminderDate` equals the notification date, so it is a read-only property.
- Notifications get a `NotificationController` and `NotificationView` so alerts and
  reminders can be shown in the app (A-14).
- Persistence: JSON files in `data/` (one per resource). JSON repositories extend the
  in-memory ones and rewrite their file after each change (temporary file + rename).
  Notifications store their subclass name so EventReminder/BudgetAlert are rebuilt.
- `BudgetStatus` moved to models (a value object used by services, views and Dashboard).
- Dashboard also lists every budget's status ("current budget status", FR-11).
- Two interfaces: desktop (Tkinter tabs, `python -m src.main`) and console (`--console`).
  Both call the same controllers, which shows the MVC separation: only the View differs.
- Console screens: each view has `run(user_id)`; `ProfileView` (UC-03) was added.
- Default expense categories are created on first run (Food, Transport, Bills, ...).
- Passwords: PBKDF2-SHA256 with a random salt per user (`utils/password_hasher.py`).
  Assumption: minimum password length is 8 characters.

## 3. OOP
- **Encapsulation**: private attributes with read-only properties for IDs, owner,
  password hash, status, amounts and dates. Values change only through validating setters
  or methods: `User.set_password`, `Appointment.reschedule`, `Budget.edit`, `Expense.edit`,
  `Task.update_status`, `Notification.mark_read`. Invalid data raises `ValueError` in the
  constructor, so an invalid object cannot exist. `User.__repr__` hides the hash.
- **Inheritance**:
  - `OwnedEntity` → Appointment, Task, PersonalGoal, Event, Budget, Expense, Notification.
  - `Notification` → EventReminder, BudgetAlert (Phase 2 generalisation, extended).
  - `BaseView` → `ScreenView` → the 8 screens; `LoginView` and `ConsoleApp` extend
    `BaseView` (shared input, menus, `section`, `error`, `attempt`).
  - `JsonFileMixin` + `InMemory...Repository` → `Json...Repository` (adds files only).
  - `BaseTab` (ttk.Frame + ABC) → the 8 desktop tabs (shared table, buttons, safe calls).
  - `InMemoryRepository` → `InMemoryUserScopedRepository` → resource repositories;
    `SequenceMixin` adds `next_id`.
- **Polymorphism**:
  - `display_text()` is overridden by EventReminder and BudgetAlert; NotificationView
    shows any list of notifications without checking their type.
  - `entity_id` is implemented by every OwnedEntity; the generic repository stores any
    record through it.
  - `refresh()` is implemented by every desktop tab; the window refreshes the selected
    tab without knowing which one it is.
  - `render()` is implemented by every view; `ConsoleApp` opens any screen through
    `ScreenView.run(user_id)` without knowing which screen it is.
  - Any class with the Protocol's methods can replace a repository (structural typing).
- **Abstraction**: `OwnedEntity`, `Notification`, `BaseView`, `ScreenView` and `BaseTab` are ABCs
  (`@abstractmethod`); the repository Protocols hide the storage technology.

## 4. SOLID
SRP: one service per module; hashing in PasswordHasher; calculation in BudgetCalculator.
OCP: new notification types, views or storage are new classes. LSP: EventReminder and
BudgetAlert work wherever a Notification is expected. ISP: one repository per resource.
DIP: services receive repository abstractions through constructors (`build_app`).

## 5. Traceability
| Service | Use cases | Requirements |
|---|---|---|
| AuthService | UC-01..03 | FR-01, FR-02 |
| AppointmentService | UC-04, UC-05 | FR-03, FR-04 |
| TaskService | UC-06 | FR-05 |
| GoalService | UC-07 | FR-06 |
| EventService | UC-08 | FR-07 |
| BudgetService | UC-09 (includes UC-11) | FR-08, FR-10 |
| ExpenseService | UC-10 (includes UC-11) | FR-09, FR-10 |
| BudgetCalculationService, NotificationService | UC-11 | FR-10 |
| DashboardService | UC-12 (includes UC-11), UC-13 | FR-11 |

Repository layer: 13 Protocols. The 10 resource interfaces plus Repository,
UserScopedRepository and SequentialRepository (next_id), mixed into Event, Notification,
Budget, Expense and Category repositories.

## 6. Rules for implementation
- Services check ownership with `services/ownership.get_owned` (NFR-03): another user's
  record is treated as missing.
- IDs: string IDs (`uuid4().hex`) for users, appointments, tasks, goals and progress
  updates; `next_id()` for events, notifications, budgets, expenses and categories.
- Email unique ignoring case: `User.normalize_email` + `UserRepository.get_by_email`.
- UC-09/UC-12 include UC-11: BudgetService and DashboardService receive
  BudgetCalculationService; ExpenseService calls `recalculate_for_expense`.
- An alert is created once per budget, limit setting and level; none if notifications are off.
- Storage is chosen only in `build_app(data_dir)`: JSON files, or memory for tests;
  no service changes.

## 7. Status
Everything is implemented: models, services (all use cases UC-01..UC-13), controllers,
console views, JSON persistence and wiring in `main.py`.
Tests: `tests/test_design.py` (design and OOP rules), `tests/test_acceptance.py`
(one test per Phase 2 acceptance test AT-01-01..AT-11-01, plus NFR-03 and persistence)
and `tests/test_gui.py` (the desktop window, with scripted dialogs).
