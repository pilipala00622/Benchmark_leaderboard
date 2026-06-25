import json
import sys
import streamlit as st
from pathlib import Path

# make ingest importable
sys.path.insert(0, str(Path(__file__).parent.parent))

from ingest.schema import BenchmarkEntry, ResultPayload, VALID_CATEGORIES
from ingest.store import (
    upsert_benchmark, delete_benchmark, list_benchmarks,
    upsert_model, list_models, get_model,
    upsert_result, delete_result, list_leaderboards,
)

TMPL_DIR = Path(__file__).parent.parent / "ingest" / "templates"

st.set_page_config(page_title="数据管理", layout="wide")

KHAKI = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');
html, body, [class*="css"] { font-family: 'Inter', sans-serif; background: #faf7f2; }
[data-testid="stSidebar"] { background: #3d3530 !important; }
[data-testid="stSidebar"] * { color: #e8dcc8 !important; }
#MainMenu {visibility: hidden;} footer {visibility: hidden;} header {visibility: hidden;}

.page-hdr {
    background: linear-gradient(135deg, #3d3530 0%, #6b5a4e 100%);
    border-radius: 12px; padding: 30px 36px; margin-bottom: 24px;
}
.page-hdr h1 { font-size: 1.6rem; font-weight:700; margin:0 0 6px; color:#faf7f2 !important; }
.page-hdr p  { opacity:.75; margin:0; color:#e8dcc8 !important; }

.info-box {
    background:#f5f0e8; border-left:3px solid #c8b89a;
    border-radius:6px; padding:10px 14px; font-size:0.83rem; color:#6b5a4e;
    margin-bottom:14px;
}
.success-box {
    background:#e8f5e9; border-left:3px solid #66bb6a;
    border-radius:6px; padding:10px 14px; font-size:0.83rem; color:#2e7d32;
    margin-bottom:14px;
}
.error-box {
    background:#fdecea; border-left:3px solid #e57373;
    border-radius:6px; padding:10px 14px; font-size:0.83rem; color:#c62828;
    margin-bottom:14px;
}
.kcard {
    background:#fffdf8; border-radius:10px; padding:16px 18px;
    border:1px solid #e8dcc8; margin-bottom:10px;
}
</style>
"""
st.markdown(KHAKI, unsafe_allow_html=True)

st.markdown("""
<div class="page-hdr">
    <h1>数据管理</h1>
    <p>新增 / 更新评测集定义或模型评测结果</p>
</div>
""", unsafe_allow_html=True)

# ─────────────────────────────────────────────────────────────────────────────
tab_bench, tab_result, tab_view = st.tabs(["上传评测集", "上传评测结果", "查看 / 删除现有数据"])


# ═════════════════════════════════════════════════════════════════════════════
# TAB 1 — 上传评测集
# ═════════════════════════════════════════════════════════════════════════════
with tab_bench:
    col_left, col_right = st.columns([1, 1])

    with col_left:
        st.markdown("#### 上传 JSON 文件")
        st.markdown("""
        <div class="info-box">
        上传符合模板格式的 JSON 文件即可自动写入。若 ID 已存在则覆盖更新，否则新建。
        </div>
        """, unsafe_allow_html=True)

        with open(TMPL_DIR / "benchmark_template.json", encoding="utf-8") as f:
            tmpl_bytes = f.read().encode()
        st.download_button("下载模板", data=tmpl_bytes,
                           file_name="benchmark_template.json", mime="application/json")

        uploaded = st.file_uploader("选择评测集 JSON 文件", type="json", key="bench_upload")
        if uploaded:
            try:
                raw = json.load(uploaded)
                # strip _comment keys
                raw = {k: v for k, v in raw.items() if not k.startswith("_")}
                entry = BenchmarkEntry.from_dict(raw)
                st.markdown(f"""
                <div class="info-box">
                预览: <b>{entry.name}</b> {entry.version} &nbsp;·&nbsp; 类目: {entry.category}
                &nbsp;·&nbsp; 维度: {len(entry.dimensions)} 个
                </div>
                """, unsafe_allow_html=True)
                if st.button("确认写入", key="bench_submit"):
                    action = upsert_benchmark(entry)
                    st.markdown(f'<div class="success-box">评测集 <b>{entry.id}</b> {action} 成功</div>',
                                unsafe_allow_html=True)
                    st.cache_data.clear()
            except (ValueError, KeyError, json.JSONDecodeError) as e:
                st.markdown(f'<div class="error-box">{e}</div>', unsafe_allow_html=True)

    with col_right:
        st.markdown("#### 手动填写")
        with st.form("bench_form"):
            bid    = st.text_input("ID（唯一标识）*", placeholder="my_bench_v1")
            name   = st.text_input("评测集名称*", placeholder="视频产物评测集")
            cat    = st.selectbox("类目*", options=sorted(VALID_CATEGORIES))
            ver    = st.text_input("版本*", placeholder="v1.0")
            vdate  = st.text_input("发布日期*", placeholder="2026-07-01")
            status = st.selectbox("状态*", options=["active", "deprecated"])
            desc   = st.text_area("描述*", height=80)
            task_n = st.number_input("题目数量*", min_value=1, value=40, step=1)
            dims_s = st.text_area("评测维度*（每行一个）", height=100,
                                  placeholder="character_consistency\nscene_consistency\nvisual_aesthetics")
            tags_s = st.text_input("标签（逗号分隔）", placeholder="视频生成, 多镜头")
            notes  = st.text_input("备注")
            submitted = st.form_submit_button("写入")

        if submitted:
            try:
                dims = [d.strip() for d in dims_s.splitlines() if d.strip()]
                tags = [t.strip() for t in tags_s.split(",") if t.strip()]
                entry = BenchmarkEntry.from_dict({
                    "id": bid, "category": cat, "name": name, "version": ver,
                    "version_date": vdate, "status": status, "description": desc,
                    "task_count": int(task_n), "dimensions": dims,
                    "tags": tags, "notes": notes,
                })
                action = upsert_benchmark(entry)
                st.markdown(f'<div class="success-box">评测集 <b>{entry.id}</b> {action} 成功</div>',
                            unsafe_allow_html=True)
                st.cache_data.clear()
            except (ValueError, KeyError) as e:
                st.markdown(f'<div class="error-box">{e}</div>', unsafe_allow_html=True)


# ═════════════════════════════════════════════════════════════════════════════
# TAB 2 — 上传评测结果
# ═════════════════════════════════════════════════════════════════════════════
with tab_result:
    col_left, col_right = st.columns([1, 1])

    with col_left:
        st.markdown("#### 上传 JSON 文件（支持批量）")
        st.markdown("""
        <div class="info-box">
        每个文件对应一个模型在一个评测集上的全部结果。<br>
        若模型是首次导入，需在 JSON 中包含 <code>model</code> 字段（见模板）。<br>
        支持同时上传多个文件批量导入。
        </div>
        """, unsafe_allow_html=True)

        with open(TMPL_DIR / "result_template.json", encoding="utf-8") as f:
            tmpl_bytes = f.read().encode()
        st.download_button("下载模板", data=tmpl_bytes,
                           file_name="result_template.json", mime="application/json")

        uploaded_files = st.file_uploader(
            "选择评测结果 JSON 文件（可多选）",
            type="json", key="result_upload", accept_multiple_files=True,
        )

        if uploaded_files:
            previews = []
            for uf in uploaded_files:
                try:
                    raw = json.load(uf)
                    raw = {k: v for k, v in raw.items() if not k.startswith("_")}
                    payload = ResultPayload.from_dict(raw)
                    previews.append((uf.name, payload, None))
                except (ValueError, KeyError, json.JSONDecodeError) as e:
                    previews.append((uf.name, None, str(e)))

            for fname, payload, err in previews:
                if err:
                    st.markdown(f'<div class="error-box"><b>{fname}</b>: {err}</div>',
                                unsafe_allow_html=True)
                else:
                    r = payload.result
                    has_meta = "含模型元数据" if payload.model_meta else "使用已有模型"
                    st.markdown(f"""
                    <div class="info-box">
                    <b>{fname}</b> &nbsp;·&nbsp; 模型: {r.model_id} &nbsp;·&nbsp;
                    评测集: {r.benchmark_id} &nbsp;·&nbsp; 综合分: {r.final_score}
                    &nbsp;·&nbsp; {has_meta}
                    </div>
                    """, unsafe_allow_html=True)

            valid = [(f, p) for f, p, e in previews if p is not None]
            if valid and st.button(f"确认写入全部 {len(valid)} 条", key="result_submit"):
                results_log = []
                for fname, payload in valid:
                    try:
                        status = upsert_result(payload)
                        results_log.append(f"<b>{fname}</b>: 模型 {status['model']} · 结果 {status['result']}")
                    except ValueError as e:
                        results_log.append(f"<b>{fname}</b>: 失败 — {e}")
                st.markdown('<div class="success-box">' + "<br>".join(results_log) + "</div>",
                            unsafe_allow_html=True)
                st.cache_data.clear()

    with col_right:
        st.markdown("#### 手动填写（单条结果）")

        existing_models = [m["id"] for m in list_models()]
        existing_benches = [b["id"] for b in list_benchmarks()]

        with st.form("result_form"):
            st.markdown("**结果信息**")
            r_model  = st.selectbox("模型 ID*", options=existing_models + ["（新模型）"])
            r_bench  = st.selectbox("评测集 ID*", options=existing_benches)
            r_date   = st.text_input("评测日期*", placeholder="2026-07-01")
            r_score  = st.number_input("综合分*", min_value=0.0, max_value=10.0, value=4.0, step=0.01)
            r_median = st.number_input("中位分数", min_value=0.0, max_value=10.0, value=0.0, step=0.01)
            r_gap    = st.number_input("中位差距", min_value=0.0, max_value=5.0, value=0.0, step=0.01)
            r_change = st.text_input("变更（如 +0.20，留空表示无）", placeholder="+0.20")
            r_time   = st.number_input("平均耗时(秒)", min_value=0.0, value=20.0, step=0.1)
            r_tokens = st.number_input("平均 Token", min_value=0, value=2000, step=100)
            r_cost   = st.number_input("测试成本(元)", min_value=0.0, value=0.0, step=0.1)
            r_notes  = st.text_input("备注")

            bench_obj = next((b for b in list_benchmarks() if b["id"] == r_bench), None)
            dims_hint = bench_obj["dimensions"] if bench_obj else []
            r_dims_json = st.text_area(
                "维度分数* (JSON 格式)",
                height=180,
                value=json.dumps({d: 4.0 for d in dims_hint}, ensure_ascii=False, indent=2),
            )

            st.markdown("**新模型信息（仅当选择「新模型」时填写）**")
            new_model_id   = st.text_input("新模型 ID", placeholder="my_model_v1")
            new_model_name = st.text_input("新模型名称", placeholder="我的模型 V1")
            new_model_org  = st.text_input("机构", placeholder="ByteDance")
            new_model_date = st.text_input("发布日期", placeholder="2026-06-15")
            new_model_price = st.number_input("价格(元/百万 Token)", min_value=0.0, value=0.0, step=0.1)
            new_model_tags = st.text_input("模型标签（逗号分隔）", placeholder="closed-source, flagship")

            submitted_r = st.form_submit_button("写入")

        if submitted_r:
            try:
                dims = json.loads(r_dims_json)
                change_val = float(r_change) if r_change.strip() else None

                actual_model_id = new_model_id if r_model == "（新模型）" else r_model
                payload_dict = {
                    "model_id": actual_model_id,
                    "benchmark_id": r_bench,
                    "evaluated_at": r_date,
                    "final_score": r_score,
                    "median_score": r_median or None,
                    "median_gap": r_gap or None,
                    "change": change_val,
                    "avg_time_seconds": r_time or None,
                    "avg_tokens": int(r_tokens) or None,
                    "test_cost": r_cost or None,
                    "dimension_scores": dims,
                    "notes": r_notes,
                }
                if r_model == "（新模型）":
                    payload_dict["model"] = {
                        "id": new_model_id, "name": new_model_name,
                        "organization": new_model_org, "release_date": new_model_date,
                        "price_per_million": new_model_price,
                        "tags": [t.strip() for t in new_model_tags.split(",") if t.strip()],
                    }
                payload = ResultPayload.from_dict(payload_dict)
                status = upsert_result(payload)
                st.markdown(f'<div class="success-box">写入成功 · 模型 {status["model"]} · 结果 {status["result"]}</div>',
                            unsafe_allow_html=True)
                st.cache_data.clear()
            except (ValueError, KeyError, json.JSONDecodeError) as e:
                st.markdown(f'<div class="error-box">{e}</div>', unsafe_allow_html=True)


# ═════════════════════════════════════════════════════════════════════════════
# TAB 3 — 查看 / 删除
# ═════════════════════════════════════════════════════════════════════════════
with tab_view:
    view_col1, view_col2 = st.columns(2)

    with view_col1:
        st.markdown("#### 现有评测集")
        benches = list_benchmarks()
        for b in benches:
            status_color = "#4a7c59" if b["status"] == "active" else "#8a7040"
            with st.expander(f"{b['name']} {b['version']} — {b['category']}"):
                st.json({k: v for k, v in b.items() if k != "dimensions"}, expanded=False)
                st.markdown(f"维度: {', '.join(b['dimensions'])}")
                if st.button(f"删除 {b['id']}", key=f"del_b_{b['id']}",
                             type="secondary"):
                    if delete_benchmark(b["id"]):
                        st.success(f"已删除 {b['id']}")
                        st.cache_data.clear()
                        st.rerun()

    with view_col2:
        st.markdown("#### 现有模型 & 榜单条目")
        models = list_models()
        lbs    = list_leaderboards()
        lb_map = {lb["benchmark_id"]: lb for lb in lbs}

        for m in models:
            with st.expander(f"{m['name']} ({m['organization']})"):
                st.json({k: v for k, v in m.items() if k != "color"}, expanded=False)
                st.markdown("**已在以下评测集中有结果：**")
                found = False
                for lb in lbs:
                    for e in lb["entries"]:
                        if e["model_id"] == m["id"]:
                            found = True
                            c1, c2 = st.columns([3, 1])
                            with c1:
                                st.markdown(f"- `{lb['benchmark_id']}` &nbsp; 综合分: **{e['final_score']:.2f}**")
                            with c2:
                                if st.button("删除", key=f"del_r_{m['id']}_{lb['benchmark_id']}",
                                             type="secondary"):
                                    delete_result(m["id"], lb["benchmark_id"])
                                    st.success("已删除")
                                    st.cache_data.clear()
                                    st.rerun()
                if not found:
                    st.markdown("暂无榜单数据")
