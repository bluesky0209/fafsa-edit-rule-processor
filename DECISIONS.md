# Design decisions

This note matches the code in the repository. It separates what the service does from what a later version could do.

Time spent: [fill in the actual hours]

## Rule representation

Each edit is a class that implements `EditRule`. The class carries an id, a description, a severity, and `evaluate(application, reference_date)`. `ValidationEngine` receives an ordered list of those objects. `app/rules/registry.py` builds the list of seven.

The conditions are ordinary Python. There are seven of them, each with boundary cases, and each one is unit tested. A JSON or YAML catalog would still need an expression language for age, SSN shape, and the spouse precondition, and that language would need its own tests. A database would add a service this assignment does not use. A rules DSL would spend the time budget on the DSL instead of the edits.

The minimum age is the constant `MINIMUM_AGE` in `app/rules/student_age.py`. Changing that number is a one-line code change plus the tests that lock it.

## Rule priority

Registration order is the response order:

1. `STUDENT_AGE`
2. `SSN_FORMAT`
3. `DEPENDENT_PARENT_INCOME`
4. `INCOME_NON_NEGATIVE`
5. `HOUSEHOLD_COLLEGE_COUNT`
6. `STATE_CODE`
7. `MARITAL_STATUS`

Order does not change pass or fail. The engine runs every rule, and no rule cancels or rewrites another. Order only keeps the JSON stable from request to request. The same body and the same `referenceDate` produce the same report.

A duplicate `rule_id` raises `ValueError` when the engine is constructed, so two copies of a rule cannot silently share one slot.

## Error handling

The invalid sample breaks several rules at once. The caller needs every finding in one response, so the engine does not stop at the first failure.

Two layers keep that possible:

- The Pydantic models answer "is this an application?" A bad date, an unknown enum, a missing structural field, a boolean sent as a number, a negative household count, or an extra field returns HTTP 422.
- The edits answer "does this application pass the rules?" Negative income, a bad SSN, a bad state, a missing parent income, a missing spouse, a young date of birth, and college greater than household are accepted by the schema and reported as findings. That response is HTTP 200. Overall `status` is `invalid` when any `FAIL` has severity `ERROR`.

An exception from a rule is a defect, not a finding. The client receives HTTP 500 and the sentence "The application could not be validated." The body does not include the exception text, a stack trace, or the request. The log line records the exception class name only.

## Rule conflicts

These seven rules do not contradict each other. A negative parent income, for example, passes the presence rule and fails the income rule. Both findings are returned.

If a future pair disagreed, the engine would still return both. It has no precedence table and does not drop a finding. Choosing a winner would hide a rule from the caller. Governing a real conflict would be a product decision: change one of the rules, or document that both findings are intentional.

## Performance

Each request does work proportional to the number of rules and holds one application in memory. The state set is a `frozenset`, so membership is a hash lookup. There is no database call and no per-rule I/O.

A batch endpoint would call the same engine in a loop. More than one process can sit behind a gateway because a request does not write shared state. The engine built for each request is a tuple of stateless rule objects.

Rule versioning by effective date is not implemented. `referenceDate` is only the clock for the age rule.

## Extensibility

A new edit is a new subclass, an instance added to `default_rules()`, and tests. The route and the engine stay as they are. The README has the steps.

`WARNING` already exists on the result model. A later warning rule can use it without a change to the status calculation.

## Severity levels

`ERROR` and `WARNING` are the severities. `PASS`, `FAIL`, and `NOT_APPLICABLE` are the rule statuses. Application status is `valid` or `invalid`.

`invalid` means at least one result is `FAIL` with severity `ERROR`. A failed warning is counted in `failed` and leaves the application `valid`. `NOT_APPLICABLE` is not a pass and not a failure. It means the precondition was false.

All seven product rules are `ERROR`. The engine's warning path is covered by a stub rule in the engine tests. There is no eighth product rule whose only job is to demonstrate a warning.

`NOT_APPLICABLE` is used in two places. Parent income does not apply to an independent student. Spouse information does not apply to a single student, including when spouse data was sent anyway.

## Security and privacy

Tests use the assignment samples and other synthetic values such as `012345678`. The service does not log the request body.

Rule messages name field paths. They do not include a Social Security number. The SSN check uses `[0-9]{9}` rather than `\d`, so full-width digits are not treated as ASCII digits, and the failure text still does not repeat the submitted value.

HTTP 422 keeps `type`, `loc`, and `msg` from Pydantic and drops `input` and `ctx`, which are where the submitted value is normally copied. HTTP 500 uses a fixed sentence.

Authentication, encryption at the gateway, and access-log policy belong to the platform around this process. They are not part of this service. Production logs should keep request bodies out of access lines for the same reason the handler omits them.

## Testing strategy

Each rule started as failing tests, then an implementation that made those tests pass. The engine is tested with stub rules so the seven edits are not required to prove ordering, counts, duplicate ids, or the warning path. Schema tests show that the invalid sample parses. API tests call the real rules through FastAPI's test client.

Age does not call today's date inside the rule. Tests pass `date(2024, 6, 15)`. On that date the valid student, born `2003-05-15`, is 21, and the invalid student, born `2015-01-01`, is 9. The HTTP API accepts the same date as `referenceDate`. When the query is omitted, an injected clock supplies the date, and the default clock is today in UTC.

The latest local run reported 173 passed and 0 failed. Line coverage was 293 of 293 statements, 100 percent. Branch coverage was 42 of 42 branches, 100 percent. Those two rates were read from `coverage.json` totals, not from pytest-cov's combined Cover column.

## Assumptions

- Minimum age is 14 completed years. There is no upper bound. A future date of birth fails the age rule. A February 29 birthday is reached on February 29 in a leap year and on March 1 in a non-leap year, because February 28 is still the day before that birthday.
- Student SSN format is exactly nine characters from `0` through `9`. `123-45-6789`, spaces, letters, and an empty string fail. A string type keeps a leading zero. The format rule looks at the student SSN only.
- Complete spouse information is a first name, a last name, and a nine-digit ASCII SSN. Blank and whitespace-only names count as missing. The marital rule reuses `is_nine_ascii_digits`. A single student is `NOT_APPLICABLE`.
- State of legal residence is one of the 50 uppercase US abbreviations. `ca`, `XX`, `CAL`, `""`, `" CA "`, DC, and the territories fail. The schema does not trim or change case. This is an assignment scope choice, not a claim about real FAFSA eligibility.
- Parent income may be missing or JSON `null`. Zero counts as present for the dependent-parent rule. A negative amount passes that presence check and fails the income rule. Independent students skip the presence rule even when a parent amount was sent. The income rule still checks a parent amount when one is present.
- Household counts are integers greater than or equal to zero. The edit fails only when college exceeds household. Equal counts pass. Both zero pass.
- Income amounts are whole dollars. `true` and `5000.5` are HTTP 422 because a boolean is a subclass of `int` in Python and must be rejected on purpose.
- Unknown JSON fields are HTTP 422.

## Limitations and future improvements

Implemented today: one application per request, seven in-memory edits, health, OpenAPI, and the error behavior above.

Not implemented, and not claimed by the tests: persistence, authentication, rate limits, a maximum body size, batch submission, rule effective dates, and aid eligibility. Horizontal scaling is possible because the handler is stateless, and it is not a deployed cluster.

pytest prints one Starlette deprecation warning because `httpx` is still the HTTP client named in the assignment. The suite still passes.

Coverage counts a branch when execution jumps from one line to another. The `referenceDate` choice and the final `valid`/`invalid` choice are single-line conditionals, so they are not part of the 42 branches. Both outcomes have tests.
