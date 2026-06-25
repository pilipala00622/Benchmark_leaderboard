import json
import streamlit as st
from pathlib import Path
from itertools import groupby

st.set_page_config(page_title="评测集介绍", layout="wide")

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

.cat-card {
    background: #fffdf8; border-radius: 10px; padding: 18px 20px;
    border: 1px solid #e8dcc8; margin-bottom: 10px;
}
.dim-pill {
    display: inline-block; background: #f0ebe3; color: #6b5a4e;
    border-radius: 5px; padding: 2px 9px; font-size: 0.73rem; margin: 2px 2px 2px 0;
}
.badge-tag {
    display: inline-block; background: #e8dcc8; color: #6b5a4e;
    border-radius: 100px; padding: 2px 9px; font-size: 0.72rem;
    font-weight: 600; margin-right: 5px;
}
</style>
""", unsafe_allow_html=True)

@st.cache_data
def load_data():
    with open(DATA_DIR / "benchmarks.json") as f:
        return json.load(f)

data = load_data()
categories = {c["id"]: c for c in data["categories"]}
benchmarks = data["benchmarks"]

st.markdown("## 评测集介绍")
st.caption("浏览 6 大类目评测集，查看版本历史与维度设计")
st.markdown("---")

# ---- Category filter ----
all_cats = [("all", "全部")] + [(c["id"], c["name"]) for c in data["categories"]]
cols = st.columns(len(all_cats))
if "sel_cat" not in st.session_state:
    st.session_state["sel_cat"] = "all"
for i, (cid, cname) in enumerate(all_cats):
    with cols[i]:
        if st.button(cname, key=f"cat_{cid}", use_container_width=True):
            st.session_state["sel_cat"] = cid
            st.rerun()

sel = st.session_state["sel_cat"]
st.markdown("<br>", unsafe_allow_html=True)

# ---- Category overview cards (only on "全部") ----
if sel == "all":
    st.markdown("#### 类目概览")
    c1, c2, c3 = st.columns(3)
    for i, cat in enumerate(data["categories"]):
        cnt = sum(1 for b in benchmarks if b["category"] == cat["id"])
        with [c1, c2, c3][i % 3]:
            st.markdown(f"""
            <div class="cat-card" style="border-left:4px solid {cat['color']};">
                <div style="font-size:0.9rem; font-weight:600; color:#3d3530;">{cat['name']}</div>
                <div style="font-size:0.78rem; color:#a89070; margin-top:2px;">{cnt} 个评测集</div>
                <div style="font-size:0.82rem; color:#6b5a4e; margin-top:8px;">{cat['description']}</div>
            </div>
            """, unsafe_allow_html=True)
    st.markdown("<br>", unsafe_allow_html=True)

# ---- Benchmark list ----
filtered = [b for b in benchmarks if sel == "all" or b["category"] == sel]
filtered_sorted = sorted(filtered, key=lambda x: x["category"])

def render_bench(b):
    status_label = "当前版本" if b["status"] == "active" else "已废弃"
    status_color = "#4a7c59" if b["status"] == "active" else "#8a7040"
    status_bg    = "#d8eed8" if b["status"] == "active" else "#f0e8c8"
    tags_html = "".join(f'<span class="badge-tag">{t}</span>' for t in b.get("tags", []))
    dims_html = "".join(f'<span class="dim-pill">{d}</span>' for d in b.get("dimensions", []))
    with st.expander(f"**{b['name']}** &nbsp; `{b['version']}` &nbsp; [{status_label}]",
                     expanded=(b["status"] == "active")):
        co1, co2, co3 = st.columns([2, 1, 1])
        with co1:
            st.markdown(b["description"])
            if b.get("notes"):
                st.markdown(
                    f'<div style="background:#f5f0e8;border-left:3px solid #c8b89a;'
                    f'padding:8px 12px;border-radius:4px;font-size:0.82rem;color:#6b5a4e;'
                    f'margin-top:8px;">{b["notes"]}</div>',
                    unsafe_allow_html=True,
                )
        with co2:
            st.markdown(f"版本 &nbsp; `{b['version']}`")
            st.markdown(f"发布 &nbsp; {b['version_date']}")
            st.markdown(f"题目 &nbsp; {b['task_count']} 条")
            st.markdown(
                f'<span style="background:{status_bg};color:{status_color};'
                f'border-radius:100px;padding:2px 10px;font-size:0.75rem;font-weight:600;">'
                f'{status_label}</span>',
                unsafe_allow_html=True,
            )
        with co3:
            st.markdown(tags_html, unsafe_allow_html=True)
            st.markdown(f"**评测维度** ({len(b['dimensions'])} 个)")
            st.markdown(dims_html, unsafe_allow_html=True)

if sel == "all":
    for cat_id, group in groupby(filtered_sorted, key=lambda x: x["category"]):
        cat = categories[cat_id]
        st.markdown(f"#### {cat['name']}")
        for b in group:
            render_bench(b)
        st.markdown("")
else:
    cat = categories[sel]
    st.markdown(f"#### {cat['name']}")
    for b in filtered:
        render_bench(b)
