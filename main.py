"""Application entry point for the Disaster Triage Response API."""

from fastapi import FastAPI

from backend.app.api.v1.endpoints import auth, incidents, users

app = FastAPI(
    title="Disaster Triage Response API",
    description="""
    A REST API for reporting, reviewing, and managing disaster incidents.

    Features:
    - User registration and authentication
    - Role-based access control
    - Incident reporting and management
    - Incident filtering, searching, and pagination

    **Note:** This API is intended for development and demonstration.
    It is not a certified emergency dispatch or life-safety system.
    """,
    version="0.1.0",
)


@app.get("/home", tags=["Home"])
def home():
    """Return a welcome message from the service root endpoint."""
    return {"message": "Welcome to the Disaster Triage Response API"}

app.include_router(incidents.router)
app.include_router(users.router)
app.include_router(auth.router)
