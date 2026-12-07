# FAFSA Edit Rule Processor

HTTP service that accepts one FAFSA application and returns a finding for every edit. A well-formed application that fails business rules still returns HTTP 200. The response lists each rule, the counts, and an overall status of `valid` or `invalid`.

The service does not store applications and does not decide whether a person is eligible for aid.

## Features

- `GET /health` reports that the process is running.
- `POST /applications/validate` runs seven edits and returns every finding.
- Business failures stay HTTP 200. Malformed JSON returns HTTP 422. An unexpected error returns HTTP 500 with a fixed sentence.
- Optional `referenceDate` query (`YYYY-MM-DD`) supplies the date used for age. When it is omitted, the date is today in UTC.
- Messages name fields and do not include Social Security numbers.

## Technology stack

Python 3.12, FastAPI, Pydantic, Uvicorn, pytest, pytest-cov, and httpx. Versions are pinned in `requirements.txt`. There is no database, authentication layer, or rules engine library.

## Prerequisites

- Python 3.12
- A shell that can create a virtual environment

## Repository structure

```text
app/
  main.py            FastAPI application and error handlers
  models.py          request schema
  results.py         statuses, severities, and the report
  engine.py          rule interface and engine
  clock.py           UTC date used when referenceDate is omitted
  rules/             one module per edit, plus registry.py
tests/               unit tests and API scenarios
requirements.txt
pytest.ini
DECISIONS.md
AI_USAGE.md
```

## Installation

From the repository root.

Windows PowerShell:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Linux and macOS:

```bash
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
```

Activating the virtual environment is optional. The commands below call the virtual environment's Python directly so they do not depend on shell activation.

## Run the application

Windows PowerShell:

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload
```

Linux and macOS:

```bash
.venv/bin/python -m uvicorn app.main:app --reload
```

The process listens on `http://127.0.0.1:8000`.

- Health: `GET http://127.0.0.1:8000/health`
- Swagger UI: `http://127.0.0.1:8000/docs`

## API

### `GET /health`

Returns `200` and `{"status":"ok"}`.

### `POST /applications/validate`

Request body is the camelCase application described below. Query parameter `referenceDate` is optional.

| Status | When |
| --- | --- |
| 200 | The body is an application. `status` is `valid` or `invalid`. |
| 422 | The body is not an application: bad JSON, unknown field, bad date, unknown enum, or a missing structural field. Submitted values are omitted from the error body. |
| 500 | An unexpected error. The body is `{"detail":"The application could not be validated."}` |

Rule order is fixed: `STUDENT_AGE`, `SSN_FORMAT`, `DEPENDENT_PARENT_INCOME`, `INCOME_NON_NEGATIVE`, `HOUSEHOLD_COLLEGE_COUNT`, `STATE_CODE`, `MARITAL_STATUS`.

## Example: valid application

`POST /applications/validate?referenceDate=2024-06-15`

```json
{
  "studentInfo": {
    "firstName": "Jane",
    "lastName": "Smith",
    "ssn": "123456789",
    "dateOfBirth": "2003-05-15"
  },
  "dependencyStatus": "dependent",
  "maritalStatus": "single",
  "household": {
    "numberInHousehold": 4,
    "numberInCollege": 1
  },
  "income": {
    "studentIncome": 5000,
    "parentIncome": 65000
  },
  "stateOfResidence": "CA"
}
```

HTTP 200:

```json
{
  "status": "valid",
  "referenceDate": "2024-06-15",
  "summary": {"passed": 6, "failed": 0, "notApplicable": 1},
  "results": [
    {"ruleId": "STUDENT_AGE", "status": "PASS", "severity": "ERROR", "message": "Student is 21 years old, which meets the minimum age of 14.", "fields": ["studentInfo.dateOfBirth"]},
    {"ruleId": "SSN_FORMAT", "status": "PASS", "severity": "ERROR", "message": "Student SSN is exactly nine ASCII digits.", "fields": ["studentInfo.ssn"]},
    {"ruleId": "DEPENDENT_PARENT_INCOME", "status": "PASS", "severity": "ERROR", "message": "Parent income is present.", "fields": ["income.parentIncome"]},
    {"ruleId": "INCOME_NON_NEGATIVE", "status": "PASS", "severity": "ERROR", "message": "Supplied income amounts are not negative.", "fields": ["income.studentIncome", "income.parentIncome"]},
    {"ruleId": "HOUSEHOLD_COLLEGE_COUNT", "status": "PASS", "severity": "ERROR", "message": "Number in college does not exceed number in household.", "fields": ["household.numberInCollege", "household.numberInHousehold"]},
    {"ruleId": "STATE_CODE", "status": "PASS", "severity": "ERROR", "message": "State abbreviation is recognized.", "fields": ["stateOfResidence"]},
    {"ruleId": "MARITAL_STATUS", "status": "NOT_APPLICABLE", "severity": "ERROR", "message": "Spouse information is not required when the student is single.", "fields": ["maritalStatus"]}
  ]
}
```

## Example: invalid application

The same URL. On `2024-06-15` this student is 9 years old. All seven edits fail.

```json
{
  "studentInfo": {
    "firstName": "John",
    "lastName": "Doe",
    "ssn": "invalid",
    "dateOfBirth": "2015-01-01"
  },
  "dependencyStatus": "dependent",
  "maritalStatus": "married",
  "household": {
    "numberInHousehold": 2,
    "numberInCollege": 5
  },
  "income": {
    "studentIncome": -1000
  },
  "stateOfResidence": "XX"
}
```

HTTP 200:

```json
{
  "status": "invalid",
  "referenceDate": "2024-06-15",
  "summary": {"passed": 0, "failed": 7, "notApplicable": 0},
  "results": [
    {"ruleId": "STUDENT_AGE", "status": "FAIL", "severity": "ERROR", "message": "Student is 9 years old; the minimum age is 14.", "fields": ["studentInfo.dateOfBirth"]},
    {"ruleId": "SSN_FORMAT", "status": "FAIL", "severity": "ERROR", "message": "Student SSN must be exactly nine ASCII digits.", "fields": ["studentInfo.ssn"]},
    {"ruleId": "DEPENDENT_PARENT_INCOME", "status": "FAIL", "severity": "ERROR", "message": "Parent income is required when the student is dependent.", "fields": ["income.parentIncome"]},
    {"ruleId": "INCOME_NON_NEGATIVE", "status": "FAIL", "severity": "ERROR", "message": "Income cannot be negative.", "fields": ["income.studentIncome"]},
    {"ruleId": "HOUSEHOLD_COLLEGE_COUNT", "status": "FAIL", "severity": "ERROR", "message": "Number in college cannot exceed number in household.", "fields": ["household.numberInCollege", "household.numberInHousehold"]},
    {"ruleId": "STATE_CODE", "status": "FAIL", "severity": "ERROR", "message": "Use a two-letter state abbreviation.", "fields": ["stateOfResidence"]},
    {"ruleId": "MARITAL_STATUS", "status": "FAIL", "severity": "ERROR", "message": "A married student needs a spouse first name, last name, and nine-digit SSN.", "fields": ["spouseInfo.firstName", "spouseInfo.lastName", "spouseInfo.ssn"]}
  ]
}
```

## Tests

Windows PowerShell:

```powershell
.\.venv\Scripts\python.exe -m pytest
```

Linux and macOS:

```bash
.venv/bin/python -m pytest
```

`pytest.ini` measures the `app` package with branch coverage and fails the run when the combined coverage rate is under 90 percent. The latest local run reported **173 passed**, **0 failed**.

One warning is expected: Starlette notes that `httpx` is deprecated in favor of `httpx2`. The assignment stack uses `httpx`, and the warning does not fail the suite.

## Line coverage and branch coverage

Run:

```powershell
.\.venv\Scripts\python.exe -m pytest --cov=app --cov-branch --cov-report=term-missing --cov-report=json
```

Read the two rates from `coverage.json`, under `totals`. Do not treat the terminal `Cover` column as either rate. That column combines them.

- Line coverage is `covered_lines / num_statements` (`percent_statements_covered`).
- Branch coverage is `covered_branches / num_branches` (`percent_branches_covered`).

The latest local run reported line coverage **293/293 (100%)** and branch coverage **42/42 (100%)**. `coverage.json` is gitignored.

## Add a validation rule

1. Add a subclass of `EditRule` with `rule_id`, `description`, `severity`, and `evaluate(application, reference_date)`.
2. Return one `RuleResult` through `self.result`. Put field paths in `fields`. Leave Social Security numbers out of `message`.
3. Register an instance in `default_rules()` in `app/rules/registry.py`. The list order is the response order.
4. Add unit tests that call the rule directly, then extend the API tests if the new rule changes the sample reports.
5. Run the full suite. Duplicate rule ids are rejected when the engine is constructed.

## Assumptions and limitations

- The minimum age is 14 completed years. There is no maximum age.
- A student SSN is exactly nine ASCII digits. Hyphens fail. Spouse SSN format is part of the marital rule.
- State of residence is one of the 50 uppercase US abbreviations. DC, territories, lowercase, and surrounding spaces fail.
- Parent income and spouse information may be absent from the JSON. Absence is a business finding only when the matching rule applies.
- The service has no authentication, persistence, or batch endpoint.

Design notes are in [DECISIONS.md](DECISIONS.md). The AI-assisted workflow is in [AI_USAGE.md](AI_USAGE.md).
