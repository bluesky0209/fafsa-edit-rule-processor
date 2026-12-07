"""Engine tests use stub rules. The seven FAFSA edits are not involved."""

from datetime import date

from app.engine import EditRule, ValidationEngine
from app.models import FAFSAApplication
from app.results import ApplicationStatus, RuleStatus, Severity
from tests.test_models import VALID_APPLICATION

REFERENCE_DATE = date(2024, 6, 15)


class StubRule(EditRule):
    def __init__(
        self,
        rule_id: str,
        status: RuleStatus,
        severity: Severity = Severity.ERROR,
        message: str = "checked",
        fields: list[str] | None = None,
    ) -> None:
        self.rule_id = rule_id
        self.description = f"Stub {rule_id}"
        self.severity = severity
        self._status = status
        self._message = message
        self._fields = [] if fields is None else fields
        self.calls = 0
        self.seen_date: date | None = None
        self.seen_application: FAFSAApplication | None = None

    def evaluate(self, application: FAFSAApplication, reference_date: date):
        self.calls += 1
        self.seen_date = reference_date
        self.seen_application = application
        return self.result(self._status, self._message, self._fields)


def application() -> FAFSAApplication:
    return FAFSAApplication.model_validate(VALID_APPLICATION)


def test_passing_rule_returns_a_valid_report() -> None:
    rule = StubRule("PASSING", RuleStatus.PASS, message="All good.", fields=["stateOfResidence"])
    report = ValidationEngine([rule]).validate(application(), REFERENCE_DATE)

    assert report.status is ApplicationStatus.VALID
    assert report.reference_date == REFERENCE_DATE
    assert report.summary.passed == 1
    assert report.summary.failed == 0
    assert report.summary.not_applicable == 0
    assert report.results[0].rule_id == "PASSING"
    assert report.results[0].status is RuleStatus.PASS
    assert report.results[0].severity is Severity.ERROR
    assert report.results[0].message == "All good."
    assert report.results[0].fields == ["stateOfResidence"]
    assert rule.seen_date == REFERENCE_DATE


def test_failing_error_marks_the_application_invalid() -> None:
    report = ValidationEngine(
        [StubRule("BROKEN", RuleStatus.FAIL, Severity.ERROR, "Fix the field.", ["income.studentIncome"])]
    ).validate(application(), REFERENCE_DATE)

    assert report.status is ApplicationStatus.INVALID
    assert report.summary.failed == 1
    assert report.results[0].status is RuleStatus.FAIL
    assert report.results[0].severity is Severity.ERROR
    assert report.results[0].fields == ["income.studentIncome"]


def test_warning_failure_keeps_the_application_valid() -> None:
    report = ValidationEngine(
        [StubRule("SOFT", RuleStatus.FAIL, Severity.WARNING, "Review this value.", ["income.parentIncome"])]
    ).validate(application(), REFERENCE_DATE)

    assert report.status is ApplicationStatus.VALID
    assert report.summary.failed == 1
    assert report.results[0].severity is Severity.WARNING


def test_not_applicable_is_counted_separately() -> None:
    report = ValidationEngine(
        [StubRule("SKIP", RuleStatus.NOT_APPLICABLE, message="Does not apply.", fields=["maritalStatus"])]
    ).validate(application(), REFERENCE_DATE)

    assert report.status is ApplicationStatus.VALID
    assert report.summary.passed == 0
    assert report.summary.failed == 0
    assert report.summary.not_applicable == 1
    assert report.results[0].status is RuleStatus.NOT_APPLICABLE


def test_every_rule_runs_in_registration_order() -> None:
    rules = [
        StubRule("FIRST", RuleStatus.FAIL, Severity.ERROR, "First failed."),
        StubRule("SECOND", RuleStatus.FAIL, Severity.WARNING, "Second failed."),
        StubRule("THIRD", RuleStatus.PASS, message="Third passed."),
    ]
    payload = application()
    report = ValidationEngine(rules).validate(payload, REFERENCE_DATE)

    assert [result.rule_id for result in report.results] == ["FIRST", "SECOND", "THIRD"]
    assert [rule.calls for rule in rules] == [1, 1, 1]
    assert all(rule.seen_application is payload for rule in rules)
    assert report.status is ApplicationStatus.INVALID
    assert report.summary.passed == 1
    assert report.summary.failed == 2
    assert report.summary.not_applicable == 0


def test_duplicate_rule_id_is_rejected() -> None:
    try:
        ValidationEngine(
            [
                StubRule("AGE", RuleStatus.PASS),
                StubRule("AGE", RuleStatus.FAIL),
            ]
        )
    except ValueError as error:
        assert str(error) == "Duplicate rule id: AGE"
    else:
        raise AssertionError("duplicate rule id was accepted")


def test_engine_does_not_mutate_the_application() -> None:
    payload = application()
    before = payload.model_dump()

    ValidationEngine([StubRule("ONLY", RuleStatus.PASS)]).validate(payload, REFERENCE_DATE)

    assert payload.model_dump() == before


def test_engine_with_no_rules_is_valid() -> None:
    report = ValidationEngine([]).validate(application(), REFERENCE_DATE)

    assert report.status is ApplicationStatus.VALID
    assert report.results == []
    assert report.summary.passed == 0
    assert report.summary.failed == 0
    assert report.summary.not_applicable == 0


class _CallsSuper(EditRule):
    rule_id = "SUPER"
    description = "Calls the base method."
    severity = Severity.ERROR

    def evaluate(self, application: FAFSAApplication, reference_date: date):
        return super().evaluate(application, reference_date)


def test_base_evaluate_has_no_result() -> None:
    try:
        _CallsSuper().evaluate(application(), REFERENCE_DATE)
    except NotImplementedError:
        return
    raise AssertionError("base evaluate returned a result")
