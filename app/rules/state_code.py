"""State of legal residence must be one of the 50 uppercase US abbreviations."""

from datetime import date

from app.engine import EditRule
from app.models import FAFSAApplication
from app.results import RuleResult, RuleStatus, Severity

STATE_FIELD = "stateOfResidence"
STATE_CODES = frozenset(
    {
        "AL", "AK", "AZ", "AR", "CA", "CO", "CT", "DE", "FL", "GA",
        "HI", "ID", "IL", "IN", "IA", "KS", "KY", "LA", "ME", "MD",
        "MA", "MI", "MN", "MS", "MO", "MT", "NE", "NV", "NH", "NJ",
        "NM", "NY", "NC", "ND", "OH", "OK", "OR", "PA", "RI", "SC",
        "SD", "TN", "TX", "UT", "VT", "VA", "WA", "WV", "WI", "WY",
    }
)


class StateCodeRule(EditRule):
    rule_id = "STATE_CODE"
    description = "State of legal residence must be an uppercase US state abbreviation."
    severity = Severity.ERROR

    def evaluate(self, application: FAFSAApplication, reference_date: date) -> RuleResult:
        del reference_date
        if application.state_of_residence in STATE_CODES:
            return self.result(
                RuleStatus.PASS,
                "State abbreviation is recognized.",
                [STATE_FIELD],
            )
        return self.result(
            RuleStatus.FAIL,
            "Use a two-letter state abbreviation.",
            [STATE_FIELD],
        )
