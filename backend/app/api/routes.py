import os
import uuid
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from fastapi.responses import FileResponse
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

from app.core.security import create_access_token, get_current_user, hash_password, verify_password
from app.database.mongo import db
from app.ml.pipeline import ForecastEngine, workforce_summary
from app.models.schemas import ForecastRequest, LoginRequest, RegisterRequest

router = APIRouter()
engine = ForecastEngine()
UPLOAD_DIR = Path("uploads")
REPORT_DIR = Path("reports")
UPLOAD_DIR.mkdir(exist_ok=True)
REPORT_DIR.mkdir(exist_ok=True)


async def load_owned_dataset(dataset_id: str, user: dict) -> tuple[dict, pd.DataFrame]:
    dataset = await db.find_one("datasets", {"_id": dataset_id, "owner_id": user["_id"]})
    if not dataset:
        raise HTTPException(404, "Dataset not found for this account.")
    path = UPLOAD_DIR / f"{dataset_id}.csv"
    if not path.exists():
        raise HTTPException(404, "The uploaded dataset file is unavailable. Upload it again to continue.")
    try:
        frame = pd.read_csv(path)
    except (OSError, pd.errors.ParserError, UnicodeDecodeError) as exc:
        raise HTTPException(422, "The uploaded dataset could not be read. Upload a valid CSV file.") from exc
    frame.columns = [str(column).strip().lower().replace(" ", "_") for column in frame.columns]
    return dataset, frame


@router.get("/health")
async def health():
    return {"status": "ok", "database": "mongo" if db.mongo is not None else "local_fallback"}


@router.post("/auth/register")
async def register(payload: RegisterRequest):
    existing = await db.find_one("users", {"email": payload.email.lower()})
    if existing:
        raise HTTPException(409, "An account with this email already exists.")
    user_id = str(uuid.uuid4())
    await db.insert_one("users", {
        "_id": user_id,
        "name": payload.name.strip(),
        "email": payload.email.lower(),
        "password_hash": hash_password(payload.password),
        "created_at": datetime.now(timezone.utc).isoformat(),
    })
    return {"access_token": create_access_token(user_id), "token_type": "bearer", "name": payload.name}


@router.post("/auth/login")
async def login(payload: LoginRequest):
    user = await db.find_one("users", {"email": payload.email.lower()})
    if not user or not verify_password(payload.password, user["password_hash"]):
        raise HTTPException(401, "Invalid email or password.")
    return {"access_token": create_access_token(user["_id"]), "token_type": "bearer", "name": user["name"]}


@router.post("/datasets/upload")
async def upload_dataset(file: UploadFile = File(...), user: dict = Depends(get_current_user)):
    if not file.filename.lower().endswith(".csv"):
        raise HTTPException(400, "Only CSV files are supported.")
    content = await file.read()
    if len(content) > 25 * 1024 * 1024:
        raise HTTPException(400, "CSV file exceeds the 25 MB limit.")
    if not content:
        raise HTTPException(400, "The uploaded CSV is empty.")

    dataset_id = str(uuid.uuid4())
    path = UPLOAD_DIR / f"{dataset_id}.csv"
    path.write_bytes(content)
    try:
        df = pd.read_csv(path)
    except Exception as exc:
        path.unlink(missing_ok=True)
        raise HTTPException(400, f"Unable to parse CSV: {exc}") from exc
    if df.empty:
        path.unlink(missing_ok=True)
        raise HTTPException(400, "The CSV has no data rows.")

    summary = engine.load_dataset(dataset_id, df)
    record = {
        "_id": dataset_id,
        "filename": os.path.basename(file.filename),
        "owner_id": user["_id"],
        "uploaded_at": datetime.now(timezone.utc).isoformat(),
        **summary.__dict__,
    }
    await db.insert_one("datasets", record)
    return {"dataset_id": dataset_id, "summary": summary.__dict__, "sample": df.head(10).fillna("").to_dict(orient="records")}


@router.get("/datasets")
async def list_datasets(user: dict = Depends(get_current_user)):
    records = await db.find_many("datasets", {"owner_id": user["_id"]})
    return {"datasets": records}


@router.post("/models/train")
async def train_model(dataset_id: str, user: dict = Depends(get_current_user)):
    dataset = await db.find_one("datasets", {"_id": dataset_id, "owner_id": user["_id"]})
    if not dataset:
        raise HTTPException(404, "Dataset not found.")
    if dataset_id not in engine.datasets:
        path = UPLOAD_DIR / f"{dataset_id}.csv"
        if not path.exists():
            raise HTTPException(404, "Uploaded file is no longer available.")
        df = pd.read_csv(path)
        engine.load_dataset(dataset_id, df)
    try:
        result = engine.train(dataset_id)
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
    await db.replace_one("models", {"_id": dataset_id, "owner_id": user["_id"]}, {
        "_id": dataset_id,
        "dataset_id": dataset_id,
        "owner_id": user["_id"],
        "trained_at": datetime.now(timezone.utc).isoformat(),
        **result,
    })
    return result


@router.post("/forecast")
async def forecast(payload: ForecastRequest, dataset_id: str, user: dict = Depends(get_current_user)):
    dataset = await db.find_one("datasets", {"_id": dataset_id, "owner_id": user["_id"]})
    if not dataset:
        raise HTTPException(404, "Dataset not found.")
    try:
        result = engine.forecast(
            dataset_id,
            payload.department,
            payload.months,
            payload.business_growth,
            payload.attrition_rate,
            payload.new_projects,
        )
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
    record = {
        "_id": str(uuid.uuid4()),
        "dataset_id": dataset_id,
        "owner_id": user["_id"],
        "inputs": payload.model_dump(),
        "outputs": result,
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    await db.insert_one("forecast_history", record)
    return result


@router.get("/forecast/history")
async def forecast_history(dataset_id: str | None = None, user: dict = Depends(get_current_user)):
    query = {"owner_id": user["_id"]}
    if dataset_id:
        await load_owned_dataset(dataset_id, user)
        query["dataset_id"] = dataset_id
    records = await db.find_many("forecast_history", query)
    records.sort(key=lambda item: item.get("created_at", ""), reverse=True)
    return {"history": records}


@router.get("/analytics/employee")
async def employee_analytics(dataset_id: str, user: dict = Depends(get_current_user)):
    dataset, df = await load_owned_dataset(dataset_id, user)

    def distribution(column: str):
        if column not in df:
            return []
        return [
            {"name": str(name), "value": int(value)}
            for name, value in df[column].fillna("Unknown").value_counts().head(20).items()
        ]

    numeric = {}
    for column in df.columns:
        values = pd.to_numeric(df[column], errors="coerce")
        if values.notna().any():
            numeric[column] = values
    correlations = {}
    if len(numeric) > 1:
        correlation_frame = pd.DataFrame(numeric).corr().replace([np.inf, -np.inf], np.nan)
        correlations = {
            column: {other: (float(value) if pd.notna(value) else None) for other, value in row.items()}
            for column, row in correlation_frame.to_dict().items()
        }

    histogram = {}
    for column in ("age", "experience", "years_at_company", "monthly_income", "salary"):
        if column in df:
            clean = pd.to_numeric(df[column], errors="coerce").dropna()
            if len(clean) and clean.nunique() > 1:
                bins = min(8, int(clean.nunique()))
                counts = pd.cut(clean, bins=bins, include_lowest=True).value_counts(sort=False)
                histogram[column] = [
                    {"name": str(interval), "value": int(count)}
                    for interval, count in counts.items()
                ]

    summary = workforce_summary(df)
    return {
        "dataset": {
            "rows": int(len(df)),
            "columns": int(len(df.columns)),
            "missing": {str(column): int(count) for column, count in df.isna().sum().items()},
            "duplicate_rows": int(df.duplicated().sum()),
            "invalid_values": dataset.get("invalid_values", {}),
        },
        "departments": distribution("department"),
        "job_roles": distribution("jobrole") if "jobrole" in df else distribution("job_role"),
        "education": distribution("education"),
        "attrition": distribution("attrition"),
        "histograms": histogram,
        "correlations": correlations,
        "workforce": summary,
    }


@router.get("/analytics/dashboard")
async def dashboard(dataset_id: str, user: dict = Depends(get_current_user)):
    dataset, frame = await load_owned_dataset(dataset_id, user)
    model = await db.find_one("models", {"_id": dataset_id, "owner_id": user["_id"]})
    history = await db.find_many("forecast_history", {"dataset_id": dataset_id, "owner_id": user["_id"]})
    history.sort(key=lambda item: item.get("created_at", ""))
    latest_record = history[-1] if history else None
    latest = latest_record.get("outputs") if latest_record else None
    workforce = workforce_summary(frame)
    department_values = {
        item["name"]: item["value"]
        for item in workforce["department_distribution"]
    }
    department = latest.get("department") if latest else None
    department_headcount = department_values.get(department) if workforce["department_distribution_type"] != "records" else None
    predicted_demand = latest.get("predicted_headcount") if latest else None
    workforce_gap = (
        predicted_demand - department_headcount
        if predicted_demand is not None and department_headcount is not None
        else None
    )
    return {
        "total_workforce": workforce["total_workforce"],
        "workforce_basis": workforce["workforce_basis"],
        "workforce_limitation": workforce["workforce_limitation"],
        "predicted_demand": predicted_demand,
        "predicted_demand_department": department,
        "department_headcount": department_headcount,
        "workforce_gap": workforce_gap,
        "workforce_gap_limitation": (
            None if workforce_gap is not None
            else "A comparable current department headcount is unavailable."
        ),
        "attrition_rate": workforce["attrition_rate"],
        "attrition_basis": workforce["attrition_basis"],
        "attrition_limitation": workforce["attrition_limitation"],
        "departments": department_values,
        "department_distribution": workforce["department_distribution"],
        "department_distribution_type": workforce["department_distribution_type"],
        "metrics": (model.get("test_metrics") or model.get("metrics")) if model else None,
        "recent_forecasts": list(reversed(history[-5:])),
        "model_trained": model is not None,
    }


@router.get("/reports/{report_type}")
async def export_report(report_type: str, dataset_id: str, user: dict = Depends(get_current_user)):
    if report_type not in {"csv", "xlsx", "pdf"}:
        raise HTTPException(400, "Supported report types are csv, xlsx, and pdf.")
    await load_owned_dataset(dataset_id, user)
    history = await db.find_many("forecast_history", {"dataset_id": dataset_id, "owner_id": user["_id"]})
    if not history:
        raise HTTPException(404, "No forecasts are available for this dataset.")
    rows = []
    for item in history:
        row = {"created_at": item["created_at"], **item["inputs"]}
        row.update(item["outputs"])
        rows.append(row)
    frame = pd.DataFrame(rows)
    filename = f"wdf_forecast_report_{datetime.now(timezone.utc):%Y%m%d_%H%M%S}"
    if report_type == "csv":
        path = REPORT_DIR / f"{filename}.csv"
        frame.to_csv(path, index=False)
        return FileResponse(path, filename=path.name, media_type="text/csv")
    if report_type == "xlsx":
        path = REPORT_DIR / f"{filename}.xlsx"
        frame.to_excel(path, index=False)
        return FileResponse(path, filename=path.name, media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")

    path = REPORT_DIR / f"{filename}.pdf"
    pdf = canvas.Canvas(str(path), pagesize=A4)
    pdf.setTitle("WDF-Net Forecast Report")
    pdf.drawString(50, 800, "WDF-Net Forecast Report")
    y = 760
    pdf.drawString(50, y, f"Generated: {datetime.now(timezone.utc).isoformat()}")
    y -= 40
    for index, row in enumerate(rows[:30], start=1):
        pdf.drawString(50, y, f"{index}. {row}")
        y -= 22
        if y < 50:
            pdf.showPage()
            y = 800
    pdf.save()
    return FileResponse(path, filename=path.name, media_type="application/pdf")
