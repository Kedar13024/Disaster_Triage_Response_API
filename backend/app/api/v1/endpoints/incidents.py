"""Routes for creating, viewing, updating, and deleting incidents."""


from datetime import datetime
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import case
from sqlalchemy.orm import Session

from backend.core.oauth2 import get_current_user, get_optional_current_user
from backend.database.database import get_db
from backend.domain.incident_taxnomy import IncidentCategory, IncidentType
from backend.models import models
from backend.schemas.incident_sch import (
    IncidentCreate,
    IncidentResponse,
    IncidentUpdate,
)
from backend.schemas.user_sch import UserRole

router = APIRouter(prefix="/incidents" , tags=["Incidents"])


@router.get(
    "",
    response_model=list[IncidentResponse],
    summary="List published incidents",
    description="""
    Retrieve published disaster incidents with pagination, filtering,
    searching, and sorting.

    **Pagination:**
    - `limit`: Maximum number of incidents to return (1–100, default 20).
    - `skip`: Number of incidents to skip (default 0).

    **Filters:**
    - `severity`: Filter by low, medium, high, or critical.
    - `incident_category`: Filter by incident category.
    - `incident_type`: Filter by incident type.
    - `start_date` and `end_date`: Filter by reporting date range.

    **Search and sorting:**
    - `search`: Search incident descriptions.
    - `sort_by`: Choose newest, oldest, or severity.

    Only published incidents are visible through this endpoint.
    """,
    responses={
        422: {
            "description": "Invalid query parameters or date range."
        }
    },
)
def get_incidents(
    db : Session = Depends(get_db) ,
    limit : int = Query(20,ge=1,le=100),
    skip : int = Query(0 , ge=0),
    severity : Literal["low", "medium", "high", "critical"] | None = Query(default=None),
    incident_category : IncidentCategory = Query(default=None),
    incident_type : IncidentType = Query(default=None),
    start_date : datetime = Query(default=None),
    end_date : datetime = Query(default=None),
    search: str | None = Query(default=None, min_length=1, max_length=200),
    sort_by: Literal["newest", "oldest", "severity"] = Query(default="newest")
    ):
    """Return published incidents with pagination and optional filters and sorting."""

    query = db.query(models.Incident).filter(models.Incident.published.is_(True))

    if severity is not None:
        query = query.filter(models.Incident.severity == severity)

    if incident_category is not None:
        query = query.filter(
            models.Incident.incident_category == incident_category.value
        )

    if incident_type is not None:
        query = query.filter(
            models.Incident.incident_type == incident_type
        )

    if start_date is not None and end_date is not None and start_date > end_date:
        raise HTTPException(
        status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
        detail="start_date must be earlier than or equal to end_date.",
    )

    if start_date is not None:
        query = query.filter(models.Incident.reported_at >= start_date)

    if end_date is not None:
        query = query.filter(models.Incident.reported_at <= end_date)


    if search is not None:
        search = search.strip()

        if not search:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail="Search cannot contain only whitespace.",
            )

        query = query.filter(models.Incident.description.ilike(f"%{search}%"))

    if sort_by == "newest":
        query = query.order_by(
            models.Incident.reported_at.desc(),
            models.Incident.incident_id.desc(),
        )

    elif sort_by == "oldest":
        query = query.order_by(
            models.Incident.reported_at.asc(),
            models.Incident.incident_id.asc(),
        )

    elif sort_by == "severity":
        severity_order = case(
            (models.Incident.severity == "critical", 1),
            (models.Incident.severity == "high", 2),
            (models.Incident.severity == "medium", 3),
            (models.Incident.severity == "low", 4),
            else_=5,
        )

        query = query.order_by(
            severity_order,
            models.Incident.reported_at.desc(),
            models.Incident.incident_id.desc(),
        )
    
    incidents = (
    query
    .limit(limit)
    .offset(skip)
    .all()
    )

    return incidents

@router.get(
    "/my",
    response_model=list[IncidentResponse],
    summary="List my incidents",
    description="""
    Retrieve incidents reported by the currently authenticated user.

    **Authentication:** Required.

    **Pagination:**
    - `limit`: Maximum number of incidents to return (1–100, default 20).
    - `skip`: Number of incidents to skip (default 0).

    Returns both published and unpublished incidents belonging to the user.
    """,
    responses={
        401: {
            "description": "Authentication credentials are missing or invalid."
        }
    },
)
def get_my_incidents(
    db : Session = Depends(get_db) ,
    limit : int = Query(20,ge=1,le=100),
    skip : int = Query(0 , ge=0),
    current_user : models.User = Depends(get_current_user)
    ):
    """Return paginated incidents reported by current user."""

    
    incidents = (
    db.query( models.Incident).filter(models.Incident.reported_by == current_user.user_id)
    .limit(limit)
    .offset(skip)
    .all()
    )

    return incidents


@router.get(
    "/{incident_id}",
    response_model=IncidentResponse,
    summary="Get incident by ID",
    description="""
    Retrieve detailed information about a specific incident.

    **Access rules:**
    - Published incidents can be viewed publicly.
    - Unpublished incidents can only be viewed by their owner
      or an administrator.
    - Authentication is optional for published incidents.
    """,
    responses={
        403: {
            "description": "You do not have permission to view this incident."
        },
        404: {
            "description": "Incident not found."
        },
    },
)
def get_incident(
    incident_id: int,
    db: Session = Depends(get_db),
    current_user: models.User | None = Depends(get_optional_current_user),
):
    """Return a published incident publicly, or an unpublished one to its owner/admin."""
    incident = (
        db.query(models.Incident)
        .filter(models.Incident.incident_id == incident_id)
        .first()
    )

    if incident is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Incident not found.",
        )

    is_owner = current_user is not None and incident.reported_by == current_user.user_id
    is_admin = current_user is not None and current_user.user_role == UserRole.ADMIN

    # Published incidents are public. Unpublished reports are for owners/admins.
    if not incident.published and not (is_owner or is_admin):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to view this incident.",
        )

    return incident


@router.post(
    "",
    response_model=IncidentResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Report a new incident",
    description="""
    Create and submit a new disaster incident report.

    **Authentication:** Required.

    The request body must contain the incident details defined
    by the IncidentCreate schema.

    The incident is automatically associated with the authenticated
    user. The reporter cannot choose another user's ID.
    """,
    responses={
        401: {
            "description": "Authentication credentials are missing or invalid."
        },
        422: {
            "description": "The submitted incident data is invalid."
        },
    },
)
def create_incident(incident: IncidentCreate , db : Session = Depends(get_db),  current_user : models.User = Depends(get_current_user)):
    """Create an incident attributed to the authenticated user."""
    new_incident = models.Incident(reported_by=current_user.user_id,**incident.model_dump())
    db.add(new_incident)
    db.commit()
    db.refresh(new_incident)
    return new_incident


@router.patch(
    "/{incident_id}",
    response_model=IncidentResponse,
    summary="Update an incident",
    description="""
    Partially update an existing incident.

    **Authentication:** Required.

    **Authorization:**
    Only the incident owner or an administrator can update it.

    Only the fields supplied in the request body are modified.
    At least one field must be provided.
    """,
    responses={
        400: {
            "description": "No fields were provided for the update."
        },
        401: {
            "description": "Authentication credentials are missing or invalid."
        },
        403: {
            "description": "You do not have permission to update this incident."
        },
        404: {
            "description": "The requested incident was not found."
        },
        422: {
            "description": "The submitted update data is invalid."
        },
    },
)
def update_incident(incident_id: int, incident: IncidentUpdate , db : Session = Depends(get_db) , current_user : models.User = Depends(get_current_user)):
    """Apply supplied changes when the authenticated user owns the incident or is an admin."""

    old_incident = db.query(models.Incident).filter(
        models.Incident.incident_id == incident_id
    ).first()


    if old_incident is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Incident {incident_id} was not found.",
        )

    is_owner = old_incident.reported_by == current_user.user_id
    is_admin = current_user.user_role == UserRole.ADMIN
    
    if not is_owner and not is_admin :
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN , detail= "You do not have permission to update this incident."
        )

    updated_fields = incident.model_dump(exclude_unset=True)

    if not updated_fields:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Provide at least one field to update.",
        )

    for field, value in updated_fields.items():
        setattr(old_incident, field, value)
    
    db.commit()
    db.refresh(old_incident)
    return old_incident



@router.delete(
    "/{incident_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete an incident",
    description="""
    Permanently delete an existing incident.

    **Authentication:** Required.

    **Authorization:**
    Only the incident owner or an administrator can delete it.

    Returns an empty response when deletion succeeds.
    """,
    responses={
        401: {
            "description": "Authentication credentials are missing or invalid."
        },
        403: {
            "description": "You do not have permission to delete this incident."
        },
        404: {
            "description": "The requested incident was not found."
        },
    },
)
def delete_incident(incident_id: int , db : Session = Depends(get_db), current_user : models.User = Depends(get_current_user)):
    """Delete an incident when the authenticated user owns it or is an admin."""
    incident = db.query(models.Incident).filter(
        models.Incident.incident_id == incident_id,
    ).first()

    if incident is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Incident {incident_id} was not found.",
        )

    is_owner = incident.reported_by == current_user.user_id
    is_admin = current_user.user_role == UserRole.ADMIN

    if not is_owner and not is_admin :
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN , detail= "You do not have permission to delete this incident."
        )

    db.delete(incident)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
