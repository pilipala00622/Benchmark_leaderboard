import json
import streamlit as st
import plotly.graph_objects as go
import pandas as pd
from pathlib import Path

st.set_page_config(page_title="评测榜单", layout="wide")

DATA_DIR = Path(__file__).parent.parent / "data"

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
.page-hdr h1 { font-size: 1.6rem; font-weight: 700; margin: 0 0 6px; color: #faf7f2 !important; }
.page-hdr p  { opacity: 0.75; margin: 0; color: #e8dcc8 !important; }

.kcard {
    background: #fffdf8; border-radius: 10px; padding: 18px 20px;
    border: 1px solid #e8dcc8; box-shadow: 0 1px 2px rgba(61,53,48,0.05);
}
.cmp-panel {
    background: #f5f0e8; border: 1px solid #e0d4c0; border-radius: 10px;
    padding: 20px 22px; margin-bottom: 20px;
}
</style>
"""
st.markdown(KHAKI, unsafe_allow_html=True)

@st.cache_data
def load_data():
    with open(DATA_DIR / "results.json") as f:
        r = json.load(f)
    with open(DATA_DIR / "benchmarks.json") as f:
        b = json.load(f)
    return r, b

results_data, bench_data = load_data()
models_map = {m["id"]: m for m in results_data["models"]}
dim_meta = results_data["dimension_meta"]
benchmarks_map = {b["id"]: b for b in bench_data["benchmarks"]}

st.markdown("""
<div class="page-hdr">
    <h1>评测榜单</h1>
    <p>综合模型排名 · 多模型维度雷达图对比</p>
</div>
""", unsafe_allow_html=True)

# ---- Benchmark selector ----
lb_map = {lb["benchmark_id"]: lb for lb in results_data["leaderboards"]}
bench_labels = {bid: f"{benchmarks_map[bid]['name']} {benchmarks_map[bid]['version']} ({benchmarks_map[bid]['version_date']})"
                for bid in lb_map}
sel_bench = st.selectbox("选择评测集", options=list(lb_map.keys()), format_func=lambda x: bench_labels[x])

lb = lb_map[sel_bench]
entries = sorted(lb["entries"], key=lambda x: x["final_score"], reverse=True)
bench_info = benchmarks_map[sel_bench]

st.caption(f"数据更新：{lb['updated_at']} · 共 {len(entries)} 个模型")
st.markdown("---")

# ============================================================
# SECTION 1 — Leaderboard table (full columns)
# ============================================================
st.markdown("### 综合排名")

MEDALS = ["🥇", "🥈", "🥉"]
colors = [models_map[e["model_id"]]["color"] for e in entries]
names  = [models_map[e["model_id"]]["name"] for e in entries]
scores = [e["final_score"] for e in entries]

fig_bar = go.Figure()
fig_bar.add_trace(go.Bar(
    x=names, y=scores, marker_color=colors,
    text=[f"{s:.2f}" for s in scores], textposition="outside",
    hovertemplate="<b>%{x}</b><br>综合分: %{y:.2f}<extra></extra>",
))
fig_bar.update_layout(
    height=280, margin=dict(l=10, r=10, t=10, b=10),
    yaxis=dict(range=[0, 5.5], title="综合分 (满分 5)", gridcolor="#e8dcc8"),
    xaxis_title="", plot_bgcolor="#fffdf8", paper_bgcolor="#faf7f2",
    font=dict(family="Inter", color="#3d3530"), showlegend=False,
)
st.plotly_chart(fig_bar, use_container_width=True)

# Full table with all required columns
rows = []
for rank, e in enumerate(entries, 1):
    m = models_map[e["model_id"]]
    change = e.get("change")
    change_str = (f"+{change:.2f}" if change and change > 0 else f"{change:.2f}" if change else "—")
    rows.append({
        "排名": MEDALS[rank-1] if rank <= 3 else str(rank),
        "模型": m["name"],
        "机构": m["organization"],
        "综合分": f"{e['final_score']:.2f}",
        "极限分数": f"{e.get('max_score', 5.0):.1f}",
        "中位分数": f"{e.get('median_score', '-')}",
        "中位差距": f"{e.get('median_gap', '-')}",
        "变更": change_str,
        "平均耗时(秒)": f"{e.get('avg_time_seconds', '-')}",
        "Token": f"{e.get('avg_tokens', '-'):,}" if isinstance(e.get('avg_tokens'), int) else "—",
        "测试成本(元)": f"¥{e.get('test_cost', 0):.1f}",
        "价格(元/百万)": f"¥{m.get('price_per_million', 0):.1f}" if m.get('price_per_million', 0) > 0 else "开源",
        "发布时间": m.get("release_date", "—"),
    })

df = pd.DataFrame(rows)
st.dataframe(df, use_container_width=True, hide_index=True,
    column_config={
        "排名": st.column_config.TextColumn("排名", width="small"),
        "变更": st.column_config.TextColumn("变更", width="small"),
    }
)

st.markdown("---")

# ============================================================
# SECTION 2 — Multi-model + cross-version comparison
# ============================================================
st.markdown("### 细粒度对比")

tab1, tab2 = st.tabs(["多模型对比（同一评测集）", "同模型跨版本对比"])

# ------ TAB 1: Multi-model comparison ------
with tab1:
    st.markdown('<div class="cmp-panel">', unsafe_allow_html=True)
    all_model_ids = [e["model_id"] for e in entries]
    default_sel = all_model_ids[:3] if len(all_model_ids) >= 3 else all_model_ids
    sel_models = st.multiselect(
        "选择对比模型（2 个及以上）",
        options=all_model_ids,
        default=default_sel,
        format_func=lambda x: models_map[x]["name"],
        key="multi_model_sel",
    )
    st.markdown("</div>", unsafe_allow_html=True)

    if len(sel_models) < 2:
        st.info("请至少选择 2 个模型")
    else:
        sel_entries = {e["model_id"]: e for e in entries if e["model_id"] in sel_models}
        dims = [d for d in bench_info["dimensions"] if d in dim_meta]
        dim_names = [dim_meta[d]["name"] for d in dims]

        radar_col, tbl_col = st.columns([1, 1])

        with radar_col:
            st.markdown("**雷达图**")
            fig_radar = go.Figure()
            for mid in sel_models:
                m = models_map[mid]
                e = sel_entries[mid]
                sc = [e["dimension_scores"].get(d, 0) for d in dims]
                fig_radar.add_trace(go.Scatterpolar(
                    r=sc + [sc[0]], theta=dim_names + [dim_names[0]],
                    fill="toself", name=m["name"],
                    line_color=m["color"], fillcolor=m["color"] + "30",
                    hovertemplate="<b>%{theta}</b><br>" + m["name"] + ": %{r:.1f}<extra></extra>",
                ))
            fig_radar.update_layout(
                polar=dict(
                    radialaxis=dict(visible=True, range=[0, 5], tickfont=dict(size=9), gridcolor="#e8dcc8"),
                    angularaxis=dict(tickfont=dict(size=9)),
                    bgcolor="#fffdf8",
                ),
                showlegend=True, height=420,
                margin=dict(l=40, r=40, t=20, b=40),
                legend=dict(orientation="h", yanchor="bottom", y=-0.22, xanchor="center", x=0.5),
                paper_bgcolor="#faf7f2", font=dict(family="Inter", color="#3d3530"),
            )
            st.plotly_chart(fig_radar, use_container_width=True)

        with tbl_col:
            st.markdown("**维度明细**")
            tbl_rows = []
            for d in dims:
                row = {"维度": dim_meta[d]["name"], "维度组": dim_meta[d]["group"]}
                for mid in sel_models:
                    row[models_map[mid]["name"]] = f"{sel_entries[mid]['dimension_scores'].get(d, '-'):.1f}" \
                        if isinstance(sel_entries[mid]["dimension_scores"].get(d), float) else "—"
                tbl_rows.append(row)
            st.dataframe(pd.DataFrame(tbl_rows), use_container_width=True, hide_index=True, height=420)

        # Grouped bar chart across all models
        st.markdown("**各维度横向对比**")
        fig_dim = go.Figure()
        for mid in sel_models:
            m = models_map[mid]
            e = sel_entries[mid]
            sc = [e["dimension_scores"].get(d, 0) for d in dims]
            fig_dim.add_trace(go.Bar(
                name=m["name"], x=dim_names, y=sc,
                marker_color=m["color"],
                hovertemplate="<b>%{x}</b><br>" + m["name"] + ": %{y:.1f}<extra></extra>",
            ))
        fig_dim.update_layout(
            barmode="group", height=320,
            margin=dict(l=10, r=10, t=10, b=80),
            xaxis=dict(tickangle=-35, tickfont=dict(size=10)),
            yaxis=dict(range=[0, 5.5], title="分数", gridcolor="#e8dcc8"),
            plot_bgcolor="#fffdf8", paper_bgcolor="#faf7f2",
            font=dict(family="Inter", color="#3d3530"),
            legend=dict(orientation="h", y=-0.35),
        )
        st.plotly_chart(fig_dim, use_container_width=True)

# ------ TAB 2: Same model, cross-version ------
with tab2:
    st.markdown('<div class="cmp-panel">', unsafe_allow_html=True)

    # Find models that appear in multiple leaderboards
    model_to_lbs = {}
    for lb_item in results_data["leaderboards"]:
        for e in lb_item["entries"]:
            model_to_lbs.setdefault(e["model_id"], []).append(lb_item["benchmark_id"])

    cross_eligible = {mid: lbs for mid, lbs in model_to_lbs.items() if len(lbs) >= 2}

    # Also allow: pick any model + any two benchmarks (even if only 1 entry exists per bench)
    # Present all models that appear in at least 2 leaderboards
    all_models_in_lbs = list({e["model_id"] for lb_item in results_data["leaderboards"] for e in lb_item["entries"]})

    cv_model = st.selectbox(
        "选择模型",
        options=all_models_in_lbs,
        format_func=lambda x: models_map[x]["name"],
        key="cv_model",
    )
    available_lbs = [lb_item["benchmark_id"] for lb_item in results_data["leaderboards"]
                     if any(e["model_id"] == cv_model for e in lb_item["entries"])]
    lb_display = {bid: bench_labels[bid] for bid in available_lbs}

    if len(available_lbs) < 2:
        st.info(f"「{models_map[cv_model]['name']}」目前仅在 1 个评测集版本中有数据，请添加更多评测结果后再进行跨版本对比。")
        st.markdown("</div>", unsafe_allow_html=True)
    else:
        sel_lbs = st.multiselect(
            "选择评测集版本（2 个及以上）",
            options=available_lbs,
            default=available_lbs[:2],
            format_func=lambda x: lb_display[x],
            key="cv_lbs",
        )
        st.markdown("</div>", unsafe_allow_html=True)

        if len(sel_lbs) < 2:
            st.info("请至少选择 2 个版本")
        else:
            model_color = models_map[cv_model]["color"]
            PALETTE = [model_color, "#a89070", "#8fa08a", "#7a8fa0", "#9a7aaa"]

            # Gather entries
            cv_entries = {}
            for bid in sel_lbs:
                lb_item = lb_map[bid]
                for e in lb_item["entries"]:
                    if e["model_id"] == cv_model:
                        cv_entries[bid] = e
                        break

            # Find common dimensions
            common_dims_sets = [set(benchmarks_map[bid]["dimensions"]) for bid in sel_lbs if bid in cv_entries]
            common_dims = list(common_dims_sets[0].intersection(*common_dims_sets[1:]))
            common_dims = [d for d in common_dims if d in dim_meta]

            if not common_dims:
                st.warning("所选版本之间没有共同评测维度，无法进行雷达图对比。")
            else:
                dim_names_cv = [dim_meta[d]["name"] for d in common_dims]

                rc1, rc2 = st.columns([1, 1])
                with rc1:
                    st.markdown(f"**{models_map[cv_model]['name']} · 跨版本雷达图**")
                    fig_cv = go.Figure()
                    for i, bid in enumerate(sel_lbs):
                        if bid not in cv_entries:
                            continue
                        sc = [cv_entries[bid]["dimension_scores"].get(d, 0) for d in common_dims]
                        label = benchmarks_map[bid]["version"]
                        fig_cv.add_trace(go.Scatterpolar(
                            r=sc + [sc[0]], theta=dim_names_cv + [dim_names_cv[0]],
                            fill="toself", name=label,
                            line_color=PALETTE[i % len(PALETTE)],
                            fillcolor=PALETTE[i % len(PALETTE)] + "30",
                        ))
                    fig_cv.update_layout(
                        polar=dict(
                            radialaxis=dict(visible=True, range=[0, 5], tickfont=dict(size=9), gridcolor="#e8dcc8"),
                            angularaxis=dict(tickfont=dict(size=9)),
                            bgcolor="#fffdf8",
                        ),
                        showlegend=True, height=400,
                        margin=dict(l=40, r=40, t=20, b=40),
                        legend=dict(orientation="h", yanchor="bottom", y=-0.22, xanchor="center", x=0.5),
                        paper_bgcolor="#faf7f2", font=dict(family="Inter", color="#3d3530"),
                    )
                    st.plotly_chart(fig_cv, use_container_width=True)

                with rc2:
                    st.markdown("**跨版本维度明细**")
                    tbl_rows = []
                    for d in common_dims:
                        row = {"维度": dim_meta[d]["name"]}
                        for bid in sel_lbs:
                            if bid in cv_entries:
                                val = cv_entries[bid]["dimension_scores"].get(d, "-")
                                row[benchmarks_map[bid]["version"]] = f"{val:.1f}" if isinstance(val, float) else "—"
                        tbl_rows.append(row)
                    st.dataframe(pd.DataFrame(tbl_rows), use_container_width=True, hide_index=True, height=400)

                # Score summary across versions
                st.markdown("**综合分变化**")
                ver_labels = [benchmarks_map[bid]["version"] for bid in sel_lbs if bid in cv_entries]
                ver_scores = [cv_entries[bid]["final_score"] for bid in sel_lbs if bid in cv_entries]
                fig_line = go.Figure()
                fig_line.add_trace(go.Scatter(
                    x=ver_labels, y=ver_scores,
                    mode="lines+markers+text",
                    line=dict(color=model_color, width=2),
                    marker=dict(size=10, color=model_color),
                    text=[f"{s:.2f}" for s in ver_scores],
                    textposition="top center",
                    name=models_map[cv_model]["name"],
                ))
                fig_line.update_layout(
                    height=220, margin=dict(l=10, r=10, t=10, b=20),
                    yaxis=dict(range=[0, 5.5], title="综合分", gridcolor="#e8dcc8"),
                    plot_bgcolor="#fffdf8", paper_bgcolor="#faf7f2",
                    font=dict(family="Inter", color="#3d3530"),
                    showlegend=False,
                )
                st.plotly_chart(fig_line, use_container_width=True)
