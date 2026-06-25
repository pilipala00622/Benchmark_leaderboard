import streamlit as st

st.set_page_config(
    page_title="评测 Dashboard",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');
html, body, [class*="css"] { font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif; }
[data-testid="stSidebar"] { background: linear-gradient(180deg, #1e1b4b 0%, #312e81 100%); }
[data-testid="stSidebar"] * { color: #e0e7ff !important; }
#MainMenu {visibility: hidden;} footer {visibility: hidden;} header {visibility: hidden;}

.metric-card {
    background: white; border-radius: 12px; padding: 20px 24px;
    box-shadow: 0 1px 3px rgba(0,0,0,0.08); border: 1px solid #f1f5f9;
}
.hero-banner {
    background: linear-gradient(135deg, #1e1b4b 0%, #4338ca 50%, #6366f1 100%);
    border-radius: 16px; padding: 48px 40px; color: white; margin-bottom: 32px;
}
.hero-banner h1 { font-size: 2.4rem; font-weight: 700; margin: 0 0 12px; color: white !important; }
.hero-banner p { font-size: 1.1rem; opacity: 0.85; margin: 0; color: #c7d2fe !important; }
.stat-chip {
    display: inline-block; background: rgba(255,255,255,0.15);
    border: 1px solid rgba(255,255,255,0.25); border-radius: 8px;
    padding: 8px 16px; font-size: 0.9rem; color: white; margin: 8px 8px 0 0;
}
</style>
""", unsafe_allow_html=True)

with st.sidebar:
    st.markdown("""
    <div style="padding: 16px 0 24px; text-align: center;">
        <div style="font-size: 2rem; margin-bottom: 4px;">📊</div>
        <div style="font-size: 1.1rem; font-weight: 700;">Eval Dashboard</div>
        <div style="font-size: 0.75rem; color: #a5b4fc !important; margin-top: 4px;">模型评测基准平台</div>
    </div>
    """, unsafe_allow_html=True)

st.markdown("""
<div class="hero-banner">
    <h1>📊 模型评测 Dashboard</h1>
    <p>追踪多版本评测集 · 对比主流模型性能 · 精细化维度分析</p>
    <div style="margin-top: 20px;">
        <span class="stat-chip">🎬 视频生成</span>
        <span class="stat-chip">🖼️ 图像生成</span>
        <span class="stat-chip">📝 文本理解</span>
        <span class="stat-chip">🔮 多模态</span>
    </div>
</div>
""", unsafe_allow_html=True)

col1, col2, col3, col4 = st.columns(4)
stats = [
    ("📋", "评测集数量", "5", "涵盖 4 大类目"),
    ("🤖", "已评测模型", "6", "持续更新中"),
    ("📐", "评测维度", "15", "Video-40 v3.0"),
    ("🏷️", "最新版本", "v3.0", "2026-06-17 发布"),
]
for col, (icon, label, value, sub) in zip([col1, col2, col3, col4], stats):
    with col:
        st.markdown(f"""
        <div class="metric-card" style="text-align:center;">
            <div style="font-size:2rem; margin-bottom:6px;">{icon}</div>
            <div style="font-size:1.8rem; font-weight:700; color:#4338ca;">{value}</div>
            <div style="font-size:0.85rem; font-weight:600; color:#374151; margin-top:2px;">{label}</div>
            <div style="font-size:0.75rem; color:#9ca3af; margin-top:4px;">{sub}</div>
        </div>
        """, unsafe_allow_html=True)

st.markdown("<br>", unsafe_allow_html=True)
st.markdown("### 快速入口")
c1, c2 = st.columns(2)
with c1:
    st.markdown("""
    <div class="metric-card" style="border-left: 4px solid #6366f1;">
        <div style="font-size:1.4rem; margin-bottom:8px;">📋</div>
        <div style="font-size:1rem; font-weight:600; color:#1e1b4b;">评测集介绍</div>
        <div style="font-size:0.85rem; color:#6b7280; margin-top:6px;">
            浏览各类目评测集详情，查看版本变更历史，了解评测维度设计。
        </div>
        <div style="margin-top:12px; font-size:0.8rem; color:#6366f1; font-weight:500;">
            → 点击左侧导航栏「评测集介绍」
        </div>
    </div>
    """, unsafe_allow_html=True)
with c2:
    st.markdown("""
    <div class="metric-card" style="border-left: 4px solid #10b981;">
        <div style="font-size:1.4rem; margin-bottom:8px;">🏆</div>
        <div style="font-size:1rem; font-weight:600; color:#1e1b4b;">评测榜单</div>
        <div style="font-size:0.85rem; color:#6b7280; margin-top:6px;">
            查看模型综合排名，选择任意两个模型进行维度细粒度对比与雷达图分析。
        </div>
        <div style="margin-top:12px; font-size:0.8rem; color:#10b981; font-weight:500;">
            → 点击左侧导航栏「评测榜单」
        </div>
    </div>
    """, unsafe_allow_html=True)

st.markdown("<br>", unsafe_allow_html=True)
st.markdown("""
<div style="text-align:center; color:#9ca3af; font-size:0.8rem; padding: 16px 0;">
    Eval Dashboard · 数据最后更新：2026-06-20
</div>
""", unsafe_allow_html=True)
