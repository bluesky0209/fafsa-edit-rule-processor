"""Findings produced by the validation engine."""

from datetime import date
from enum import Enum

from pydantic import BaseModel, ConfigDict, Field


class _ReportModel(BaseModel):
    model_config = ConfigDict(populate_by_name=True, extra="forbid")


class RuleStatus(str, Enum):
    PASS = "PASS"
    FAIL = "FAIL"
    NOT_APPLICABLE = "NOT_APPLICABLE"


class Severity(str, Enum):
    ERROR = "ERROR"
    WARNING = "WARNING"


class ApplicationStatus(str, Enum):
    VALID = "valid"
    INVALID = "invalid"


class RuleResult(_ReportModel):
    rule_id: str = Field(alias="ruleId")
    status: RuleStatus
    severity: Severity
    message: str
    fields: list[str]


class ValidationSummary(_ReportModel):
    passed: int
    failed: int
    not_applicable: int = Field(alias="notApplicable")


class ValidationReport(_ReportModel):
    status: ApplicationStatus
    reference_date: date = Field(alias="referenceDate")
    summary: ValidationSummary
    results: list[RuleResult]

    @classmethod
    def from_results(cls, results: list[RuleResult], reference_date: date) -> "ValidationReport":
        passed = 0
        failed = 0
        not_applicable = 0
        for result in results:
            if result.status is RuleStatus.PASS:
                passed += 1
            elif result.status is RuleStatus.FAIL:
                failed += 1
            else:
                not_applicable += 1
        has_error = any(
            result.status is RuleStatus.FAIL and result.severity is Severity.ERROR
            for result in results
        )
        return cls(
            status=ApplicationStatus.INVALID if has_error else ApplicationStatus.VALID,
            reference_date=reference_date,
            summary=ValidationSummary(
                passed=passed,
                failed=failed,
                not_applicable=not_applicable,
            ),
            results=list(results),
        )
