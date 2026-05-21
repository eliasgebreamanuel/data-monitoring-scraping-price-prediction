import os
import logging
from dotenv import load_dotenv
from fastapi import HTTPException, status, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from jose import jwt
import httpx
load_dotenv()

logger = logging.getLogger(__name__)

CLERK_JWKS_URL = os.getenv("CLERK_JWKS_URL")
CLERK_AUDIENCE = os.getenv("CLERK_AUDIENCE")

security = HTTPBearer()

cached_jwks = None

async def get_jwks():
    global cached_jwks
    if cached_jwks is None:
        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(CLERK_JWKS_URL, timeout=10.0)
                response.raise_for_status()
                cached_jwks = response.json()
        except Exception as e:
            logger.error(f"Failed to fetch Clerk JWKS: {e}")
            raise HTTPException(status_code=500, detail="Could not verify authentication with Clerk")
    return cached_jwks

async def get_current_clerk_id(res: HTTPAuthorizationCredentials = Depends(security)):
    token = res.credentials
    
    jwks = await get_jwks()

    try:
        payload = jwt.decode(
            token,
            jwks,
            algorithms=["RS256"],
            options={
                "verify_aud": False,
                "verify_at_hash": False
            }
        )
        
        clerk_user_id = payload.get("sub")
        if not clerk_user_id:
            logger.warning("Token decoded but 'sub' (User ID) is missing")
            raise HTTPException(status_code=401, detail="Invalid token structure")
            
        return clerk_user_id

    except jwt.ExpiredSignatureError:
        logger.error("Clerk Token has expired")
        raise HTTPException(status_code=401, detail="Session expired")
    except jwt.JWTError as e:
        logger.error(f"JWT Decode Error: {str(e)}")
        raise HTTPException(status_code=401, detail=f"Invalid token: {str(e)}")
    except Exception as e:
        logger.error(f"Unexpected Auth Error: {str(e)}")
        raise HTTPException(status_code=401, detail="Authentication failed")