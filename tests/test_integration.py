"""End-to-end validation through the HTTP API.

These tests call the real rules. The reference date is 2024-06-15, the date
on which the assignment's invalid student is 9 years old.
"""

from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient

from app.main import app
from tests.test_models import INVALID_APPLICATION, VALID_APPLICATION, updated, without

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
STUDENT_SSN = VALID_APPLICATION["studentInfo"]["ssn"]
INVALID_SSN = INVALID_APPLICATION["studentInfo"]["ssn"]


@pytest.fixture
def client() -> Iterator[TestClient]:
    with TestClient(app) as test_client:
        yield test_client


def _validate(client: TestClient, payload: dict, reference_date: str = REFERENCE_DATE):
    return client.post(
        "/applications/validate",
        json=payload,
        params={"referenceDate": reference_date},
    )


def _results(body: dict) -> dict[str, dict]:
    return {item["ruleId"]: item for item in body["results"]}


def test_valid_sample_is_accepted(client: TestClient) -> None:
    response = _validate(client, VALID_APPLICATION)

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "valid"
    assert body["referenceDate"] == REFERENCE_DATE
    assert body["summary"] == {"passed": 6, "failed": 0, "notApplicable": 1}
    assert [item["ruleId"] for item in body["results"]] == RULE_IDS
    results = _results(body)
    assert results["STUDENT_AGE"]["status"] == "PASS"
    assert results["STUDENT_AGE"]["message"] == (
        "Student is 21 years old, which meets the minimum age of 14."
    )
    assert results["SSN_FORMAT"]["status"] == "PASS"
    assert results["DEPENDENT_PARENT_INCOME"]["status"] == "PASS"
    assert results["INCOME_NON_NEGATIVE"]["status"] == "PASS"
    assert results["HOUSEHOLD_COLLEGE_COUNT"]["status"] == "PASS"
    assert results["STATE_CODE"]["status"] == "PASS"
    assert results["MARITAL_STATUS"]["status"] == "NOT_APPLICABLE"
    assert STUDENT_SSN not in response.text


def test_invalid_sample_reports_every_failure(client: TestClient) -> None:
    response = _validate(client, INVALID_APPLICATION)

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "invalid"
    assert body["referenceDate"] == REFERENCE_DATE
    assert body["summary"] == {"passed": 0, "failed": 7, "notApplicable": 0}
    assert [item["ruleId"] for item in body["results"]] == RULE_IDS
    assert body["results"][0]["status"] == "FAIL"
    assert body["results"][-1]["status"] == "FAIL"
    results = _results(body)
    assert results["STUDENT_AGE"] == {
        "ruleId": "STUDENT_AGE",
        "status": "FAIL",
        "severity": "ERROR",
        "message": "Student is 9 years old; the minimum age is 14.",
        "fields": ["studentInfo.dateOfBirth"],
    }
    assert results["SSN_FORMAT"]["status"] == "FAIL"
    assert results["SSN_FORMAT"]["fields"] == ["studentInfo.ssn"]
    assert results["DEPENDENT_PARENT_INCOME"]["status"] == "FAIL"
    assert results["DEPENDENT_PARENT_INCOME"]["fields"] == ["income.parentIncome"]
    assert results["INCOME_NON_NEGATIVE"]["status"] == "FAIL"
    assert results["INCOME_NON_NEGATIVE"]["fields"] == ["income.studentIncome"]
    assert results["HOUSEHOLD_COLLEGE_COUNT"]["status"] == "FAIL"
    assert results["HOUSEHOLD_COLLEGE_COUNT"]["fields"] == [
        "household.numberInCollege",
        "household.numberInHousehold",
    ]
    assert results["STATE_CODE"]["status"] == "FAIL"
    assert results["STATE_CODE"]["fields"] == ["stateOfResidence"]
    assert results["MARITAL_STATUS"]["status"] == "FAIL"
    assert results["MARITAL_STATUS"]["fields"] == [
        "spouseInfo.firstName",
        "spouseInfo.lastName",
        "spouseInfo.ssn",
    ]
    assert all(item["severity"] == "ERROR" for item in body["results"])
    assert all(INVALID_SSN not in item["message"] for item in body["results"])


def test_conditional_rules_do_not_apply_outside_their_precondition(client: TestClient) -> None:
    independent = without(
        updated(VALID_APPLICATION, {"dependencyStatus": "independent"}),
        "income.parentIncome",
    )
    single_with_spouse = updated(
        VALID_APPLICATION,
        {"spouseInfo": {"firstName": "Alex", "lastName": "Smith", "ssn": "012345678"}},
    )

    independent_body = _validate(client, independent).json()
    spouse_body = _validate(client, single_with_spouse).json()

    assert independent_body["status"] == "valid"
    assert independent_body["summary"] == {"passed": 5, "failed": 0, "notApplicable": 2}
    assert _results(independent_body)["DEPENDENT_PARENT_INCOME"]["status"] == "NOT_APPLICABLE"
    assert _results(spouse_body)["MARITAL_STATUS"]["status"] == "NOT_APPLICABLE"
    assert "012345678" not in spouse_body["results"][6]["message"]


def test_repeated_requests_return_the_same_report(client: TestClient) -> None:
    first_valid = _validate(client, VALID_APPLICATION)
    second_valid = _validate(client, VALID_APPLICATION)
    first_invalid = _validate(client, INVALID_APPLICATION)
    second_invalid = _validate(client, INVALID_APPLICATION)

    assert first_valid.json() == second_valid.json()
    assert first_invalid.json() == second_invalid.json()
    assert [item["ruleId"] for item in first_valid.json()["results"]] == RULE_IDS
    assert [item["ruleId"] for item in first_invalid.json()["results"]] == RULE_IDS


def test_malformed_json_returns_422(client: TestClient) -> None:
    response = client.post(
        "/applications/validate",
        content=b"{",
        headers={"content-type": "application/json"},
    )

    assert response.status_code == 422


def test_unknown_field_returns_422(client: TestClient) -> None:
    response = _validate(client, updated(VALID_APPLICATION, {"notes": "extra"}))

    assert response.status_code == 422
    assert STUDENT_SSN not in response.text


@pytest.mark.parametrize(
    "payload",
    [
        updated(VALID_APPLICATION, {"studentInfo": {"dateOfBirth": "05-15-2003"}}),
        updated(VALID_APPLICATION, {"studentInfo": {"dateOfBirth": "2015-02-31"}}),
    ],
)
def test_invalid_date_of_birth_returns_422(client: TestClient, payload: dict) -> None:
    response = _validate(client, payload)

    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"][-1] == "dateOfBirth"
    assert STUDENT_SSN not in response.text


def test_invalid_reference_date_returns_422(client: TestClient) -> None:
    response = _validate(client, VALID_APPLICATION, reference_date="06-15-2024")

    assert response.status_code == 422
    assert STUDENT_SSN not in response.text


@pytest.mark.parametrize(
    ("changes", "field_name"),
    [
        ({"dependencyStatus": "Dependent"}, "dependencyStatus"),
        ({"maritalStatus": "divorced"}, "maritalStatus"),
    ],
)
def test_unknown_status_values_return_422(
    client: TestClient,
    changes: dict,
    field_name: str,
) -> None:
    response = _validate(client, updated(VALID_APPLICATION, changes))

    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"][-1] == field_name
    assert STUDENT_SSN not in response.text


@pytest.mark.parametrize(
    ("payload", "field_name"),
    [
        (without(VALID_APPLICATION, "studentInfo"), "studentInfo"),
        (without(VALID_APPLICATION, "studentInfo.dateOfBirth"), "dateOfBirth"),
        (without(VALID_APPLICATION, "income.studentIncome"), "studentIncome"),
    ],
)
def test_missing_structural_fields_return_422(
    client: TestClient,
    payload: dict,
    field_name: str,
) -> None:
    response = _validate(client, payload)

    assert response.status_code == 422
    locations = [part for error in response.json()["detail"] for part in error["loc"]]
    assert field_name in locations
    assert STUDENT_SSN not in response.text


def test_schema_errors_do_not_echo_an_ssn(client: TestClient) -> None:
    numeric_student = updated(VALID_APPLICATION, {"studentInfo": {"ssn": 123456789}})
    numeric_spouse = updated(
        VALID_APPLICATION,
        {"maritalStatus": "married", "spouseInfo": {"ssn": 987654321}},
    )

    student_response = _validate(client, numeric_student)
    spouse_response = _validate(client, numeric_spouse)

    assert student_response.status_code == 422
    assert spouse_response.status_code == 422
    assert "123456789" not in student_response.text
    assert "987654321" not in spouse_response.text


def test_business_failure_does_not_echo_a_spouse_ssn(client: TestClient) -> None:
    payload = updated(
        VALID_APPLICATION,
        {
            "maritalStatus": "married",
            "spouseInfo": {"firstName": "Alex", "lastName": "Smith", "ssn": "123-45-6789"},
        },
    )

    response = _validate(client, payload)
    marital = _results(response.json())["MARITAL_STATUS"]

    assert response.status_code == 200
    assert marital["status"] == "FAIL"
    assert marital["fields"] == ["spouseInfo.ssn"]
    assert "123-45-6789" not in response.text
