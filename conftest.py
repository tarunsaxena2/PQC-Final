import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

# Yatharth's V8-4 / V8-6 tests need the `reedsolo` package (requirements.txt). If it is missing, skip those files
# with a visible hint instead of stopping the whole run with collection errors.
try:
    import reedsolo  # noqa: F401  (only a presence check)
except ImportError:
    collect_ignore = ["tests/test_v8_4_policy.py", "tests/test_v8_6_channel.py", "tests/test_v8_6_ecc.py",
                      "tests/test_v8_6_integration.py"]

    def pytest_report_header(config):
        return "reedsolo is not installed: tests/test_v8_4_*, test_v8_6_* are skipped. Run: pip install -r requirements.txt"
