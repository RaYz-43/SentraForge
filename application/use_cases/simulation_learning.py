from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
import csv
import json
import joblib
from sklearn.ensemble import GradientBoostingClassifier
from sklearn.feature_extraction import DictVectorizer
from sklearn.pipeline import Pipeline

from infrastructure.repositories.memory_repository import MemoryRepository


@dataclass
class LearningPrediction:
    phase: str
    confidence: float
    reason: str
    memory_signal: str


@dataclass
class TrainingStatus:
    csv_path: str
    records_used: int
    model_path: str
    retrained: bool
    last_retrained_at: str | None
    model_confidence_trend: str
    session_count: int
    healthy: bool


class SimulationLearningService:
    def __init__(self, model_path: str = "artifacts/simulation_learning.joblib", export_path: str = "artifacts/simulation_history.csv") -> None:
        self._model_path = Path(model_path)
        self._export_path = Path(export_path)
        self._status_path = self._export_path.with_suffix(".status.json")
        self._model_path.parent.mkdir(parents=True, exist_ok=True)
        self._export_path.parent.mkdir(parents=True, exist_ok=True)
        self._pipeline: Pipeline | None = None
        self._status = TrainingStatus(str(self._export_path), 0, str(self._model_path), False, None, "stale", 0, False)
        self._load_status_from_disk()

    def _load_status_from_disk(self) -> None:
        if not self._status_path.exists():
            return
        try:
            data = json.loads(self._status_path.read_text(encoding="utf-8"))
            self._status = TrainingStatus(**data)
        except Exception:
            pass

    def _persist_status(self) -> None:
        self._status_path.write_text(json.dumps(asdict(self._status), indent=2), encoding="utf-8")

    def _recompute_health(self) -> None:
        if self._status.records_used < 1:
            self._status.healthy = False
            self._status.model_confidence_trend = "stale"
        elif self._status.records_used < 3:
            self._status.healthy = True
            self._status.model_confidence_trend = "stable"
        else:
            self._status.healthy = True
            self._status.model_confidence_trend = "improving"

    def get_training_status(self) -> dict[str, object]:
        self._load_status_from_disk()
        self._recompute_health()
        return asdict(self._status)

    def export_csv(self, memory_repo: MemoryRepository) -> Path:
        rows = memory_repo.export_rows()
        with self._export_path.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=["session_id", "round_number", "category", "summary", "outcome", "bias_score", "created_at", "target_phase"])
            writer.writeheader()
            for row in rows:
                target_phase = self._choose_target_phase(row)
                writer.writerow({**row, "target_phase": target_phase})
        self._status.csv_path = str(self._export_path)
        self._status.records_used = len(rows)
        self._status.session_count = memory_repo.count_sessions()
        self._recompute_health()
        self._persist_status()
        return self._export_path

    def _choose_target_phase(self, row: dict[str, object]) -> str:
        summary = str(row.get("summary", "")).lower()
        category = str(row.get("category", "")).lower()
        if "persistence" in summary or category == "missed_detection":
            return "persistence"
        if "lateral" in summary:
            return "lateral_movement"
        if "exfiltration" in summary:
            return "exfiltration"
        return "initial_access"

    def build_dataset(self, csv_path: str) -> list[dict[str, object]]:
        path = Path(csv_path)
        rows: list[dict[str, object]] = []
        if not path.exists():
            return rows
        with path.open("r", encoding="utf-8", newline="") as handle:
            reader = csv.DictReader(handle)
            for row in reader:
                rows.append(row)
        return rows

    def train(self, rows: list[dict[str, object]]) -> None:
        if len(rows) < 1:
            self._status.retrained = False
            self._status.last_retrained_at = None
            self._status.healthy = False
            self._status.model_confidence_trend = "stale"
            self._persist_status()
            return
        features = [{k: v for k, v in row.items() if k not in {"target_phase"}} for row in rows]
        targets = [str(row["target_phase"]) for row in rows]
        self._pipeline = Pipeline([("vectorizer", DictVectorizer(sparse=False)), ("model", GradientBoostingClassifier(random_state=42))])
        self._pipeline.fit(features, targets)
        joblib.dump(self._pipeline, self._model_path)
        self._status.retrained = True
        self._status.model_path = str(self._model_path)
        self._status.last_retrained_at = datetime.now(timezone.utc).isoformat()
        self._status.healthy = True
        self._status.model_confidence_trend = "improving" if len(rows) > 5 else "stable"
        self._persist_status()

    def train_from_memory(self, memory_repo: MemoryRepository) -> TrainingStatus:
        csv_path = self.export_csv(memory_repo)
        rows = self.build_dataset(str(csv_path))
        self.train(rows)
        return self._status

    def load(self) -> Pipeline | None:
        if self._pipeline is not None:
            return self._pipeline
        if self._model_path.exists():
            self._pipeline = joblib.load(self._model_path)
        return self._pipeline

    def predict_next_phase(self, features: dict[str, object]) -> LearningPrediction | None:
        pipeline = self.load()
        if pipeline is None:
            return None
        predicted = str(pipeline.predict([features])[0])
        confidence = float(max(pipeline.predict_proba([features])[0])) if hasattr(pipeline, "predict_proba") else 0.5
        return LearningPrediction(predicted, confidence, f"predicted from session features: {predicted}", f"memory-backed prediction for {predicted}")
