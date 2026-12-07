"""Schema tests for the FAFSA application payload.

Business edits such as age, SSN shape, and negative income are intentionally
not rejected here. Those values have to reach the rule engine.
"""

import copy
from datetime import date
from typing import Any

import pytest
from pydantic import ValidationError

from app.models import DependencyStatus, FAFSAApplication, MaritalStatus

VALID_APPLICATION: dict[str, Any] = {
    "studentInfo": {
        "firstName": "Jane",
        "lastName": "Smith",
        "ssn": "123456789",
        "dateOfBirth": "2003-05-15",
    },
    "dependencyStatus": "dependent",
    "maritalStatus": "single",
    "household": {
        "numberInHousehold": 4,
        "numberInCollege": 1,
    },
    "income": {
        "studentIncome": 5000,
        "parentIncome": 65000,
    },
    "stateOfResidence": "CA",
}

INVALID_APPLICATION: dict[str, Any] = {
    "studentInfo": {
        "firstName": "John",
        "lastName": "Doe",
        "ssn": "invalid",
        "dateOfBirth": "2015-01-01",
    },
    "dependencyStatus": "dependent",
    "maritalStatus": "married",
    "household": {
        "numberInHousehold": 2,
        "numberInCollege": 5,
    },
    "income": {
        "studentIncome": -1000,
    },
    "stateOfResidence": "XX",
}


def updated(payload: dict[str, Any], changes: dict[str, Any]) -> dict[str, Any]:
    """Deep-copy payload and overlay changes. Nested dictionaries merge."""

    merged = copy.deepcopy(payload)
    for key, value in changes.items():
        if isinstance(value, dict) and isinstance(merged.get(key), dict):
            merged[key] = updated(merged[key], value)
        else:
            merged[key] = copy.deepcopy(value)
    return merged


def without(payload: dict[str, Any], *paths: str) -> dict[str, Any]:
    """Deep-copy payload and delete each dotted path."""

    result = copy.deepcopy(payload)
    for path in paths:
        cursor = result
        parts = path.split(".")
        for part in parts[:-1]:
            cursor = cursor[part]
        del cursor[parts[-1]]
    return result


def assert_rejected_at(payload: dict[str, Any], *field_names: str) -> None:
    with pytest.raises(ValidationError) as caught:
        FAFSAApplication.model_validate(payload)
    locations = {str(part) for error in caught.value.errors() for part in error["loc"]}
    assert locations & set(field_names), caught.value


def test_valid_sample_parses() -> None:
    application = FAFSAApplication.model_validate(VALID_APPLICATION)

    assert application.student_info.first_name == "Jane"
    assert application.student_info.last_name == "Smith"
    assert application.student_info.ssn == "123456789"
    assert application.student_info.date_of_birth == date(2003, 5, 15)
    assert application.dependency_status is DependencyStatus.DEPENDENT
    assert application.marital_status is MaritalStatus.SINGLE
    assert application.spouse_info is None
    assert application.household.number_in_household == 4
    assert application.household.number_in_college == 1
    assert application.income.student_income == 5000
    assert application.income.parent_income == 65000
    assert application.state_of_residence == "CA"


def test_invalid_sample_keeps_business_violations() -> None:
    application = FAFSAApplication.model_validate(INVALID_APPLICATION)

    assert application.student_info.ssn == "invalid"
    assert application.student_info.date_of_birth == date(2015, 1, 1)
    assert application.dependency_status is DependencyStatus.DEPENDENT
    assert application.marital_status is MaritalStatus.MARRIED
    assert application.spouse_info is None
    assert application.household.number_in_household == 2
    assert application.household.number_in_college == 5
    assert application.income.student_income == -1000
    assert application.income.parent_income is None
    assert application.state_of_residence == "XX"


def test_optional_parent_income_and_spouse_shapes_are_accepted() -> None:
    omitted = FAFSAApplication.model_validate(without(VALID_APPLICATION, "income.parentIncome"))
    null_parent = FAFSAApplication.model_validate(
        updated(VALID_APPLICATION, {"income": {"parentIncome": None}})
    )
    null_spouse = FAFSAApplication.model_validate(
        updated(VALID_APPLICATION, {"spouseInfo": None})
    )
    empty_spouse = FAFSAApplication.model_validate(
        updated(VALID_APPLICATION, {"maritalStatus": "married", "spouseInfo": {}})
    )
    partial_spouse = FAFSAApplication.model_validate(
        updated(
            VALID_APPLICATION,
            {"spouseInfo": {"firstName": "Pat", "lastName": "  ", "ssn": ""}},
        )
    )
    zero_parent = FAFSAApplication.model_validate(
        updated(VALID_APPLICATION, {"income": {"parentIncome": 0}})
    )

    assert omitted.income.parent_income is None
    assert null_parent.income.parent_income is None
    assert null_spouse.spouse_info is None
    assert empty_spouse.spouse_info is not None
    assert empty_spouse.spouse_info.first_name is None
    assert empty_spouse.spouse_info.last_name is None
    assert empty_spouse.spouse_info.ssn is None
    assert partial_spouse.spouse_info is not None
    assert partial_spouse.spouse_info.first_name == "Pat"
    assert partial_spouse.spouse_info.last_name == "  "
    assert partial_spouse.spouse_info.ssn == ""
    assert zero_parent.income.parent_income == 0


def test_independent_student_and_complete_spouse_parse() -> None:
    application = FAFSAApplication.model_validate(
        updated(
            VALID_APPLICATION,
            {
                "dependencyStatus": "independent",
                "maritalStatus": "married",
                "spouseInfo": {
                    "firstName": "Alex",
                    "lastName": "Smith",
                    "ssn": "012345678",
                },
            },
        )
    )

    assert application.dependency_status is DependencyStatus.INDEPENDENT
    assert application.marital_status is MaritalStatus.MARRIED
    assert application.spouse_info is not None
    assert application.spouse_info.ssn == "012345678"


def test_schema_preserves_values_the_edit_rules_will_judge() -> None:
    application = FAFSAApplication.model_validate(
        updated(
            VALID_APPLICATION,
            {
                "studentInfo": {"ssn": "123-45-6789", "dateOfBirth": "2030-01-01"},
                "stateOfResidence": " ca ",
                "income": {"studentIncome": -1000},
                "household": {"numberInHousehold": 0, "numberInCollege": 0},
            },
        )
    )

    assert application.student_info.ssn == "123-45-6789"
    assert application.student_info.date_of_birth == date(2030, 1, 1)
    assert application.state_of_residence == " ca "
    assert application.income.student_income == -1000
    assert application.household.number_in_household == 0
    assert application.household.number_in_college == 0


def test_json_round_trip_uses_camel_case() -> None:
    valid = FAFSAApplication.model_validate(VALID_APPLICATION)
    invalid = FAFSAApplication.model_validate(INVALID_APPLICATION)

    assert valid.model_dump(mode="json", by_alias=True, exclude_none=True) == VALID_APPLICATION
    assert invalid.model_dump(mode="json", by_alias=True, exclude_none=True) == INVALID_APPLICATION


@pytest.mark.parametrize(
    ("payload", "field_names"),
    [
        (
            updated(VALID_APPLICATION, {"studentInfo": {"dateOfBirth": "2015-02-31"}}),
            ("dateOfBirth", "date_of_birth"),
        ),
        (
            updated(VALID_APPLICATION, {"studentInfo": {"dateOfBirth": "05-15-2003"}}),
            ("dateOfBirth", "date_of_birth"),
        ),
        (
            updated(VALID_APPLICATION, {"dependencyStatus": "Dependent"}),
            ("dependencyStatus", "dependency_status"),
        ),
        (
            updated(VALID_APPLICATION, {"maritalStatus": "divorced"}),
            ("maritalStatus", "marital_status"),
        ),
        (
            updated(VALID_APPLICATION, {"household": {"numberInHousehold": -1}}),
            ("numberInHousehold", "number_in_household"),
        ),
        (
            updated(VALID_APPLICATION, {"household": {"numberInCollege": -1}}),
            ("numberInCollege", "number_in_college"),
        ),
        (
            updated(VALID_APPLICATION, {"income": {"studentIncome": True}}),
            ("studentIncome", "student_income"),
        ),
        (
            updated(VALID_APPLICATION, {"income": {"parentIncome": False}}),
            ("parentIncome", "parent_income"),
        ),
        (
            updated(VALID_APPLICATION, {"income": {"studentIncome": 5000.5}}),
            ("studentIncome", "student_income"),
        ),
        (
            updated(VALID_APPLICATION, {"household": {"numberInHousehold": "4"}}),
            ("numberInHousehold", "number_in_household"),
        ),
        (
            updated(VALID_APPLICATION, {"studentInfo": {"ssn": 123456789}}),
            ("ssn",),
        ),
        (
            updated(VALID_APPLICATION, {"spouseInfo": {"ssn": 123456789}}),
            ("ssn",),
        ),
        (
            without(VALID_APPLICATION, "studentInfo"),
            ("studentInfo", "student_info"),
        ),
        (
            without(VALID_APPLICATION, "studentInfo.dateOfBirth"),
            ("dateOfBirth", "date_of_birth"),
        ),
        (
            without(VALID_APPLICATION, "income.studentIncome"),
            ("studentIncome", "student_income"),
        ),
        (
            updated(VALID_APPLICATION, {"notes": "extra"}),
            ("notes",),
        ),
        (
            updated(VALID_APPLICATION, {"studentInfo": {"middleName": "Q"}}),
            ("middleName", "middle_name"),
        ),
    ],
)
def test_malformed_payloads_are_rejected(payload: dict[str, Any], field_names: tuple[str, ...]) -> None:
    assert_rejected_at(payload, *field_names)
