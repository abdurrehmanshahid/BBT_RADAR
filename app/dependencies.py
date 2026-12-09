from fastapi import HTTPException, Request
from itsdangerous import BadSignature, URLSafeSerializer

from app.config import get_settings


def csrf_token() -> str:
    return URLSafeSerializer(get_settings().csrf_secret, salt="csrf").dumps("bbt-radar")


async def require_csrf(request: Request) -> None:
    form = await request.form()
    try:
        value = URLSafeSerializer(get_settings().csrf_secret, salt="csrf").loads(str(form.get("csrf_token", "")))
    except BadSignature as exc:
        raise HTTPException(403, "Invalid CSRF token") from exc
    if value != "bbt-radar":
        raise HTTPException(403, "Invalid CSRF token")

