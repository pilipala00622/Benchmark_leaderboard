import json
import streamlit as st
import plotly.graph_objects as go
import pandas as pd
from pathlib import Path

st.set_page_config(page_title="评测榜单", layout="wide")

DATA_DIR = Path(__file__).parent.parent / "data"

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');
html, body, [class*="css"] { font-family: 'Inter', sans-serif; background: #faf7f2; }
#MainMenu { visibility: hidden; }
footer { visibility: hidden; }
.stDeployButton { display: none; }

[data-testid="stSidebar"] { background: #3d3530 !important; }
[data-testid="stSidebar"] * { color: #e8dcc8 !important; }

.kcard {
    background: #fffdf8; border-radius: 10px; padding: 18px 20px;
    border: 1px solid #e8dcc8; box-shadow: 0 1px 2px rgba(61,53,48,0.05);
}
.cmp-panel {
    background: #f5f0e8; border: 1px solid #e0d4c0; border-radius: 10px;
    padding: 20px 22px; margin-bottom: 20px;
}
</style>
""", unsafe_allow_html=True)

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

st.markdown("## 评测榜单")
st.caption("综合模型排名 · 多模型维度雷达图对比")
st.markdown("---")

# ---- Benchmark selector ----
lb_map = {lb["benchmark_id"]: lb for lb in results_data["leaderboards"]}
bench_labels = {
    bid: f"{benchmarks_map[bid]['name']} {benchmarks_map[bid]['version']} ({benchmarks_map[bid]['version_date']})"
    for bid in lb_map
}
sel_bench = st.selectbox("选择评测集", options=list(lb_map.keys()), format_func=lambda x: bench_labels[x])

lb = lb_map[sel_bench]
entries = sorted(lb["entries"], key=lambda x: x["final_score"], reverse=True)
bench_info = benchmarks_map[sel_bench]

st.caption(f"数据更新：{lb['updated_at']} · 共 {len(entries)} 个模型")
st.markdown("---")

# ══════════════════════════════════════════════════════
# SECTION 1 — 综合排名
# ══════════════════════════════════════════════════════
st.markdown("### 综合排名")

colors = [models_map[e["model_id"]]["color"] for e in entries]
names  = [models_map[e["model_id"]]["name"]  for e in entries]
scores = [e["final_score"] for e in entries]

fig_bar = go.Figure()
fig_bar.add_trace(go.Bar(
    x=names, y=scores, marker_color=colors,
    text=[f"{s:.2f}" for s in scores], textposition="outside",
    hovertemplate="<b>%{x}</b><br>综合分: %{y:.2f}<extra></extra>",
))
fig_bar.update_layout(
    height=280, margin=dict(l=10, r=10, t=10, b=10),
    yaxis=dict(range=[0, 5.6], title="综合分 (满分 5)", gridcolor="#e8dcc8"),
    xaxis_title="",
    plot_bgcolor="#fffdf8", paper_bgcolor="#faf7f2",
    font=dict(family="Inter", color="#3d3530"),
    showlegend=False,
)
st.plotly_chart(fig_bar, use_container_width=True)

# Full table
MEDALS = ["🥇", "🥈", "🥉"]
rows = []
for rank, e in enumerate(entries, 1):
    m = models_map[e["model_id"]]
    change = e.get("change")
    rows.append({
        "排名":        MEDALS[rank - 1] if rank <= 3 else str(rank),
        "模型":        m["name"],
        "机构":        m["organization"],
        "综合分":      f"{e['final_score']:.2f}",
        "极限分数":    f"{e.get('max_score', 5.0):.1f}",
        "中位分数":    f"{e.get('median_score', '-')}",
        "中位差距":    f"{e.get('median_gap', '-')}",
        "变更":        (f"+{change:.2f}" if change and change > 0 else f"{change:.2f}" if change else "—"),
        "平均耗时(秒)": f"{e.get('avg_time_seconds', '—')}",
        "Token":       f"{e['avg_tokens']:,}" if isinstance(e.get("avg_tokens"), int) else "—",
        "测试成本(元)": f"¥{e.get('test_cost', 0):.1f}",
        "价格(元/百万)": f"¥{m.get('price_per_million', 0):.1f}" if m.get("price_per_million", 0) > 0 else "开源",
        "发布时间":    m.get("release_date", "—"),
    })

st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)
st.markdown("---")

# ══════════════════════════════════════════════════════
# SECTION 2 — 细粒度对比
# ══════════════════════════════════════════════════════
st.markdown("### 细粒度对比")

tab1, tab2 = st.tabs(["多模型对比（同一评测集）", "同模型跨版本对比"])

# ── Tab 1: 多模型对比 ──────────────────────────────────
with tab1:
    st.markdown('<div class="cmp-panel">', unsafe_allow_html=True)
    all_ids = [e["model_id"] for e in entries]
    sel_models = st.multiselect(
        "选择对比模型（2 个及以上）",
        options=all_ids,
        default=all_ids[:min(3, len(all_ids))],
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

        radar_col, tbl_col = st.columns(2)

        with radar_col:
            st.markdown("#### 雷达图")
            fig_radar = go.Figure()
            for mid in sel_models:
                m = models_map[mid]
                sc = [sel_entries[mid]["dimension_scores"].get(d, 0) for d in dims]
                fig_radar.add_trace(go.Scatterpolar(
                    r=sc + [sc[0]], theta=dim_names + [dim_names[0]],
                    fill="toself", name=m["name"],
                    line_color=m["color"], fillcolor=m["color"] + "28",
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
            st.markdown("#### 维度明细")
            tbl_rows = []
            for d in dims:
                row = {"维度": dim_meta[d]["name"], "组": dim_meta[d]["group"]}
                for mid in sel_models:
                    val = sel_entries[mid]["dimension_scores"].get(d)
                    row[models_map[mid]["name"]] = f"{val:.1f}" if isinstance(val, float) else "—"
                tbl_rows.append(row)
            st.dataframe(pd.DataFrame(tbl_rows), use_container_width=True, hide_index=True, height=420)

        st.markdown("#### 各维度横向对比")
        fig_dim = go.Figure()
        for mid in sel_models:
            m = models_map[mid]
            sc = [sel_entries[mid]["dimension_scores"].get(d, 0) for d in dims]
            fig_dim.add_trace(go.Bar(
                name=m["name"], x=dim_names, y=sc, marker_color=m["color"],
                hovertemplate="<b>%{x}</b><br>" + m["name"] + ": %{y:.1f}<extra></extra>",
            ))
        fig_dim.update_layout(
            barmode="group", height=320,
            margin=dict(l=10, r=10, t=10, b=90),
            xaxis=dict(tickangle=-35, tickfont=dict(size=10)),
            yaxis=dict(range=[0, 5.6], title="分数", gridcolor="#e8dcc8"),
            plot_bgcolor="#fffdf8", paper_bgcolor="#faf7f2",
            font=dict(family="Inter", color="#3d3530"),
            legend=dict(orientation="h", y=-0.4),
        )
        st.plotly_chart(fig_dim, use_container_width=True)

# ── Tab 2: 同模型跨版本 ────────────────────────────────
with tab2:
    st.markdown('<div class="cmp-panel">', unsafe_allow_html=True)

    all_model_ids_in_lbs = list({e["model_id"] for lb_item in results_data["leaderboards"] for e in lb_item["entries"]})
    cv_model = st.selectbox(
        "选择模型",
        options=all_model_ids_in_lbs,
        format_func=lambda x: models_map[x]["name"],
        key="cv_model",
    )
    available_lbs = [
        lb_item["benchmark_id"]
        for lb_item in results_data["leaderboards"]
        if any(e["model_id"] == cv_model for e in lb_item["entries"])
    ]

    if len(available_lbs) < 2:
        st.info(f"「{models_map[cv_model]['name']}」目前仅在 {len(available_lbs)} 个评测集版本中有数据，请添加更多评测结果后再进行跨版本对比。")
        st.markdown("</div>", unsafe_allow_html=True)
    else:
        lb_display = {
            bid: f"{benchmarks_map[bid]['name']} {benchmarks_map[bid]['version']} ({benchmarks_map[bid]['version_date']})"
            for bid in available_lbs
        }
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
            PALETTE = ["#8b7d6b", "#a89070", "#8fa08a", "#7a8fa0", "#9a7aaa"]
            cv_entries = {}
            for bid in sel_lbs:
                for lb_item in results_data["leaderboards"]:
                    if lb_item["benchmark_id"] == bid:
                        for e in lb_item["entries"]:
                            if e["model_id"] == cv_model:
                                cv_entries[bid] = e
                                break

            common_dims = list(
                set.intersection(*[set(benchmarks_map[bid]["dimensions"]) for bid in sel_lbs if bid in cv_entries])
            )
            common_dims = [d for d in common_dims if d in dim_meta]

            if not common_dims:
                st.warning("所选版本之间没有共同评测维度，无法进行雷达图对比。")
            else:
                dim_names_cv = [dim_meta[d]["name"] for d in common_dims]
                rc1, rc2 = st.columns(2)

                with rc1:
                    st.markdown(f"#### {models_map[cv_model]['name']} · 跨版本雷达图")
                    fig_cv = go.Figure()
                    for i, bid in enumerate(sel_lbs):
                        if bid not in cv_entries:
                            continue
                        sc = [cv_entries[bid]["dimension_scores"].get(d, 0) for d in common_dims]
                        fig_cv.add_trace(go.Scatterpolar(
                            r=sc + [sc[0]], theta=dim_names_cv + [dim_names_cv[0]],
                            fill="toself", name=benchmarks_map[bid]["version"],
                            line_color=PALETTE[i % len(PALETTE)],
                            fillcolor=PALETTE[i % len(PALETTE)] + "28",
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
                    st.markdown("#### 跨版本维度明细")
                    tbl_rows = []
                    for d in common_dims:
                        row = {"维度": dim_meta[d]["name"]}
                        for bid in sel_lbs:
                            if bid in cv_entries:
                                val = cv_entries[bid]["dimension_scores"].get(d)
                                row[benchmarks_map[bid]["version"]] = f"{val:.1f}" if isinstance(val, float) else "—"
                        tbl_rows.append(row)
                    st.dataframe(pd.DataFrame(tbl_rows), use_container_width=True, hide_index=True, height=400)

                st.markdown("#### 综合分变化")
                ver_labels = [benchmarks_map[bid]["version"] for bid in sel_lbs if bid in cv_entries]
                ver_scores = [cv_entries[bid]["final_score"] for bid in sel_lbs if bid in cv_entries]
                fig_line = go.Figure()
                fig_line.add_trace(go.Scatter(
                    x=ver_labels, y=ver_scores,
                    mode="lines+markers+text",
                    line=dict(color="#8b7d6b", width=2),
                    marker=dict(size=10, color="#8b7d6b"),
                    text=[f"{s:.2f}" for s in ver_scores],
                    textposition="top center",
                ))
                fig_line.update_layout(
                    height=220, margin=dict(l=10, r=10, t=10, b=20),
                    yaxis=dict(range=[0, 5.5], title="综合分", gridcolor="#e8dcc8"),
                    plot_bgcolor="#fffdf8", paper_bgcolor="#faf7f2",
                    font=dict(family="Inter", color="#3d3530"),
                    showlegend=False,
                )
                st.plotly_chart(fig_line, use_container_width=True)
