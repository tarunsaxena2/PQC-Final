# F-16: pytest from the root

Fix: pytest.ini with testpaths = tests and norecursedirs for the non-test folders.

| Check | Before | After |
|---|---|---|
| python -m pytest --collect-only -q (root) | 667 collected, 2 collection errors (test_merge_results.py, test_tool_layer.py: same basename as other test files) | 667 collected, 0 errors |
| python -m pytest -q (root) | does not start | 667 tests run (2 failed, 571 passed, 94 skipped) |
| python -m pytest -q (inside tests/) | n/a | 667 tests run |
| python -m pytest tests -q | n/a | 667 tests run |

Failures seen on this machine, none from the pytest configuration: two tests that need liboqs (no liboqs here) and one GUI test whose result changes between runs. Status: fixed (collection verified here); a full green run needs a machine with liboqs (Tarun or Vaibhav).