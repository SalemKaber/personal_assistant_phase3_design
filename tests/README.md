`test_acceptance.py`: Phase 2 acceptance tests (Section 10), one test per Test ID,
run through the controllers, plus NFR-03 (data isolation) and JSON persistence.
`test_design.py`: design checks (OOP rules, layer contracts, repositories vs Protocols).

Run: `python -m unittest discover -s tests -t . -v`
`test_gui.py`: the desktop window with scripted dialogs (skipped without Tkinter/display).
