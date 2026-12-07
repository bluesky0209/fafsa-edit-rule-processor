"""Run a caller-supplied list of edit rules."""

from abc import ABC, abstractmethod
from collections.abc import Sequence
from datetime import date

from app.models import FAFSAApplication
from app.results import RuleResult, RuleStatus, Severity, ValidationReport


class EditRule(ABC):
    """One edit.

    A subclass sets ``rule_id``, ``description``, and ``severity``, and
    implements ``evaluate``. Pass an instance to ``ValidationEngine`` to
    register it. The engine does not import a fixed catalog.
    """

    rule_id: str
    description: str
    severity: Severity

    def result(self, status: RuleStatus, message: str, fields: list[str]) -> RuleResult:
        return RuleResult(
            rule_id=self.rule_id,
            status=status,
            severity=self.severity,
            message=message,
            fields=list(fields),
        )

    @abstractmethod
    def evaluate(self, application: FAFSAApplication, reference_date: date) -> RuleResult:
        """Return one finding. Ordinary invalid data is a result, not an exception."""
        raise NotImplementedError


class ValidationEngine:
    """Apply every rule and return one report.

    Rules run in the order given. A failed rule does not stop the later rules.
    ``reference_date`` is the date age rules use, so tests do not depend on today.
    """

    def __init__(self, rules: Sequence[EditRule]) -> None:
        seen: set[str] = set()
        for rule in rules:
            if rule.rule_id in seen:
                raise ValueError(f"Duplicate rule id: {rule.rule_id}")
            seen.add(rule.rule_id)
        self._rules = tuple(rules)

    def validate(self, application: FAFSAApplication, reference_date: date) -> ValidationReport:
        results = [rule.evaluate(application, reference_date) for rule in self._rules]
        return ValidationReport.from_results(results, reference_date)
