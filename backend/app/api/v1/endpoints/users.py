"""Routes for user registration and administrator user lookup."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from backend.core.oauth2 import require_roles
from backend.core.security import hashed_pass
from backend.database.database import get_db
from backend.models import models
from backend.schemas.user_sch import User, User_response, UserRole

router = APIRouter(prefix="/users" , tags=["Users"])

@router.post(
    "",
    response_model=User_response,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new user",
    description="""
    Create a new citizen account.

    **Request body:**
    - `user_fullname`: User's full name.
    - `user_phoneno`: User's phone number.
    - `user_email`: Email address for the account.
    - `user_password`: Password for the account.

    The password is securely hashed before being stored.
    Newly registered users are assigned the CITIZEN role.

    Returns the newly created user's public profile.
    """,
    responses={
        409: {
            "description": "An account with this email address already exists."
        }
    },
)
def create_user(user: User, db: Session = Depends(get_db)):
    """Register a user with a securely hashed password."""
    existing_user = (
        db.query(models.User)
        .filter(models.User.user_email == str(user.user_email))
        .first()
    )
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        )

    new_user = models.User(
        user_fullname=user.user_fullname,
        user_phoneno=str(user.user_phoneno),
        user_email=str(user.user_email),
        user_password=hashed_pass(user.user_password),
        user_role=UserRole.CITIZEN,
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    return new_user


@router.get(
    "/{user_id}",
    response_model=User_response,
    dependencies=[Depends(require_roles(UserRole.ADMIN))],
    summary="Get user by ID",
    description="""
    Retrieve a user's public profile using their user ID.

    **Access:** Administrator only.

    The endpoint returns the user's public information.
    Password hashes are not included in the response.
    """,
    responses={
        403: {
            "description": "The authenticated user does not have administrator privileges."
        },
        404: {
            "description": "The requested user does not exist."
        },
    },
)
def get_user(user_id: int , db: Session = Depends(get_db)):
    """Return a user's public profile by ID for an administrator."""

    matched_user = (
        db.query(models.User)
        .filter(
            models.User.user_id == user_id
        )
        .first()
    )

    if matched_user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"The user with id {user_id} doesnt't exist.",
        )

    return matched_user
