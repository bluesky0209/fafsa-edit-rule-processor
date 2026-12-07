
from datetime import date

from app.engine import EditRule
from app.models import FAFSAApplication
from app.results import RuleResult, RuleStatus, Severity


class IncomeValidationRule(EditRule):
    rule_id = "INCOME_NON_NEGATIVE"
    description = "Supplied student and parent income amounts cannot be negative."
    severity = Severity.ERROR

    def evaluate(self, application: FAFSAApplication, reference_date: date) -> RuleResult:
        del application, reference_date
        return self.result(RuleStatus.NOT_APPLICABLE, "not implemented", [])
