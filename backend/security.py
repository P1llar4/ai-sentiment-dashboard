import os
import time
import secrets
import base64

from collections import deque
from fastapi import Request
from fastapi.responses import JSONResponse

REQUEST_LIMIT = 10
WINDOW_SECONDS = 60

submissions = deque()


def authenticated(request: Request) -> bool:
    username = os.getenv("DASHBOARD_USERNAME", "admin")
    password = os.getenv("DASHBOARD_PASSWORD", "")

    if not password:
        return False

    authorization = request.headers.get("Authorization", "")

    if not authorization.startswith("Basic "):
        return False

    try:
        decoded = base64.b64decode(
            authorization[6:], validate=True
        ).decode("utf-8")
        supplied_user, supplied_password = decoded.split(":", 1)
    except (ValueError, UnicodeError):
        return False

    user_valid = secrets.compare_digest(
        supplied_user.encode(), username.encode()
    )
    password_valid = secrets.compare_digest(
        supplied_password.encode(), password.encode()
    )
    return user_valid and password_valid


async def security_middleware(request: Request, call_next):
    enabled = os.getenv("DASHBOARD_AUTH_REQUIRED", "false").lower() == "true"

    if enabled and request.url.path != "/api/health":
        if not authenticated(request):
            return JSONResponse(
                {"detail": "Authentication required"},
                status_code=401,
                headers={
                    "WWW-Authenticate": 'Basic realm="Sentiment Dashboard"',
                    "Cache-Control": "no-store",
                },
            )

    if request.method == "POST" and request.url.path.startswith("/api/"):
        now = time.monotonic()

        while submissions and now - submissions[0] >= WINDOW_SECONDS:
            submissions.popleft()

        if len(submissions) >= REQUEST_LIMIT:
            return JSONResponse(
                {"detail": "Rate limit exceeded"},
                status_code=429,
                headers={"Retry-After": "60"},
            )

        submissions.append(now)

    response = await call_next(request)

    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["Permissions-Policy"] = (
        "camera=(), microphone=(), geolocation=()"
    )
    response.headers["Cache-Control"] = "no-store"

    return response
