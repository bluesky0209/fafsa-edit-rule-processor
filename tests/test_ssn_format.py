"""SSN format cases. The accepted shape is exactly nine ASCII digits.

The values below are synthetic. A failure message must not repeat the SSN.
"""

from datetime import date

import pytest

from app.models import FAFSAApplication
from app.results import RuleStatus, Severity
from app.rules.ssn_format import SsnFormatRule
from tests.test_models import VALID_APPLICATION, updated

RULE = SsnFormatRule()
REFERENCE_DATE = date(2024, 6, 15)
FULLWIDTH_DIGITS = "\uff11\uff12\uff13\uff14\uff15\uff16\uff17\uff18\uff19"


def _evaluate(ssn: str):
    payload = updated(VALID_APPLICATION, {"studentInfo": {"ssn": ssn}})
    application = FAFSAApplication.model_validate(payload)
    return RULE.evaluate(application, REFERENCE_DATE)


def test_nine_digit_ssn_passes() -> None:
    result = _evaluate("123456789")

    assert result.rule_id == "SSN_FORMAT"
    assert result.status is RuleStatus.PASS
    assert result.severity is Severity.ERROR
    assert result.fields == ["studentInfo.ssn"]
    assert "123456789" not in result.message


def test_leading_zero_passes() -> None:
    result = _evaluate("012345678")

    assert result.status is RuleStatus.PASS
    assert result.fields == ["studentInfo.ssn"]
    assert "012345678" not in result.message


@pytest.mark.parametrize(
    "ssn",
    [
        "12345678",
        "1234567890",
        "ABCDEFGHI",
        "123-45-6789",
        " 123456789 ",
        "",
        FULLWIDTH_DIGITS,
    ],
)
def test_ssn_that_is_not_nine_ascii_digits_fails(ssn: str) -> None:
    result = _evaluate(ssn)

    assert result.rule_id == "SSN_FORMAT"
    assert result.status is RuleStatus.FAIL
    assert result.severity is Severity.ERROR
    assert result.fields == ["studentInfo.ssn"]
    if ssn:
        assert ssn not in result.message
