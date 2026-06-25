"""
Data schemas and validation for benchmark / result ingestion.
"""
from __future__ import annotations
import re
from dataclasses import dataclass, field
from typing import Any

# ── helpers ──────────────────────────────────────────────────────────────────

def _require(d: dict, key: str, label: str) -> Any:
    if key not in d or d[key] is None or d[key] == "":
        raise ValueError(f"[{label}] 缺少必填字段: '{key}'")
    return d[key]

def _date(s: str, label: str) -> str:
    if not re.match(r"^\d{4}-\d{2}-\d{2}$", str(s)):
        raise ValueError(f"[{label}] 日期格式须为 YYYY-MM-DD，当前值: {s!r}")
    return s

VALID_STATUSES = {"active", "deprecated"}
VALID_CATEGORIES = {
    "routing", "creative", "image_artifact",
    "video_artifact", "script", "storyboard",
}


# ── Benchmark schema ──────────────────────────────────────────────────────────

@dataclass
class BenchmarkEntry:
    id: str
    category: str
    name: str
    version: str
    version_date: str
    status: str
    description: str
    task_count: int
    dimensions: list[str]
    tags: list[str] = field(default_factory=list)
    notes: str = ""

    def to_dict(self) -> dict:
        return self.__dict__.copy()

    @classmethod
    def from_dict(cls, d: dict) -> "BenchmarkEntry":
        label = "评测集"
        bid        = _require(d, "id", label)
        category   = _require(d, "category", label)
        name       = _require(d, "name", label)
        version    = _require(d, "version", label)
        vdate      = _date(_require(d, "version_date", label), label)
        status     = _require(d, "status", label)
        desc       = _require(d, "description", label)
        task_count = _require(d, "task_count", label)
        dimensions = _require(d, "dimensions", label)

        if category not in VALID_CATEGORIES:
            raise ValueError(f"[{label}] category='{category}' 不在合法值: {sorted(VALID_CATEGORIES)}")
        if status not in VALID_STATUSES:
            raise ValueError(f"[{label}] status='{status}' 须为 'active' 或 'deprecated'")
        if not isinstance(dimensions, list) or len(dimensions) == 0:
            raise ValueError(f"[{label}] dimensions 须为非空列表")
        if not isinstance(task_count, int) or task_count <= 0:
            raise ValueError(f"[{label}] task_count 须为正整数")

        return cls(
            id=bid, category=category, name=name, version=version,
            version_date=vdate, status=status, description=desc,
            task_count=task_count, dimensions=dimensions,
            tags=d.get("tags", []), notes=d.get("notes", ""),
        )


# ── Model schema ──────────────────────────────────────────────────────────────

@dataclass
class ModelMeta:
    id: str
    name: str
    organization: str
    release_date: str
    color: str = "#8b7d6b"
    price_per_million: float = 0.0
    tags: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return self.__dict__.copy()

    @classmethod
    def from_dict(cls, d: dict) -> "ModelMeta":
        label = "模型元数据"
        mid   = _require(d, "id", label)
        name  = _require(d, "name", label)
        org   = _require(d, "organization", label)
        rdate = _date(_require(d, "release_date", label), label)
        return cls(
            id=mid, name=name, organization=org, release_date=rdate,
            color=d.get("color", "#8b7d6b"),
            price_per_million=float(d.get("price_per_million", 0.0)),
            tags=d.get("tags", []),
        )


# ── Result schema ─────────────────────────────────────────────────────────────

@dataclass
class ResultEntry:
    model_id: str
    benchmark_id: str
    evaluated_at: str
    final_score: float
    dimension_scores: dict[str, float]
    max_score: float = 5.0
    median_score: float | None = None
    median_gap: float | None = None
    change: float | None = None
    avg_time_seconds: float | None = None
    avg_tokens: int | None = None
    test_cost: float | None = None
    sample_count: int | None = None
    notes: str = ""

    def to_dict(self) -> dict:
        return {k: v for k, v in self.__dict__.items() if v is not None or k in
                ("final_score", "dimension_scores", "model_id", "benchmark_id", "evaluated_at", "notes")}

    @classmethod
    def from_dict(cls, d: dict) -> "ResultEntry":
        label = "评测结果"
        mid    = _require(d, "model_id", label)
        bid    = _require(d, "benchmark_id", label)
        edate  = _date(_require(d, "evaluated_at", label), label)
        fscore = _require(d, "final_score", label)
        dims   = _require(d, "dimension_scores", label)

        if not isinstance(dims, dict) or len(dims) == 0:
            raise ValueError(f"[{label}] dimension_scores 须为非空 dict")
        if not (0.0 <= float(fscore) <= 10.0):
            raise ValueError(f"[{label}] final_score={fscore} 超出合理范围 [0, 10]")

        return cls(
            model_id=mid, benchmark_id=bid, evaluated_at=edate,
            final_score=float(fscore),
            dimension_scores={k: float(v) for k, v in dims.items()},
            max_score=float(d.get("max_score", 5.0)),
            median_score=float(d["median_score"]) if d.get("median_score") is not None else None,
            median_gap=float(d["median_gap"]) if d.get("median_gap") is not None else None,
            change=float(d["change"]) if d.get("change") is not None else None,
            avg_time_seconds=float(d["avg_time_seconds"]) if d.get("avg_time_seconds") is not None else None,
            avg_tokens=int(d["avg_tokens"]) if d.get("avg_tokens") is not None else None,
            test_cost=float(d["test_cost"]) if d.get("test_cost") is not None else None,
            sample_count=int(d["sample_count"]) if d.get("sample_count") is not None else None,
            notes=d.get("notes", ""),
        )


# ── Ingestion payload (结果文件可以是单条或批量) ──────────────────────────────

@dataclass
class ResultPayload:
    """
    One JSON file = one model's result on one benchmark.
    Optionally includes model metadata (if the model is new).
    """
    result: ResultEntry
    model_meta: ModelMeta | None = None   # optional: only needed for new models

    @classmethod
    def from_dict(cls, d: dict) -> "ResultPayload":
        result = ResultEntry.from_dict(d)
        model_meta = ModelMeta.from_dict(d["model"]) if "model" in d else None
        return cls(result=result, model_meta=model_meta)
