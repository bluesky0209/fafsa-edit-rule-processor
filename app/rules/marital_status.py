"""Spouse name and a nine-digit SSN are required when the student is married."""

from datetime import date

from app.engine import EditRule
from app.models import FAFSAApplication, MaritalStatus
from app.results import RuleResult, RuleStatus, Severity
from app.rules.ssn_format import is_nine_ascii_digits

FIRST_NAME_FIELD = "spouseInfo.firstName"
LAST_NAME_FIELD = "spouseInfo.lastName"
SPOUSE_SSN_FIELD = "spouseInfo.ssn"
SPOUSE_FIELDS = [FIRST_NAME_FIELD, LAST_NAME_FIELD, SPOUSE_SSN_FIELD]


def _name_present(value: str | None) -> bool:
    return value is not None and value.strip() != ""


class MaritalStatusRule(EditRule):
    rule_id = "MARITAL_STATUS"
    description = "Spouse name and a nine-digit SSN are required when the student is married."
    severity = Severity.ERROR

    def evaluate(self, application: FAFSAApplication, reference_date: date) -> RuleResult:
        del reference_date
        if application.marital_status is not MaritalStatus.MARRIED:
            return self.result(
                RuleStatus.NOT_APPLICABLE,
                "Spouse information is not required when the student is single.",
                ["maritalStatus"],
            )
        spouse = application.spouse_info
        missing: list[str] = []
        if spouse is None or not _name_present(spouse.first_name):
            missing.append(FIRST_NAME_FIELD)
        if spouse is None or not _name_present(spouse.last_name):
            missing.append(LAST_NAME_FIELD)
        if spouse is None or spouse.ssn is None or not is_nine_ascii_digits(spouse.ssn):
            missing.append(SPOUSE_SSN_FIELD)
        if missing:
            return self.result(
                RuleStatus.FAIL,
                "A married student needs a spouse first name, last name, and nine-digit SSN.",
                missing,
            )
        return self.result(
            RuleStatus.PASS,
            "Spouse name and SSN are present.",
            list(SPOUSE_FIELDS),
        )
