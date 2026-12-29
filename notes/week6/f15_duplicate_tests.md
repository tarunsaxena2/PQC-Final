# Duplicate and misplaced test files (input for the F-15 cleanup)

The copy in tests/ is the live one. A copy elsewhere is an identical duplicate (archive it) or a different file with the same name (its owner decides).

## Same file name in more than one place (3 names)

### conftest.py: DIFFERENT content
- conftest.py  (sha256 f3972573f3, last author tarunsaxena2)
- tests/conftest.py  (sha256 0f0b23adde, last author VaibhavGautam01)

### test_merge_results.py: identical content
- docs/week1_week2/tests/test_merge_results.py  (sha256 b033261636, last author VaibhavGautam01)
- tests/test_merge_results.py  (sha256 b033261636, last author VaibhavGautam01)

### test_tool_layer.py: identical content
- docs/week1_week2/tests/test_tool_layer.py  (sha256 7a29a16f03, last author VaibhavGautam01)
- tests/test_tool_layer.py  (sha256 7a29a16f03, last author VaibhavGautam01)

## test_*.py outside tests/ (3 files): pytest from the root would collect them without testpaths
- docs/week1_week2/tests/test_merge_results.py  (last author VaibhavGautam01)
- docs/week1_week2/tests/test_tool_layer.py  (last author VaibhavGautam01)
- tools/test_summary_v2.py  (last author tarunsaxena2)
