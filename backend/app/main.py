"""FastAPI application entry point for HireMind AI."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.openapi.utils import get_openapi

from app.api.v1.endpoints.jobs import router as jobs_router
from app.api.v1.endpoints.matching import router as matching_router
from app.api.v1.endpoints.resumes import router as resumes_router
from app.core.config import settings

app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    debug=settings.debug,
)

# Allow the local Next.js frontend to call this backend API
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Register API routers
app.include_router(resumes_router, prefix="/api/v1/resumes", tags=["Resumes"])
app.include_router(jobs_router, prefix="/api/v1/jobs", tags=["Jobs"])
app.include_router(matching_router, prefix="/api/v1/matching", tags=["Matching"])


def _normalize_to_openapi_3_0(node: object) -> None:
    """Convert OpenAPI 3.1 constructs to valid OpenAPI 3.0.3 for Swagger UI compatibility."""
    if isinstance(node, dict):
        # Convert OpenAPI 3.1 binary upload marker to OpenAPI 3.0 format='binary'
        if (
            node.get("type") == "string"
            and node.get("contentMediaType") == "application/octet-stream"
        ):
            node.pop("contentMediaType", None)
            node["format"] = "binary"

        # Convert OpenAPI 3.1 nullable anyOf unions (e.g. [T, null]) to nullable: true
        any_of = node.get("anyOf")
        if isinstance(any_of, list):
            non_null = [item for item in any_of if item != {"type": "null"}]
            if len(non_null) < len(any_of):
                node["nullable"] = True
                if len(non_null) == 1 and isinstance(non_null[0], dict):
                    node.pop("anyOf", None)
                    for key, value in non_null[0].items():
                        node.setdefault(key, value)
                else:
                    node["anyOf"] = non_null

        # Convert OpenAPI 3.1 type arrays like ["string", "null"] to nullable: true
        node_type = node.get("type")
        if isinstance(node_type, list) and "null" in node_type:
            remaining = [t for t in node_type if t != "null"]
            if len(remaining) == 1:
                node["type"] = remaining[0]
                node["nullable"] = True

        for value in node.values():
            _normalize_to_openapi_3_0(value)
    elif isinstance(node, list):
        for item in node:
            _normalize_to_openapi_3_0(item)


def custom_openapi() -> dict:
    """Generate a valid OpenAPI 3.0.3 schema so Swagger UI renders binary file pickers."""
    if app.openapi_schema:
        return app.openapi_schema

    openapi_schema = get_openapi(
        title=app.title,
        version=app.version,
        openapi_version="3.0.3",
        routes=app.routes,
    )
    _normalize_to_openapi_3_0(openapi_schema)
    app.openapi_schema = openapi_schema
    return app.openapi_schema


app.openapi_version = "3.0.3"
app.openapi = custom_openapi


@app.get("/")
def read_root() -> dict[str, str]:
    """Return a welcome message for the API root."""
    return {
        "message": f"Welcome to {settings.app_name} API",
        "docs": "/docs",
    }


@app.get("/health")
def health_check() -> dict[str, str]:
    """Return the current health status of the backend service."""
    return {
        "status": "healthy",
        "service": settings.app_name,
        "environment": settings.environment,
    }
