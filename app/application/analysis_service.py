import asyncio
import uuid
from typing import Dict

from app.domain.analyzer import analyze_file
from app.infrastructure.job_store import InMemoryJobStore
from app.infrastructure.metrics_store import MetricsStore


class AnalysisService:
    def __init__(self, job_store: InMemoryJobStore, metrics_store: MetricsStore) -> None:
        self.job_store = job_store
        self.metrics_store = metrics_store

    async def enqueue_analysis(self, file_bytes: bytes, filename: str) -> str:
        job_id = str(uuid.uuid4())
        await self.job_store.create(job_id)
        asyncio.create_task(self._run_analysis(job_id, file_bytes, filename))
        return job_id

    async def _run_analysis(self, job_id: str, file_bytes: bytes, filename: str) -> None:
        try:
            result = await asyncio.to_thread(analyze_file, file_bytes, filename)
            await self.job_store.set_completed(job_id, result)
            await self.metrics_store.register_scan(result.virus_detected)
        except Exception as exc:
            await self.job_store.set_failed(job_id, str(exc))

    async def get_metrics(self) -> Dict[str, int]:
        return await self.metrics_store.get_metrics()
