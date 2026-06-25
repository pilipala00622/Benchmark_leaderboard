"""
Read / write helpers for benchmarks.json and results.json.
All mutations go through these functions to keep the files consistent.
"""
from __future__ import annotations
import json
import shutil
from datetime import datetime
from pathlib import Path
from typing import Any

from .schema import BenchmarkEntry, ModelMeta, ResultEntry, ResultPayload

DATA_DIR = Path(__file__).parent.parent / "data"
BENCH_FILE  = DATA_DIR / "benchmarks.json"
RESULT_FILE = DATA_DIR / "results.json"


# ── low-level I/O ─────────────────────────────────────────────────────────────

def _load(path: Path) -> dict:
    with open(path, encoding="utf-8") as f:
        return json.load(f)

def _save(path: Path, data: dict) -> None:
    backup = path.with_suffix(f".bak{datetime.now().strftime('%Y%m%d%H%M%S')}.json")
    shutil.copy2(path, backup)          # keep one rolling backup
    # prune old backups (keep last 5)
    baks = sorted(path.parent.glob(f"{path.stem}.bak*.json"))
    for old in baks[:-5]:
        old.unlink()
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


# ── benchmark operations ──────────────────────────────────────────────────────

def list_benchmarks() -> list[dict]:
    return _load(BENCH_FILE)["benchmarks"]

def get_benchmark(bid: str) -> dict | None:
    for b in list_benchmarks():
        if b["id"] == bid:
            return b
    return None

def upsert_benchmark(entry: BenchmarkEntry) -> str:
    """Insert or update a benchmark. Returns 'created' or 'updated'."""
    db = _load(BENCH_FILE)
    benches = db["benchmarks"]
    for i, b in enumerate(benches):
        if b["id"] == entry.id:
            benches[i] = entry.to_dict()
            _save(BENCH_FILE, db)
            return "updated"
    benches.append(entry.to_dict())
    _save(BENCH_FILE, db)
    return "created"

def delete_benchmark(bid: str) -> bool:
    db = _load(BENCH_FILE)
    before = len(db["benchmarks"])
    db["benchmarks"] = [b for b in db["benchmarks"] if b["id"] != bid]
    if len(db["benchmarks"]) < before:
        _save(BENCH_FILE, db)
        return True
    return False


# ── model operations ──────────────────────────────────────────────────────────

def list_models() -> list[dict]:
    return _load(RESULT_FILE)["models"]

def get_model(mid: str) -> dict | None:
    for m in list_models():
        if m["id"] == mid:
            return m
    return None

def upsert_model(meta: ModelMeta) -> str:
    db = _load(RESULT_FILE)
    for i, m in enumerate(db["models"]):
        if m["id"] == meta.id:
            db["models"][i] = meta.to_dict()
            _save(RESULT_FILE, db)
            return "updated"
    db["models"].append(meta.to_dict())
    _save(RESULT_FILE, db)
    return "created"


# ── result / leaderboard operations ──────────────────────────────────────────

def list_leaderboards() -> list[dict]:
    return _load(RESULT_FILE)["leaderboards"]

def upsert_result(payload: ResultPayload) -> dict[str, str]:
    """
    Upsert one model-result into the matching leaderboard.
    Also upserts model metadata if provided.
    Returns {"model": "created|updated|skipped", "result": "created|updated"}
    """
    db = _load(RESULT_FILE)
    status: dict[str, str] = {}

    # 1. model metadata
    if payload.model_meta:
        status["model"] = upsert_model(payload.model_meta)
        db = _load(RESULT_FILE)          # reload after model write
    else:
        mid = payload.result.model_id
        if not get_model(mid):
            raise ValueError(
                f"模型 '{mid}' 在 results.json 中不存在，请在 result 文件中提供 'model' 字段以自动注册。"
            )
        status["model"] = "skipped"

    # 2. leaderboard entry
    r = payload.result
    lbs = db["leaderboards"]
    lb = next((x for x in lbs if x["benchmark_id"] == r.benchmark_id), None)
    if lb is None:
        lbs.append({
            "benchmark_id": r.benchmark_id,
            "updated_at": r.evaluated_at,
            "entries": [r.to_dict()],
        })
        status["result"] = "created"
    else:
        lb["updated_at"] = r.evaluated_at
        entries = lb["entries"]
        for i, e in enumerate(entries):
            if e["model_id"] == r.model_id:
                entries[i] = r.to_dict()
                status["result"] = "updated"
                break
        else:
            entries.append(r.to_dict())
            status["result"] = "created"

    _save(RESULT_FILE, db)
    return status

def delete_result(model_id: str, benchmark_id: str) -> bool:
    db = _load(RESULT_FILE)
    changed = False
    for lb in db["leaderboards"]:
        if lb["benchmark_id"] == benchmark_id:
            before = len(lb["entries"])
            lb["entries"] = [e for e in lb["entries"] if e["model_id"] != model_id]
            if len(lb["entries"]) < before:
                changed = True
    if changed:
        _save(RESULT_FILE, db)
    return changed
