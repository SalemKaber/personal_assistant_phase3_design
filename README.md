# Personal Assistant

One application for appointments, tasks, personal goals, events, budgets and expenses,
with in-app reminders and alerts and a personal dashboard.
Software Engineering course project (Fall 2026), Phase 3: design, prototype and tests.

Python 3.10+, standard library only (nothing to install).

## Run
From this folder (the one that contains `src/` and `tests/`):

```bash
python -m src.main             # desktop window (Tkinter); data is saved in data/*.json
python -m src.main --console   # the same application in the terminal
python -m src.main --demo      # a short automatic demo with temporary data
```

Tkinter comes with Python on Windows and macOS. On Linux, if the window does not open,
install it (`sudo apt install python3-tk`); the app falls back to the console version.

Desktop: register, log in, then use the tabs (Dashboard, Appointments, Tasks, Goals,
Events, Budgets & Expenses, Notifications, Profile). Select a row, then a button.
Console: type the number of an option; leave a required field empty to cancel.

## Test
```bash
python -m unittest discover -s tests -t . -v
```
`tests/test_acceptance.py` runs the Phase 2 acceptance tests (AT-01-01 to AT-11-01)
through the controllers; `tests/test_design.py` checks the OOP and layer rules;
`tests/test_gui.py` drives the desktop window (skipped where Tkinter is missing).

## Structure (MVC)
| Folder | Layer |
|---|---|
| `src/models` | Domain entities (OOP: OwnedEntity, Notification hierarchy, validation) |
| `src/repositories` | Repository Protocols, in-memory and JSON implementations |
| `src/services` | Business logic, one service per use case group |
| `src/controllers` | Connect views to services |
| `src/views` | Console screens; `src/views/gui` desktop window (Tkinter tabs) |
| `src/main.py` | Composition root: builds and connects all layers |
| `docs/` | Refined design and class diagrams (`python docs/generate_diagrams.py`) |
| `data/` | JSON files created at run time (not committed) |

See `docs/refined_design.md` for the design decisions and where each OOP principle is used.
