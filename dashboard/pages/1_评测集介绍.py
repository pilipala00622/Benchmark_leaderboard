import json
import streamlit as st
from pathlib import Path
from itertools import groupby

st.set_page_config(page_title="评测集介绍", layout="wide")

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

.cat-card {
    background: #fffdf8; border-radius: 10px; padding: 18px 20px;
    border: 1px solid #e8dcc8; margin-bottom: 10px;
    box-shadow: 0 1px 2px rgba(61,53,48,0.05);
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
"""
st.markdown(KHAKI, unsafe_allow_html=True)

@st.cache_data
def load_data():
    with open(DATA_DIR / "benchmarks.json") as f:
        return json.load(f)

data = load_data()
categories = {c["id"]: c for c in data["categories"]}
benchmarks = data["benchmarks"]

st.markdown("""
<div class="page-hdr">
    <h1>评测集介绍</h1>
    <p>浏览 6 大类目评测集，查看版本历史与维度设计</p>
</div>
""", unsafe_allow_html=True)

# ---- Category filter ----
st.markdown("**评测类目**")
all_cats = [("all", "全部")] + [(c["id"], c["name"]) for c in data["categories"]]
cols = st.columns(len(all_cats))
if "sel_cat" not in st.session_state:
    st.session_state["sel_cat"] = "all"
for i, (cid, cname) in enumerate(all_cats):
    with cols[i]:
        active = st.session_state["sel_cat"] == cid
        btn_style = "background:#6b5a4e;color:#faf7f2;border:none;" if active else "background:#fffdf8;color:#3d3530;border:1px solid #e8dcc8;"
        if st.button(cname, key=f"cat_{cid}", use_container_width=True):
            st.session_state["sel_cat"] = cid
            st.rerun()

sel = st.session_state["sel_cat"]
st.markdown("<br>", unsafe_allow_html=True)

# ---- Category overview cards ----
if sel == "all":
    st.markdown("**类目概览**")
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
    status_bg = "#d8eed8" if b["status"] == "active" else "#f0e8c8"
    tags_html = "".join(f'<span class="badge-tag">{t}</span>' for t in b.get("tags", []))
    dims_html = "".join(f'<span class="dim-pill">{d}</span>' for d in b.get("dimensions", []))
    label = f"**{b['name']}** &nbsp; `{b['version']}` &nbsp; [{status_label}]"
    with st.expander(label, expanded=(b["status"] == "active")):
        co1, co2, co3 = st.columns([2, 1, 1])
        with co1:
            st.markdown(b["description"])
            if b.get("notes"):
                st.markdown(f"""<div style="background:#f5f0e8;border-left:3px solid #c8b89a;padding:8px 12px;border-radius:4px;font-size:0.82rem;color:#6b5a4e;margin-top:8px;">{b['notes']}</div>""", unsafe_allow_html=True)
        with co2:
            st.markdown(f"版本 &nbsp; `{b['version']}`")
            st.markdown(f"发布 &nbsp; {b['version_date']}")
            st.markdown(f"题目 &nbsp; {b['task_count']} 条")
            st.markdown(f"""<span style="background:{status_bg};color:{status_color};border-radius:100px;padding:2px 10px;font-size:0.75rem;font-weight:600;">{status_label}</span>""", unsafe_allow_html=True)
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

# ---- Version timeline (video only) ----
video_benches = sorted([b for b in benchmarks if b["category"] == "video_artifact"], key=lambda x: x["version_date"])
if video_benches:
    st.markdown("<br>", unsafe_allow_html=True)
    st.markdown("#### 视频产物评测集版本演进")
    tl = '<div style="position:relative;padding-left:24px;border-left:2px solid #e8dcc8;">'
    for b in video_benches:
        dc = "#6b5a4e" if b["status"] == "active" else "#c8b89a"
        sb = ('<span style="background:#d8eed8;color:#4a7c59;border-radius:100px;padding:2px 8px;font-size:0.72rem;font-weight:600;">当前版本</span>'
              if b["status"] == "active" else
              '<span style="background:#f0e8c8;color:#8a7040;border-radius:100px;padding:2px 8px;font-size:0.72rem;font-weight:600;">已废弃</span>')
        tl += f"""
        <div style="position:relative;margin-bottom:20px;">
            <div style="position:absolute;left:-33px;top:4px;width:14px;height:14px;border-radius:50%;
                        background:{dc};border:3px solid #faf7f2;box-shadow:0 0 0 2px {dc};"></div>
            <div style="background:#fffdf8;border:1px solid #e8dcc8;border-radius:10px;padding:14px 18px;">
                <div style="display:flex;align-items:center;gap:10px;margin-bottom:6px;">
                    <span style="font-size:0.85rem;font-weight:700;color:{dc};">{b['version']}</span>
                    <span style="font-size:0.78rem;color:#a89070;">{b['version_date']}</span>
                    {sb}
                </div>
                <div style="font-size:0.82rem;color:#6b5a4e;">{b['description'][:110]}...</div>
                <div style="margin-top:6px;font-size:0.78rem;color:#a89070;">
                    维度: <b>{len(b['dimensions'])}</b> &nbsp;|&nbsp; 题目: <b>{b['task_count']}</b>
                </div>
            </div>
        </div>"""
    tl += "</div>"
    st.markdown(tl, unsafe_allow_html=True)
