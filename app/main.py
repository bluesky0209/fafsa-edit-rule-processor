"""HTTP application for the FAFSA edit rule processor."""

from fastapi import FastAPI

app = FastAPI(
    title="FAFSA Edit Rule Processor",
    version="0.1.0",
)


@app.get("/health")
def health() -> dict[str, str]:
    """Report that the process is running."""
    return {"status": "ok"}
