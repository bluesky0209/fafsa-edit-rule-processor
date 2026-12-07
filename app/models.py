"""Request schema for a FAFSA application.

These models check JSON shape and data types. The seven edit rules run later,
so a negative income, a bad state code, or a missing parent income is kept.
"""

from datetime import date
from enum import Enum

from pydantic import BaseModel, ConfigDict, Field


class _Schema(BaseModel):
    model_config = ConfigDict(populate_by_name=True, extra="forbid")


class DependencyStatus(str, Enum):
    DEPENDENT = "dependent"
    INDEPENDENT = "independent"


class MaritalStatus(str, Enum):
    SINGLE = "single"
    MARRIED = "married"


class StudentInfo(_Schema):
    first_name: str = Field(alias="firstName", strict=True)
    last_name: str = Field(alias="lastName", strict=True)
    ssn: str = Field(strict=True)
    date_of_birth: date = Field(alias="dateOfBirth")


class SpouseInfo(_Schema):
    first_name: str | None = Field(default=None, alias="firstName", strict=True)
    last_name: str | None = Field(default=None, alias="lastName", strict=True)
    ssn: str | None = Field(default=None, strict=True)


class Household(_Schema):
    number_in_household: int = Field(alias="numberInHousehold", ge=0, strict=True)
    number_in_college: int = Field(alias="numberInCollege", ge=0, strict=True)


class Income(_Schema):
    student_income: int = Field(alias="studentIncome", strict=True)
    parent_income: int | None = Field(default=None, alias="parentIncome", strict=True)


class FAFSAApplication(_Schema):
    student_info: StudentInfo = Field(alias="studentInfo")
    dependency_status: DependencyStatus = Field(alias="dependencyStatus")
    marital_status: MaritalStatus = Field(alias="maritalStatus")
    spouse_info: SpouseInfo | None = Field(default=None, alias="spouseInfo")
    household: Household
    income: Income
    state_of_residence: str = Field(alias="stateOfResidence", strict=True)
