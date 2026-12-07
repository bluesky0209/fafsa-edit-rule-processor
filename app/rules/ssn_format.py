"""SSN format edit. The format check is intentionally not implemented yet."""

from datetime import date

from app.engine import EditRule
from app.models import FAFSAApplication
from app.results import RuleResult, RuleStatus, Severity


class SsnFormatRule(EditRule):
    rule_id = "SSN_FORMAT"
    description = "Student SSN must be exactly nine ASCII digits."
    severity = Severity.ERROR

    def evaluate(self, application: FAFSAApplication, reference_date: date) -> RuleResult:
        del application, reference_date
        return self.result(RuleStatus.NOT_APPLICABLE, "not implemented", [])
