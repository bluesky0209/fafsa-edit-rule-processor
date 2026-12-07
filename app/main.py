"""HTTP application for the FAFSA edit rule processor."""

import logging
from datetime import date
from typing import Annotated

from fastapi import Depends, FastAPI, Query, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app.clock import Clock, UtcClock
from app.engine import ValidationEngine
from app.models import FAFSAApplication
from app.results import ValidationReport
from app.rules.registry import default_rules

logger = logging.getLogger(__name__)

INTERNAL_ERROR = "The application could not be validated."

app = FastAPI(
    title="FAFSA Edit Rule Processor",
    version="0.1.0",
)


def get_clock() -> Clock:
    """Return the clock used when a request omits referenceDate."""
    return UtcClock()


def get_engine() -> ValidationEngine:
    """Return an engine loaded with the seven registered edits."""
    return ValidationEngine(default_rules())


@app.get("/health")
def health() -> dict[str, str]:
    """Report that the process is running."""
    return {"status": "ok"}


@app.post(
    "/applications/validate",
    response_model=ValidationReport,
    summary="Validate one FAFSA application",
    description=(
        "Runs every registered edit. A well-formed application returns HTTP 200 "
        "even when one or more edits fail. The response does not include an SSN."
    ),
    responses={500: {"description": INTERNAL_ERROR}},
)
def validate_application(
    application: FAFSAApplication,
    engine: ValidationEngine = Depends(get_engine),
    clock: Clock = Depends(get_clock),
    reference_date: Annotated[date | None, Query(alias="referenceDate")] = None,
) -> ValidationReport:
    """Validate the application against every registered edit."""
    as_of = clock.today() if reference_date is None else reference_date
    return engine.validate(application, as_of)


@app.exception_handler(RequestValidationError)
async def hide_rejected_input(request: Request, exc: RequestValidationError) -> JSONResponse:
    """Return field locations without the submitted values."""
    del request
    detail = [
        {"type": error["type"], "loc": list(error["loc"]), "msg": error["msg"]}
        for error in exc.errors()
    ]
    return JSONResponse(status_code=422, content={"detail": detail})


@app.exception_handler(Exception)
async def hide_internal_error(request: Request, exc: Exception) -> JSONResponse:
    """Return a fixed sentence. The log records the exception type only."""
    del request
    logger.error("Validation failed with %s", type(exc).__name__)
    return JSONResponse(status_code=500, content={"detail": INTERNAL_ERROR})
