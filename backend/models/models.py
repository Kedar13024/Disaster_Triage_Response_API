"""SQLAlchemy ORM models for incidents """

from sqlalchemy import (
    TIMESTAMP,
    Boolean,
    Column,
    ForeignKey,
    Index,
    Integer,
    String,
    text,
)
from sqlalchemy import Enum as SQLEnum
from sqlalchemy.orm import relationship

from backend.database.database import Base
from backend.schemas.user_sch import UserRole


class Incident(Base):
    """Represent an incident reported by a user.

    Attributes:
        incident_id: Primary key of the incident.
        incident_category: Broad classification of the incident.
        incident_type: Specific type of incident.
        description: Details supplied by the reporter.
        severity: Urgency level of the incident.
        published: Whether the incident is publicly visible.
        reported_at: Timestamp when the incident was created.
        reported_by: ID of the user who reported the incident.
    """

    __tablename__ = "incidents"
    incident_id = Column(Integer , primary_key=True , nullable=False)
    incident_category = Column(String, nullable=False)
    incident_type = Column(String, nullable=False)
    description = Column(String , nullable=False)
    severity = Column(String , nullable=False, server_default="low")
    published = Column(Boolean ,nullable=False, server_default=text('TRUE'))
    reported_at = Column(TIMESTAMP(timezone=True), nullable=False , server_default=text('now()'))
    reported_by = Column(Integer, ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False)

    reporter = relationship("User", back_populates="incidents")

    __table_args__ = (
        Index(
            "ix_incidents_published_feed",
            "reported_at",
            "incident_id",
            postgresql_where=text("published = TRUE"),
        ),
        Index(
            "ix_incidents_reporter_feed",
            "reported_by",
            "reported_at",
            "incident_id",
        ),
    )
    


class User(Base):
    """Represent an application user and their login credentials."""

    __tablename__ = "users"
    user_id = Column(Integer, primary_key=True, nullable=False)
    user_fullname = Column(String(50), nullable=False)
    user_phoneno = Column(String(20), nullable=False)
    user_email = Column(String, unique=True, nullable=False)
    user_password = Column(String, nullable=False)
    user_role = Column(
        SQLEnum(
            UserRole,
            name="user_role",
            values_callable=lambda enum: [role.value for role in enum],
        ),
        nullable=False,
        server_default=UserRole.CITIZEN.value,
    )
    created_at = Column(TIMESTAMP(timezone=True), nullable=False, server_default=text('now()'))

    incidents = relationship("Incident", back_populates="reporter")
