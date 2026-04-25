import asyncio
import json
from pathlib import Path
from typing import Dict


class MetricsStore:
    def __init__(self, file_path: Path) -> None:
        self._file_path = file_path
        self._lock = asyncio.Lock()
        self._file_path.parent.mkdir(parents=True, exist_ok=True)
        if not self._file_path.exists():
            self._write_metrics({"total_scans": 0, "virus_detected_total": 0})

    async def register_scan(self, virus_detected: bool) -> Dict[str, int]:
        async with self._lock:
            metrics = self._read_metrics()
            metrics["total_scans"] += 1
            if virus_detected:
                metrics["virus_detected_total"] += 1
            self._write_metrics(metrics)
            return metrics

    async def get_metrics(self) -> Dict[str, int]:
        async with self._lock:
            return self._read_metrics()

    def _read_metrics(self) -> Dict[str, int]:
        with self._file_path.open("r", encoding="utf-8") as file:
            data = json.load(file)
        return {
            "total_scans": int(data.get("total_scans", 0)),
            "virus_detected_total": int(data.get("virus_detected_total", 0)),
        }

    def _write_metrics(self, metrics: Dict[str, int]) -> None:
        with self._file_path.open("w", encoding="utf-8") as file:
            json.dump(metrics, file)
