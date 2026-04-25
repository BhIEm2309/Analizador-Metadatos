import asyncio
from dataclasses import asdict
from typing import Dict, Optional

from app.domain.models import AnalysisJob, AnalysisResult


class InMemoryJobStore:
    def __init__(self) -> None:
        self._jobs: Dict[str, AnalysisJob] = {}
        self._lock = asyncio.Lock()

    async def create(self, job_id: str) -> AnalysisJob:
        async with self._lock:
            job = AnalysisJob(job_id=job_id, status="processing")
            self._jobs[job_id] = job
            return job

    async def set_completed(self, job_id: str, result: AnalysisResult) -> None:
        async with self._lock:
            job = self._jobs[job_id]
            job.status = "completed"
            job.result = result
            job.error = None

    async def set_failed(self, job_id: str, error: str) -> None:
        async with self._lock:
            job = self._jobs[job_id]
            job.status = "failed"
            job.result = None
            job.error = error

    async def get(self, job_id: str) -> Optional[AnalysisJob]:
        async with self._lock:
            return self._jobs.get(job_id)


def job_to_dict(job: AnalysisJob) -> Dict:
    payload = asdict(job)
    if payload.get("result") is not None:
        payload["result"] = asdict(job.result)  # type: ignore[arg-type]
    return payload
