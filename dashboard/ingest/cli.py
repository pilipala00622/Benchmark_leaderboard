#!/usr/bin/env python3
"""
Command-line interface for ingesting benchmark metadata and evaluation results.

Usage
-----
# Add / update a benchmark definition
python3 -m ingest.cli benchmark  --file path/to/benchmark.json

# Add / update one model's result on a benchmark
python3 -m ingest.cli result     --file path/to/result.json

# Batch-import a directory of result files
python3 -m ingest.cli result     --dir  path/to/results/

# List current benchmarks
python3 -m ingest.cli list benchmarks

# List current models
python3 -m ingest.cli list models

# Delete a benchmark
python3 -m ingest.cli delete benchmark --id video40_v1

# Delete a model's result from a leaderboard
python3 -m ingest.cli delete result --model sora_v1 --benchmark video40_v3
"""
import argparse
import json
import sys
from pathlib import Path

# make sure dashboard/ is on the path when running from repo root
sys.path.insert(0, str(Path(__file__).parent.parent))

from ingest.schema import BenchmarkEntry, ResultPayload
from ingest import (
    upsert_benchmark, delete_benchmark, list_benchmarks,
    list_models, upsert_result, delete_result,
)


def _load_json(path: Path) -> dict:
    with open(path, encoding="utf-8") as f:
        return json.load(f)

def _ok(msg: str):
    print(f"  [OK] {msg}")

def _err(msg: str):
    print(f"  [ERROR] {msg}", file=sys.stderr)
    sys.exit(1)


# ── sub-commands ──────────────────────────────────────────────────────────────

def cmd_benchmark(args):
    if not args.file:
        _err("请通过 --file 指定 JSON 文件路径")
    path = Path(args.file)
    if not path.exists():
        _err(f"文件不存在: {path}")
    try:
        entry = BenchmarkEntry.from_dict(_load_json(path))
        action = upsert_benchmark(entry)
        _ok(f"评测集 '{entry.id}' ({entry.name} {entry.version}) {action}")
    except (ValueError, KeyError) as e:
        _err(str(e))


def cmd_result(args):
    paths = []
    if args.file:
        paths = [Path(args.file)]
    elif args.dir:
        paths = sorted(Path(args.dir).glob("*.json"))
        if not paths:
            _err(f"目录中没有找到 .json 文件: {args.dir}")
    else:
        _err("请通过 --file 或 --dir 指定文件路径")

    ok_count = 0
    for p in paths:
        try:
            payload = ResultPayload.from_dict(_load_json(p))
            status = upsert_result(payload)
            _ok(f"{p.name}  →  模型:{status['model']}  结果:{status['result']}")
            ok_count += 1
        except (ValueError, KeyError) as e:
            print(f"  [SKIP] {p.name}: {e}", file=sys.stderr)

    print(f"\n完成: {ok_count}/{len(paths)} 条成功导入")


def cmd_list(args):
    if args.target == "benchmarks":
        rows = list_benchmarks()
        print(f"\n{'ID':<25} {'名称':<20} {'版本':<8} {'类目':<18} 状态")
        print("-" * 85)
        for b in rows:
            print(f"{b['id']:<25} {b['name']:<20} {b['version']:<8} {b['category']:<18} {b['status']}")
    elif args.target == "models":
        rows = list_models()
        print(f"\n{'ID':<20} {'名称':<20} {'机构':<15} 发布日期")
        print("-" * 70)
        for m in rows:
            print(f"{m['id']:<20} {m['name']:<20} {m['organization']:<15} {m['release_date']}")
    else:
        _err("请指定 'benchmarks' 或 'models'")


def cmd_delete(args):
    if args.target == "benchmark":
        if not args.id:
            _err("请通过 --id 指定评测集 ID")
        ok = delete_benchmark(args.id)
        _ok(f"已删除评测集 '{args.id}'") if ok else _err(f"找不到评测集 '{args.id}'")
    elif args.target == "result":
        if not args.model or not args.benchmark:
            _err("请通过 --model 和 --benchmark 指定模型 ID 和评测集 ID")
        ok = delete_result(args.model, args.benchmark)
        _ok(f"已删除 {args.model} 在 {args.benchmark} 的结果") if ok else _err("未找到对应记录")
    else:
        _err("请指定 'benchmark' 或 'result'")


# ── main ──────────────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(
        prog="python3 -m ingest.cli",
        description="Benchmark Dashboard 数据管理 CLI",
    )
    sub = parser.add_subparsers(dest="cmd", required=True)

    # benchmark
    p_bench = sub.add_parser("benchmark", help="新增/更新评测集定义")
    p_bench.add_argument("--file", help="JSON 文件路径")

    # result
    p_res = sub.add_parser("result", help="新增/更新模型评测结果")
    p_res.add_argument("--file", help="单个 JSON 文件")
    p_res.add_argument("--dir",  help="批量导入目录下所有 .json 文件")

    # list
    p_list = sub.add_parser("list", help="列出现有数据")
    p_list.add_argument("target", choices=["benchmarks", "models"])

    # delete
    p_del = sub.add_parser("delete", help="删除数据")
    p_del.add_argument("target", choices=["benchmark", "result"])
    p_del.add_argument("--id",        help="评测集 ID（删除 benchmark 时用）")
    p_del.add_argument("--model",     help="模型 ID（删除 result 时用）")
    p_del.add_argument("--benchmark", help="评测集 ID（删除 result 时用）")

    args = parser.parse_args()
    dispatch = {"benchmark": cmd_benchmark, "result": cmd_result,
                "list": cmd_list, "delete": cmd_delete}
    dispatch[args.cmd](args)


if __name__ == "__main__":
    main()
