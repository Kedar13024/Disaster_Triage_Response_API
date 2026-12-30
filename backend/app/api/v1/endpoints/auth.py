"""Authenticate a user and return a JWT access token."""

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session

from backend.core.oauth2 import create_access_token
from backend.core.security import verify_pass
from backend.database.database import get_db
from backend.models import models
from backend.schemas.auth_sch import Token

router = APIRouter(prefix="/login" , tags=["Authentication"])

@router.post(
    "",
    response_model=Token,
    summary="User login",
    description="""
    Authenticate a user using their registered email address and password.

    **Request fields:**
    - `username`: Registered email address.
    - `password`: User password.

    On successful authentication, returns a JWT access token and the user's role.
    """,
    responses={
        401: {
            "description": "Invalid email address or password."
        }
    },
)
def login(creds : OAuth2PasswordRequestForm = Depends() , db : Session = Depends(get_db)):
    """Verify submitted credentials and return a signed bearer token."""

    existing_user = db.query(models.User).filter(models.User.user_email == creds.username).first()

    if not existing_user or not verify_pass(creds.password, existing_user.user_password):
        raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid email address or password."
    )
    access_token = create_access_token(data={"user_id":existing_user.user_id})

    return {"access_token" : access_token , "token_type" :"bearer" , "role": existing_user.user_role}
