"""State of legal residence must be one of the 50 uppercase US abbreviations.

DC and the inhabited territories are excluded. That is the scope chosen for
this assignment, not a claim about real FAFSA eligibility. Lowercase and
whitespace are not normalized.
"""

from datetime import date

import pytest

from app.models import FAFSAApplication
from app.results import RuleStatus, Severity
from app.rules.state_code import StateCodeRule
from tests.test_models import VALID_APPLICATION, updated

RULE = StateCodeRule()
REFERENCE_DATE = date(2024, 6, 15)
STATE_FIELD = "stateOfResidence"
STATE_CODES = (
    "AL", "AK", "AZ", "AR", "CA", "CO", "CT", "DE", "FL", "GA",
    "HI", "ID", "IL", "IN", "IA", "KS", "KY", "LA", "ME", "MD",
    "MA", "MI", "MN", "MS", "MO", "MT", "NE", "NV", "NH", "NJ",
    "NM", "NY", "NC", "ND", "OH", "OK", "OR", "PA", "RI", "SC",
    "SD", "TN", "TX", "UT", "VT", "VA", "WA", "WV", "WI", "WY",
)


def _evaluate(state: str):
    payload = updated(VALID_APPLICATION, {"stateOfResidence": state})
    application = FAFSAApplication.model_validate(payload)
    return RULE.evaluate(application, REFERENCE_DATE)


def test_state_catalog_contains_fifty_codes_including_ca_ny_and_tx() -> None:
    assert len(STATE_CODES) == 50
    assert {"CA", "NY", "TX"} <= set(STATE_CODES)


@pytest.mark.parametrize("state", STATE_CODES)
def test_uppercase_state_abbreviation_passes(state: str) -> None:
    result = _evaluate(state)

    assert result.rule_id == "STATE_CODE"
    assert result.status is RuleStatus.PASS
    assert result.severity is Severity.ERROR
    assert result.fields == [STATE_FIELD]


@pytest.mark.parametrize(
    "state",
    ["XX", "", "CAL", "ca", " CA ", "DC", "PR", "GU", "VI", "AS", "MP"],
)
def test_unsupported_state_text_fails(state: str) -> None:
    result = _evaluate(state)

    assert result.status is RuleStatus.FAIL
    assert result.severity is Severity.ERROR
    assert result.fields == [STATE_FIELD]
    if state.strip():
        assert state not in result.message
