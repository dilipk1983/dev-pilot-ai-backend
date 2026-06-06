from fastapi import Depends, Header, HTTPException

from app.core.security_utils import security_utils


def _get_token_payload(authorization: str = Header(None)):
    if not authorization:
        raise HTTPException(status_code=401, detail="Missing token")

    parts = authorization.split(" ", 1)
    if len(parts) != 2 or parts[0].lower() != "bearer":
        raise HTTPException(status_code=401, detail="Invalid authorization header")

    token = parts[1]
    payload = security_utils.decode_token(token)

    if not payload:
        raise HTTPException(status_code=401, detail="Invalid or expired token")

    return payload


def get_current_user_id(payload: dict = Depends(_get_token_payload)):
    user_id = payload.get("user_id")
    if not isinstance(user_id, int):
        raise HTTPException(status_code=401, detail="Invalid token payload")

    return user_id


def get_current_user_name(payload: dict = Depends(_get_token_payload)):
    name = payload.get("name")
    if not isinstance(name, str) or not name.strip():
        raise HTTPException(status_code=401, detail="Invalid token payload")

    return name.strip()