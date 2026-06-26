"""Shared top navigation bar used by every page."""
import streamlit as st
from pathlib import Path

PAGES = [
    ("Home.py",                "首页"),
    ("pages/1_评测集介绍.py",  "评测集介绍"),
    ("pages/2_评测榜单.py",    "评测榜单"),
    ("pages/3_数据管理.py",    "数据管理"),
]

BASE_DIR = Path(__file__).parent

COMMON_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');
html, body, [class*="css"] { font-family: 'Inter', sans-serif; background: #faf7f2; }
#MainMenu { visibility: hidden; }
footer   { visibility: hidden; }

/* hide deploy button only — leave sidebar toggle untouched */
[data-testid="stToolbarActions"] { display: none !important; }

[data-testid="stSidebar"] { background: #3d3530 !important; }
[data-testid="stSidebar"] * { color: #e8dcc8 !important; }

/* top nav pill links */
.top-nav {
    display: flex;
    gap: 8px;
    flex-wrap: wrap;
    padding: 10px 0 14px;
    border-bottom: 1px solid #e8dcc8;
    margin-bottom: 20px;
}

/* override st.page_link default styling */
div[data-testid="stPageLink"] a {
    display: inline-block !important;
    padding: 5px 18px !important;
    border-radius: 100px !important;
    font-size: 0.83rem !important;
    font-weight: 500 !important;
    border: 1px solid #d4c9a8 !important;
    background: #fffdf8 !important;
    color: #6b5a4e !important;
    text-decoration: none !important;
    transition: all 0.15s !important;
    line-height: 1.6 !important;
}
div[data-testid="stPageLink"] a:hover {
    background: #f0ebe3 !important;
    border-color: #a89070 !important;
}
div[data-testid="stPageLink-active"] a {
    background: #6b5a4e !important;
    color: #faf7f2 !important;
    border-color: #6b5a4e !important;
}

.kcard {
    background: #fffdf8; border-radius: 10px; padding: 18px 20px;
    border: 1px solid #e8dcc8; box-shadow: 0 1px 2px rgba(61,53,48,0.05);
}
.cmp-panel {
    background: #f5f0e8; border: 1px solid #e0d4c0;
    border-radius: 10px; padding: 16px 20px; margin-bottom: 18px;
}
</style>
"""

def render_nav():
    """Inject CSS and render top navigation pills."""
    st.markdown(COMMON_CSS, unsafe_allow_html=True)
    cols = st.columns(len(PAGES) + 8)
    for i, (path, label) in enumerate(PAGES):
        with cols[i]:
            st.page_link(str(BASE_DIR / path), label=label)
    st.markdown('<div style="border-top:1px solid #e8dcc8; margin-bottom:20px;"></div>',
                unsafe_allow_html=True)
