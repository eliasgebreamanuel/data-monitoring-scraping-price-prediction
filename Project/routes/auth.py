import os
import logging
from pathlib import Path
from dotenv import load_dotenv
from fastapi import HTTPException, status, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from jose import jwt
import httpx
logger = logging.getLogger(__name__)

base_dir = Path(__file__).resolve().parent.parent 
env_path = base_dir / ".env"
load_dotenv(dotenv_path=env_path)

CLERK_JWKS_URL = os.getenv("CLERK_JWKS_URL")
CLERK_AUDIENCE = os.getenv("CLERK_AUDIENCE")

if not CLERK_JWKS_URL:
    print(f"ERROR: CLERK_JWKS_URL is None! Looked in: {env_path}")
else:
    print(f" SUCCESS: Loaded JWKS_URL: {CLERK_JWKS_URL}")
if not CLERK_AUDIENCE:
    logger.error("Environment variable CLERK_AUDIENCE is not set.")

security = HTTPBearer()

cached_jwks = None

async def get_jwks():
    global cached_jwks
    if cached_jwks is None:
        logger.info("Fetching fresh JWKS from Clerk: %s", CLERK_JWKS_URL)
        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(CLERK_JWKS_URL, timeout=10.0)
                response.raise_for_status()
                cached_jwks = response.json()
                logger.info("JWKS successfully cached.")
        except Exception as e:
            logger.error(f"Failed to fetch Clerk JWKS: {e}")
            raise HTTPException(status_code=500, detail="Could not verify authentication with Clerk")
    return cached_jwks

async def get_current_clerk_id(res: HTTPAuthorizationCredentials = Depends(security)):
    token = res.credentials
    logger.debug("Attempting to decode JWT token...") 
    jwks = await get_jwks()
    try:
        payload = jwt.decode(
            token,
            jwks,
            algorithms=["RS256"],
            audience=CLERK_AUDIENCE,
            options={
                "verify_aud": True,
                "verify_at_hash": False
            }
        ) 
        logger.debug("JWT successfully decoded.")
        clerk_user_id = payload.get("sub")
        logger.info("Token verified for subject (clerk_id): %s", clerk_user_id)
        if not clerk_user_id:
            logger.warning("Token decoded successfully but 'sub' field is missing.")
            raise HTTPException(status_code=401, detail="Invalid token structure")
            
        return clerk_user_id

    except jwt.ExpiredSignatureError:
        logger.warning("Authentication failed: Token has expired.")
        raise HTTPException(status_code=401, detail="Session expired")
    
    except jwt.JWTClaimsError as e:
        logger.error("JWT Claim Verification Error (Check CLERK_AUDIENCE): %s", str(e))
        raise HTTPException(
            status_code=401, 
            detail=f"Token claim verification failed: {str(e)}"
        )
        
    except jwt.JWTError as e:
        logger.error("JWT Decode Error: %s", str(e))
        raise HTTPException(status_code=401, detail=f"Invalid token: {str(e)}")
        
    except Exception as e:
        logger.exception("Unexpected error during token verification: %s", str(e))
        raise HTTPException(status_code=401, detail="Authentication failed")