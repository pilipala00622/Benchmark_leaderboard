import json
import streamlit as st
import plotly.graph_objects as go
import pandas as pd
from pathlib import Path

st.set_page_config(page_title="评测榜单", page_icon="🏆", layout="wide")

DATA_DIR = Path(__file__).parent.parent / "data"

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');
html, body, [class*="css"] { font-family: 'Inter', sans-serif; }
#MainMenu {visibility: hidden;} footer {visibility: hidden;} header {visibility: hidden;}

.page-header {
    background: linear-gradient(135deg, #064e3b 0%, #065f46 50%, #047857 100%);
    border-radius: 12px; padding: 32px 36px; margin-bottom: 28px; color: white;
}
.page-header h1 { font-size: 1.8rem; font-weight: 700; margin: 0 0 8px; color: white !important; }
.page-header p { opacity: 0.8; margin: 0; color: #a7f3d0 !important; }

.compare-panel {
    background: linear-gradient(135deg, #faf5ff 0%, #ede9fe 100%);
    border: 1px solid #ddd6fe; border-radius: 12px; padding: 24px; margin-bottom: 24px;
}
.score-highlight { font-size: 1.4rem; font-weight: 700; color: #4338ca; }
.score-sub { font-size: 0.78rem; color: #6b7280; margin-top: 2px; }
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

st.markdown("""
<div class="page-header">
    <h1>🏆 评测榜单</h1>
    <p>综合模型排名 · 选择两个模型进行细粒度对比</p>
</div>
""", unsafe_allow_html=True)

# ---- Benchmark Selector ----
lb_options = {lb["benchmark_id"]: lb for lb in results_data["leaderboards"]}
bench_labels = {bid: f"{benchmarks_map[bid]['name']} {benchmarks_map[bid]['version']} ({benchmarks_map[bid]['version_date']})"
                for bid in lb_options}
selected_bench = st.selectbox("选择评测集", options=list(lb_options.keys()), format_func=lambda x: bench_labels[x])

leaderboard = lb_options[selected_bench]
entries = sorted(leaderboard["entries"], key=lambda x: x["final_score"], reverse=True)
bench_info = benchmarks_map[selected_bench]

st.caption(f"数据更新时间：{leaderboard['updated_at']} &nbsp;|&nbsp; 共 {len(entries)} 个模型")
st.markdown("---")

# ============================================================
# SECTION 1: Leaderboard
# ============================================================
st.markdown("### 📊 综合排名")

MEDALS = ["🥇", "🥈", "🥉"]
colors = [models_map[e["model_id"]]["color"] for e in entries]
model_names = [models_map[e["model_id"]]["name"] for e in entries]
scores = [e["final_score"] for e in entries]

fig_bar = go.Figure()
fig_bar.add_trace(go.Bar(
    x=model_names, y=scores, marker_color=colors,
    text=[f"{s:.2f}" for s in scores], textposition="outside",
    hovertemplate="<b>%{x}</b><br>综合分: %{y:.2f}<extra></extra>",
))
fig_bar.update_layout(
    height=300, margin=dict(l=20, r=20, t=20, b=20),
    yaxis=dict(range=[0, 5.5], title="综合分 (满分 5)"),
    xaxis_title="", plot_bgcolor="white", paper_bgcolor="white",
    font=dict(family="Inter"), showlegend=False,
)
fig_bar.update_yaxes(gridcolor="#f3f4f6")
st.plotly_chart(fig_bar, use_container_width=True)

# Table
rows = []
for rank, entry in enumerate(entries, 1):
    model = models_map[entry["model_id"]]
    rows.append({
        "排名": MEDALS[rank - 1] if rank <= 3 else str(rank),
        "模型": model["name"],
        "机构": model["organization"],
        "综合分": f"{entry['final_score']:.2f}",
        **{dim_meta[k]["name"]: f"{v:.1f}" for k, v in entry["dimension_scores"].items() if k in dim_meta},
    })

display_cols = ["排名", "模型", "机构", "综合分"] + [dim_meta[k]["name"] for k in bench_info["dimensions"] if k in dim_meta]
st.dataframe(pd.DataFrame(rows)[display_cols], use_container_width=True, hide_index=True)

st.markdown("---")

# ============================================================
# SECTION 2: Model Comparison
# ============================================================
st.markdown("### 🔍 模型细粒度对比")

st.markdown('<div class="compare-panel"><div style="font-size:0.9rem; color:#5b21b6; font-weight:600; margin-bottom:16px;">⚡ 选择两个模型，查看维度对比与雷达图分析</div>', unsafe_allow_html=True)

model_options = [e["model_id"] for e in entries]
col_sel1, col_sel2 = st.columns(2)
with col_sel1:
    model_a_id = st.selectbox("模型 A", options=model_options, format_func=lambda x: models_map[x]["name"], index=0, key="model_a")
with col_sel2:
    other_opts = [m for m in model_options if m != model_a_id]
    model_b_id = st.selectbox("模型 B", options=other_opts, format_func=lambda x: models_map[x]["name"], index=0, key="model_b")

st.markdown("</div>", unsafe_allow_html=True)

entry_a = next(e for e in entries if e["model_id"] == model_a_id)
entry_b = next(e for e in entries if e["model_id"] == model_b_id)
model_a = models_map[model_a_id]
model_b = models_map[model_b_id]

# Overview
oc1, oc2, oc3 = st.columns([2, 1, 2])
with oc1:
    st.markdown(f"""
    <div style="background:white; border-radius:10px; padding:16px 20px; border:2px solid {model_a['color']}; text-align:center;">
        <div style="font-size:0.85rem; color:#6b7280; margin-bottom:4px;">{model_a['organization']}</div>
        <div style="font-size:1.1rem; font-weight:700; color:{model_a['color']};">{model_a['name']}</div>
        <div style="font-size:1.4rem; font-weight:700; color:{model_a['color']}; margin-top:10px;">{entry_a['final_score']:.2f}</div>
        <div style="font-size:0.78rem; color:#6b7280; margin-top:2px;">综合分 (满分 5)</div>
    </div>
    """, unsafe_allow_html=True)
with oc2:
    diff = entry_a["final_score"] - entry_b["final_score"]
    diff_str = f"+{diff:.2f}" if diff > 0 else f"{diff:.2f}"
    diff_color = "#059669" if diff > 0 else ("#dc2626" if diff < 0 else "#6b7280")
    winner = model_a["name"] if diff > 0 else (model_b["name"] if diff < 0 else "平局")
    st.markdown(f"""
    <div style="background:#f8fafc; border-radius:10px; padding:16px; text-align:center;">
        <div style="font-size:0.8rem; color:#9ca3af; margin-bottom:6px;">综合分差值</div>
        <div style="font-size:1.6rem; font-weight:700; color:{diff_color};">{diff_str}</div>
        <div style="font-size:0.75rem; color:#6b7280; margin-top:6px;">{'🏆 ' + winner + ' 领先' if diff != 0 else '⚖️ 不相上下'}</div>
    </div>
    """, unsafe_allow_html=True)
with oc3:
    st.markdown(f"""
    <div style="background:white; border-radius:10px; padding:16px 20px; border:2px solid {model_b['color']}; text-align:center;">
        <div style="font-size:0.85rem; color:#6b7280; margin-bottom:4px;">{model_b['organization']}</div>
        <div style="font-size:1.1rem; font-weight:700; color:{model_b['color']};">{model_b['name']}</div>
        <div style="font-size:1.4rem; font-weight:700; color:{model_b['color']}; margin-top:10px;">{entry_b['final_score']:.2f}</div>
        <div style="font-size:0.78rem; color:#6b7280; margin-top:2px;">综合分 (满分 5)</div>
    </div>
    """, unsafe_allow_html=True)

st.markdown("<br>", unsafe_allow_html=True)

# Radar + Diff bar
dims = [d for d in bench_info["dimensions"] if d in dim_meta]
dim_names = [dim_meta[d]["name"] for d in dims]
scores_a = [entry_a["dimension_scores"].get(d, 0) for d in dims]
scores_b = [entry_b["dimension_scores"].get(d, 0) for d in dims]

radar_col, bar_col = st.columns(2)

with radar_col:
    st.markdown("#### 雷达图对比")
    fig_radar = go.Figure()
    for entry, model, scores in [(entry_a, model_a, scores_a), (entry_b, model_b, scores_b)]:
        fig_radar.add_trace(go.Scatterpolar(
            r=scores + [scores[0]],
            theta=dim_names + [dim_names[0]],
            fill="toself",
            name=model["name"],
            line_color=model["color"],
            fillcolor=model["color"] + "33",
            hovertemplate="<b>%{theta}</b><br>" + model["name"] + ": %{r:.1f}<extra></extra>",
        ))
    fig_radar.update_layout(
        polar=dict(radialaxis=dict(visible=True, range=[0, 5], tickfont=dict(size=9)),
                   angularaxis=dict(tickfont=dict(size=9))),
        showlegend=True, height=420, margin=dict(l=40, r=40, t=20, b=20),
        legend=dict(orientation="h", yanchor="bottom", y=-0.15, xanchor="center", x=0.5),
        paper_bgcolor="white", font=dict(family="Inter"),
    )
    st.plotly_chart(fig_radar, use_container_width=True)

with bar_col:
    st.markdown("#### 维度分差对比")
    diffs = [sa - sb for sa, sb in zip(scores_a, scores_b)]
    bar_colors = [model_a["color"] if d > 0 else model_b["color"] for d in diffs]
    fig_diff = go.Figure()
    fig_diff.add_trace(go.Bar(
        y=dim_names, x=diffs, orientation="h", marker_color=bar_colors,
        text=[f"{d:+.1f}" for d in diffs], textposition="outside",
        hovertemplate="<b>%{y}</b><br>差值: %{x:+.1f}<extra></extra>",
    ))
    fig_diff.add_vline(x=0, line_color="#9ca3af", line_width=1)
    fig_diff.update_layout(
        height=420, margin=dict(l=10, r=40, t=20, b=20),
        xaxis=dict(title="差值 (正值: A 领先, 负值: B 领先)", range=[-2.5, 2.5], zeroline=False),
        plot_bgcolor="white", paper_bgcolor="white", font=dict(family="Inter"),
        annotations=[
            dict(x=-1.2, y=len(dim_names)-0.5, text=f"← {model_b['name']} 领先",
                 showarrow=False, font=dict(size=9, color=model_b["color"])),
            dict(x=1.2, y=len(dim_names)-0.5, text=f"{model_a['name']} 领先 →",
                 showarrow=False, font=dict(size=9, color=model_a["color"])),
        ],
    )
    fig_diff.update_yaxes(gridcolor="#f3f4f6")
    st.plotly_chart(fig_diff, use_container_width=True)

# Dimension detail table
st.markdown("#### 维度明细")
groups = {}
for d in dims:
    grp = dim_meta[d]["group"]
    groups.setdefault(grp, []).append(d)

detail_rows = []
for grp, gdims in groups.items():
    for d in gdims:
        sa = entry_a["dimension_scores"].get(d, "-")
        sb = entry_b["dimension_scores"].get(d, "-")
        if isinstance(sa, float) and isinstance(sb, float):
            dv = sa - sb
            diff_str = f"+{dv:.1f}" if dv > 0 else f"{dv:.1f}"
            icon = "🔵" if dv > 0.05 else ("🟠" if dv < -0.05 else "⚪")
        else:
            diff_str, icon = "-", "⚪"
        detail_rows.append({
            "维度组": grp, "维度": dim_meta[d]["name"],
            model_a["name"]: f"{sa:.1f}" if isinstance(sa, float) else sa,
            model_b["name"]: f"{sb:.1f}" if isinstance(sb, float) else sb,
            "差值": diff_str, "优势方": icon,
        })

st.dataframe(pd.DataFrame(detail_rows), use_container_width=True, hide_index=True)
st.markdown(f"""
<div style="margin-top:8px; font-size:0.78rem; color:#9ca3af;">
🔵 = {model_a['name']} 领先 &nbsp;|&nbsp; 🟠 = {model_b['name']} 领先 &nbsp;|&nbsp; ⚪ = 基本相当（差值 ≤ 0.05）
</div>
""", unsafe_allow_html=True)

# Group radar
st.markdown("---")
st.markdown("#### 📊 维度组均分雷达图")
group_scores_a = {grp: sum(entry_a["dimension_scores"].get(d, 0) for d in gdims) / len(gdims)
                  for grp, gdims in groups.items()}
group_scores_b = {grp: sum(entry_b["dimension_scores"].get(d, 0) for d in gdims) / len(gdims)
                  for grp, gdims in groups.items()}
grp_names = list(group_scores_a.keys())
grp_a = [group_scores_a[g] for g in grp_names]
grp_b = [group_scores_b[g] for g in grp_names]

gcol1, gcol2 = st.columns([1, 2])
with gcol1:
    fig_grp = go.Figure()
    for scores, model in [(grp_a, model_a), (grp_b, model_b)]:
        fig_grp.add_trace(go.Scatterpolar(
            r=scores + [scores[0]], theta=grp_names + [grp_names[0]],
            fill="toself", name=model["name"],
            line_color=model["color"], fillcolor=model["color"] + "44",
        ))
    fig_grp.update_layout(
        polar=dict(radialaxis=dict(visible=True, range=[0, 5])),
        showlegend=True, height=320, margin=dict(l=20, r=20, t=20, b=40),
        legend=dict(orientation="h", yanchor="bottom", y=-0.25, xanchor="center", x=0.5),
        paper_bgcolor="white", font=dict(family="Inter"),
    )
    st.plotly_chart(fig_grp, use_container_width=True)

with gcol2:
    st.markdown("**维度组均分对比**")
    grp_df = pd.DataFrame({
        "维度组": grp_names,
        model_a["name"]: [f"{v:.2f}" for v in grp_a],
        model_b["name"]: [f"{v:.2f}" for v in grp_b],
        "差值": [f"{a-b:+.2f}" for a, b in zip(grp_a, grp_b)],
    })
    st.dataframe(grp_df, use_container_width=True, hide_index=True)

    bar_w = 0.35
    x_pos = list(range(len(grp_names)))
    fig_grp_bar = go.Figure()
    for offset, scores, model in [(-bar_w/2, grp_a, model_a), (bar_w/2, grp_b, model_b)]:
        fig_grp_bar.add_trace(go.Bar(
            x=[x + offset for x in x_pos], y=scores, name=model["name"],
            marker_color=model["color"], width=bar_w,
            text=[f"{v:.2f}" for v in scores], textposition="outside",
        ))
    fig_grp_bar.update_layout(
        barmode="overlay",
        xaxis=dict(tickvals=x_pos, ticktext=grp_names),
        yaxis=dict(range=[0, 5.8], title="均分"),
        height=240, margin=dict(l=10, r=10, t=10, b=30),
        plot_bgcolor="white", paper_bgcolor="white",
        legend=dict(orientation="h", y=-0.3), font=dict(family="Inter"),
    )
    fig_grp_bar.update_yaxes(gridcolor="#f3f4f6")
    st.plotly_chart(fig_grp_bar, use_container_width=True)
