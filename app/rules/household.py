
from datetime import date

from app.engine import EditRule
from app.models import FAFSAApplication
from app.results import RuleResult, RuleStatus, Severity


class HouseholdRule(EditRule):
    rule_id = "HOUSEHOLD_COLLEGE_COUNT"
    description = "Number in college cannot exceed number in household."
    severity = Severity.ERROR

    def evaluate(self, application: FAFSAApplication, reference_date: date) -> RuleResult:
        del application, reference_date
        return self.result(RuleStatus.NOT_APPLICABLE, "not implemented", [])
