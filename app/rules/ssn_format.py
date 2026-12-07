"""Student SSN must be exactly nine ASCII digits."""

import re
from datetime import date

from app.engine import EditRule
from app.models import FAFSAApplication
from app.results import RuleResult, RuleStatus, Severity

STUDENT_SSN_FIELD = "studentInfo.ssn"
_NINE_ASCII_DIGITS = re.compile(r"[0-9]{9}")


def is_nine_ascii_digits(value: str) -> bool:
    """Return whether ``value`` is nine characters from 0 through 9.

    ``\\d`` is not used. In Python it also matches digits from other alphabets,
    including the full-width digits this rule rejects.
    """

    return _NINE_ASCII_DIGITS.fullmatch(value) is not None


class SsnFormatRule(EditRule):
    rule_id = "SSN_FORMAT"
    description = "Student SSN must be exactly nine ASCII digits."
    severity = Severity.ERROR

    def evaluate(self, application: FAFSAApplication, reference_date: date) -> RuleResult:
        del reference_date
        if is_nine_ascii_digits(application.student_info.ssn):
            return self.result(
                RuleStatus.PASS,
                "Student SSN is exactly nine ASCII digits.",
                [STUDENT_SSN_FIELD],
            )
        return self.result(
            RuleStatus.FAIL,
            "Student SSN must be exactly nine ASCII digits.",
            [STUDENT_SSN_FIELD],
        )
