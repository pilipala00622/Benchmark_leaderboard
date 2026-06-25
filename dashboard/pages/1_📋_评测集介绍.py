import json
import streamlit as st
from pathlib import Path

st.set_page_config(page_title="评测集介绍", page_icon="📋", layout="wide")

DATA_DIR = Path(__file__).parent.parent / "data"

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');
html, body, [class*="css"] { font-family: 'Inter', sans-serif; }
#MainMenu {visibility: hidden;} footer {visibility: hidden;} header {visibility: hidden;}

.page-header {
    background: linear-gradient(135deg, #1e1b4b 0%, #4338ca 100%);
    border-radius: 12px; padding: 32px 36px; margin-bottom: 28px; color: white;
}
.page-header h1 { font-size: 1.8rem; font-weight: 700; margin: 0 0 8px; color: white !important; }
.page-header p { opacity: 0.8; margin: 0; color: #c7d2fe !important; }

.cat-card {
    background: white; border-radius: 12px; padding: 20px;
    border: 1px solid #e5e7eb; margin-bottom: 12px;
    box-shadow: 0 1px 3px rgba(0,0,0,0.06);
}
.badge-tag { background: #ede9fe; color: #5b21b6; display: inline-block;
    padding: 3px 10px; border-radius: 100px; font-size: 0.75rem; font-weight: 600; margin-right: 6px; }
.dim-pill { display: inline-block; background: #f3f4f6; color: #374151;
    border-radius: 6px; padding: 3px 10px; font-size: 0.75rem; margin: 3px 3px 3px 0; }
</style>
""", unsafe_allow_html=True)

@st.cache_data
def load_data():
    with open(DATA_DIR / "benchmarks.json") as f:
        return json.load(f)

data = load_data()
categories = {c["id"]: c for c in data["categories"]}
benchmarks = data["benchmarks"]

st.markdown("""
<div class="page-header">
    <h1>📋 评测集介绍</h1>
    <p>浏览各类目评测集，查看版本历史与维度设计</p>
</div>
""", unsafe_allow_html=True)

# ---- Category Filter ----
st.markdown("### 评测类目")
all_cats = [("all", "全部类目", "🔍")] + [(c["id"], c["name"], c["icon"]) for c in data["categories"]]
col_filter = st.columns(len(all_cats))

if "selected_cat" not in st.session_state:
    st.session_state["selected_cat"] = "all"

for i, (cid, cname, cicon) in enumerate(all_cats):
    with col_filter[i]:
        if st.button(f"{cicon} {cname}", key=f"cat_{cid}", use_container_width=True):
            st.session_state["selected_cat"] = cid
            st.rerun()

selected_cat = st.session_state["selected_cat"]
st.markdown("<br>", unsafe_allow_html=True)

# ---- Category Overview ----
if selected_cat == "all":
    st.markdown("### 类目概览")
    cols = st.columns(2)
    for i, cat in enumerate(data["categories"]):
        count = sum(1 for b in benchmarks if b["category"] == cat["id"])
        with cols[i % 2]:
            st.markdown(f"""
            <div class="cat-card" style="border-left: 4px solid {cat['color']};">
                <div style="display:flex; align-items:center; gap:12px;">
                    <div style="font-size:2rem;">{cat['icon']}</div>
                    <div>
                        <div style="font-size:1rem; font-weight:600; color:#111827;">{cat['name']}</div>
                        <div style="font-size:0.8rem; color:#6b7280;">{cat['name_en']} · {count} 个评测集</div>
                    </div>
                </div>
                <div style="margin-top:12px; font-size:0.85rem; color:#4b5563;">{cat['description']}</div>
            </div>
            """, unsafe_allow_html=True)
    st.markdown("<br>", unsafe_allow_html=True)

# ---- Benchmark Cards ----
filtered = [b for b in benchmarks if selected_cat == "all" or b["category"] == selected_cat]

from itertools import groupby
filtered_sorted = sorted(filtered, key=lambda x: x["category"])

def render_bench(bench):
    status_label = "🟢 当前版本" if bench["status"] == "active" else "🟡 已废弃"
    tags_html = " ".join(f'<span class="badge-tag">{t}</span>' for t in bench.get("tags", []))
    dims_html = " ".join(f'<span class="dim-pill">{d}</span>' for d in bench.get("dimensions", []))
    with st.expander(f"**{bench['name']}** &nbsp; `{bench['version']}` &nbsp; — {status_label}", expanded=(bench["status"] == "active")):
        c1, c2, c3 = st.columns([2, 1, 1])
        with c1:
            st.markdown(f"**描述**\n\n{bench['description']}")
            if bench.get("notes"):
                st.info(f"📌 {bench['notes']}")
        with c2:
            st.markdown(f"**版本** &nbsp; `{bench['version']}`")
            st.markdown(f"**发布日期** &nbsp; {bench['version_date']}")
            st.markdown(f"**题目数量** &nbsp; {bench['task_count']} 条")
            st.markdown(f"**状态** &nbsp; {status_label}")
        with c3:
            st.markdown(f"**标签**\n\n{tags_html}", unsafe_allow_html=True)
            st.markdown(f"**评测维度** ({len(bench['dimensions'])} 个)")
            st.markdown(dims_html, unsafe_allow_html=True)

if selected_cat == "all":
    for cat_id, group in groupby(filtered_sorted, key=lambda x: x["category"]):
        cat = categories[cat_id]
        st.markdown(f"### {cat['icon']} {cat['name']}")
        for bench in group:
            render_bench(bench)
else:
    cat = categories[selected_cat]
    st.markdown(f"### {cat['icon']} {cat['name']} 评测集")
    for bench in filtered:
        render_bench(bench)

# ---- Version Timeline ----
st.markdown("<br>", unsafe_allow_html=True)
st.markdown("### 📅 Video-40 版本演进")
video_benches = sorted([b for b in benchmarks if b["category"] == "video_generation"], key=lambda x: x["version_date"])

timeline_html = '<div style="position:relative; padding-left:24px; border-left:2px solid #e5e7eb;">'
for b in video_benches:
    dot_color = "#4338ca" if b["status"] == "active" else "#d1d5db"
    status_badge = ('<span style="background:#d1fae5;color:#065f46;border-radius:100px;padding:2px 8px;font-size:0.72rem;font-weight:600;">当前版本</span>'
                    if b["status"] == "active" else
                    '<span style="background:#fef3c7;color:#92400e;border-radius:100px;padding:2px 8px;font-size:0.72rem;font-weight:600;">已废弃</span>')
    timeline_html += f"""
    <div style="position:relative; margin-bottom:24px;">
        <div style="position:absolute; left:-33px; top:4px; width:16px; height:16px; border-radius:50%;
                    background:{dot_color}; border:3px solid white; box-shadow:0 0 0 2px {dot_color};"></div>
        <div style="background:white; border:1px solid #e5e7eb; border-radius:10px; padding:16px 20px; box-shadow:0 1px 3px rgba(0,0,0,0.05);">
            <div style="display:flex; align-items:center; gap:10px; margin-bottom:6px;">
                <span style="font-size:0.85rem; font-weight:700; color:{dot_color};">{b['version']}</span>
                <span style="font-size:0.78rem; color:#9ca3af;">{b['version_date']}</span>
                {status_badge}
            </div>
            <div style="font-size:0.82rem; color:#4b5563;">{b['description'][:120]}...</div>
            <div style="margin-top:8px; font-size:0.78rem; color:#6b7280;">
                维度数量: <b>{len(b['dimensions'])}</b> &nbsp;|&nbsp; 题目数: <b>{b['task_count']}</b>
            </div>
        </div>
    </div>"""
timeline_html += "</div>"
st.markdown(timeline_html, unsafe_allow_html=True)
