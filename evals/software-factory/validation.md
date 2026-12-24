# Local validation for v0.5.0

The initial control run against 8e0035c failed on `tests/test_api.py`. Python treats underscores as word characters, so the API risk signal missed a common test filename. The updated classifier treats underscores as separators when checking a Lite code request. The API case now uses Standard and `tests/test_capital.py` stays Lite.

To check sensitivity, we made one change at a time in disposable copies, reran the suite and observed the following assertion failures. No changed control was retained.

| Simulated defect | Detecting case |
| --- | --- |
| Restore the old API check | api_contract_test |
| Ignore an existing claim | duplicate_claim |
| Accept a stale verdict | stale |
| Remove the Strict trace requirement | strict_without_trace |
| Skip the missing documentation check | missing_documentation |
| Allow spending up to the larger of the two budgets | insufficient_job_funds and insufficient_org_funds |

The latest public suite passed 37 control cases, four grader checks, seven comparison checks and one interface check. The 18 Software Factory CLI tests and 28 WaveStack tests also passed. The distribution test adds synthetic private files to a temporary skill and checks the installer and npm file list. These offline checks do not establish real-world agent speed or cost.
