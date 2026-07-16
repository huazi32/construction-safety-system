from datetime import datetime
from pathlib import Path
from uuid import uuid4

from fastapi import FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from .config import settings
from .database import dashboard_stats, init_db, insert_inspection, list_inspections
from .services.audit import build_audit_result, list_rules
from .services.detector import SafetyDetector


APP_DIR = Path(__file__).resolve().parent

settings.ensure_directories()
app = FastAPI(title=settings.app_name, version=settings.app_version)
app.mount("/static", StaticFiles(directory=APP_DIR / "static"), name="static")
app.mount("/uploads", StaticFiles(directory=settings.upload_dir), name="uploads")
templates = Jinja2Templates(directory=str(APP_DIR / "templates"))
detector = SafetyDetector()


@app.on_event("startup")
def startup() -> None:
    init_db()


@app.get("/", response_class=HTMLResponse)
def index(request: Request) -> HTMLResponse:
    return templates.TemplateResponse(
        request,
        "index.html",
        {
            "app_name": settings.app_name,
            "default_site_name": settings.default_site_name,
        },
    )


@app.get("/health")
def health() -> dict:
    detector_status = detector.runtime_status()
    return {
        "status": "ok",
        **detector_status,
        "timestamp": datetime.now().isoformat(),
    }


@app.get("/api/rules")
def api_rules() -> dict:
    return {"items": list_rules()}


@app.get("/api/dashboard")
def api_dashboard() -> dict:
    stats = dashboard_stats()
    recent = list_inspections(limit=8)
    recent_alerts = []
    for inspection in recent:
        for violation in inspection["violations"]:
            if violation.get("code") != "helmet_required":
                continue
            recent_alerts.append(
                {
                    "site_name": inspection["site_name"],
                    "created_at": inspection["created_at"],
                    "title": violation["title"],
                    "severity": violation["severity"],
                    "detail": violation["detail"],
                }
            )
    return {"stats": stats, "recent": recent, "recent_alerts": recent_alerts[:10]}


@app.get("/api/incidents")
def api_incidents(limit: int = 20) -> dict:
    safe_limit = max(min(limit, 100), 1)
    return {"items": list_inspections(limit=safe_limit)}


@app.post("/api/analyze")
async def api_analyze(
    site_name: str = Form(default=settings.default_site_name),
    image: UploadFile = File(...),
) -> dict:
    content = await image.read()
    if not content:
        raise HTTPException(status_code=400, detail="上传文件为空。")
    if len(content) > settings.max_upload_mb * 1024 * 1024:
        raise HTTPException(status_code=400, detail="上传图片超过大小限制。")

    suffix = Path(image.filename or "upload.jpg").suffix or ".jpg"
    today_dir = settings.upload_dir / datetime.now().strftime("%Y%m%d")
    target_name = f"{datetime.now().strftime('%H%M%S')}_{uuid4().hex[:8]}{suffix}"
    target_path = today_dir / target_name
    stored_image_path: str | None = None

    try:
        today_dir.mkdir(parents=True, exist_ok=True)
        target_path.write_bytes(content)
        stored_image_path = str(target_path.relative_to(settings.upload_dir).as_posix())
    except OSError:
        stored_image_path = None

    summary = detector.analyze(content, image.filename or target_name)
    audit = build_audit_result(summary, require_gloves=False, require_mask=False)
    created_at = datetime.now().isoformat(timespec="seconds")

    record = {
        "site_name": site_name,
        "image_path": stored_image_path,
        "created_at": created_at,
        "total_workers": audit.summary.total_workers,
        "helmet_compliant": audit.summary.helmet_compliant,
        "vest_compliant": audit.summary.vest_compliant,
        "gloves_compliant": audit.summary.gloves_compliant,
        "mask_compliant": audit.summary.mask_compliant,
        "risk_level": audit.risk_level,
        "score": audit.score,
        "violations": [item.model_dump() for item in audit.violations],
        "recommendations": audit.recommendations,
        "summary": audit.summary.model_dump(),
    }
    record_id = insert_inspection(record)

    return {
        "id": record_id,
        "site_name": site_name,
        "created_at": created_at,
        "image_url": f"/uploads/{record['image_path']}" if record["image_path"] else None,
        "score": audit.score,
        "risk_level": audit.risk_level,
        "violations": [item.model_dump() for item in audit.violations],
        "recommendations": audit.recommendations,
        "summary": audit.summary.model_dump(),
    }


@app.post("/api/seed-demo")
def api_seed_demo() -> dict:
    samples = [
        ("东区主体结构作业面", {"total_workers": 9, "helmet_compliant": 7}),
        ("地下室钢筋绑扎区", {"total_workers": 6, "helmet_compliant": 5}),
        ("材料运输通道", {"total_workers": 11, "helmet_compliant": 10}),
        ("高空作业临边区域", {"total_workers": 4, "helmet_compliant": 2}),
    ]

    inserted_ids = []
    for site_name, counts in samples:
        total_workers = counts["total_workers"]
        summary = detector._mock_summary(
            image_bytes=site_name.encode("utf-8"),
            filename=f"{site_name}.jpg",
            width=1280,
            height=720,
        ).model_copy(
            update={
                "total_workers": total_workers,
                "helmet_compliant": counts["helmet_compliant"],
                "vest_compliant": total_workers,
                "gloves_compliant": total_workers,
                "mask_compliant": total_workers,
                "raw_labels": {
                    "person": total_workers,
                    "helmet": counts["helmet_compliant"],
                    "head": max(total_workers - counts["helmet_compliant"], 0),
                },
            }
        )
        audit = build_audit_result(summary, require_gloves=False, require_mask=False)
        payload = {
            "site_name": site_name,
            "image_path": None,
            "created_at": datetime.now().isoformat(timespec="seconds"),
            "total_workers": audit.summary.total_workers,
            "helmet_compliant": audit.summary.helmet_compliant,
            "vest_compliant": audit.summary.vest_compliant,
            "gloves_compliant": audit.summary.gloves_compliant,
            "mask_compliant": audit.summary.mask_compliant,
            "risk_level": audit.risk_level,
            "score": audit.score,
            "violations": [item.model_dump() for item in audit.violations],
            "recommendations": audit.recommendations,
            "summary": audit.summary.model_dump(),
        }
        inserted_ids.append(insert_inspection(payload))
    return {"inserted_ids": inserted_ids}
