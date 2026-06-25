import json
import streamlit as st
import plotly.graph_objects as go
import plotly.express as px
import pandas as pd
import numpy as np
from pathlib import Path

st.set_page_config(page_title="评测榜单", layout="wide")

DATA_DIR = Path(__file__).parent.parent / "data"

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');
html, body, [class*="css"] { font-family: 'Inter', sans-serif; background: #faf7f2; }
#MainMenu { visibility: hidden; }
footer { visibility: hidden; }
[data-testid="stToolbar"] { visibility: hidden !important; }
.stDeployButton { display: none !important; }
[data-testid="stAppDeployButton"] { display: none !important; }
[data-testid="stSidebar"] { background: #3d3530 !important; }
[data-testid="stSidebar"] * { color: #e8dcc8 !important; }

/* ── top nav pills ── */
.nav-bar {
    display: flex; gap: 8px; flex-wrap: wrap;
    margin-bottom: 24px; padding-bottom: 16px;
    border-bottom: 1px solid #e8dcc8;
}
.nav-pill {
    display: inline-block; padding: 6px 18px;
    border-radius: 100px; font-size: 0.85rem; font-weight: 500;
    cursor: pointer; border: 1px solid #e8dcc8;
    background: #fffdf8; color: #6b5a4e;
    transition: all 0.15s;
}
.nav-pill.active {
    background: #6b5a4e; color: #faf7f2; border-color: #6b5a4e;
}

/* ── chart-type pills ── */
.chart-bar {
    display: flex; gap: 6px; flex-wrap: wrap; margin-bottom: 16px;
}
.chart-pill {
    display: inline-block; padding: 4px 14px;
    border-radius: 100px; font-size: 0.78rem; font-weight: 500;
    cursor: pointer; border: 1px solid #d4c9a8;
    background: #f5f0e8; color: #8b7d6b;
}
.chart-pill.active {
    background: #a89070; color: #faf7f2; border-color: #a89070;
}

/* ── misc ── */
.cmp-panel {
    background: #f5f0e8; border: 1px solid #e0d4c0;
    border-radius: 10px; padding: 16px 20px; margin-bottom: 18px;
}
div[data-testid="stButton"] > button {
    border-radius: 100px !important;
    font-size: 0.82rem !important;
    padding: 4px 16px !important;
}
</style>
""", unsafe_allow_html=True)

# ── load data ──────────────────────────────────────────────────────────────
@st.cache_data
def load_data():
    with open(DATA_DIR / "results.json") as f:
        r = json.load(f)
    with open(DATA_DIR / "benchmarks.json") as f:
        b = json.load(f)
    return r, b

results_data, bench_data = load_data()
models_map      = {m["id"]: m for m in results_data["models"]}
dim_meta        = results_data["dimension_meta"]
benchmarks_map  = {b["id"]: b for b in bench_data["benchmarks"]}
lb_map          = {lb["benchmark_id"]: lb for lb in results_data["leaderboards"]}

# ── page title ─────────────────────────────────────────────────────────────
st.markdown("## 评测榜单")

# ── TOP NAV ────────────────────────────────────────────────────────────────
VIEWS = ["综合排名", "细粒度对比", "跨版本对比"]
if "lb_view" not in st.session_state:
    st.session_state["lb_view"] = "综合排名"

nav_cols = st.columns(len(VIEWS) + 6)   # extra cols push pills left
for i, v in enumerate(VIEWS):
    with nav_cols[i]:
        active_style = "background:#6b5a4e;color:#faf7f2;border-color:#6b5a4e;" if st.session_state["lb_view"] == v else ""
        if st.button(v, key=f"nav_{v}", use_container_width=False):
            st.session_state["lb_view"] = v
            st.rerun()

st.markdown('<hr style="border:none;border-top:1px solid #e8dcc8;margin:4px 0 20px;">', unsafe_allow_html=True)

# ── benchmark selector (shared) ────────────────────────────────────────────
bench_labels = {
    bid: f"{benchmarks_map[bid]['name']} {benchmarks_map[bid]['version']} ({benchmarks_map[bid]['version_date']})"
    for bid in lb_map
}
sel_bench = st.selectbox("评测集", options=list(lb_map.keys()),
                          format_func=lambda x: bench_labels[x], label_visibility="collapsed")
lb       = lb_map[sel_bench]
entries  = sorted(lb["entries"], key=lambda x: x["final_score"], reverse=True)
bench_info = benchmarks_map[sel_bench]
dims_all = [d for d in bench_info["dimensions"] if d in dim_meta]

view = st.session_state["lb_view"]

# ══════════════════════════════════════════════════════════════════════════════
# VIEW 1 — 综合排名
# ══════════════════════════════════════════════════════════════════════════════
if view == "综合排名":
    st.caption(f"数据更新：{lb['updated_at']} · 共 {len(entries)} 个模型")

    colors = [models_map[e["model_id"]]["color"] for e in entries]
    names  = [models_map[e["model_id"]]["name"]  for e in entries]
    scores = [e["final_score"] for e in entries]

    fig_bar = go.Figure(go.Bar(
        x=names, y=scores, marker_color=colors,
        text=[f"{s:.2f}" for s in scores], textposition="outside",
        hovertemplate="<b>%{x}</b><br>综合分: %{y:.2f}<extra></extra>",
    ))
    fig_bar.update_layout(
        height=280, margin=dict(l=10, r=10, t=10, b=10),
        yaxis=dict(range=[0, 5.8], title="综合分 (满分 5)", gridcolor="#e8dcc8"),
        xaxis_title="",
        plot_bgcolor="#fffdf8", paper_bgcolor="#faf7f2",
        font=dict(family="Inter", color="#3d3530"), showlegend=False,
    )
    st.plotly_chart(fig_bar, use_container_width=True)

    MEDALS = ["🥇", "🥈", "🥉"]
    rows = []
    for rank, e in enumerate(entries, 1):
        m = models_map[e["model_id"]]
        ch = e.get("change")
        rows.append({
            "排名":         MEDALS[rank-1] if rank <= 3 else str(rank),
            "模型":         m["name"],
            "机构":         m["organization"],
            "综合分":       f"{e['final_score']:.2f}",
            "极限分数":     f"{e.get('max_score', 5.0):.1f}",
            "中位分数":     f"{e.get('median_score', '—')}",
            "中位差距":     f"{e.get('median_gap', '—')}",
            "变更":         (f"+{ch:.2f}" if ch and ch > 0 else f"{ch:.2f}" if ch else "—"),
            "平均耗时(秒)": str(e.get("avg_time_seconds", "—")),
            "Token":        f"{e['avg_tokens']:,}" if isinstance(e.get("avg_tokens"), int) else "—",
            "测试成本(元)": f"¥{e.get('test_cost', 0):.1f}",
            "价格(元/百万)": f"¥{m.get('price_per_million', 0):.1f}" if m.get("price_per_million", 0) > 0 else "开源",
            "发布时间":     m.get("release_date", "—"),
        })
    st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)


# ══════════════════════════════════════════════════════════════════════════════
# VIEW 2 — 细粒度对比
# ══════════════════════════════════════════════════════════════════════════════
elif view == "细粒度对比":

    # model selector
    st.markdown('<div class="cmp-panel">', unsafe_allow_html=True)
    all_ids = [e["model_id"] for e in entries]
    sel_models = st.multiselect(
        "选择对比模型（2 个及以上）",
        options=all_ids,
        default=all_ids[:min(3, len(all_ids))],
        format_func=lambda x: models_map[x]["name"],
        key="cmp_models",
    )
    st.markdown("</div>", unsafe_allow_html=True)

    if len(sel_models) < 2:
        st.info("请至少选择 2 个模型")
        st.stop()

    sel_entries  = {e["model_id"]: e for e in entries if e["model_id"] in sel_models}
    dim_names    = [dim_meta[d]["name"] for d in dims_all]
    score_matrix = {mid: [sel_entries[mid]["dimension_scores"].get(d, 0) for d in dims_all]
                    for mid in sel_models}

    # ── chart type pills ──────────────────────────────────────────────────
    CHART_TYPES = ["雷达图", "热力图", "分组柱状图", "平行坐标图"]
    if "cmp_chart" not in st.session_state:
        st.session_state["cmp_chart"] = "雷达图"

    chart_cols = st.columns(len(CHART_TYPES) + 8)
    for i, ct in enumerate(CHART_TYPES):
        with chart_cols[i]:
            if st.button(ct, key=f"ct_{ct}"):
                st.session_state["cmp_chart"] = ct
                st.rerun()

    chart = st.session_state["cmp_chart"]
    st.markdown(f"<div style='font-size:0.78rem;color:#a89070;margin:4px 0 16px;'>当前图表：{chart}</div>",
                unsafe_allow_html=True)

    # ── 雷达图 ────────────────────────────────────────────────────────────
    if chart == "雷达图":
        fig = go.Figure()
        for mid in sel_models:
            m  = models_map[mid]
            sc = score_matrix[mid]
            fig.add_trace(go.Scatterpolar(
                r     = sc + [sc[0]],
                theta = dim_names + [dim_names[0]],
                fill  = "toself",
                name  = m["name"],
                line  = dict(color=m["color"], width=2),
                fillcolor = m["color"] + "28",
                hovertemplate = "<b>%{theta}</b><br>" + m["name"] + ": %{r:.2f}<extra></extra>",
            ))
        fig.update_layout(
            polar=dict(
                radialaxis=dict(
                    visible=True, range=[0, 5],
                    tickvals=[1, 2, 3, 4, 5],
                    tickfont=dict(size=9, color="#a89070"),
                    gridcolor="#e8dcc8", linecolor="#e8dcc8",
                ),
                angularaxis=dict(
                    tickfont=dict(size=10, color="#3d3530"),
                    linecolor="#e8dcc8", gridcolor="#e8dcc8",
                ),
                bgcolor="#fffdf8",
            ),
            showlegend=True, height=520,
            margin=dict(l=60, r=60, t=40, b=60),
            legend=dict(orientation="h", yanchor="bottom", y=-0.15, xanchor="center", x=0.5,
                        font=dict(size=12)),
            paper_bgcolor="#faf7f2",
            font=dict(family="Inter", color="#3d3530"),
        )
        st.plotly_chart(fig, use_container_width=True)

    # ── 热力图 ────────────────────────────────────────────────────────────
    elif chart == "热力图":
        model_names_sel = [models_map[mid]["name"] for mid in sel_models]
        z = np.array([score_matrix[mid] for mid in sel_models])

        fig = go.Figure(go.Heatmap(
            z=z,
            x=dim_names,
            y=model_names_sel,
            colorscale=[
                [0.0,  "#f5f0e8"],
                [0.4,  "#d4c9a8"],
                [0.7,  "#a89070"],
                [1.0,  "#6b5a4e"],
            ],
            zmin=0, zmax=5,
            text=[[f"{v:.1f}" for v in row] for row in z],
            texttemplate="%{text}",
            textfont=dict(size=11, color="#3d3530"),
            hovertemplate="<b>%{y}</b><br>%{x}: %{z:.2f}<extra></extra>",
            colorbar=dict(title="分数", tickfont=dict(size=10), len=0.7),
        ))
        fig.update_layout(
            height=max(260, 80 * len(sel_models)),
            margin=dict(l=10, r=80, t=20, b=120),
            xaxis=dict(tickangle=-40, tickfont=dict(size=10), side="bottom"),
            yaxis=dict(tickfont=dict(size=11)),
            plot_bgcolor="#fffdf8", paper_bgcolor="#faf7f2",
            font=dict(family="Inter", color="#3d3530"),
        )
        st.plotly_chart(fig, use_container_width=True)

    # ── 分组柱状图 ────────────────────────────────────────────────────────
    elif chart == "分组柱状图":
        fig = go.Figure()
        for mid in sel_models:
            m  = models_map[mid]
            sc = score_matrix[mid]
            fig.add_trace(go.Bar(
                name=m["name"], x=dim_names, y=sc,
                marker_color=m["color"],
                hovertemplate="<b>%{x}</b><br>" + m["name"] + ": %{y:.2f}<extra></extra>",
            ))
        fig.update_layout(
            barmode="group", height=380,
            margin=dict(l=10, r=10, t=20, b=110),
            xaxis=dict(tickangle=-38, tickfont=dict(size=10)),
            yaxis=dict(range=[0, 5.6], title="分数", gridcolor="#e8dcc8"),
            plot_bgcolor="#fffdf8", paper_bgcolor="#faf7f2",
            font=dict(family="Inter", color="#3d3530"),
            legend=dict(orientation="h", y=-0.45),
        )
        st.plotly_chart(fig, use_container_width=True)

    # ── 平行坐标图 ────────────────────────────────────────────────────────
    elif chart == "平行坐标图":
        model_names_sel = [models_map[mid]["name"] for mid in sel_models]
        # encode model as integer for color
        df_par = pd.DataFrame(
            {dim_meta[d]["name"]: [sel_entries[mid]["dimension_scores"].get(d, 0) for mid in sel_models]
             for d in dims_all},
        )
        df_par.insert(0, "模型", model_names_sel)
        df_par["_idx"] = range(len(sel_models))

        dims_par = [
            dict(range=[0, 5], label=dim_meta[d]["name"],
                 values=[sel_entries[mid]["dimension_scores"].get(d, 0) for mid in sel_models])
            for d in dims_all
        ]

        # color scale from model colors (use index)
        color_vals = list(range(len(sel_models)))
        colorscale  = [[i / max(len(sel_models)-1, 1), models_map[mid]["color"]]
                       for i, mid in enumerate(sel_models)]

        fig = go.Figure(go.Parcoords(
            line=dict(
                color=color_vals,
                colorscale=colorscale,
                showscale=False,
            ),
            dimensions=dims_par,
            labelangle=-30,
            labelside="bottom",
        ))
        fig.update_layout(
            height=420,
            margin=dict(l=60, r=60, t=60, b=120),
            paper_bgcolor="#faf7f2",
            font=dict(family="Inter", color="#3d3530", size=10),
        )
        # add manual legend
        for i, mid in enumerate(sel_models):
            m = models_map[mid]
            label = "<b>" + m["name"] + "</b>"
            fig.add_annotation(
                x=i / max(len(sel_models)-1, 1), y=1.08, xref="paper", yref="paper",
                text=label,
                showarrow=False, font=dict(size=11, color=m["color"]),
                xanchor="center",
            )
        st.plotly_chart(fig, use_container_width=True)

    # ── 维度明细表（共用） ────────────────────────────────────────────────
    st.markdown("---")
    st.markdown("#### 维度明细")

    groups: dict = {}
    for d in dims_all:
        grp = dim_meta[d]["group"]
        groups.setdefault(grp, []).append(d)

    tbl_rows = []
    for grp, gdims in groups.items():
        for d in gdims:
            row: dict = {"维度组": grp, "维度": dim_meta[d]["name"]}
            vals = []
            for mid in sel_models:
                v = sel_entries[mid]["dimension_scores"].get(d)
                row[models_map[mid]["name"]] = f"{v:.1f}" if isinstance(v, float) else "—"
                if isinstance(v, float):
                    vals.append(v)
            if len(vals) >= 2:
                best = max(vals)
                row["最高分"] = f"{best:.1f}"
                row["极差"]   = f"{max(vals)-min(vals):.1f}"
            tbl_rows.append(row)

    st.dataframe(pd.DataFrame(tbl_rows), use_container_width=True, hide_index=True)


# ══════════════════════════════════════════════════════════════════════════════
# VIEW 3 — 跨版本对比
# ══════════════════════════════════════════════════════════════════════════════
elif view == "跨版本对比":

    st.markdown('<div class="cmp-panel">', unsafe_allow_html=True)
    all_model_ids = list({e["model_id"] for lb_item in results_data["leaderboards"] for e in lb_item["entries"]})
    cv_model = st.selectbox(
        "选择模型",
        options=all_model_ids,
        format_func=lambda x: models_map[x]["name"],
        key="cv_model",
    )
    available_lbs = [
        lb_item["benchmark_id"]
        for lb_item in results_data["leaderboards"]
        if any(e["model_id"] == cv_model for e in lb_item["entries"])
    ]

    if len(available_lbs) < 2:
        st.info(f"「{models_map[cv_model]['name']}」目前仅在 {len(available_lbs)} 个版本中有数据。")
        st.markdown("</div>", unsafe_allow_html=True)
        st.stop()

    lb_disp = {bid: f"{benchmarks_map[bid]['name']} {benchmarks_map[bid]['version']} ({benchmarks_map[bid]['version_date']})"
               for bid in available_lbs}
    sel_lbs = st.multiselect(
        "选择评测集版本（2 个及以上）",
        options=available_lbs,
        default=available_lbs[:2],
        format_func=lambda x: lb_disp[x],
        key="cv_lbs",
    )
    st.markdown("</div>", unsafe_allow_html=True)

    if len(sel_lbs) < 2:
        st.info("请至少选择 2 个版本")
        st.stop()

    # gather entries
    cv_entries: dict = {}
    for bid in sel_lbs:
        for lb_item in results_data["leaderboards"]:
            if lb_item["benchmark_id"] == bid:
                for e in lb_item["entries"]:
                    if e["model_id"] == cv_model:
                        cv_entries[bid] = e

    common_dims = list(set.intersection(
        *[set(benchmarks_map[bid]["dimensions"]) for bid in sel_lbs if bid in cv_entries]
    ))
    common_dims = [d for d in common_dims if d in dim_meta]

    if not common_dims:
        st.warning("所选版本之间没有共同评测维度。")
        st.stop()

    dim_names_cv = [dim_meta[d]["name"] for d in common_dims]
    PALETTE = ["#8b7d6b", "#a89070", "#8fa08a", "#7a8fa0", "#9a7aaa"]

    # ── chart type pills ──────────────────────────────────────────────────
    CV_CHARTS = ["雷达图", "热力图", "折线图（综合分）", "分组柱状图"]
    if "cv_chart" not in st.session_state:
        st.session_state["cv_chart"] = "雷达图"

    cv_chart_cols = st.columns(len(CV_CHARTS) + 8)
    for i, ct in enumerate(CV_CHARTS):
        with cv_chart_cols[i]:
            if st.button(ct, key=f"cv_ct_{ct}"):
                st.session_state["cv_chart"] = ct
                st.rerun()

    cv_chart = st.session_state["cv_chart"]
    st.markdown(f"<div style='font-size:0.78rem;color:#a89070;margin:4px 0 16px;'>当前图表：{cv_chart}</div>",
                unsafe_allow_html=True)

    # ── 雷达图 ────────────────────────────────────────────────────────────
    if cv_chart == "雷达图":
        fig = go.Figure()
        for i, bid in enumerate(sel_lbs):
            if bid not in cv_entries:
                continue
            sc = [cv_entries[bid]["dimension_scores"].get(d, 0) for d in common_dims]
            fig.add_trace(go.Scatterpolar(
                r=sc + [sc[0]], theta=dim_names_cv + [dim_names_cv[0]],
                fill="toself", name=benchmarks_map[bid]["version"],
                line=dict(color=PALETTE[i % len(PALETTE)], width=2),
                fillcolor=PALETTE[i % len(PALETTE)] + "28",
            ))
        fig.update_layout(
            polar=dict(
                radialaxis=dict(visible=True, range=[0, 5], tickvals=[1,2,3,4,5],
                                tickfont=dict(size=9, color="#a89070"),
                                gridcolor="#e8dcc8", linecolor="#e8dcc8"),
                angularaxis=dict(tickfont=dict(size=10), linecolor="#e8dcc8", gridcolor="#e8dcc8"),
                bgcolor="#fffdf8",
            ),
            showlegend=True, height=480,
            margin=dict(l=60, r=60, t=40, b=60),
            legend=dict(orientation="h", yanchor="bottom", y=-0.15, xanchor="center", x=0.5),
            paper_bgcolor="#faf7f2", font=dict(family="Inter", color="#3d3530"),
        )
        st.plotly_chart(fig, use_container_width=True)

    # ── 热力图 ────────────────────────────────────────────────────────────
    elif cv_chart == "热力图":
        ver_labels = [benchmarks_map[bid]["version"] for bid in sel_lbs if bid in cv_entries]
        z = np.array([[cv_entries[bid]["dimension_scores"].get(d, 0) for d in common_dims]
                      for bid in sel_lbs if bid in cv_entries])
        fig = go.Figure(go.Heatmap(
            z=z, x=dim_names_cv, y=ver_labels,
            colorscale=[[0,"#f5f0e8"],[0.5,"#a89070"],[1,"#6b5a4e"]],
            zmin=0, zmax=5,
            text=[[f"{v:.1f}" for v in row] for row in z],
            texttemplate="%{text}", textfont=dict(size=11),
            hovertemplate="<b>%{y}</b><br>%{x}: %{z:.2f}<extra></extra>",
            colorbar=dict(title="分数", len=0.7),
        ))
        fig.update_layout(
            height=max(220, 90*len(sel_lbs)), margin=dict(l=10,r=80,t=20,b=120),
            xaxis=dict(tickangle=-40, tickfont=dict(size=10)),
            plot_bgcolor="#fffdf8", paper_bgcolor="#faf7f2",
            font=dict(family="Inter", color="#3d3530"),
        )
        st.plotly_chart(fig, use_container_width=True)

    # ── 折线图 ────────────────────────────────────────────────────────────
    elif cv_chart == "折线图（综合分）":
        ver_labels = [benchmarks_map[bid]["version"] for bid in sel_lbs if bid in cv_entries]
        ver_scores = [cv_entries[bid]["final_score"]  for bid in sel_lbs if bid in cv_entries]
        fig = go.Figure(go.Scatter(
            x=ver_labels, y=ver_scores,
            mode="lines+markers+text",
            line=dict(color="#8b7d6b", width=2.5),
            marker=dict(size=11, color="#8b7d6b", line=dict(width=2, color="#faf7f2")),
            text=[f"{s:.2f}" for s in ver_scores], textposition="top center",
        ))
        fig.update_layout(
            height=260, margin=dict(l=10,r=10,t=30,b=20),
            yaxis=dict(range=[max(0, min(ver_scores)-0.5), min(5.5, max(ver_scores)+0.5)],
                       title="综合分", gridcolor="#e8dcc8"),
            plot_bgcolor="#fffdf8", paper_bgcolor="#faf7f2",
            font=dict(family="Inter", color="#3d3530"), showlegend=False,
        )
        st.plotly_chart(fig, use_container_width=True)

    # ── 分组柱状图 ────────────────────────────────────────────────────────
    elif cv_chart == "分组柱状图":
        fig = go.Figure()
        for i, bid in enumerate(sel_lbs):
            if bid not in cv_entries:
                continue
            sc = [cv_entries[bid]["dimension_scores"].get(d, 0) for d in common_dims]
            fig.add_trace(go.Bar(
                name=benchmarks_map[bid]["version"], x=dim_names_cv, y=sc,
                marker_color=PALETTE[i % len(PALETTE)],
            ))
        fig.update_layout(
            barmode="group", height=360,
            margin=dict(l=10,r=10,t=20,b=110),
            xaxis=dict(tickangle=-38, tickfont=dict(size=10)),
            yaxis=dict(range=[0,5.6], title="分数", gridcolor="#e8dcc8"),
            plot_bgcolor="#fffdf8", paper_bgcolor="#faf7f2",
            font=dict(family="Inter", color="#3d3530"),
            legend=dict(orientation="h", y=-0.45),
        )
        st.plotly_chart(fig, use_container_width=True)

    # ── 维度明细表 ────────────────────────────────────────────────────────
    st.markdown("---")
    st.markdown("#### 跨版本维度明细")
    tbl_rows = []
    for d in common_dims:
        row = {"维度": dim_meta[d]["name"]}
        for bid in sel_lbs:
            if bid in cv_entries:
                v = cv_entries[bid]["dimension_scores"].get(d)
                row[benchmarks_map[bid]["version"]] = f"{v:.1f}" if isinstance(v, float) else "—"
        tbl_rows.append(row)
    st.dataframe(pd.DataFrame(tbl_rows), use_container_width=True, hide_index=True)
