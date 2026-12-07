"""Parent income must be present when the student is dependent."""

from datetime import date

from app.engine import EditRule
from app.models import DependencyStatus, FAFSAApplication
from app.results import RuleResult, RuleStatus, Severity

PARENT_INCOME_FIELD = "income.parentIncome"


class DependentParentIncomeRule(EditRule):
    rule_id = "DEPENDENT_PARENT_INCOME"
    description = "Parent income is required when the student is dependent."
    severity = Severity.ERROR

    def evaluate(self, application: FAFSAApplication, reference_date: date) -> RuleResult:
        del reference_date
        if application.dependency_status is not DependencyStatus.DEPENDENT:
            return self.result(
                RuleStatus.NOT_APPLICABLE,
                "Parent income is not required when the student is independent.",
                ["dependencyStatus"],
            )
        if application.income.parent_income is None:
            return self.result(
                RuleStatus.FAIL,
                "Parent income is required when the student is dependent.",
                [PARENT_INCOME_FIELD],
            )
        return self.result(
            RuleStatus.PASS,
            "Parent income is present.",
            [PARENT_INCOME_FIELD],
        )
