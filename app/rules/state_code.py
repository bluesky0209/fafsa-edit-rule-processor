"""State-code edit."""

from datetime import date

from app.engine import EditRule
from app.models import FAFSAApplication
from app.results import RuleResult, RuleStatus, Severity


class StateCodeRule(EditRule):
    rule_id = "STATE_CODE"
    description = "State of legal residence must be an uppercase US state abbreviation."
    severity = Severity.ERROR

    def evaluate(self, application: FAFSAApplication, reference_date: date) -> RuleResult:
        del application, reference_date
        return self.result(RuleStatus.NOT_APPLICABLE, "not implemented", [])
