"""
Shared visual theme for all Podsite screens.

Importing `apply_theme()` once at the top of any Streamlit screen guarantees the
same palette, spacing, typography and component styling everywhere — so app.py
(OpenAI) and app_oss.py (open-source) always look like the same product.
"""

import streamlit as st

# Single source of truth for the palette. Change a value here and every screen updates.
COLORS = {
    "bg": "#0b0f19",
    "surface": "#141a29",
    "surface_alt": "#1b2233",
    "border": "#26304a",
    "text": "#f4f6fb",
    "text_muted": "#8b95ad",
    "accent": "#7c5cff",
    "accent_alt": "#22d3ee",
    "speaker_1": "#ec4899",
    "speaker_2": "#22d3ee",
    "speaker_3": "#fbbf24",
    "success": "#34d399",
    "warning": "#fbbf24",
    "danger": "#f87171",
}


def apply_theme():
    """Inject the shared CSS. Call once near the top of every screen's main()."""
    st.markdown(
        f"""
        <style>
            .stApp {{
                background: radial-gradient(circle at top left, #161d30 0%, {COLORS['bg']} 55%);
            }}

            /* Typography */
            h1, h2, h3, h4, .main-header {{
                color: {COLORS['text']} !important;
                font-weight: 700 !important;
                letter-spacing: -0.01em;
            }}
            p, span, label, .stMarkdown {{
                color: {COLORS['text']};
            }}

            /* Hero header used on every screen */
            .ps-hero {{
                text-align: center;
                padding: 28px 16px 22px 16px;
                margin-bottom: 18px;
                border-radius: 16px;
                background: linear-gradient(135deg, rgba(124,92,255,0.18), rgba(34,211,238,0.10));
                border: 1px solid {COLORS['border']};
            }}
            .ps-hero h1 {{
                font-size: 30px;
                margin: 0 0 6px 0;
                background: linear-gradient(90deg, {COLORS['accent']}, {COLORS['accent_alt']});
                -webkit-background-clip: text;
                -webkit-text-fill-color: transparent;
            }}
            .ps-hero p {{
                color: {COLORS['text_muted']};
                font-size: 15px;
                margin: 0;
            }}
            .ps-badge {{
                display: inline-block;
                margin-top: 10px;
                padding: 3px 12px;
                font-size: 11px;
                font-weight: 600;
                letter-spacing: 0.04em;
                text-transform: uppercase;
                border-radius: 999px;
                color: {COLORS['accent_alt']};
                background: rgba(34,211,238,0.10);
                border: 1px solid rgba(34,211,238,0.30);
            }}

            /* Section header used to introduce each panel/tab */
            .ps-section-title {{
                font-size: 18px;
                font-weight: 700;
                color: {COLORS['text']};
                margin: 4px 0 2px 0;
            }}
            .ps-section-sub {{
                font-size: 13px;
                color: {COLORS['text_muted']};
                margin-bottom: 14px;
            }}

            /* Generic card, reused by sources, scripts, empty-states */
            .ps-card {{
                background: {COLORS['surface']};
                border: 1px solid {COLORS['border']};
                border-radius: 12px;
                padding: 14px 16px;
                margin: 8px 0;
            }}

            .source-item {{
                background: {COLORS['surface']};
                border: 1px solid {COLORS['border']};
                border-radius: 10px;
                padding: 12px 14px;
                margin: 8px 0;
                border-left: 3px solid {COLORS['accent']};
            }}
            .source-title {{
                font-weight: 600;
                color: {COLORS['text']};
                margin-bottom: 4px;
            }}
            .source-meta {{
                font-size: 12px;
                color: {COLORS['text_muted']};
            }}
            .source-tag {{
                display: inline-block;
                font-size: 10px;
                font-weight: 700;
                letter-spacing: 0.03em;
                text-transform: uppercase;
                padding: 2px 8px;
                border-radius: 999px;
                margin-right: 6px;
                background: rgba(124,92,255,0.15);
                color: #c4b5fd;
            }}

            .script-segment {{
                background: {COLORS['surface_alt']};
                border-radius: 10px;
                padding: 14px 16px;
                margin: 10px 0;
                border: 1px solid {COLORS['border']};
            }}
            .speaker-1 {{ border-left: 3px solid {COLORS['speaker_1']}; }}
            .speaker-2 {{ border-left: 3px solid {COLORS['speaker_2']}; }}
            .speaker-3 {{ border-left: 3px solid {COLORS['speaker_3']}; }}

            .source-count {{
                background: {COLORS['surface_alt']};
                border: 1px solid {COLORS['border']};
                color: {COLORS['text']};
                border-radius: 999px;
                padding: 4px 12px;
                font-size: 12px;
                font-weight: 600;
            }}

            .ps-empty {{
                text-align: center;
                padding: 36px 16px;
                color: {COLORS['text_muted']};
                background: {COLORS['surface']};
                border: 1px dashed {COLORS['border']};
                border-radius: 12px;
            }}

            /* Buttons */
            .stButton > button {{
                background: linear-gradient(90deg, {COLORS['accent']}, #6366f1);
                color: white;
                border-radius: 8px;
                border: none;
                padding: 8px 22px;
                font-weight: 600;
                transition: transform 0.05s ease-in-out, opacity 0.15s ease-in-out;
            }}
            .stButton > button:hover {{
                opacity: 0.92;
                transform: translateY(-1px);
            }}

            /* Inputs */
            .stTextInput > div > div > input,
            .stTextArea textarea,
            .stSelectbox > div > div {{
                background: {COLORS['surface']} !important;
                border: 1px solid {COLORS['border']} !important;
                color: {COLORS['text']} !important;
                border-radius: 8px !important;
            }}

            /* Tabs */
            .stTabs [data-baseweb="tab-list"] {{
                gap: 6px;
                border-bottom: 1px solid {COLORS['border']};
            }}
            .stTabs [data-baseweb="tab"] {{
                border-radius: 8px 8px 0 0;
                color: {COLORS['text_muted']};
                font-weight: 600;
                padding: 8px 16px;
            }}
            .stTabs [aria-selected="true"] {{
                color: {COLORS['text']} !important;
                background: {COLORS['surface']};
                border-bottom: 2px solid {COLORS['accent']} !important;
            }}

            /* Sidebar */
            section[data-testid="stSidebar"] {{
                background: {COLORS['surface']};
                border-right: 1px solid {COLORS['border']};
            }}

            .ps-footer {{
                text-align: center;
                color: {COLORS['text_muted']};
                font-size: 12px;
                padding: 14px 0 4px 0;
            }}
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_hero(title: str, subtitle: str, badge: str | None = None):
    """Shared hero banner so every screen opens with the same visual anchor."""
    badge_html = f'<div class="ps-badge">{badge}</div>' if badge else ""
    st.markdown(
        f"""
        <div class="ps-hero">
            <h1>{title}</h1>
            <p>{subtitle}</p>
            {badge_html}
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_section_title(title: str, subtitle: str = ""):
    sub_html = f'<div class="ps-section-sub">{subtitle}</div>' if subtitle else ""
    st.markdown(
        f'<div class="ps-section-title">{title}</div>{sub_html}',
        unsafe_allow_html=True,
    )


def render_empty_state(title: str, subtitle: str = ""):
    st.markdown(
        f"""
        <div class="ps-empty">
            <p style="font-weight:600; color:#f4f6fb; margin-bottom:4px;">{title}</p>
            <p style="font-size:13px; margin:0;">{subtitle}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_footer(text: str):
    st.markdown(f'<div class="ps-footer">{text}</div>', unsafe_allow_html=True)
