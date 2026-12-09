"""
Static, SEO, legal, contact, and report routes.

SEO:     robots.txt, sitemap.xml, humans.txt, security.txt, favicon.ico
Docs:    /docs → external redirect, privacy policy, terms of service
Contact: GET/POST /contact, GET/POST /report
"""

from __future__ import annotations

import io
import os
from datetime import datetime, timezone

import segno
from fastapi import APIRouter, Query, Request
from fastapi.responses import FileResponse, RedirectResponse, Response

from app.dependencies import ContactSvc, Settings, UrlSvc
from app.errors import AppError, ForbiddenError, ValidationError
from app.infrastructure.logging import get_logger
from app.infrastructure.templates import templates
from app.middleware.rate_limiter import Limits, limiter
from app.shared.ip_utils import get_client_ip

log = get_logger(__name__)

router = APIRouter(include_in_schema=False)

_PACKAGE_DIR = os.path.dirname(os.path.dirname(__file__))
_STATIC_DIR = os.path.join(_PACKAGE_DIR, "static")


# ── SEO files ────────────────────────────────────────────────────────────────


@router.get("/robots.txt")
@limiter.exempt
async def robots(request: Request) -> Response:
    return FileResponse(
        os.path.join(_STATIC_DIR, "robots.txt"), media_type="text/plain"
    )


@router.get("/sitemap.xml")
@limiter.exempt
async def sitemap(request: Request) -> Response:
    return FileResponse(
        os.path.join(_STATIC_DIR, "sitemap.xml"), media_type="application/xml"
    )


@router.get("/humans.txt")
@limiter.exempt
async def humans(request: Request) -> Response:
    return FileResponse(
        os.path.join(_STATIC_DIR, "humans.txt"), media_type="text/plain"
    )


@router.get("/security.txt")
@limiter.exempt
async def security(request: Request) -> Response:
    return FileResponse(
        os.path.join(_STATIC_DIR, "security.txt"), media_type="text/plain"
    )


@router.get("/favicon.ico")
@limiter.exempt
async def favicon(request: Request) -> Response:
    return FileResponse(
        os.path.join(_STATIC_DIR, "images", "favicon.ico"),
        media_type="image/x-icon",
    )


# ── Docs / legal ─────────────────────────────────────────────────────────────

_SCALAR_CDN = "https://cdn.jsdelivr.net/npm/@scalar/api-reference"


@router.get("/api")
@limiter.exempt
async def api_redirect(request: Request) -> Response:
    return RedirectResponse("/docs", status_code=301)


@router.get("/docs")
@router.get("/docs/")
@limiter.exempt
async def docs_redirect(request: Request, settings: Settings) -> Response:
    return templates.TemplateResponse(
        request,
        "scalar_docs.html",
        {"app_name": settings.app_name, "scalar_cdn": _SCALAR_CDN},
    )


@router.get("/docs/privacy-policy")
@router.get("/legal/privacy-policy")
@router.get("/privacy-policy")
@router.get("/privacy")
@limiter.exempt
async def privacy_policy(request: Request) -> Response:
    return templates.TemplateResponse(
        request,
        "legal/privacy-policy.html",
        {"host_url": str(request.base_url)},
    )


@router.get("/docs/terms-of-service")
@router.get("/docs/tos")
@router.get("/legal/terms-of-service")
@router.get("/legal/tos")
@router.get("/tos")
@router.get("/terms-of-service")
@limiter.exempt
async def terms_of_service(request: Request) -> Response:
    return templates.TemplateResponse(
        request,
        "legal/terms-of-service.html",
        {"host_url": str(request.base_url)},
    )


@router.get("/docs/{path:path}")
@limiter.exempt
async def docs_wildcard(path: str, request: Request) -> Response:
    return RedirectResponse("/docs", status_code=301)


@router.get("/qr/image")
@limiter.limit(Limits.QR_IMAGE)
async def local_qr_image(
    request: Request,
    content: str = Query(..., min_length=1, max_length=2048),
    size: int = Query(280, ge=64, le=1000),
) -> Response:
    """Render a self-hosted PNG QR code locally without external dependencies."""
    qr = segno.make(content, error="m")
    modules = qr.symbol_size(border=2)[0]
    scale = max(2, min(20, round(size / max(modules, 1))))
    buf = io.BytesIO()
    qr.save(buf, kind="png", scale=scale, border=2, dark="#1d1919", light="#ffffff")
    return Response(
        content=buf.getvalue(),
        media_type="image/png",
        headers={"Cache-Control": "public, max-age=3600"},
    )


# ── Contact ──────────────────────────────────────────────────────────────────


@router.api_route("/contact", methods=["GET", "POST"], include_in_schema=False)
@limiter.limit(Limits.CONTACT)
async def contact(
    request: Request,
    contact_service: ContactSvc,
    settings: Settings,
) -> Response:
    host_url = str(request.base_url)

    if request.method == "GET":
        return templates.TemplateResponse(
            request,
            "contact.html",
            {"host_url": host_url},
        )

    form = await request.form()
    email = form.get("email")
    message = form.get("message")
    captcha_token = form.get("h-captcha-response", "")

    if settings.hcaptcha_sitekey and not captcha_token:
        return templates.TemplateResponse(
            request,
            "contact.html",
            {
                "error": "Please complete the captcha",
                "host_url": host_url,
                "email": email,
                "message": message,
            },
            status_code=400,
        )

    if not email or not message:
        return templates.TemplateResponse(
            request,
            "contact.html",
            {"error": "All fields are required", "host_url": host_url},
            status_code=400,
        )

    if not settings.contact_webhook:
        db = getattr(request.app.state, "db", None)
        if db is not None:
            await db["contact_messages"].insert_one(
                {
                    "email": str(email),
                    "message": str(message),
                    "created_at": datetime.now(timezone.utc),
                }
            )
        return templates.TemplateResponse(
            request,
            "contact.html",
            {
                "success": "Message received! Thank you for reaching out.",
                "host_url": host_url,
            },
        )

    try:
        await contact_service.send_contact_message(email, message, captcha_token)
    except (ForbiddenError, AppError) as exc:
        return templates.TemplateResponse(
            request,
            "contact.html",
            {
                "error": str(exc),
                "host_url": host_url,
                "email": email,
                "message": message,
            },
            status_code=400,
        )

    return templates.TemplateResponse(
        request,
        "contact.html",
        {"success": "Message sent successfully", "host_url": host_url},
    )


# ── Report ───────────────────────────────────────────────────────────────────


@router.api_route("/report", methods=["GET", "POST"], include_in_schema=False)
@limiter.limit(Limits.CONTACT)
async def report(
    request: Request,
    contact_service: ContactSvc,
    url_service: UrlSvc,
    settings: Settings,
) -> Response:
    host_url = str(request.base_url)

    if request.method == "GET":
        return templates.TemplateResponse(
            request,
            "report.html",
            {"host_url": host_url},
        )

    form = await request.form()
    short_code = form.get("short_code")
    reason = form.get("reason")
    captcha_token = form.get("h-captcha-response", "")

    if settings.hcaptcha_sitekey and not captcha_token:
        return templates.TemplateResponse(
            request,
            "report.html",
            {
                "error": "Please complete the captcha",
                "host_url": host_url,
                "short_code": short_code,
                "reason": reason,
            },
            status_code=400,
        )

    if not short_code or not reason:
        return templates.TemplateResponse(
            request,
            "report.html",
            {"error": "All fields are required", "host_url": host_url},
            status_code=400,
        )

    short_code = short_code.split("/")[-1]
    url_exists = not await url_service.check_alias_available(short_code)

    if not settings.url_report_webhook:
        if not url_exists:
            return templates.TemplateResponse(
                request,
                "report.html",
                {
                    "error": "Invalid short code, short code does not exist",
                    "host_url": host_url,
                    "short_code": short_code,
                    "reason": reason,
                },
                status_code=400,
            )
        db = getattr(request.app.state, "db", None)
        if db is not None:
            await db["url_reports"].insert_one(
                {
                    "short_code": short_code,
                    "reason": str(reason),
                    "client_ip": get_client_ip(request),
                    "created_at": datetime.now(timezone.utc),
                }
            )
        return templates.TemplateResponse(
            request,
            "report.html",
            {"success": "Report submitted successfully", "host_url": host_url},
        )

    try:
        await contact_service.send_report(
            short_code,
            reason,
            get_client_ip(request),
            host_url,
            captcha_token,
            url_exists,
        )
    except (ForbiddenError, ValidationError, AppError) as exc:
        return templates.TemplateResponse(
            request,
            "report.html",
            {
                "error": str(exc),
                "host_url": host_url,
                "short_code": short_code,
                "reason": reason,
            },
            status_code=400,
        )

    return templates.TemplateResponse(
        request,
        "report.html",
        {"success": "Report sent successfully", "host_url": host_url},
    )
