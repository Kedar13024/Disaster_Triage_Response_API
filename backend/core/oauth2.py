"""JWT creation, authentication dependencies, and role authorization."""

from datetime import UTC, datetime, timedelta

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError, jwt
from sqlalchemy.orm import Session

from backend.core.config import get_settings
from backend.database.database import get_db
from backend.models.models import User
from backend.schemas.auth_sch import TokenData
from backend.schemas.user_sch import UserRole

settings = get_settings()

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/login", auto_error=False)

def create_access_token(data : dict):
    """Encode token claims with an expiration using configured JWT settings."""

    payload = data.copy()

    expire = datetime.now(UTC) + timedelta(minutes=settings.access_token_minutes)

    payload.update({"exp":expire})

    return jwt.encode(
    payload,
    settings.secret_key.get_secret_value(),
    algorithm=settings.algorithm,
)

def verify_access_token(token : str , cred_exception) -> TokenData:
    """Decode a bearer token and return its user ID or raise the credential error."""

    try:
        payload = jwt.decode(token,settings.secret_key.get_secret_value(),algorithms=[settings.algorithm],)

        user_id = payload.get("user_id")

        if not isinstance(user_id, int) or isinstance(user_id, bool):
            raise cred_exception

        token_data = TokenData(id=user_id)

    except JWTError:
        raise cred_exception from None

    return token_data


def get_current_user(token : str = Depends(oauth2_scheme) , db : Session = Depends(get_db)):
    """Resolve the authenticated user from the bearer token and database."""

    cred_exception = HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired token", headers={"WWW-Authenticate":"Bearer"})

    if token is None:
        raise cred_exception
    
    token = verify_access_token(token , cred_exception)

    current_user = db.query(User).filter(User.user_id == token.id).first()

    if current_user is None:
        raise cred_exception

    return current_user

# Optional auth: ignore invalid credentials on public reads only.
def get_optional_current_user(
    token: str | None = Depends(oauth2_scheme),
    db: Session = Depends(get_db),
):
    """Return a user for a valid token, or None when no token or an invalid token is supplied.

    Use only on endpoints that are intentionally public. Protected endpoints should
    depend on get_current_user, which rejects missing or invalid credentials.
    """
    if token is None:
        return None

    try:
        return get_current_user(token, db)
    except HTTPException as exc:
        if exc.status_code == status.HTTP_401_UNAUTHORIZED:
            return None
        raise

def require_roles(*allowed_roles : UserRole):
    """Allow an endpoint only to users with one of the listed roles."""
    def role_checker(current_user = Depends(get_current_user)):
        """Reject the request unless the authenticated user has an allowed role."""
        if current_user.user_role not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You do not have permission to perform this action.",
            )
        return current_user

    return role_checker

