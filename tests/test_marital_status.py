"""Spouse information is required only when the student is married.

Complete spouse information means a first name, a last name, and an SSN of
exactly nine ASCII digits. Blank and whitespace-only names are missing.
Single students do not apply to this rule.
"""

from datetime import date
from typing import Any

from app.models import FAFSAApplication
from app.results import RuleStatus, Severity
from app.rules.marital_status import MaritalStatusRule
from app.rules.ssn_format import is_nine_ascii_digits
from tests.test_models import VALID_APPLICATION, updated

RULE = MaritalStatusRule()
REFERENCE_DATE = date(2024, 6, 15)
FIRST_NAME = "spouseInfo.firstName"
LAST_NAME = "spouseInfo.lastName"
SPOUSE_SSN = "spouseInfo.ssn"
COMPLETE_SPOUSE = {
    "firstName": "Alex",
    "lastName": "Smith",
    "ssn": "012345678",
}


def _evaluate(payload: dict[str, Any]):
    application = FAFSAApplication.model_validate(payload)
    return RULE.evaluate(application, REFERENCE_DATE)


def _married(spouse: dict[str, Any] | None) -> dict[str, Any]:
    return updated(VALID_APPLICATION, {"maritalStatus": "married", "spouseInfo": spouse})


def test_nine_digit_helper_defines_a_complete_spouse_ssn() -> None:
    assert is_nine_ascii_digits(COMPLETE_SPOUSE["ssn"])
    assert not is_nine_ascii_digits("123-45-6789")


def test_single_without_spouse_information_is_not_applicable() -> None:
    result = _evaluate(VALID_APPLICATION)

    assert result.rule_id == "MARITAL_STATUS"
    assert result.status is RuleStatus.NOT_APPLICABLE
    assert result.severity is Severity.ERROR


def test_single_with_spouse_information_is_not_applicable() -> None:
    result = _evaluate(updated(VALID_APPLICATION, {"spouseInfo": COMPLETE_SPOUSE}))

    assert result.status is RuleStatus.NOT_APPLICABLE


def test_married_with_complete_spouse_information_passes() -> None:
    result = _evaluate(_married(COMPLETE_SPOUSE))

    assert result.status is RuleStatus.PASS
    assert result.fields == [FIRST_NAME, LAST_NAME, SPOUSE_SSN]
    assert "012345678" not in result.message


def test_married_with_missing_spouse_information_fails() -> None:
    result = _evaluate(updated(VALID_APPLICATION, {"maritalStatus": "married"}))

    assert result.status is RuleStatus.FAIL
    assert result.fields == [FIRST_NAME, LAST_NAME, SPOUSE_SSN]


def test_married_with_null_spouse_fails() -> None:
    result = _evaluate(_married(None))

    assert result.status is RuleStatus.FAIL
    assert result.fields == [FIRST_NAME, LAST_NAME, SPOUSE_SSN]


def test_married_with_empty_spouse_object_fails() -> None:
    result = _evaluate(_married({}))

    assert result.status is RuleStatus.FAIL
    assert result.fields == [FIRST_NAME, LAST_NAME, SPOUSE_SSN]


def test_married_with_missing_first_name_fails() -> None:
    spouse = {"lastName": "Smith", "ssn": "012345678"}
    result = _evaluate(_married(spouse))

    assert result.status is RuleStatus.FAIL
    assert result.fields == [FIRST_NAME]


def test_married_with_missing_last_name_fails() -> None:
    spouse = {"firstName": "Alex", "ssn": "012345678"}
    result = _evaluate(_married(spouse))

    assert result.status is RuleStatus.FAIL
    assert result.fields == [LAST_NAME]


def test_married_with_missing_ssn_fails() -> None:
    spouse = {"firstName": "Alex", "lastName": "Smith"}
    result = _evaluate(_married(spouse))

    assert result.status is RuleStatus.FAIL
    assert result.fields == [SPOUSE_SSN]


def test_married_with_blank_or_whitespace_names_fails() -> None:
    spouse = {"firstName": "", "lastName": "   ", "ssn": "123456789"}
    result = _evaluate(_married(spouse))

    assert result.status is RuleStatus.FAIL
    assert result.fields == [FIRST_NAME, LAST_NAME]


def test_married_with_invalid_spouse_ssn_fails() -> None:
    spouse = {"firstName": "Alex", "lastName": "Smith", "ssn": "123-45-6789"}
    result = _evaluate(_married(spouse))

    assert result.status is RuleStatus.FAIL
    assert result.fields == [SPOUSE_SSN]
    assert "123-45-6789" not in result.message
