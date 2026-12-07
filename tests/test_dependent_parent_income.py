"""Presence of parent income. Negative amounts belong to the income rule."""

from datetime import date

from app.models import FAFSAApplication
from app.results import RuleStatus, Severity
from app.rules.dependent_parent_income import DependentParentIncomeRule
from tests.test_models import VALID_APPLICATION, updated, without

RULE = DependentParentIncomeRule()
REFERENCE_DATE = date(2024, 6, 15)
PARENT_INCOME = "income.parentIncome"


def _evaluate(payload: dict):
    application = FAFSAApplication.model_validate(payload)
    return RULE.evaluate(application, REFERENCE_DATE)


def test_dependent_with_positive_parent_income_passes() -> None:
    result = _evaluate(VALID_APPLICATION)

    assert result.rule_id == "DEPENDENT_PARENT_INCOME"
    assert result.status is RuleStatus.PASS
    assert result.severity is Severity.ERROR
    assert result.fields == [PARENT_INCOME]


def test_dependent_with_zero_parent_income_passes() -> None:
    result = _evaluate(updated(VALID_APPLICATION, {"income": {"parentIncome": 0}}))

    assert result.status is RuleStatus.PASS
    assert result.fields == [PARENT_INCOME]


def test_dependent_with_missing_parent_income_fails() -> None:
    result = _evaluate(without(VALID_APPLICATION, "income.parentIncome"))

    assert result.status is RuleStatus.FAIL
    assert result.severity is Severity.ERROR
    assert result.fields == [PARENT_INCOME]


def test_dependent_with_null_parent_income_fails() -> None:
    result = _evaluate(updated(VALID_APPLICATION, {"income": {"parentIncome": None}}))

    assert result.status is RuleStatus.FAIL
    assert result.fields == [PARENT_INCOME]


def test_independent_with_missing_parent_income_is_not_applicable() -> None:
    payload = without(
        updated(VALID_APPLICATION, {"dependencyStatus": "independent"}),
        "income.parentIncome",
    )
    result = _evaluate(payload)

    assert result.status is RuleStatus.NOT_APPLICABLE


def test_independent_with_supplied_parent_income_is_not_applicable() -> None:
    result = _evaluate(updated(VALID_APPLICATION, {"dependencyStatus": "independent"}))

    assert result.rule_id == "DEPENDENT_PARENT_INCOME"
    assert result.status is RuleStatus.NOT_APPLICABLE


def test_dependent_with_negative_parent_income_passes_presence_rule() -> None:
    result = _evaluate(updated(VALID_APPLICATION, {"income": {"parentIncome": -1}}))

    assert result.status is RuleStatus.PASS
    assert result.fields == [PARENT_INCOME]
