"""Basic HTTP tests for validation. The assignment samples are checked here
only enough to prove the route, the status codes, and the injected engine.
"""

from datetime import date, datetime, timezone

from fastapi.testclient import TestClient

from app.clock import UtcClock
from app.engine import EditRule, ValidationEngine
from app.main import app, get_clock, get_engine
from app.models import FAFSAApplication
from app.results import RuleStatus, Severity
from tests.test_models import INVALID_APPLICATION, VALID_APPLICATION, updated

REFERENCE_DATE = "2024-06-15"
RULE_IDS = [
    "STUDENT_AGE",
    "SSN_FORMAT",
    "DEPENDENT_PARENT_INCOME",
    "INCOME_NON_NEGATIVE",
    "HOUSEHOLD_COLLEGE_COUNT",
    "STATE_CODE",
    "MARITAL_STATUS",
]


class FixedClock:
    def today(self) -> date:
        return date(2024, 6, 15)


class MarkerRule(EditRule):
    rule_id = "MARKER"
    description = "Proves the route called the injected engine."
    severity = Severity.WARNING

    def evaluate(self, application: FAFSAApplication, reference_date: date):
        del application, reference_date
        return self.result(RuleStatus.PASS, "injected engine", ["stateOfResidence"])


class RaisingRule(EditRule):
    rule_id = "RAISING"
    description = "Proves an unexpected rule error stays inside the server."
    severity = Severity.ERROR

    def evaluate(self, application: FAFSAApplication, reference_date: date):
        del application, reference_date
        raise RuntimeError("student ssn 123456789")


def _client() -> TestClient:
    return TestClient(app, raise_server_exceptions=False)


def setup_function() -> None:
    app.dependency_overrides.clear()


def teardown_function() -> None:
    app.dependency_overrides.clear()


def test_utc_clock_uses_the_current_utc_date() -> None:
    assert UtcClock().today() == datetime.now(timezone.utc).date()


def test_valid_application_returns_every_rule() -> None:
    response = _client().post(
        "/applications/validate",
        json=VALID_APPLICATION,
        params={"referenceDate": REFERENCE_DATE},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "valid"
    assert body["referenceDate"] == REFERENCE_DATE
    assert body["summary"] == {"passed": 6, "failed": 0, "notApplicable": 1}
    assert [item["ruleId"] for item in body["results"]] == RULE_IDS
    assert all(item["severity"] == "ERROR" for item in body["results"])
    assert all(item["message"] and isinstance(item["fields"], list) for item in body["results"])
    assert "123456789" not in response.text


def test_business_failures_stay_http_200() -> None:
    response = _client().post(
        "/applications/validate",
        json=INVALID_APPLICATION,
        params={"referenceDate": REFERENCE_DATE},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "invalid"
    assert [item["ruleId"] for item in body["results"]] == RULE_IDS
    assert body["summary"]["failed"] == 7
    assert all("invalid" not in item["message"] for item in body["results"])


def test_omitted_reference_date_uses_the_injected_clock() -> None:
    app.dependency_overrides[get_clock] = lambda: FixedClock()

    response = _client().post("/applications/validate", json=VALID_APPLICATION)

    assert response.status_code == 200
    assert response.json()["referenceDate"] == REFERENCE_DATE


def test_route_uses_the_injected_engine() -> None:
    app.dependency_overrides[get_engine] = lambda: ValidationEngine([MarkerRule()])

    response = _client().post(
        "/applications/validate",
        json=VALID_APPLICATION,
        params={"referenceDate": REFERENCE_DATE},
    )

    assert response.status_code == 200
    assert response.json()["results"] == [
        {
            "ruleId": "MARKER",
            "status": "PASS",
            "severity": "WARNING",
            "message": "injected engine",
            "fields": ["stateOfResidence"],
        }
    ]


def test_malformed_application_returns_422_without_the_ssn() -> None:
    payload = updated(VALID_APPLICATION, {"studentInfo": {"dateOfBirth": "not-a-date"}})

    response = _client().post("/applications/validate", json=payload)

    assert response.status_code == 422
    assert "123456789" not in response.text


def test_unexpected_error_hides_the_request_and_the_traceback(caplog) -> None:
    app.dependency_overrides[get_engine] = lambda: ValidationEngine([RaisingRule()])

    with caplog.at_level("ERROR"):
        response = _client().post(
            "/applications/validate",
            json=VALID_APPLICATION,
            params={"referenceDate": REFERENCE_DATE},
        )

    assert response.status_code == 500
    assert response.json() == {"detail": "The application could not be validated."}
    assert "123456789" not in response.text
    assert "Traceback" not in response.text
    assert "RuntimeError" not in response.text
    assert "123456789" not in caplog.text


def test_openapi_documents_validation() -> None:
    spec = _client().get("/openapi.json").json()
    operation = spec["paths"]["/applications/validate"]["post"]
    parameter_names = [item["name"] for item in operation["parameters"]]

    assert "/health" in spec["paths"]
    assert "referenceDate" in parameter_names
    assert operation["summary"]
