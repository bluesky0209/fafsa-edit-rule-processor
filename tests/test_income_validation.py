
from datetime import date
from typing import Any

from app.models import FAFSAApplication
from app.results import RuleStatus, Severity
from app.rules.income_validation import IncomeValidationRule
from tests.test_models import VALID_APPLICATION, updated, without

RULE = IncomeValidationRule()
REFERENCE_DATE = date(2024, 6, 15)
STUDENT_INCOME = "income.studentIncome"
PARENT_INCOME = "income.parentIncome"


def _evaluate(payload: dict[str, Any]):
    application = FAFSAApplication.model_validate(payload)
    return RULE.evaluate(application, REFERENCE_DATE)


def test_positive_student_and_parent_income_passes() -> None:
    result = _evaluate(VALID_APPLICATION)

    assert result.rule_id == "INCOME_NON_NEGATIVE"
    assert result.status is RuleStatus.PASS
    assert result.severity is Severity.ERROR
    assert result.fields == [STUDENT_INCOME, PARENT_INCOME]


def test_zero_student_and_parent_income_passes() -> None:
    result = _evaluate(
        updated(VALID_APPLICATION, {"income": {"studentIncome": 0, "parentIncome": 0}})
    )

    assert result.status is RuleStatus.PASS
    assert result.fields == [STUDENT_INCOME, PARENT_INCOME]


def test_negative_student_income_fails() -> None:
    result = _evaluate(updated(VALID_APPLICATION, {"income": {"studentIncome": -1000}}))

    assert result.status is RuleStatus.FAIL
    assert result.severity is Severity.ERROR
    assert result.fields == [STUDENT_INCOME]
    assert "-1000" not in result.message


def test_negative_parent_income_fails() -> None:
    result = _evaluate(updated(VALID_APPLICATION, {"income": {"parentIncome": -2500}}))

    assert result.status is RuleStatus.FAIL
    assert result.fields == [PARENT_INCOME]
    assert "-2500" not in result.message


def test_both_income_values_negative_names_both_fields() -> None:
    result = _evaluate(
        updated(
            VALID_APPLICATION,
            {"income": {"studentIncome": -1000, "parentIncome": -2500}},
        )
    )

    assert result.status is RuleStatus.FAIL
    assert result.fields == [STUDENT_INCOME, PARENT_INCOME]
    assert "-1000" not in result.message
    assert "-2500" not in result.message


def test_missing_parent_income_is_ignored() -> None:
    result = _evaluate(without(VALID_APPLICATION, "income.parentIncome"))

    assert result.status is RuleStatus.PASS
    assert result.fields == [STUDENT_INCOME]


def test_independent_student_with_negative_parent_income_fails() -> None:
    result = _evaluate(
        updated(
            VALID_APPLICATION,
            {"dependencyStatus": "independent", "income": {"parentIncome": -2500}},
        )
    )

    assert result.status is RuleStatus.FAIL
    assert result.fields == [PARENT_INCOME]
    assert "-2500" not in result.message
