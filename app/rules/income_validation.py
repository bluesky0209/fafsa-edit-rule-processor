"""Supplied income amounts cannot be negative."""

from datetime import date

from app.engine import EditRule
from app.models import FAFSAApplication
from app.results import RuleResult, RuleStatus, Severity

STUDENT_INCOME_FIELD = "income.studentIncome"
PARENT_INCOME_FIELD = "income.parentIncome"


class IncomeValidationRule(EditRule):
    rule_id = "INCOME_NON_NEGATIVE"
    description = "Supplied student and parent income amounts cannot be negative."
    severity = Severity.ERROR

    def evaluate(self, application: FAFSAApplication, reference_date: date) -> RuleResult:
        del reference_date
        invalid: list[str] = []
        checked = [STUDENT_INCOME_FIELD]
        if application.income.student_income < 0:
            invalid.append(STUDENT_INCOME_FIELD)
        parent_income = application.income.parent_income
        if parent_income is not None:
            checked.append(PARENT_INCOME_FIELD)
            if parent_income < 0:
                invalid.append(PARENT_INCOME_FIELD)
        if invalid:
            return self.result(
                RuleStatus.FAIL,
                "Income cannot be negative.",
                invalid,
            )
        return self.result(
            RuleStatus.PASS,
            "Supplied income amounts are not negative.",
            checked,
        )
