"""Student age edit. The age calculation is intentionally not implemented yet."""

from datetime import date

from app.engine import EditRule
from app.models import FAFSAApplication
from app.results import RuleResult, RuleStatus, Severity


class StudentAgeRule(EditRule):
    rule_id = "STUDENT_AGE"
    description = "Student must be at least 14 years old."
    severity = Severity.ERROR

    def evaluate(self, application: FAFSAApplication, reference_date: date) -> RuleResult:
        del application, reference_date
        return self.result(RuleStatus.NOT_APPLICABLE, "not implemented", [])
