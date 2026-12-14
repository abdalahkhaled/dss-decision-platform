"""
DSS Web Interface (Streamlit Multi-Step Wizard)
---------------------------------------------
Professional, step-by-step Decision Support System (DSS) web application
built with Streamlit and Plotly on top of `dss_platform.py`.

Guided Flow:
  Step 1: Welcome Screen
  Step 2: Problem Definition (Company, Problem, Alternatives)
  Step 3: Technique Selection (AHP, Uncertainty & EMV, or Both)
  Step 4: Method Execution (one step at a time, showing each method's
          results & visuals immediately before moving to the next)
  Step 5: Comparison & Final Recommendations (when Both Methods are chosen)
"""

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from dss_platform import compare_techniques, run_ahp, run_uncertainty_emv

# =====================================================================
# 1. PAGE CONFIG & FULL PALETTE ENFORCEMENT
# =====================================================================
st.set_page_config(
    page_title="DSS Decision Platform",
    page_icon="🧭",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# Exact Palette A ("Nile paper") — strictly 5 harmonious colors
PRIMARY = "#1D3557"       # Deep Navy (primary buttons, #1 winner bar, active step)
BG = "#F7F4EE"            # Nile Paper (main app & chart background)
SECONDARY_BG = "#EDE7DA"  # Warm Sand (cards, hero banner, metric boxes, secondary buttons)
TEXT = "#12202E"          # Dark Slate (all headings, labels, body text)
ACCENT = "#E8B34A"        # Warm Gold (secondary bars, highlights, accents)
FONT = "sans serif"


def ranking_bar_colors(n_items):
    """Return Palette A bar colors: #1D3557 for the #1 winner, #E8B34A for others."""
    return [PRIMARY] + [ACCENT] * max(0, n_items - 1)

# Enforce all 5 palette tokens across backgrounds, text, buttons, cards, and inputs
st.markdown(
    f"""
    <style>
        /* Smooth entrance & subtle pulse animations */
        @keyframes fadeSlideUp {{
            from {{ opacity: 0; transform: translateY(14px); }}
            to   {{ opacity: 1; transform: translateY(0); }}
        }}
        @keyframes activePulse {{
            0%, 100% {{ box-shadow: 0 0 0 0 rgba(29, 53, 87, 0.28); }}
            50%      {{ box-shadow: 0 0 0 6px rgba(29, 53, 87, 0.0); }}
        }}
        @keyframes dashFlow {{
            to {{ stroke-dashoffset: -48; }}
        }}
        @keyframes nodePulse {{
            0%, 100% {{ transform: scale(1); opacity: 0.45; }}
            50%      {{ transform: scale(1.22); opacity: 0.85; }}
        }}

        /* Hide default Streamlit chrome for a clean enterprise product look */
        #MainMenu, footer {{ visibility: hidden; }}

        /* Keep app content above ambient decision-network background */
        .block-container {{
            position: relative;
            z-index: 2;
        }}

        /* Subtle DSS Decision-Network & Analytical Grid background */
        .dss-network-bg {{
            position: fixed;
            inset: 0;
            pointer-events: none;
            z-index: 0;
            opacity: 0.32;
            background-image:
                linear-gradient(to right, rgba(29, 53, 87, 0.04) 1px, transparent 1px),
                linear-gradient(to bottom, rgba(29, 53, 87, 0.04) 1px, transparent 1px);
            background-size: 48px 48px;
        }}
        .dss-network-bg svg {{
            width: 100%;
            height: 100%;
        }}
        .dss-edge {{
            stroke: #1D3557;
            stroke-width: 1.5;
            stroke-dasharray: 6 6;
            fill: none;
            opacity: 0.25;
            animation: dashFlow 4s linear infinite;
        }}
        .dss-edge-gold {{
            stroke: #E8B34A;
            stroke-width: 1.5;
            stroke-dasharray: 5 7;
            fill: none;
            opacity: 0.4;
            animation: dashFlow 5s linear infinite reverse;
        }}
        .dss-node {{
            fill: #1D3557;
            transform-box: fill-box;
            transform-origin: center;
            animation: nodePulse 4.5s ease-in-out infinite;
        }}
        .dss-node-gold {{
            fill: #E8B34A;
            transform-box: fill-box;
            transform-origin: center;
            animation: nodePulse 5.5s ease-in-out infinite;
        }}

        html, body, .stApp, [data-testid="stAppViewContainer"], [data-testid="stHeader"] {{
            background-color: {BG} !important;
            color: {TEXT} !important;
            font-family: {FONT} !important;
        }}
        [data-testid="stSidebar"] {{
            background-color: {SECONDARY_BG} !important;
            color: {TEXT} !important;
        }}
        h1, h2, h3, h4, h5, h6, p, label, span, div {{
            color: {TEXT};
            font-family: {FONT};
        }}
        /* Primary buttons with gradient and smooth hover lift */
        div.stButton > button[kind="primary"], div.stDownloadButton > button {{
            background: linear-gradient(135deg, {PRIMARY} 0%, #274773 100%) !important;
            color: #FFFFFF !important;
            border: none !important;
            border-radius: 8px !important;
            padding: 0.55rem 1.25rem !important;
            font-weight: 600 !important;
            transition: transform 0.2s ease, box-shadow 0.2s ease !important;
        }}
        div.stButton > button[kind="primary"]:hover, div.stDownloadButton > button:hover {{
            transform: translateY(-2px) !important;
            box-shadow: 0 6px 14px rgba(29, 53, 87, 0.22) !important;
        }}
        div.stButton > button[kind="primary"] p, div.stDownloadButton > button p {{
            color: #FFFFFF !important;
        }}
        /* Secondary buttons (Reset / Back) matching Nile paper style */
        div.stButton > button[kind="secondary"] {{
            background-color: {SECONDARY_BG} !important;
            color: {PRIMARY} !important;
            border: 1.5px solid {PRIMARY} !important;
            border-radius: 8px !important;
            padding: 0.55rem 1.25rem !important;
            font-weight: 600 !important;
            transition: transform 0.2s ease, background-color 0.2s ease !important;
        }}
        div.stButton > button[kind="secondary"]:hover {{
            transform: translateY(-2px) !important;
            box-shadow: 0 4px 10px rgba(29, 53, 87, 0.12) !important;
        }}
        div.stButton > button[kind="secondary"] p {{
            color: {PRIMARY} !important;
        }}
        /* Clean Nile Paper Hero Card with frosted glass + sand-to-cream gradient */
        .dss-hero {{
            background: linear-gradient(135deg, rgba(237, 231, 218, 0.92) 0%, rgba(247, 244, 238, 0.88) 100%);
            backdrop-filter: blur(8px);
            color: {TEXT} !important;
            padding: 1.8rem 2.2rem;
            border-radius: 14px;
            border-left: 6px solid {PRIMARY};
            margin-bottom: 1.4rem;
            animation: fadeSlideUp 0.45s ease-out;
            box-shadow: 0 4px 16px rgba(18, 32, 46, 0.06);
        }}
        .dss-hero h1 {{
            color: {TEXT} !important;
            margin: 0;
            font-size: 1.75rem;
        }}
        .dss-hero p {{
            color: {TEXT} !important;
            opacity: 0.85;
            margin: 0.45rem 0 0 0;
            font-size: 1.02rem;
        }}
        .dss-card {{
            background: linear-gradient(135deg, {SECONDARY_BG} 0%, #F5F1E8 100%);
            padding: 1.15rem 1.35rem;
            border-radius: 10px;
            border-left: 4px solid {PRIMARY};
            margin-bottom: 1rem;
            animation: fadeSlideUp 0.55s ease-out;
            transition: transform 0.22s ease, box-shadow 0.22s ease;
        }}
        .dss-card:hover {{
            transform: translateY(-2px);
            box-shadow: 0 6px 16px rgba(18, 32, 46, 0.08);
        }}
        /* Winner spotlight card with warm sand-to-gold gradient */
        .dss-winner-card {{
            background: linear-gradient(135deg, {SECONDARY_BG} 0%, rgba(232, 179, 74, 0.22) 100%);
            padding: 1.25rem 1.5rem;
            border-radius: 12px;
            border-left: 6px solid {ACCENT};
            border-top: 1px solid rgba(29, 53, 87, 0.12);
            margin: 0.8rem 0 1.1rem 0;
            animation: fadeSlideUp 0.6s ease-out;
            box-shadow: 0 4px 14px rgba(29, 53, 87, 0.08);
        }}
        .dss-stepper {{
            display: flex;
            gap: 0.5rem;
            margin-bottom: 1.1rem;
            flex-wrap: wrap;
            animation: fadeSlideUp 0.35s ease-out;
        }}
        .dss-step {{
            background-color: {SECONDARY_BG};
            color: {TEXT};
            padding: 0.38rem 0.9rem;
            border-radius: 20px;
            font-size: 0.84rem;
            font-weight: 600;
        }}
        .dss-step-done {{
            background: linear-gradient(135deg, {SECONDARY_BG} 0%, rgba(232, 179, 74, 0.28) 100%);
            color: {PRIMARY};
            border: 1px solid rgba(29, 53, 87, 0.25);
            padding: 0.38rem 0.9rem;
            border-radius: 20px;
            font-size: 0.84rem;
            font-weight: 600;
        }}
        .dss-step-active {{
            background: linear-gradient(135deg, {PRIMARY} 0%, #274773 100%);
            color: #FFFFFF !important;
            padding: 0.38rem 0.9rem;
            border-radius: 999px;
            font-size: 0.84rem;
            font-weight: 600;
            animation: activePulse 2.2s infinite;
        }}
        /* Clickable Stepper Pills: true oval shape + blended Nile Paper gradients */
        [class*="st-key-nav_step_"] button {{
            border-radius: 999px !important;
            padding: 0.38rem 0.85rem !important;
            min-height: 2.15rem !important;
            font-size: 0.82rem !important;
            font-weight: 600 !important;
            transition: transform 0.2s ease, box-shadow 0.2s ease !important;
        }}
        [class*="st-key-nav_step_"] button[kind="primary"] {{
            background: linear-gradient(135deg, {PRIMARY} 0%, #2F507D 65%, {ACCENT} 145%) !important;
            color: #FFFFFF !important;
            border: none !important;
            box-shadow: 0 4px 12px rgba(29, 53, 87, 0.22) !important;
        }}
        [class*="st-key-nav_step_"] button[kind="secondary"] {{
            background: linear-gradient(135deg, {SECONDARY_BG} 0%, rgba(232, 179, 74, 0.34) 100%) !important;
            color: {PRIMARY} !important;
            border: 1.5px solid rgba(29, 53, 87, 0.28) !important;
        }}
        [class*="st-key-nav_step_"] button:disabled {{
            background: linear-gradient(135deg, {SECONDARY_BG} 0%, {BG} 100%) !important;
            color: {TEXT} !important;
            border: 1px solid rgba(29, 53, 87, 0.12) !important;
            opacity: 0.58 !important;
        }}
        .dss-badge-ok {{
            display: inline-block;
            background: linear-gradient(135deg, {PRIMARY} 0%, #274773 100%);
            color: #FFFFFF !important;
            padding: 0.3rem 0.75rem;
            border-radius: 6px;
            font-weight: 600;
            font-size: 0.85rem;
        }}
        .dss-badge-warn {{
            display: inline-block;
            background: linear-gradient(135deg, {ACCENT} 0%, #F0C66B 100%);
            color: {TEXT} !important;
            padding: 0.3rem 0.75rem;
            border-radius: 6px;
            font-weight: 700;
            font-size: 0.85rem;
        }}
        /* Metric boxes with subtle sand-to-cream gradient */
        [data-testid="stMetric"] {{
            background: linear-gradient(180deg, {SECONDARY_BG} 0%, #F5F1E8 100%);
            padding: 0.85rem 1rem;
            border-radius: 10px;
            border-top: 3px solid {PRIMARY};
            animation: fadeSlideUp 0.5s ease-out;
            transition: transform 0.2s ease, box-shadow 0.2s ease;
        }}
        [data-testid="stMetric"]:hover {{
            transform: translateY(-2px);
            box-shadow: 0 6px 14px rgba(18, 32, 46, 0.08);
        }}
    </style>
    <div class="dss-network-bg">
        <svg viewBox="0 0 1440 900" preserveAspectRatio="xMidYMid slice">
            <path class="dss-edge" d="M 140 160 L 340 280 L 560 190 L 780 310" />
            <path class="dss-edge-gold" d="M 340 280 L 420 460 L 680 520 L 920 390" />
            <path class="dss-edge" d="M 960 150 L 1160 270 L 1320 180" />
            <path class="dss-edge-gold" d="M 1160 270 L 1080 510 L 1280 680" />
            <path class="dss-edge" d="M 180 650 L 390 740 L 680 520" />
            <circle class="dss-node" cx="140" cy="160" r="6" />
            <circle class="dss-node-gold" cx="340" cy="280" r="8" />
            <circle class="dss-node" cx="560" cy="190" r="5" />
            <circle class="dss-node-gold" cx="780" cy="310" r="7" />
            <circle class="dss-node" cx="420" cy="460" r="6" />
            <circle class="dss-node-gold" cx="680" cy="520" r="8" />
            <circle class="dss-node" cx="960" cy="150" r="6" />
            <circle class="dss-node-gold" cx="1160" cy="270" r="9" />
            <circle class="dss-node" cx="1320" cy="180" r="5" />
            <circle class="dss-node-gold" cx="1080" cy="510" r="7" />
            <circle class="dss-node" cx="1280" cy="680" r="6" />
            <circle class="dss-node" cx="180" cy="650" r="5" />
            <circle class="dss-node-gold" cx="390" cy="740" r="7" />
        </svg>
    </div>
    """,
    unsafe_allow_html=True,
)


def style_plotly(fig):
    """Apply the exact warm-cream background, slate text, and smooth animation to Plotly charts."""
    fig.update_layout(
        paper_bgcolor=BG,
        plot_bgcolor=BG,
        font=dict(color=TEXT, family=FONT),
        title_font=dict(color=PRIMARY, size=16),
        margin=dict(t=48, b=36, l=36, r=24),
        transition=dict(duration=600, easing="cubic-in-out"),
    )
    return fig


# =====================================================================
# 2. SESSION STATE INITIALIZATION (WIZARD STATE)
# =====================================================================
def init_state():
    """Initialize wizard state variables cleanly on first load."""
    defaults = {
        "step": "welcome",         # welcome -> problem -> method -> ahp -> emv -> compare
        "company": "",
        "problem": "",
        "alternatives": ["Option 1", "Option 2", "Option 3"],
        "method_choice": "Both Methods & Compare",
        "ahp_res": None,
        "ahp_payload": None,
        "ahp_n_crit": 3,
        "ahp_scores_saved": None,
        "emv_res": None,
        "emv_margin": 35.0,
        "emv_years": 5,
        "emv_alpha": 0.6,
        "emv_fin_saved": None,
        "emv_scen_saved": None,
    }
    for k, v in defaults.items():
        if k not in st.session_state:
            st.session_state[k] = v


init_state()


def highlight_winner_row(df, winner_name):
    """Highlight the winning alternative's row with a soft gold tint and bold text."""
    def _style_row(row):
        if row.name == winner_name:
            return ["background-color: rgba(232, 179, 74, 0.26); font-weight: 700;"] * len(row)
        return [""] * len(row)
    return df.style.apply(_style_row, axis=1)


def render_stepper(current_step):
    """Render a clickable top progress bar with checkmarks on completed steps."""
    steps = [
        ("welcome", "1. Welcome"),
        ("problem", "2. Problem"),
        ("method",  "3. Method"),
        ("ahp",     "4. AHP"),
        ("emv",     "5. EMV"),
        ("compare", "6. Compare"),
    ]
    # Filter steps based on chosen method
    choice = st.session_state.method_choice
    if current_step in ("ahp", "emv", "compare"):
        if choice == "Method 1: AHP":
            steps = [s for s in steps if s[0] not in ("emv", "compare")]
        elif choice == "Method 2: Uncertainty & EMV":
            steps = [s for s in steps if s[0] not in ("ahp", "compare")]

    current_idx = next((idx for idx, s in enumerate(steps) if s[0] == current_step), 0)
    problem_ready = bool(st.session_state.company.strip() and st.session_state.problem.strip())
    both_done = (st.session_state.ahp_res is not None and st.session_state.emv_res is not None)

    cols = st.columns(len(steps))
    for idx, (col, (key, label)) in enumerate(zip(cols, steps)):
        is_current = (key == current_step)
        is_done = (idx < current_idx)

        # Determine if this step can be jumped to directly
        if key in ("welcome", "problem") or is_done or is_current:
            can_click = True
        elif key in ("method", "ahp", "emv"):
            can_click = problem_ready
        elif key == "compare":
            can_click = both_done
        else:
            can_click = False

        btn_text = f"✓ {label}" if is_done else label
        btn_type = "primary" if is_current else "secondary"
        with col:
            if st.button(
                btn_text,
                key=f"nav_step_{key}",
                type=btn_type,
                disabled=not can_click,
                use_container_width=True,
            ):
                if not is_current:
                    st.session_state.step = key
                    st.rerun()


def reset_wizard():
    """Reset all session state to start a fresh decision analysis."""
    for key in list(st.session_state.keys()):
        del st.session_state[key]
    st.rerun()


# =====================================================================
# 3. STEP 1: WELCOME SCREEN
# =====================================================================
if st.session_state.step == "welcome":
    st.markdown(
        """
        <div class="dss-hero">
            <h1>Welcome to the Decision Support System (DSS) Platform</h1>
            <p>A structured, data-driven platform to evaluate complex business decisions using
            <strong>Analytic Hierarchy Process (AHP)</strong> and
            <strong>Decision Analysis under Uncertainty &amp; EMV</strong>.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    c1, c2, c3 = st.columns(3)
    with c1:
        st.markdown(
            """
            <div class="dss-card">
                <h4>1. Define Your Problem</h4>
                <p>Enter your organization name, business decision, and candidate alternatives.</p>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with c2:
        st.markdown(
            """
            <div class="dss-card">
                <h4>2. Apply DSS Techniques</h4>
                <p>Run <strong>AHP</strong>, <strong>Uncertainty &amp; EMV</strong>, or both step by step with instant visuals.</p>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with c3:
        st.markdown(
            """
            <div class="dss-card">
                <h4>3. Compare &amp; Decide</h4>
                <p>Understand why methods agree or differ and get clear, risk-aware recommendations.</p>
            </div>
            """,
            unsafe_allow_html=True,
        )

    st.write("")
    _, center_col, _ = st.columns([2, 1, 2])
    with center_col:
        if st.button("Get Started →", type="primary", use_container_width=True):
            st.session_state.step = "problem"
            st.rerun()


# =====================================================================
# 4. STEP 2: PROBLEM DEFINITION
# =====================================================================
elif st.session_state.step == "problem":
    render_stepper("problem")
    st.markdown(
        """
        <div class="dss-hero" style="padding: 1.4rem 1.8rem;">
            <h1>Step 2: Problem Definition</h1>
            <p>Tell us about your organization, the decision to solve, and the alternatives to evaluate.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    col_left, col_right = st.columns([1.2, 1])
    with col_left:
        company = st.text_input(
            "Company / Organization Name",
            value=st.session_state.company,
            placeholder="e.g. Delta Logistics",
        )
        problem = st.text_area(
            "Business Problem to Solve",
            value=st.session_state.problem,
            placeholder="e.g. Selecting the optimal warehouse location for 2027 expansion",
            height=110,
        )

    with col_right:
        n_alts = st.number_input(
            "Number of Alternatives (min 2)",
            min_value=2, max_value=10,
            value=len(st.session_state.alternatives),
            step=1,
        )
        alts = []
        for i in range(int(n_alts)):
            default_val = st.session_state.alternatives[i] if i < len(st.session_state.alternatives) else f"Option {i + 1}"
            alts.append(st.text_input(f"Alternative {i + 1} Name", value=default_val, key=f"wiz_alt_{i}").strip())

    st.divider()
    b1, _, b2 = st.columns([1, 3, 1.5])
    with b1:
        if st.button("← Back", type="secondary", use_container_width=True):
            st.session_state.step = "welcome"
            st.rerun()
    with b2:
        if st.button("Continue to Method Selection →", type="primary", use_container_width=True):
            if not company.strip() or not problem.strip():
                st.error("Please enter both the Company Name and Business Problem.")
            elif any(not a for a in alts):
                st.error("All alternative names must be non-empty.")
            elif len(set(alts)) != len(alts):
                st.error("Alternative names must be unique.")
            else:
                st.session_state.company = company.strip()
                st.session_state.problem = problem.strip()
                st.session_state.alternatives = alts
                # Reset downstream results if problem changed
                st.session_state.ahp_res = None
                st.session_state.emv_res = None
                st.session_state.step = "method"
                st.rerun()


# =====================================================================
# 5. STEP 3: TECHNIQUE SELECTION
# =====================================================================
elif st.session_state.step == "method":
    render_stepper("method")
    st.markdown(
        f"""
        <div class="dss-hero" style="padding: 1.4rem 1.8rem;">
            <h1>Step 3: Choose Your Decision Technique(s)</h1>
            <p><strong>{st.session_state.company}</strong> — {st.session_state.problem}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    method_cards = [
        (
            "Method 1: AHP",
            "Multi-Criteria",
            "Compare criteria in pairs on Saaty's 1–9 scale, verify consistency (CR &lt; 0.10), and rank alternatives using weighted scores.",
        ),
        (
            "Method 2: Uncertainty & EMV",
            "Risk &amp; Payoff",
            "Build a financial Payoff Table across demand scenarios and evaluate EMV, Maximax, Maximin, Laplace, Hurwicz, and Minimax Regret.",
        ),
        (
            "Both Methods & Compare",
            "Recommended",
            "Run Method 1 first, Method 2 second, then compare both outcomes with diagnostic explanations and final recommendations.",
        ),
    ]

    cols = st.columns(3)
    for col, (m_key, m_tag, m_desc) in zip(cols, method_cards):
        is_sel = (st.session_state.method_choice == m_key)
        border_style = f"2px solid {PRIMARY}" if is_sel else "1px solid rgba(29, 53, 87, 0.12)"
        bg_style = (
            f"linear-gradient(135deg, {SECONDARY_BG} 0%, rgba(232, 179, 74, 0.25) 100%)"
            if is_sel
            else f"linear-gradient(135deg, {SECONDARY_BG} 0%, #F5F1E8 100%)"
        )
        tag_cls = "dss-badge-ok" if is_sel else "dss-badge-warn"
        tag_text = f"✓ Selected · {m_tag}" if is_sel else m_tag
        with col:
            st.markdown(
                f"""
                <div style="background: {bg_style}; border: {border_style}; border-radius: 12px;
                            padding: 1.2rem 1.3rem; min-height: 175px; margin-bottom: 0.6rem;
                            animation: fadeSlideUp 0.5s ease-out;">
                    <span class="{tag_cls}" style="margin-bottom: 0.6rem;">{tag_text}</span>
                    <h4 style="margin: 0.4rem 0;">{m_key}</h4>
                    <p style="font-size: 0.92rem; opacity: 0.88; margin: 0;">{m_desc}</p>
                </div>
                """,
                unsafe_allow_html=True,
            )
            btn_label = "✓ Selected" if is_sel else f"Select {m_key.split(':')[0]}"
            if st.button(btn_label, key=f"sel_{m_key}", type="primary" if is_sel else "secondary", use_container_width=True):
                st.session_state.method_choice = m_key
                st.rerun()

    st.divider()
    b1, _, b2 = st.columns([1, 3, 1.5])
    with b1:
        if st.button("← Back", type="secondary", use_container_width=True):
            st.session_state.step = "problem"
            st.rerun()
    with b2:
        if st.button("Start Analysis →", type="primary", use_container_width=True):
            selected = st.session_state.method_choice
            st.session_state.step = "emv" if selected == "Method 2: Uncertainty & EMV" else "ahp"
            st.rerun()


# =====================================================================
# 6. STEP 4: METHOD 1 — AHP (INPUTS -> IMMEDIATE RESULTS)
# =====================================================================
elif st.session_state.step == "ahp":
    render_stepper("ahp")
    alternatives = st.session_state.alternatives
    st.markdown(
        f"""
        <div class="dss-hero" style="padding: 1.4rem 1.8rem;">
            <h1>Method 1: Analytic Hierarchy Process (AHP)</h1>
            <p><strong>{st.session_state.company}</strong> — Evaluating: {', '.join(alternatives)}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # ---- AHP Inputs ----
    with st.container():
        n_crit = st.number_input(
            "Number of Decision Criteria (2 to 10)",
            min_value=2, max_value=10,
            value=int(st.session_state.ahp_n_crit), step=1,
        )
        st.session_state.ahp_n_crit = int(n_crit)
        crit_cols = st.columns(int(n_crit))
        criteria = []
        for i in range(int(n_crit)):
            with crit_cols[i]:
                criteria.append(
                    st.text_input(f"Criterion {i + 1}", value=f"Criterion {i + 1}", key=f"ahp_c_{i}").strip()
                )

        if any(not c for c in criteria) or len(set(criteria)) != len(criteria):
            st.error("All criterion names must be non-empty and unique.")
            st.stop()

        st.markdown("#### Pairwise Comparisons (Saaty Scale 1–9)")
        st.caption("Select which criterion is more important in each pair and set its intensity (1 = Equal, 9 = Extreme).")

        judgments = {}
        pairs = [(i, j) for i in range(int(n_crit)) for j in range(i + 1, int(n_crit))]
        for row_start in range(0, len(pairs), 2):
            grid_cols = st.columns(2)
            for col_idx, (i, j) in enumerate(pairs[row_start:row_start + 2]):
                c1, c2 = criteria[i], criteria[j]
                with grid_cols[col_idx]:
                    st.markdown(f"**{c1}** vs **{c2}**")
                    pc_pref, pc_val = st.columns([1.1, 1])
                    with pc_pref:
                        pref = st.selectbox(
                            "Preference", options=["Equal (1)", c1, c2],
                            key=f"wiz_pref_{i}_{j}", label_visibility="collapsed",
                        )
                    with pc_val:
                        if pref == "Equal (1)":
                            judgments[(i, j)] = 1.0
                            st.caption("Saaty: 1 (Equal)")
                        else:
                            val = st.slider(
                                "Intensity", min_value=2, max_value=9, value=3,
                                key=f"wiz_val_{i}_{j}", label_visibility="collapsed",
                            )
                            judgments[(i, j)] = float(val) if pref == c1 else (1.0 / float(val))

        st.markdown("#### Alternative Performance Scores (1 = Worst, 5 = Best)")
        saved_s = st.session_state.ahp_scores_saved
        if saved_s is not None and list(saved_s.index) == alternatives and list(saved_s.columns) == criteria:
            default_scores = saved_s.copy()
        else:
            default_scores = pd.DataFrame({c: [3.0] * len(alternatives) for c in criteria}, index=alternatives)
            default_scores.index.name = "Alternative"
        scores_df = st.data_editor(default_scores, use_container_width=True, key="wiz_ahp_scores")

        if st.button("Calculate AHP Results →", type="primary"):
            if scores_df.isna().any().any() or (scores_df < 1).any().any() or (scores_df > 5).any().any():
                st.error("All scores must be numbers between 1 and 5.")
            else:
                st.session_state.ahp_scores_saved = scores_df.copy()
                payload = {
                    "locations_df": pd.DataFrame({"Alternative": alternatives}),
                    "ahp_mode": "1-level",
                    "flat_criteria": criteria,
                    "flat_judgments": judgments,
                    "scores": {alt: scores_df.loc[alt, criteria].tolist() for alt in alternatives},
                }
                st.session_state.ahp_payload = payload
                st.session_state.ahp_res = run_ahp(payload)
                st.toast(f"AHP Complete! Winner: {st.session_state.ahp_res['winner']}", icon="✅")

    # ---- Immediate AHP Results & Visuals ----
    if st.session_state.ahp_res is not None:
        res = st.session_state.ahp_res
        l1 = res["level1"]
        st.divider()
        st.markdown("### AHP Results & Visuals")

        k1, k2, k3, k4 = st.columns(4)
        k1.metric("Best Alternative (AHP)", res["winner"])
        k2.metric("Top Score (/500)", f"{res['ranking'].loc[res['winner'], 'Total (out of 500)']:.1f}")
        k3.metric("Consistency Ratio (CR)", f"{l1['cr']:.4f}")
        with k4:
            st.markdown("**Consistency Check**")
            if res["all_consistent"]:
                st.markdown('<span class="dss-badge-ok">CONSISTENT (CR &lt; 0.10)</span>', unsafe_allow_html=True)
            else:
                st.markdown('<span class="dss-badge-warn">REVISE (CR &ge; 0.10)</span>', unsafe_allow_html=True)

        v1, v2 = st.columns(2)
        with v1:
            w_df = pd.DataFrame({
                "Criterion": list(res["final_weights"].keys()),
                "Weight (%)": [v * 100 for v in res["final_weights"].values()],
            }).sort_values("Weight (%)", ascending=True)
            w_colors = [ACCENT] * max(0, len(w_df) - 1) + [PRIMARY]
            fig_w = go.Figure(go.Bar(
                x=w_df["Weight (%)"], y=w_df["Criterion"], orientation="h",
                text=w_df["Weight (%)"].round(1), textposition="outside",
                marker_color=w_colors,
            ))
            fig_w.update_layout(title="AHP Criteria Weights (%)", xaxis_title="Weight (%)", showlegend=False)
            st.plotly_chart(style_plotly(fig_w), use_container_width=True)

        with v2:
            r_df = res["ranking"].reset_index()
            fig_r = go.Figure(go.Bar(
                x=r_df["Total (out of 500)"], y=r_df["Alternative"], orientation="h",
                text=r_df["Total (out of 500)"].round(1), textposition="outside",
                marker_color=ranking_bar_colors(len(r_df)),
            ))
            fig_r.update_layout(
                title="AHP Ranking (out of 500)",
                xaxis_title="Score (/500)",
                yaxis=dict(autorange="reversed"),
                showlegend=False,
            )
            st.plotly_chart(style_plotly(fig_r), use_container_width=True)

        with st.expander("View Pairwise Matrix & Detailed Scoring Table"):
            st.dataframe(pd.DataFrame(l1["matrix"], index=l1["labels"], columns=l1["labels"]).style.format("{:.3f}"))
            st.markdown(f"**λ_max:** `{l1['lmax']:.4f}` | **CI:** `{l1['ci']:.4f}` | **CR:** `{l1['cr']:.4f}`")
            st.dataframe(
                highlight_winner_row(res["ranking"], res["winner"]).format(
                    "{:.1f}", subset=res["order"] + ["Total (out of 500)"]
                )
            )

        with st.expander("Sensitivity Analysis (What-If Weight Slider)"):
            top_c = max(res["final_weights"], key=res["final_weights"].get)
            orig_p = round(res["final_weights"][top_c] * 100, 1)
            new_p = st.slider(f"Shift weight of '{top_c}' (original: {orig_p}%)", 5.0, 85.0, float(orig_p), 1.0)
            rem = 100.0 - orig_p
            sens_w = {
                c: (new_p / 100.0 if c == top_c else ((w * 100.0) / rem) * ((100.0 - new_p) / 100.0) if rem > 0 else 0.0)
                for c, w in res["final_weights"].items()
            }
            sens_res = run_ahp(st.session_state.ahp_payload, custom_weights=sens_w)
            st.info(
                f"With **{top_c} = {new_p:.1f}%**, #1 is **{sens_res['winner']}** "
                f"({sens_res['ranking'].loc[sens_res['winner'], 'Total (out of 500)']:.1f}/500)."
            )

        top_c_name = max(res["final_weights"], key=res["final_weights"].get)
        st.markdown(
            f"""
            <div class="dss-winner-card">
                <strong>AHP Winner Spotlight:</strong> <strong>{res['winner']}</strong>
                leads with <strong>{res['ranking'].loc[res['winner'], 'Total (out of 500)']:.1f} / 500</strong>,
                driven primarily by <strong>{top_c_name}</strong> ({res['final_weights'][top_c_name]*100:.1f}%).
            </div>
            """,
            unsafe_allow_html=True,
        )

    st.divider()
    nav1, _, nav2, nav3 = st.columns([1, 2, 1.5, 1.5])
    with nav1:
        if st.button("← Back to Methods", type="secondary", use_container_width=True):
            st.session_state.step = "method"
            st.rerun()
    with nav2:
        if st.session_state.method_choice == "Both Methods & Compare" and st.session_state.ahp_res is not None:
            if st.button("Proceed to Method 2 (EMV) →", type="primary", use_container_width=True):
                st.session_state.step = "emv"
                st.rerun()
    with nav3:
        if st.button("Start New Decision", type="secondary", use_container_width=True):
            reset_wizard()


# =====================================================================
# 7. STEP 5: METHOD 2 — UNCERTAINTY & EMV (INPUTS -> IMMEDIATE RESULTS)
# =====================================================================
elif st.session_state.step == "emv":
    render_stepper("emv")
    alternatives = st.session_state.alternatives
    st.markdown(
        f"""
        <div class="dss-hero" style="padding: 1.4rem 1.8rem;">
            <h1>Method 2: Decision Analysis (Uncertainty &amp; EMV)</h1>
            <p><strong>{st.session_state.company}</strong> — Financial &amp; Scenario Evaluation</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    c1, c2, c3 = st.columns(3)
    with c1:
        margin = st.slider("Gross Margin %", 5.0, 90.0, float(st.session_state.emv_margin), 0.5)
    with c2:
        years = st.number_input("Project / Lease Horizon (Years)", min_value=1, max_value=30, value=int(st.session_state.emv_years), step=1)
    with c3:
        alpha = st.slider("Hurwicz Optimism Alpha (α)", 0.0, 1.0, float(st.session_state.emv_alpha), 0.05)

    ec1, ec2 = st.columns(2)
    with ec1:
        st.markdown("#### Financial Inputs per Alternative")
        saved_fin = st.session_state.emv_fin_saved
        if saved_fin is not None and list(saved_fin["Alternative"]) == alternatives:
            fin_df = saved_fin.copy()
        else:
            fin_df = pd.DataFrame({
                "Alternative": alternatives,
                "Revenue":     [1000.0] * len(alternatives),
                "Annual Cost": [200.0] * len(alternatives),
                "Setup Cost":  [500.0] * len(alternatives),
            })
        locations_df = st.data_editor(fin_df, hide_index=True, disabled=["Alternative"], use_container_width=True)

    with ec2:
        st.markdown("#### Demand Scenarios (Add/Edit Rows)")
        if st.session_state.emv_scen_saved is not None:
            scen_df = st.session_state.emv_scen_saved.copy()
        else:
            scen_df = pd.DataFrame({
                "State":       ["High", "Medium", "Low"],
                "Revenue %":   [120.0, 100.0, 70.0],
                "Probability": [0.3, 0.5, 0.2],
            })
        scenarios_df = st.data_editor(scen_df, num_rows="dynamic", hide_index=True, use_container_width=True)

    if st.button("Calculate Uncertainty & EMV Results →", type="primary"):
        try:
            st.session_state.emv_margin = margin
            st.session_state.emv_years = years
            st.session_state.emv_alpha = alpha
            st.session_state.emv_fin_saved = locations_df.copy()
            st.session_state.emv_scen_saved = scenarios_df.copy()
            st.session_state.emv_res = run_uncertainty_emv({
                "locations_df": locations_df,
                "scenarios_df": scenarios_df,
                "margin": margin,
                "years": years,
                "alpha": alpha,
            })
            st.toast(f"EMV Complete! Winner: {st.session_state.emv_res['winner']}", icon="✅")
        except ValueError as err:
            st.error(f"Input Validation Error: {err}")

    # ---- Immediate Uncertainty & EMV Results & Visuals ----
    if st.session_state.emv_res is not None:
        res = st.session_state.emv_res
        top = res["winner"]
        st.divider()
        st.markdown("### Uncertainty & EMV Results & Visuals")

        k1, k2, k3, k4 = st.columns(4)
        k1.metric("Best Alternative (EMV)", top)
        k2.metric("Highest EMV", f"{res['results'].loc[top, 'EMV']:,.1f}")
        k3.metric("Minimax Regret Winner", res["winners"]["Max Regret"])
        k4.metric("Maximin (Safe) Winner", res["winners"]["Maximin"])

        g1, g2 = st.columns(2)
        with g1:
            payoff_long = res["payoff"].reset_index().melt(
                id_vars="index", var_name="Scenario", value_name="Net Profit"
            ).rename(columns={"index": "Alternative"})
            fig_pay = px.bar(
                payoff_long, x="Alternative", y="Net Profit", color="Scenario",
                barmode="group", title="Payoff (Net Profit) by Scenario",
                color_discrete_sequence=[PRIMARY, ACCENT, TEXT, SECONDARY_BG],
            )
            st.plotly_chart(style_plotly(fig_pay), use_container_width=True)

        with g2:
            rank_df = res["ranking"].reset_index().rename(columns={"index": "Alternative"})
            fig_e = go.Figure(go.Bar(
                x=rank_df["EMV"], y=rank_df["Alternative"], orientation="h",
                text=rank_df["EMV"].round(1), textposition="outside",
                marker_color=ranking_bar_colors(len(rank_df)),
            ))
            fig_e.update_layout(
                title="Ranking by EMV",
                xaxis_title="Expected Monetary Value (EMV)",
                yaxis=dict(autorange="reversed"),
                showlegend=False,
            )
            st.plotly_chart(style_plotly(fig_e), use_container_width=True)

        t1, t2, t3 = st.tabs(["Payoff Table", "Regret Table", "All 6 Criteria & Winners"])
        with t1:
            st.dataframe(res["payoff"].style.format("{:,.1f}"), use_container_width=True)
        with t2:
            st.dataframe(res["regret"].style.format("{:,.1f}"), use_container_width=True)
        with t3:
            st.dataframe(res["results"].style.format("{:,.1f}"), use_container_width=True)
            st.table(res["winners"].rename("Best Alternative"))

        st.markdown(
            f"""
            <div class="dss-winner-card">
                <strong>EMV Winner Spotlight:</strong> Choose <strong>{top}</strong>
                with the highest Expected Monetary Value of <strong>{res['results'].loc[top, 'EMV']:,.1f}</strong>.
            </div>
            """,
            unsafe_allow_html=True,
        )
        if res["loss_states"]:
            st.warning(f"Financial Risk Alert: **{top}** incurs a loss in scenario(s): **{', '.join(res['loss_states'])}**.")

    st.divider()
    nav1, _, nav2, nav3 = st.columns([1, 2, 1.8, 1.5])
    with nav1:
        back_target = "ahp" if st.session_state.method_choice == "Both Methods & Compare" else "method"
        if st.button("← Back", type="secondary", use_container_width=True):
            st.session_state.step = back_target
            st.rerun()
    with nav2:
        if st.session_state.method_choice == "Both Methods & Compare" and st.session_state.emv_res is not None:
            if st.button("View Comparison & Recommendations →", type="primary", use_container_width=True):
                st.session_state.step = "compare"
                st.rerun()
    with nav3:
        if st.button("Start New Decision", type="secondary", use_container_width=True):
            reset_wizard()


# =====================================================================
# 8. STEP 6: COMPARISON & FINAL RECOMMENDATIONS
# =====================================================================
elif st.session_state.step == "compare":
    render_stepper("compare")
    st.markdown(
        f"""
        <div class="dss-hero" style="padding: 1.4rem 1.8rem;">
            <h1>Comparison &amp; Final DSS Recommendations</h1>
            <p><strong>{st.session_state.company}</strong> — {st.session_state.problem}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    comp = compare_techniques(st.session_state.ahp_res, st.session_state.emv_res)

    c1, c2, c3 = st.columns(3)
    c1.metric("Method 1 Winner (AHP)", comp["ahp_winner"])
    c2.metric("Method 2 Winner (EMV)", comp["emv_winner"])
    c3.metric("Methods Agreement", "AGREE" if comp["agreed"] else "DISAGREE")

    st.markdown("#### Side-by-Side Comparison Table")
    st.dataframe(
        highlight_winner_row(comp["comparison_table"], comp["ahp_winner"]).format("{:,.1f}"),
        use_container_width=True,
    )

    # Normalized relative charts: Grouped Bar + Executive Radar Chart
    comp_df = comp["comparison_table"].reset_index().rename(columns={"Alternative": "Alternative"})
    max_emv = comp_df["EMV (Profit)"].abs().max()
    comp_df["AHP (% of max)"] = (comp_df["AHP Score (/500)"] / comp_df["AHP Score (/500)"].max()) * 100.0
    comp_df["EMV (% of max)"] = (comp_df["EMV (Profit)"] / max_emv) * 100.0 if max_emv > 0 else 0.0

    vc1, vc2 = st.columns(2)
    with vc1:
        fig_cmp = go.Figure(data=[
            go.Bar(name="AHP Score (Relative %)", x=comp_df["Alternative"], y=comp_df["AHP (% of max)"], marker_color=PRIMARY),
            go.Bar(name="EMV Profit (Relative %)", x=comp_df["Alternative"], y=comp_df["EMV (% of max)"], marker_color=ACCENT),
        ])
        fig_cmp.update_layout(barmode="group", title="Relative Performance: AHP vs. EMV (%)")
        st.plotly_chart(style_plotly(fig_cmp), use_container_width=True)

    with vc2:
        # Multi-metric Radar Chart using Palette A colors
        radar_cats = ["AHP Score", "EMV", "Maximax", "Maximin"]
        radar_cols = ["AHP Score (/500)", "EMV (Profit)", "Maximax", "Maximin"]
        fig_rad = go.Figure()
        rad_colors = [PRIMARY, ACCENT, TEXT]
        for idx, row in comp_df.iterrows():
            vals = []
            for col in radar_cols:
                c_min, c_max = comp_df[col].min(), comp_df[col].max()
                norm_v = ((row[col] - c_min) / (c_max - c_min) * 80.0 + 20.0) if c_max > c_min else 60.0
                vals.append(norm_v)
            fig_rad.add_trace(go.Scatterpolar(
                r=vals + [vals[0]],
                theta=radar_cats + [radar_cats[0]],
                fill="toself",
                name=row["Alternative"],
                line_color=rad_colors[idx % len(rad_colors)],
                opacity=0.65,
            ))
        fig_rad.update_layout(
            polar=dict(bgcolor=SECONDARY_BG, radialaxis=dict(visible=True, range=[0, 100])),
            title="Multi-Metric Decision Profile (Radar)",
        )
        st.plotly_chart(style_plotly(fig_rad), use_container_width=True)

    st.markdown("#### Why Do the Two Methods Agree or Differ?")
    st.markdown(f'<div class="dss-card">{"<br>".join(comp["reasons"])}</div>', unsafe_allow_html=True)

    st.markdown("#### Final Actionable Recommendations")
    for rec in comp["recommendations"]:
        if rec.startswith("WARNING") or rec.startswith("Financial Risk") or rec.startswith("Sensitivity"):
            st.warning(rec)
        else:
            st.success(rec)

    # Build downloadable Executive Summary Markdown report
    ahp_w_lines = "\n".join(f"- **{k}**: {v*100:.1f}%" for k, v in st.session_state.ahp_res["final_weights"].items())
    reason_lines = "\n".join(f"- {r}" for r in comp["reasons"])
    rec_lines = "\n".join(f"- {r}" for r in comp["recommendations"])
    exec_report = (
        f"# DSS Executive Report — {st.session_state.company}\n\n"
        f"**Business Problem:** {st.session_state.problem}\n\n"
        f"**Alternatives:** {', '.join(st.session_state.alternatives)}\n\n"
        f"## 1. Method Winners\n"
        f"- **AHP Winner:** {comp['ahp_winner']}\n"
        f"- **EMV Winner:** {comp['emv_winner']}\n"
        f"- **Agreement:** {'AGREE' if comp['agreed'] else 'DISAGREE'}\n\n"
        f"## 2. AHP Criteria Weights\n{ahp_w_lines}\n\n"
        f"## 3. Why Methods Agree or Differ\n{reason_lines}\n\n"
        f"## 4. Final Recommendations\n{rec_lines}\n"
    )

    dl1, dl2, _ = st.columns([1.4, 1.6, 2])
    with dl1:
        st.download_button(
            "Download Comparison (CSV)",
            data=comp["comparison_table"].to_csv(),
            file_name="dss_comparison_results.csv",
            mime="text/csv",
            use_container_width=True,
        )
    with dl2:
        st.download_button(
            "Download Executive Report (.md)",
            data=exec_report,
            file_name="dss_executive_report.md",
            mime="text/markdown",
            use_container_width=True,
        )

    st.divider()
    b1, _, b2 = st.columns([1, 3, 1.5])
    with b1:
        if st.button("← Back to EMV", type="secondary", use_container_width=True):
            st.session_state.step = "emv"
            st.rerun()
    with b2:
        if st.button("Start New Decision", type="primary", use_container_width=True):
            reset_wizard()
