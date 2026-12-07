"""Number in college cannot exceed number in household."""

from datetime import date

from app.engine import EditRule
from app.models import FAFSAApplication
from app.results import RuleResult, RuleStatus, Severity

FIELDS = ["household.numberInCollege", "household.numberInHousehold"]


class HouseholdRule(EditRule):
    rule_id = "HOUSEHOLD_COLLEGE_COUNT"
    description = "Number in college cannot exceed number in household."
    severity = Severity.ERROR

    def evaluate(self, application: FAFSAApplication, reference_date: date) -> RuleResult:
        del reference_date
        college = application.household.number_in_college
        household = application.household.number_in_household
        if college > household:
            return self.result(
                RuleStatus.FAIL,
                "Number in college cannot exceed number in household.",
                FIELDS,
            )
        return self.result(
            RuleStatus.PASS,
            "Number in college does not exceed number in household.",
            FIELDS,
        )
