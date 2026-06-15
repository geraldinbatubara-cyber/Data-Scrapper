import csv
import io
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse, StreamingResponse
from pydantic import BaseModel, Field

from app.bps_client import BPSAPIError, BPSClient
from app.config import settings
from app.normalizer import normalize_dynamic_data, normalize_static_html


app = FastAPI(title="BPS Data Scrapper", version="0.1.0")
WEB_DIR = Path(__file__).parent / "web"


class DynamicRequest(BaseModel):
    domain: str = Field(pattern=r"^\d{4}$")
    variable: int
    period: str
    derived_variable: int | None = None
    vertical_variable: int | None = None
    derived_period: str | None = None


class ExportRequest(BaseModel):
    columns: list[str]
    rows: list[dict[str, Any]]


def client() -> BPSClient:
    return BPSClient(settings.bps_api_key, settings.bps_api_base_url)


def api_error(exc: BPSAPIError) -> HTTPException:
    return HTTPException(status_code=502, detail=str(exc))


@app.get("/", include_in_schema=False)
async def home() -> FileResponse:
    return FileResponse(WEB_DIR / "index.html")


@app.get("/api/health")
async def health() -> dict[str, Any]:
    return {"status": "ok", "bps_api_key_configured": bool(settings.bps_api_key)}


@app.get("/api/domains")
async def domains(
    domain_type: str = Query("all", pattern="^(all|prov|kab|kabbyprov)$"),
    province: str | None = None,
) -> dict[str, Any]:
    try:
        return await client().domains(domain_type, province)
    except BPSAPIError as exc:
        raise api_error(exc) from exc


@app.get("/api/static-tables")
async def static_tables(
    domain: str = Query(pattern=r"^\d{4}$"), page: int = 1, keyword: str | None = None
) -> dict[str, Any]:
    try:
        return await client().static_tables(domain, page, keyword)
    except BPSAPIError as exc:
        raise api_error(exc) from exc


@app.get("/api/static-tables/{table_id}")
async def static_table(table_id: int, domain: str = Query(pattern=r"^\d{4}$")) -> dict[str, Any]:
    try:
        payload = await client().static_table(domain, table_id)
    except BPSAPIError as exc:
        raise api_error(exc) from exc

    detail = payload.get("data") or {}
    normalized = normalize_static_html(detail.get("table", ""))
    return {"source": detail, "dataset": normalized}


@app.post("/api/dynamic-data")
async def dynamic_data(request: DynamicRequest) -> dict[str, Any]:
    try:
        payload = await client().dynamic_data(
            domain=request.domain,
            variable=request.variable,
            period=request.period,
            derived_variable=request.derived_variable,
            vertical_variable=request.vertical_variable,
            derived_period=request.derived_period,
        )
    except BPSAPIError as exc:
        raise api_error(exc) from exc
    return {"source": payload, "dataset": normalize_dynamic_data(payload)}


@app.post("/api/normalize/dynamic")
async def normalize_dynamic(payload: dict[str, Any]) -> dict[str, Any]:
    return normalize_dynamic_data(payload)


@app.post("/api/export/csv")
async def export_csv(request: ExportRequest) -> StreamingResponse:
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=request.columns, extrasaction="ignore")
    writer.writeheader()
    writer.writerows(request.rows)
    content = buffer.getvalue().encode("utf-8-sig")
    return StreamingResponse(
        io.BytesIO(content),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="bps_dataset.csv"'},
    )

