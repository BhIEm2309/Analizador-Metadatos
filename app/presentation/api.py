from pathlib import Path

from fastapi import APIRouter, HTTPException, UploadFile, File

from app.application.analysis_service import AnalysisService
from app.infrastructure.job_store import InMemoryJobStore, job_to_dict
from app.infrastructure.metrics_store import MetricsStore

router = APIRouter()
job_store = InMemoryJobStore()
metrics_store = MetricsStore(Path("data/metrics.json"))
analysis_service = AnalysisService(job_store, metrics_store)


@router.post("/analyze")
async def analyze_file(file: UploadFile = File(...)):
    file_bytes = await file.read()
    job_id = await analysis_service.enqueue_analysis(file_bytes, file.filename)
    return {
        "job_id": job_id,
        "status": "processing",
        "message": "Analisis iniciado. Consulta el estado en /analyze/{job_id}",
    }


@router.get("/analyze/{job_id}")
async def get_analysis_status(job_id: str):
    job = await job_store.get(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Trabajo no encontrado")
    return job_to_dict(job)


@router.get("/metrics")
async def get_metrics():
    return await analysis_service.get_metrics()
