"""Boundary cases for the student age edit.

Age is the number of completed years on a fixed reference date. A February 29
birthday counts on February 29 in a leap year and on March 1 in a non-leap year.
There is no maximum age.
"""

from datetime import date

from app.models import FAFSAApplication
from app.results import RuleStatus, Severity
from app.rules.student_age import StudentAgeRule
from tests.test_models import VALID_APPLICATION, updated

RULE = StudentAgeRule()


def _born(iso_date: str) -> FAFSAApplication:
    payload = updated(VALID_APPLICATION, {"studentInfo": {"dateOfBirth": iso_date}})
    return FAFSAApplication.model_validate(payload)


def _evaluate(iso_date: str, reference_date: date):
    return RULE.evaluate(_born(iso_date), reference_date)


def test_student_aged_13_fails() -> None:
    result = _evaluate("2011-06-15", date(2024, 6, 15))

    assert result.rule_id == "STUDENT_AGE"
    assert result.status is RuleStatus.FAIL
    assert result.severity is Severity.ERROR
    assert result.fields == ["studentInfo.dateOfBirth"]
    assert "13" in result.message
    assert "14" in result.message


def test_student_exactly_14_passes() -> None:
    result = _evaluate("2010-06-15", date(2024, 6, 15))

    assert result.status is RuleStatus.PASS
    assert result.fields == ["studentInfo.dateOfBirth"]


def test_student_older_than_14_passes() -> None:
    result = _evaluate("2003-05-15", date(2024, 6, 15))

    assert result.status is RuleStatus.PASS


def test_fourteenth_birthday_tomorrow_fails() -> None:
    result = _evaluate("2010-06-16", date(2024, 6, 15))

    assert result.status is RuleStatus.FAIL
    assert result.fields == ["studentInfo.dateOfBirth"]


def test_fourteenth_birthday_today_passes() -> None:
    result = _evaluate("2006-03-01", date(2020, 3, 1))

    assert result.status is RuleStatus.PASS


def test_future_date_of_birth_fails() -> None:
    result = _evaluate("2025-01-01", date(2024, 6, 15))

    assert result.status is RuleStatus.FAIL
    assert result.fields == ["studentInfo.dateOfBirth"]


def test_student_older_than_120_still_passes() -> None:
    result = _evaluate("1900-01-01", date(2024, 6, 15))

    assert result.status is RuleStatus.PASS


def test_leap_day_birthday_is_not_reached_on_february_28() -> None:
    result = _evaluate("2004-02-29", date(2018, 2, 28))

    assert result.status is RuleStatus.FAIL
    assert "13" in result.message


def test_leap_day_birthday_is_reached_on_march_1_in_a_non_leap_year() -> None:
    result = _evaluate("2004-02-29", date(2018, 3, 1))

    assert result.status is RuleStatus.PASS


def test_leap_day_birthday_counts_on_february_29() -> None:
    result = _evaluate("2004-02-29", date(2016, 2, 29))

    assert result.status is RuleStatus.FAIL
    assert "12" in result.message
