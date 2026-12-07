"""The seven edits, in the order a response lists them."""

from app.engine import EditRule
from app.rules.dependent_parent_income import DependentParentIncomeRule
from app.rules.household import HouseholdRule
from app.rules.income_validation import IncomeValidationRule
from app.rules.marital_status import MaritalStatusRule
from app.rules.ssn_format import SsnFormatRule
from app.rules.state_code import StateCodeRule
from app.rules.student_age import StudentAgeRule


def default_rules() -> tuple[EditRule, ...]:
    return (
        StudentAgeRule(),
        SsnFormatRule(),
        DependentParentIncomeRule(),
        IncomeValidationRule(),
        HouseholdRule(),
        StateCodeRule(),
        MaritalStatusRule(),
    )
