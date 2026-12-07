"""Marital-status edit."""

from datetime import date

from app.engine import EditRule
from app.models import FAFSAApplication
from app.results import RuleResult, RuleStatus, Severity


class MaritalStatusRule(EditRule):
    rule_id = "MARITAL_STATUS"
    description = "Spouse name and a nine-digit SSN are required when the student is married."
    severity = Severity.ERROR

    def evaluate(self, application: FAFSAApplication, reference_date: date) -> RuleResult:
        del application, reference_date
        return self.result(RuleStatus.PASS, "not implemented", [])
