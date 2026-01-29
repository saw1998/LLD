"""
API Versioning & Breaking Changes Demo
======================================
Demonstrates: URL, Header, Query param versioning + deprecation handling

Run: uvicorn main:app --reload
Docs: http://localhost:8000/docs
"""

from fastapi import FastAPI, HTTPException, Header, Query, Request, Depends
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field, EmailStr
from typing import Optional, List, Callable
from datetime import datetime, date
from enum import Enum
from functools import wraps
import warnings

app = FastAPI(title="API Versioning Demo", version="2.0.0")

# ============== CONFIGURATION ==============

SUPPORTED_VERSIONS = ["v1", "v2"]
DEFAULT_VERSION = "v2"
DEPRECATED_VERSIONS = ["v1"]  # Versions marked for deprecation

# Sunset dates for deprecated versions
SUNSET_DATES = {
    "v1": "2025-06-01"
}

# ============== IN-MEMORY DATABASE ==============

users_db = {
    "1": {
        "id": "1",
        "name": "John Doe",           # v1 field
        "first_name": "John",          # v2 field (breaking change: split name)
        "last_name": "Doe",            # v2 field
        "email": "john@example.com",
        "created_at": "2024-01-15T10:30:00"
    },
    "2": {
        "id": "2",
        "name": "Jane Smith",
        "first_name": "Jane",
        "last_name": "Smith",
        "email": "jane@example.com",
        "created_at": "2024-02-20T14:45:00"
    }
}

# ============== PYDANTIC MODELS (Different per version) ==============

# --- V1 Models (Legacy) ---
class UserResponseV1(BaseModel):
    """V1: Single 'name' field (being deprecated)"""
    id: str
    name: str                          # Combined name
    email: str
    
class UserCreateV1(BaseModel):
    name: str = Field(..., min_length=1)
    email: EmailStr

# --- V2 Models (Current) ---
class UserResponseV2(BaseModel):
    """V2: Split into first_name/last_name (breaking change)"""
    id: str
    first_name: str                    # New field
    last_name: str                     # New field
    email: str
    created_at: datetime               # New field added

class UserCreateV2(BaseModel):
    first_name: str = Field(..., min_length=1)
    last_name: str = Field(..., min_length=1)
    email: EmailStr


# ============== VERSIONING UTILITIES ==============

class APIVersion(str, Enum):
    """Supported API versions"""
    V1 = "v1"
    V2 = "v2"


def get_version_from_header(
    x_api_version: Optional[str] = Header(None, alias="X-API-Version"),
    accept: Optional[str] = Header(None)
) -> Optional[str]:
    """
    Extract version from headers
    
    Supports:
    - X-API-Version: v1
    - Accept: application/vnd.myapi.v1+json
    """
    # Check custom header first
    if x_api_version:
        return x_api_version.lower()
    
    # Check Accept header for versioned media type
    if accept and "vnd.myapi." in accept:
        # Parse: application/vnd.myapi.v1+json
        try:
            version = accept.split("vnd.myapi.")[1].split("+")[0]
            return version.lower()
        except IndexError:
            pass
    
    return None


def get_version_from_query(
    version: Optional[str] = Query(None, alias="api-version")
) -> Optional[str]:
    """Extract version from query parameter"""
    return version.lower() if version else None


async def resolve_api_version(
    request: Request,
    header_version: Optional[str] = Depends(get_version_from_header),
    query_version: Optional[str] = Depends(get_version_from_query)
) -> str:
    """
    Resolve API version with priority:
    1. URL path (if using /v1/, /v2/ pattern)
    2. Query parameter (?api-version=v1)
    3. Header (X-API-Version: v1)
    4. Default version
    
    EDGE CASE: Handle conflicting versions from different sources
    """
    # Check URL path for version
    path = request.url.path
    url_version = None
    for v in SUPPORTED_VERSIONS:
        if f"/{v}/" in path or path.endswith(f"/{v}"):
            url_version = v
            break
    
    # Priority: URL > Query > Header > Default
    version = url_version or query_version or header_version or DEFAULT_VERSION
    
    # EDGE CASE: Validate version is supported
    if version not in SUPPORTED_VERSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported API version: {version}. Supported: {SUPPORTED_VERSIONS}"
        )
    
    return version


# ============== DEPRECATION MIDDLEWARE ==============

@app.middleware("http")
async def add_deprecation_headers(request: Request, call_next):
    """
    Add deprecation warnings to responses for deprecated versions
    
    Headers added:
    - Deprecation: true
    - Sunset: <date when version will be removed>
    - X-API-Warn: Deprecation message
    """
    response = await call_next(request)
    
    # Check if request is using deprecated version
    path = request.url.path
    query_version = request.query_params.get("api-version", "").lower()
    header_version = request.headers.get("X-API-Version", "").lower()
    
    # Determine which version is being used
    used_version = None
    for v in DEPRECATED_VERSIONS:
        if f"/{v}/" in path or query_version == v or header_version == v:
            used_version = v
            break
    
    if used_version and used_version in DEPRECATED_VERSIONS:
        sunset_date = SUNSET_DATES.get(used_version, "TBD")
        
        # Add deprecation headers (RFC 8594)
        response.headers["Deprecation"] = "true"
        response.headers["Sunset"] = sunset_date
        response.headers["X-API-Version"] = used_version
        response.headers["X-API-Warn"] = (
            f"API version {used_version} is deprecated. "
            f"Please migrate to {DEFAULT_VERSION} before {sunset_date}. "
            f"See docs: /api/migration-guide"
        )
        response.headers["Link"] = f'</api/{DEFAULT_VERSION}/docs>; rel="successor-version"'
    
    return response


# ============== VERSION ROUTING DECORATOR ==============

def versioned_route(v1_handler: Optional[Callable] = None, v2_handler: Optional[Callable] = None):
    """
    Decorator to route requests to version-specific handlers
    
    Usage:
        @versioned_route(v1_handler=get_users_v1, v2_handler=get_users_v2)
        async def get_users(version: str = Depends(resolve_api_version)):
            pass
    """
    def decorator(func):
        @wraps(func)
        async def wrapper(*args, version: str = None, **kwargs):
            if version == "v1" and v1_handler:
                return await v1_handler(*args, **kwargs)
            elif version == "v2" and v2_handler:
                return await v2_handler(*args, **kwargs)
            else:
                raise HTTPException(status_code=400, detail=f"No handler for version {version}")
        return wrapper
    return decorator


# ============== APPROACH 1: URL PATH VERSIONING ==============
# Most explicit and commonly used

# --- V1 Endpoints (Deprecated) ---
@app.get("/api/v1/users", tags=["V1 - Users (Deprecated)"])
async def get_users_v1():
    """
    [DEPRECATED] Get all users - V1 format
    
    Returns 'name' as single field (legacy format)
    
    ⚠️ This endpoint will be removed on 2025-06-01
    Please migrate to /api/v2/users
    """
    users = []
    for user in users_db.values():
        users.append(UserResponseV1(
            id=user["id"],
            name=user["name"],  # V1: Combined name
            email=user["email"]
        ))
    return {"data": users, "version": "v1"}


@app.get("/api/v1/users/{user_id}", tags=["V1 - Users (Deprecated)"])
async def get_user_v1(user_id: str):
    """[DEPRECATED] Get single user - V1 format"""
    # EDGE CASE: User not found
    if user_id not in users_db:
        raise HTTPException(status_code=404, detail="User not found")
    
    user = users_db[user_id]
    return UserResponseV1(
        id=user["id"],
        name=user["name"],
        email=user["email"]
    )


@app.post("/api/v1/users", status_code=201, tags=["V1 - Users (Deprecated)"])
async def create_user_v1(user: UserCreateV1):
    """[DEPRECATED] Create user - V1 format"""
    user_id = str(len(users_db) + 1)
    
    # Store in both formats for compatibility
    users_db[user_id] = {
        "id": user_id,
        "name": user.name,
        "first_name": user.name.split()[0] if user.name else "",
        "last_name": " ".join(user.name.split()[1:]) if len(user.name.split()) > 1 else "",
        "email": user.email,
        "created_at": datetime.utcnow().isoformat()
    }
    
    return {"message": "User created", "id": user_id, "version": "v1"}


# --- V2 Endpoints (Current) ---
@app.get("/api/v2/users", tags=["V2 - Users (Current)"])
async def get_users_v2():
    """
    Get all users - V2 format
    
    Returns 'first_name' and 'last_name' separately (new format)
    """
    users = []
    for user in users_db.values():
        users.append(UserResponseV2(
            id=user["id"],
            first_name=user["first_name"],  # V2: Split names
            last_name=user["last_name"],
            email=user["email"],
            created_at=datetime.fromisoformat(user["created_at"])
        ))
    return {"data": users, "version": "v2"}


@app.get("/api/v2/users/{user_id}", tags=["V2 - Users (Current)"])
async def get_user_v2(user_id: str):
    """Get single user - V2 format"""
    if user_id not in users_db:
        raise HTTPException(status_code=404, detail="User not found")
    
    user = users_db[user_id]
    return UserResponseV2(
        id=user["id"],
        first_name=user["first_name"],
        last_name=user["last_name"],
        email=user["email"],
        created_at=datetime.fromisoformat(user["created_at"])
    )


@app.post("/api/v2/users", status_code=201, tags=["V2 - Users (Current)"])
async def create_user_v2(user: UserCreateV2):
    """Create user - V2 format"""
    user_id = str(len(users_db) + 1)
    
    users_db[user_id] = {
        "id": user_id,
        "name": f"{user.first_name} {user.last_name}",  # For V1 compatibility
        "first_name": user.first_name,
        "last_name": user.last_name,
        "email": user.email,
        "created_at": datetime.utcnow().isoformat()
    }
    
    return {"message": "User created", "id": user_id, "version": "v2"}


# ============== APPROACH 2: HEADER-BASED VERSIONING ==============
# Clean URLs, version in header

@app.get("/api/products", tags=["Header Versioning"])
async def get_products(
    version: str = Depends(resolve_api_version)
):
    """
    Get products - Version determined by header
    
    Send header: X-API-Version: v1 or v2
    Or: Accept: application/vnd.myapi.v2+json
    """
    products = [
        {"id": "1", "name": "Laptop", "price": 999.99},
        {"id": "2", "name": "Phone", "price": 699.99}
    ]
    
    if version == "v1":
        # V1: Simple format
        return {"products": products}
    else:
        # V2: Enhanced format with metadata
        return {
            "data": products,
            "meta": {
                "total": len(products),
                "version": version,
                "timestamp": datetime.utcnow().isoformat()
            }
        }


# ============== APPROACH 3: QUERY PARAMETER VERSIONING ==============
# Easy to test, explicit in URL

@app.get("/api/orders", tags=["Query Param Versioning"])
async def get_orders(
    api_version: str = Query(default="v2", alias="api-version")
):
    """
    Get orders - Version via query param
    
    Usage: /api/orders?api-version=v1
    """
    # EDGE CASE: Validate version
    if api_version not in SUPPORTED_VERSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid version. Use: {SUPPORTED_VERSIONS}"
        )
    
    orders = [
        {"id": "101", "total": 150.00, "status": "completed"},
        {"id": "102", "total": 89.99, "status": "pending"}
    ]
    
    if api_version == "v1":
        # V1: Minimal response
        return orders
    else:
        # V2: Wrapped response with pagination
        return {
            "data": orders,
            "pagination": {"page": 1, "total": len(orders)},
            "version": api_version
        }


# ============== BACKWARD COMPATIBILITY PATTERNS ==============

class UserResponseCompatible(BaseModel):
    """
    Response that works for both V1 and V2 clients
    Uses OPTIONAL fields for backward compatibility
    """
    id: str
    # V1 field (kept for backward compatibility)
    name: Optional[str] = Field(None, deprecated=True)
    # V2 fields
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    email: str
    # New field - V1 clients can ignore
    created_at: Optional[datetime] = None


@app.get("/api/compatible/users/{user_id}", tags=["Backward Compatible"])
async def get_user_compatible(
    user_id: str,
    version: str = Depends(resolve_api_version)
):
    """
    Single endpoint supporting multiple versions
    Returns all fields - clients use what they need
    
    STRATEGY: Additive changes only, never remove fields
    """
    if user_id not in users_db:
        raise HTTPException(status_code=404, detail="User not found")
    
    user = users_db[user_id]
    
    # Return ALL fields - let client pick what they need
    response = UserResponseCompatible(
        id=user["id"],
        name=user["name"],              # V1 clients use this
        first_name=user["first_name"],  # V2 clients use these
        last_name=user["last_name"],
        email=user["email"],
        created_at=datetime.fromisoformat(user["created_at"])
    )
    
    return {"data": response, "version": version}


# ============== SUNSET/DEPRECATION ENDPOINT ==============

@app.get("/api/v0/legacy", tags=["Sunset Example"])
async def sunset_endpoint():
    """
    Example of a fully sunset endpoint
    Returns 410 Gone with migration info
    """
    raise HTTPException(
        status_code=410,  # Gone
        detail={
            "error": "This API version has been sunset",
            "message": "Please upgrade to /api/v2/",
            "documentation": "https://api.example.com/migration-guide",
            "sunset_date": "2024-01-01"
        }
    )


# ============== MIGRATION GUIDE ENDPOINT ==============

@app.get("/api/migration-guide", tags=["Documentation"])
async def migration_guide():
    """
    Provide migration guide for clients
    """
    return {
        "title": "API Migration Guide: V1 to V2",
        "changes": [
            {
                "type": "BREAKING",
                "description": "User 'name' field split into 'first_name' and 'last_name'",
                "v1": {"name": "John Doe"},
                "v2": {"first_name": "John", "last_name": "Doe"},
                "migration": "Split the 'name' field by space"
            },
            {
                "type": "ADDITION",
                "description": "Added 'created_at' timestamp to user responses",
                "v1": "Not available",
                "v2": {"created_at": "2024-01-15T10:30:00Z"}
            },
            {
                "type": "RESPONSE_CHANGE", 
                "description": "Responses now wrapped in 'data' key with metadata",
                "v1": "[{...}, {...}]",
                "v2": {"data": [{...}], "meta": {...}}
            }
        ],
        "deprecation_timeline": {
            "v1_deprecated": "2024-06-01",
            "v1_sunset": "2025-06-01",
            "notice_period": "12 months"
        },
        "support": "api-support@example.com"
    }


# ============== VERSION INFO ENDPOINT ==============

@app.get("/api/versions", tags=["Documentation"])
async def get_versions():
    """List all API versions and their status"""
    return {
        "versions": [
            {
                "version": "v0",
                "status": "sunset",
                "sunset_date": "2024-01-01"
            },
            {
                "version": "v1", 
                "status": "deprecated",
                "sunset_date": SUNSET_DATES["v1"],
                "message": "Migrate to v2 before sunset"
            },
            {
                "version": "v2",
                "status": "current",
                "message": "Latest stable version"
            }
        ],
        "default": DEFAULT_VERSION,
        "recommended": "v2"
    }


# ============== HEALTH CHECK ==============

@app.get("/health")
async def health():
    return {
        "status": "healthy",
        "api_version": DEFAULT_VERSION,
        "supported_versions": SUPPORTED_VERSIONS,
        "deprecated_versions": DEPRECATED_VERSIONS
    }


# ============== MAIN ==============

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)