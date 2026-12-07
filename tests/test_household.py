"""College count cannot exceed household count.

Negative counts are structurally invalid. The household model rejects them
with ge=0, so this rule only compares two counts that are already zero or greater.
"""

from datetime import date
from typing import Any

import pytest
from pydantic import ValidationError

from app.models import FAFSAApplication
from app.results import RuleStatus, Severity
from app.rules.household import HouseholdRule
from tests.test_models import VALID_APPLICATION, updated

RULE = HouseholdRule()
REFERENCE_DATE = date(2024, 6, 15)
COLLEGE = "household.numberInCollege"
HOUSEHOLD = "household.numberInHousehold"
FIELDS = [COLLEGE, HOUSEHOLD]


def _evaluate(college: int, household: int):
    payload = updated(
        VALID_APPLICATION,
        {"household": {"numberInCollege": college, "numberInHousehold": household}},
    )
    application = FAFSAApplication.model_validate(payload)
    return RULE.evaluate(application, REFERENCE_DATE)


def test_negative_household_count_is_rejected_by_the_schema() -> None:
    payload: dict[str, Any] = updated(
        VALID_APPLICATION,
        {"household": {"numberInHousehold": -1}},
    )

    with pytest.raises(ValidationError):
        FAFSAApplication.model_validate(payload)


def test_college_count_less_than_household_passes() -> None:
    result = _evaluate(1, 4)

    assert result.rule_id == "HOUSEHOLD_COLLEGE_COUNT"
    assert result.status is RuleStatus.PASS
    assert result.severity is Severity.ERROR
    assert result.fields == FIELDS


def test_college_count_equal_to_household_passes() -> None:
    result = _evaluate(2, 2)

    assert result.status is RuleStatus.PASS
    assert result.fields == FIELDS


def test_college_count_greater_than_household_fails() -> None:
    result = _evaluate(5, 2)

    assert result.status is RuleStatus.FAIL
    assert result.severity is Severity.ERROR
    assert result.fields == FIELDS


def test_college_count_of_zero_passes() -> None:
    result = _evaluate(0, 4)

    assert result.status is RuleStatus.PASS
    assert result.fields == FIELDS


def test_household_of_one_with_no_one_in_college_passes() -> None:
    result = _evaluate(0, 1)

    assert result.status is RuleStatus.PASS


def test_household_of_one_with_one_in_college_passes() -> None:
    result = _evaluate(1, 1)

    assert result.status is RuleStatus.PASS
    assert result.fields == FIELDS


def test_household_of_one_with_two_in_college_fails() -> None:
    result = _evaluate(2, 1)

    assert result.status is RuleStatus.FAIL
    assert result.fields == FIELDS


def test_both_counts_zero_passes() -> None:
    result = _evaluate(0, 0)

    assert result.status is RuleStatus.PASS
    assert result.fields == FIELDS
