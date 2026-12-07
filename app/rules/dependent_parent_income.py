"""Dependent parent-income edit. The check is intentionally not implemented yet."""

from datetime import date

from app.engine import EditRule
from app.models import FAFSAApplication
from app.results import RuleResult, RuleStatus, Severity


class DependentParentIncomeRule(EditRule):
    rule_id = "DEPENDENT_PARENT_INCOME"
    description = "Parent income is required when the student is dependent."
    severity = Severity.ERROR

    def evaluate(self, application: FAFSAApplication, reference_date: date) -> RuleResult:
        del application, reference_date
        return self.result(RuleStatus.PASS, "not implemented", [])
