import os
from typing import Annotated
from fastapi import Header, HTTPException, status
from dotenv import load_dotenv

# Load env variables required for the Expected Token
load_dotenv()

EXPECTED_TOKEN = os.getenv("BEARER_TOKEN", "my_secret_token")

async def verify_bearer_token(authorization: Annotated[str, Header()]):
    if not authorization:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authorization header missing"
        )
    
    parts = authorization.split(" ")
    if len(parts) != 2 or parts[0].lower() != "bearer":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authorization format. Expecting 'Bearer <token>'"
        )
    
    token = parts[1]
    if token != EXPECTED_TOKEN:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid bearer token"
        )
    
    return token
