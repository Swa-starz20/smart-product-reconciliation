# Test execution

Windows / Python 3.12.16 / pytest 9.2.0. Command run from the project directory with synthetic workbooks. Machine-specific paths omitted.

    python -m pytest -v

```text
============================= test session starts =============================
configfile: pytest.ini
testpaths: tests
collecting ... collected 41 items

tests/test_reconciliation.py::test_name[Cucumber-Cucumber-Exact] PASSED  [  2%]
tests/test_reconciliation.py::test_name[CUCUMBER-Cucumber-Normalized] PASSED [  4%]
tests/test_reconciliation.py::test_name[  Fresh   fruit -fresh fruit-Normalized] PASSED [  7%]
tests/test_reconciliation.py::test_name[fruit fresh-Fresh fruit-Normalized] PASSED [  9%]
tests/test_reconciliation.py::test_name[Cauliflowr-Cauliflower-Fuzzy] PASSED [ 12%]
tests/test_reconciliation.py::test_name[Spinach-Palak-Alias] PASSED      [ 14%]
tests/test_reconciliation.py::test_name[Bananas-Banana-Alias] PASSED     [ 17%]
tests/test_reconciliation.py::test_name[Cucumber 1 pc-Cucumber-Normalized] PASSED [ 19%]
tests/test_reconciliation.py::test_name[\uff23ucumber-Cucumber-Normalized] PASSED [ 21%]
tests/test_reconciliation.py::test_rejection[Red capsicum-Yellow capsicum-Unmatched] PASSED [ 24%]
tests/test_reconciliation.py::test_rejection[Apricot-Soy milk-Unmatched] PASSED [ 26%]
tests/test_reconciliation.py::test_rejection[Raw banana-Ripe banana-Unmatched] PASSED [ 29%]
tests/test_reconciliation.py::test_units PASSED                          [ 31%]
tests/test_reconciliation.py::test_confirmed_pack_count PASSED           [ 34%]
tests/test_reconciliation.py::test_pack_conflicts[attrs0] PASSED         [ 36%]
tests/test_reconciliation.py::test_pack_conflicts[attrs1] PASSED         [ 39%]
tests/test_reconciliation.py::test_pack_conflicts[attrs2] PASSED         [ 41%]
tests/test_reconciliation.py::test_pack_conflicts[attrs3] PASSED         [ 43%]
tests/test_reconciliation.py::test_ambiguity_and_approval PASSED         [ 46%]
tests/test_reconciliation.py::test_duplicate_id PASSED                   [ 48%]
tests/test_reconciliation.py::test_identifier PASSED                     [ 51%]
tests/test_reconciliation.py::test_deliveries PASSED                     [ 53%]
tests/test_reconciliation.py::test_conflicts[kw0] PASSED                 [ 56%]
tests/test_reconciliation.py::test_conflicts[kw1] PASSED                 [ 58%]
tests/test_reconciliation.py::test_conflicts[kw2] PASSED                 [ 60%]
tests/test_reconciliation.py::test_fields[kw0-expected0] PASSED          [ 63%]
tests/test_reconciliation.py::test_fields[kw1-expected1] PASSED          [ 65%]
tests/test_reconciliation.py::test_fields[kw2-expected2] PASSED          [ 68%]
tests/test_reconciliation.py::test_fields[kw3-expected3] PASSED          [ 70%]
tests/test_reconciliation.py::test_fields[kw4-expected4] PASSED          [ 73%]
tests/test_reconciliation.py::test_fields[kw5-expected5] PASSED          [ 75%]
tests/test_reconciliation.py::test_fields[kw6-expected6] PASSED          [ 78%]
tests/test_reconciliation.py::test_fields[kw7-expected7] PASSED          [ 80%]
tests/test_reconciliation.py::test_fields[kw8-expected8] PASSED          [ 82%]
tests/test_reconciliation.py::test_negative PASSED                       [ 85%]
tests/test_reconciliation.py::test_missing_stock PASSED                  [ 87%]
tests/test_reconciliation.py::test_decimal PASSED                        [ 90%]
tests/test_reconciliation.py::test_end_to_end_and_repeat PASSED          [ 92%]
tests/test_reconciliation.py::test_preview PASSED                        [ 95%]
tests/test_reconciliation.py::test_headers PASSED                        [ 97%]
tests/test_reconciliation.py::test_manual_file PASSED                    [100%]

============================= 41 passed in 2.28s ==============================
```

The separate supplied-data check passed for all 11,452 catalogue cells. See Data_Profiling_Report.md.
