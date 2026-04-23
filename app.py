"""
CKEditor Interlinker — Streamlit Web App
========================================
Pure UI layer on top of ckeditor_interlinker.py.
No existing logic, functions, or variable names were modified.
"""

import streamlit as st
import io
from ckeditor_interlinker import process_html

# ──────────────────────────────────────────────────────────────────────────────
#  PAGE CONFIG
# ──────────────────────────────────────────────────────────────────────────────

st.set_page_config(
    page_title="CKEditor Interlinker",
    page_icon="🔗",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ──────────────────────────────────────────────────────────────────────────────
#  CUSTOM CSS
# ──────────────────────────────────────────────────────────────────────────────

st.markdown("""
<style>
    /* ── Global ── */
    [data-testid="stAppViewContainer"] {
        background: #f8f9fc;
    }
    [data-testid="stSidebar"] {
        background: #1a1d27;
    }
    [data-testid="stSidebar"] * {
        color: #e8eaf0 !important;
    }
    [data-testid="stSidebar"] .stCheckbox label {
        color: #c8cad4 !important;
        font-size: 0.88rem;
    }
    [data-testid="stSidebar"] h1, [data-testid="stSidebar"] h2,
    [data-testid="stSidebar"] h3, [data-testid="stSidebar"] p {
        color: #e8eaf0 !important;
    }

    /* ── Header banner ── */
    .app-header {
        background: linear-gradient(135deg, #1a1d27 0%, #2d3150 60%, #3d4470 100%);
        border-radius: 12px;
        padding: 2rem 2.4rem 1.6rem;
        margin-bottom: 1.6rem;
        box-shadow: 0 4px 24px rgba(0,0,0,0.10);
    }
    .app-header h1 {
        color: #ffffff !important;
        font-size: 1.9rem;
        font-weight: 700;
        margin: 0 0 0.3rem;
        letter-spacing: -0.3px;
    }
    .app-header p {
        color: #a8b0cc !important;
        font-size: 0.95rem;
        margin: 0;
    }

    /* ── Cards ── */
    .card {
        background: #ffffff;
        border-radius: 10px;
        padding: 1.4rem 1.6rem;
        margin-bottom: 1.2rem;
        box-shadow: 0 1px 6px rgba(0,0,0,0.07);
        border: 1px solid #e8ecf4;
    }
    .card-title {
        font-size: 0.80rem;
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: 0.8px;
        color: #6b7899;
        margin-bottom: 0.7rem;
    }

    /* ── Stat pills ── */
    .stats-row {
        display: flex;
        gap: 0.8rem;
        flex-wrap: wrap;
        margin-bottom: 1.2rem;
    }
    .stat-pill {
        background: #eef1fb;
        border-radius: 8px;
        padding: 0.65rem 1.1rem;
        min-width: 130px;
        flex: 1;
        text-align: center;
    }
    .stat-pill .num {
        font-size: 1.6rem;
        font-weight: 800;
        color: #2d3150;
        line-height: 1.1;
    }
    .stat-pill .lbl {
        font-size: 0.72rem;
        color: #7880a0;
        text-transform: uppercase;
        letter-spacing: 0.6px;
        margin-top: 0.15rem;
    }

    /* ── Anchor map table ── */
    .anchor-table {
        width: 100%;
        border-collapse: collapse;
        font-size: 0.85rem;
    }
    .anchor-table th {
        background: #f0f2fa;
        color: #4a5070;
        font-weight: 600;
        padding: 0.5rem 0.8rem;
        text-align: left;
        border-bottom: 2px solid #dde2f0;
    }
    .anchor-table td {
        padding: 0.45rem 0.8rem;
        border-bottom: 1px solid #eef0f8;
        color: #2d3150;
    }
    .anchor-table tr:last-child td { border-bottom: none; }
    .anchor-table tr:hover td { background: #f7f8fd; }
    .slug-cell { font-family: monospace; color: #5060c0; }

    /* ── Status badges ── */
    .badge {
        display: inline-block;
        padding: 0.2rem 0.65rem;
        border-radius: 20px;
        font-size: 0.75rem;
        font-weight: 600;
    }
    .badge-green  { background: #e2f5ea; color: #1a7a3a; }
    .badge-red    { background: #fdecea; color: #9b2020; }
    .badge-yellow { background: #fff8e1; color: #8a6000; }
    .badge-blue   { background: #e8eeff; color: #2d3faa; }

    /* ── Textarea style ── */
    textarea { font-family: 'Fira Mono', monospace !important; font-size: 0.82rem !important; }

    /* ── Tab tweaks ── */
    [data-testid="stTabs"] [role="tab"] {
        font-weight: 600;
        font-size: 0.88rem;
    }

    /* ── Sidebar section labels ── */
    .sidebar-section {
        font-size: 0.72rem;
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: 0.9px;
        color: #7880a0;
        margin: 1.2rem 0 0.4rem;
        padding-bottom: 0.3rem;
        border-bottom: 1px solid #2e3248;
    }
</style>
""", unsafe_allow_html=True)

# ──────────────────────────────────────────────────────────────────────────────
#  SIDEBAR — Options
# ──────────────────────────────────────────────────────────────────────────────

with st.sidebar:
    st.markdown("## ⚙️ Options")

    st.markdown('<div class="sidebar-section">Phase 1 — Global Fixes</div>', unsafe_allow_html=True)
    opt_fontfix   = st.checkbox("Font size  pt → px",          value=True)
    opt_tablefix  = st.checkbox("Table width → 100%",          value=True)
    opt_newwindow = st.checkbox('Links → open in new window',  value=True)

    st.markdown('<div class="sidebar-section">Phase 2 — Anchors & Links</div>', unsafe_allow_html=True)
    opt_ql_block   = st.checkbox("Generate Quick Links block",  value=True)
    opt_quicklinks = st.checkbox("Quick Links interlinking",    value=True)

    st.markdown("---")
    st.markdown(
        "<small style='color:#555e80'>All original functions from "
        "<code style='color:#8898d8'>ckeditor_interlinker.py</code> "
        "are used unchanged.</small>",
        unsafe_allow_html=True,
    )

# ──────────────────────────────────────────────────────────────────────────────
#  HEADER
# ──────────────────────────────────────────────────────────────────────────────

st.markdown("""
<div class="app-header">
    <h1>🔗 CKEditor Interlinker</h1>
    <p>Automates Phase 1 global replacements + Phase 2 anchor &amp; Quick Links injection from your publishing SOP.</p>
</div>
""", unsafe_allow_html=True)

# ──────────────────────────────────────────────────────────────────────────────
#  INPUT — paste or upload
# ──────────────────────────────────────────────────────────────────────────────

col_in, col_sep, col_out = st.columns([6, 0.3, 6])

with col_in:
    st.markdown('<div class="card-title">📥 Input HTML</div>', unsafe_allow_html=True)

    input_tab1, input_tab2 = st.tabs(["✏️ Paste HTML", "📂 Upload File"])

    raw_html = ""

    with input_tab1:
        pasted = st.text_area(
            label="Paste CKEditor source HTML here",
            height=340,
            placeholder="<h2>Clinic Overview</h2>\n<p>Your content...</p>\n...",
            label_visibility="collapsed",
        )
        raw_html = pasted

    with input_tab2:
        uploaded = st.file_uploader("Upload .html file", type=["html", "htm"], label_visibility="collapsed")
        if uploaded:
            raw_html = uploaded.read().decode("utf-8")
            st.success(f"✅ Loaded **{uploaded.name}** — {len(raw_html):,} chars")
            with st.expander("Preview uploaded content"):
                st.code(raw_html[:2000] + ("…" if len(raw_html) > 2000 else ""), language="html")

with col_out:
    st.markdown('<div class="card-title">📤 Processed Output</div>', unsafe_allow_html=True)

    output_placeholder = st.empty()

# ──────────────────────────────────────────────────────────────────────────────
#  PROCESS BUTTON
# ──────────────────────────────────────────────────────────────────────────────

btn_col, _ = st.columns([2, 8])
with btn_col:
    run = st.button("⚡ Process HTML", type="primary", use_container_width=True)

# ──────────────────────────────────────────────────────────────────────────────
#  PROCESSING
# ──────────────────────────────────────────────────────────────────────────────

if run:
    if not raw_html or not raw_html.strip():
        st.error("❌ No HTML provided. Paste or upload source HTML first.")
        st.stop()

    opts = {
        "fontfix":    opt_fontfix,
        "tablefix":   opt_tablefix,
        "newwindow":  opt_newwindow,
        "ql_block":   opt_ql_block,
        "quicklinks": opt_quicklinks,
    }

    with st.spinner("Processing…"):
        processed_html, headings, ql_heading, unmatched, counts = process_html(raw_html, opts)

    # ── Output text area ──────────────────────────────────────
    with col_out:
        output_placeholder.empty()
        st.text_area(
            label="Copy this into CKEditor source view",
            value=processed_html,
            height=340,
            label_visibility="collapsed",
        )
        dl_bytes = processed_html.encode("utf-8")
        st.download_button(
            label="💾 Download as .html",
            data=dl_bytes,
            file_name="output_interlinked.html",
            mime="text/html",
            use_container_width=True,
        )

    # ── Report section ────────────────────────────────────────
    st.markdown("---")
    st.markdown("### 📋 Processing Report")

    # ── Stat pills ────────────────────────────────────────────
    st.markdown(f"""
    <div class="stats-row">
        <div class="stat-pill">
            <div class="num">{counts.get('fonts', 0)}</div>
            <div class="lbl">Font sizes fixed</div>
        </div>
        <div class="stat-pill">
            <div class="num">{counts.get('tables', 0)}</div>
            <div class="lbl">Table widths fixed</div>
        </div>
        <div class="stat-pill">
            <div class="num">{counts.get('links', 0)}</div>
            <div class="lbl">Links → new window</div>
        </div>
        <div class="stat-pill">
            <div class="num">{len(headings)}</div>
            <div class="lbl">H2 headings found</div>
        </div>
        <div class="stat-pill">
            <div class="num">{counts.get('anchors', 0)}</div>
            <div class="lbl">Anchors injected</div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    # ── Quick Links status ────────────────────────────────────
    rcol1, rcol2 = st.columns(2)

    with rcol1:
        st.markdown('<div class="card">', unsafe_allow_html=True)
        st.markdown('<div class="card-title">🔗 Quick Links H2</div>', unsafe_allow_html=True)
        if ql_heading:
            st.markdown(
                f'<span class="badge badge-green">✅ Found</span>&nbsp; '
                f'<code>{ql_heading["text"]}</code>',
                unsafe_allow_html=True,
            )
        else:
            st.markdown('<span class="badge badge-red">❌ Not found</span>', unsafe_allow_html=True)
        st.markdown('</div>', unsafe_allow_html=True)

    with rcol2:
        st.markdown('<div class="card">', unsafe_allow_html=True)
        st.markdown('<div class="card-title">📌 Quick Links Block</div>', unsafe_allow_html=True)
        if counts.get("ql_block_generated"):
            placement = "after 🔗 Quick Links H2" if counts.get("ql_block_after_ql") else "fallback position"
            st.markdown(
                f'<span class="badge badge-green">✅ Inserted</span>&nbsp; '
                f'<span style="font-size:0.82rem;color:#555">{placement} — {len(headings)} items</span>',
                unsafe_allow_html=True,
            )
        else:
            st.markdown('<span class="badge badge-yellow">⏭ Skipped</span>', unsafe_allow_html=True)
        st.markdown('</div>', unsafe_allow_html=True)

    # ── Anchor map ────────────────────────────────────────────
    if headings:
        with st.expander(f"⚓ H2 Anchor Map — {len(headings)} headings", expanded=True):
            rows = "".join(
                f'<tr>'
                f'<td>{i+1}</td>'
                f'<td>{h["text"]}</td>'
                f'<td class="slug-cell">#{h["slug"]}</td>'
                f'</tr>'
                for i, h in enumerate(headings)
            )
            st.markdown(f"""
            <table class="anchor-table">
                <thead>
                    <tr>
                        <th>#</th>
                        <th>H2 Heading Text</th>
                        <th>Anchor Slug</th>
                    </tr>
                </thead>
                <tbody>{rows}</tbody>
            </table>
            """, unsafe_allow_html=True)

    # ── Unmatched warnings ────────────────────────────────────
    if unmatched:
        with st.expander(f"⚠️ Unmatched Quick Links — {len(unmatched)}", expanded=True):
            for u in unmatched:
                st.markdown(f'<span class="badge badge-yellow">⚠️</span> <code>{u}</code>', unsafe_allow_html=True)

else:
    # Default placeholder for output column
    with col_out:
        output_placeholder.markdown("""
        <div style="
            height: 340px;
            display: flex;
            align-items: center;
            justify-content: center;
            border: 2px dashed #cdd4e8;
            border-radius: 8px;
            color: #8898c0;
            font-size: 0.9rem;
            text-align: center;
            padding: 2rem;
        ">
            ⬅️ Paste or upload your HTML,<br>then click <strong>Process HTML</strong>
        </div>
        """, unsafe_allow_html=True)
