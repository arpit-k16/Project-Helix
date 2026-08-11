from __future__ import annotations

from fastapi import FastAPI
from fastapi.openapi.utils import get_openapi


def configure_openapi(app: FastAPI) -> None:
    def custom_openapi() -> dict[str, object]:
        if app.openapi_schema:
            return app.openapi_schema

        schema = get_openapi(
            title=app.title,
            version=app.version,
            description=app.description,
            routes=app.routes,
            tags=[
                {"name": "health", "description": "Service health and readiness checks."},
                {"name": "auth", "description": "JWT authentication and current user access."},
            ],
        )

        # Ensure Bearer auth is documented in OpenAPI
        components = schema.setdefault("components", {})
        security_schemes = components.setdefault("securitySchemes", {})
        security_schemes.setdefault(
            "BearerAuth",
            {
                "type": "http",
                "scheme": "bearer",
                "bearerFormat": "JWT",
            },
        )

        app.openapi_schema = schema
        return app.openapi_schema

    app.openapi = custom_openapi
