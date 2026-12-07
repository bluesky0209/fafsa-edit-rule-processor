"""Student must be at least 14 completed years old on the reference date."""

from datetime import date

from app.engine import EditRule
from app.models import FAFSAApplication
from app.results import RuleResult, RuleStatus, Severity

MINIMUM_AGE = 14
DATE_OF_BIRTH_FIELD = "studentInfo.dateOfBirth"


def completed_years(born: date, as_of: date) -> int:
    """Return how many birthdays have occurred from ``born`` through ``as_of``.

    A February 29 birthday is reached on February 29 when that day exists.
    In a non-leap year it is reached on March 1, because February 28 is still
    the day before that birthday.
    """

    years = as_of.year - born.year
    if (as_of.month, as_of.day) < (born.month, born.day):
        years -= 1
    return years


class StudentAgeRule(EditRule):
    rule_id = "STUDENT_AGE"
    description = "Student must be at least 14 years old."
    severity = Severity.ERROR

    def evaluate(self, application: FAFSAApplication, reference_date: date) -> RuleResult:
        years = completed_years(application.student_info.date_of_birth, reference_date)
        if years < MINIMUM_AGE:
            return self.result(
                RuleStatus.FAIL,
                f"Student is {years} years old; the minimum age is {MINIMUM_AGE}.",
                [DATE_OF_BIRTH_FIELD],
            )
        return self.result(
            RuleStatus.PASS,
            f"Student is {years} years old, which meets the minimum age of {MINIMUM_AGE}.",
            [DATE_OF_BIRTH_FIELD],
        )
