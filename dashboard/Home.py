import json
import streamlit as st
from pathlib import Path

st.set_page_config(
    page_title="评测 Dashboard",
    layout="wide",
    initial_sidebar_state="expanded",
)

DATA_DIR = Path(__file__).parent / "data"

KHAKI = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');
html, body, [class*="css"] { font-family: 'Inter', sans-serif; background: #faf7f2; }

[data-testid="stSidebar"] { background: #3d3530 !important; }
[data-testid="stSidebar"] * { color: #e8dcc8 !important; }
[data-testid="stSidebar"] .stMarkdown p { color: #c8b89a !important; }

#MainMenu {visibility: hidden;} footer {visibility: hidden;}
/* 只隐藏 header 里的 deploy 按钮，保留侧边栏开关 */
[data-testid="stToolbar"] {visibility: hidden;}

.hero {
    background: #f5f0e8;
    border: 1px solid #e8dcc8;
    border-radius: 12px; padding: 32px 36px; margin-bottom: 28px;
}
.hero h1 { font-size: 1.8rem; font-weight: 700; margin: 0 0 8px; color: #3d3530 !important; }
.hero p  { font-size: 0.95rem; color: #8b7d6b !important; margin: 0; }

.kcard {
    background: #fffdf8; border-radius: 10px; padding: 20px 22px;
    border: 1px solid #e8dcc8; box-shadow: 0 1px 3px rgba(61,53,48,0.06);
}
.kcard-num { font-size: 1.7rem; font-weight: 700; color: #6b5a4e; }
.kcard-label { font-size: 0.82rem; font-weight: 600; color: #3d3530; margin-top: 2px; }
.kcard-sub { font-size: 0.75rem; color: #a89070; margin-top: 3px; }

.nav-card {
    background: #fffdf8; border-radius: 10px; padding: 22px 24px;
    border: 1px solid #e8dcc8; box-shadow: 0 1px 3px rgba(61,53,48,0.06);
}
</style>
"""
st.markdown(KHAKI, unsafe_allow_html=True)

with st.sidebar:
    st.markdown("""
    <div style="padding:16px 0 24px; text-align:center;">
        <div style="font-size:1.1rem; font-weight:700; color:#e8dcc8;">Eval Dashboard</div>
        <div style="font-size:0.75rem; color:#a89070; margin-top:4px;">模型评测基准平台</div>
    </div>
    """, unsafe_allow_html=True)

@st.cache_data
def load_counts():
    with open(DATA_DIR / "benchmarks.json") as f:
        b = json.load(f)
    with open(DATA_DIR / "results.json") as f:
        r = json.load(f)
    return len(b["benchmarks"]), len(b["categories"]), len(r["models"])

nb, nc, nm = load_counts()

st.markdown("""
<div class="hero">
    <h1>模型评测 Dashboard</h1>
    <p>追踪多版本评测集 · 对比主流模型性能 · 精细化维度分析</p>
</div>
""", unsafe_allow_html=True)


c1, c2, c3, c4 = st.columns(4)
for col, num, label, sub in zip(
    [c1, c2, c3, c4],
    [nc, nb, nm, "v3.0"],
    ["评测类目", "评测集数量", "已评测模型", "最新版本"],
    ["6 大类目", "含多版本追踪", "持续更新中", "2026-06-17"],
):
    with col:
        st.markdown(f"""
        <div class="kcard" style="text-align:center;">
            <div class="kcard-num">{num}</div>
            <div class="kcard-label">{label}</div>
            <div class="kcard-sub">{sub}</div>
        </div>
        """, unsafe_allow_html=True)

st.markdown("<br>", unsafe_allow_html=True)
st.markdown("### 快速入口")
nc1, nc2 = st.columns(2)
with nc1:
    st.markdown("""
    <div class="nav-card" style="border-left:4px solid #8b7d6b;">
        <div style="font-size:0.95rem; font-weight:600; color:#3d3530;">评测集介绍</div>
        <div style="font-size:0.83rem; color:#6b5a4e; margin-top:8px;">
            浏览 6 大类目评测集详情，查看版本变更历史，了解评测维度设计。
        </div>
        <div style="margin-top:12px; font-size:0.78rem; color:#a89070;">→ 左侧导航 · 评测集介绍</div>
    </div>
    """, unsafe_allow_html=True)
with nc2:
    st.markdown("""
    <div class="nav-card" style="border-left:4px solid #8b7d6b;">
        <div style="font-size:0.95rem; font-weight:600; color:#3d3530;">评测榜单</div>
        <div style="font-size:0.83rem; color:#6b5a4e; margin-top:8px;">
            查看模型综合排名（含 Token / 耗时 / 成本），多模型维度雷达图对比。
        </div>
        <div style="margin-top:12px; font-size:0.78rem; color:#a89070;">→ 左侧导航 · 评测榜单</div>
    </div>
    """, unsafe_allow_html=True)

st.markdown("<br>", unsafe_allow_html=True)
st.markdown('<div style="text-align:center; color:#c8b89a; font-size:0.78rem; padding:12px 0;">Eval Dashboard · 数据最后更新：2026-06-20</div>', unsafe_allow_html=True)
