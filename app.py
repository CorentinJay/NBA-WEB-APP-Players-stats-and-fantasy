import base64
import os
from pathlib import Path

import streamlit as st
import pandas as pd
from datetime import datetime, date, timedelta
import pytz
import plotly.graph_objects as go

from quiz import render_quiz_page

# ─────────────────────────────────────────────
# CONFIG & CONSTANTS
# ─────────────────────────────────────────────

st.set_page_config(
    page_title="NBA Stats Fantasy",
    page_icon="🏀",
    layout="wide",
    initial_sidebar_state="expanded"
)

NBA_BLUE  = "#1D428A"
NBA_RED   = "#C8102E"
NBA_WHITE = "#FFFFFF"

ALL_STAR_START = date(2027, 2, 19)
ALL_STAR_END   = date(2027, 2, 21)

PAGES = ["🏠 Home", "👤 Players", "⚔️ Player VS", "🏟️ Team Stats", "🏥 Injuries", "🔮 Fantasy Predictions"]
QUIZ_PAGE = "🧠 QUIZZ NBA"   # separate "Game" section in the sidebar

# Sidebar menu groups (the name is only for readability: groups are separated by spacing)
NAV_GROUPS = [
    (None,      ["🏠 Home"]),
    ("Stats",   ["👤 Players", "⚔️ Player VS", "🏟️ Team Stats", "🏥 Injuries"]),
    ("Fantasy", ["🔮 Fantasy Predictions"]),
    ("Game",    [QUIZ_PAGE]),
]

# ─────────────────────────────────────────────
# IMAGES
# ─────────────────────────────────────────────

APP_DIR = Path(__file__).parent
MIME_TYPES = {".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png",
              ".webp": "image/webp", ".avif": "image/avif"}

@st.cache_data
def _encode_image(path: str, mtime: float) -> str:
    """Cached per file version (mtime): replacing an image refreshes it without restarting."""
    p = Path(path)
    mime = MIME_TYPES.get(p.suffix.lower(), "image/jpeg")
    return f"data:{mime};base64,{base64.b64encode(p.read_bytes()).decode()}"

def image_data_uri(filename: str) -> str | None:
    """Embed a local image as a base64 data URI (CSS cannot read local files directly)."""
    path = APP_DIR / filename
    if not path.exists():
        return None
    return _encode_image(str(path), path.stat().st_mtime)

SIDEBAR_IMG = image_data_uri("ban_left.jpg")
HOME_HEADER_IMG = image_data_uri("head_home.avif")

# Sidebar: image + blue overlay to keep the white text readable (plain blue if image missing)
SIDEBAR_BG = (
    f"background-image: linear-gradient(rgba(29, 66, 138, 0.80), rgba(29, 66, 138, 0.80)), url('{SIDEBAR_IMG}');"
    " background-size: cover; background-position: center;"
    if SIDEBAR_IMG else ""
)

# ─────────────────────────────────────────────
# STYLING
# ─────────────────────────────────────────────

st.markdown(f"""
<style>
    [data-testid="stSidebar"] {{ background-color: {NBA_BLUE}; {SIDEBAR_BG} }}
    .home-header {{
        background-color: {NBA_BLUE};
        background-size: cover; background-position: center;
        border-radius: 12px; padding: 48px 32px; margin-bottom: 8px;
    }}
    .home-header h1 {{ color: {NBA_WHITE} !important; margin: 0; padding: 0; font-size: 2.8rem;
                       text-shadow: 0 2px 8px rgba(0, 0, 0, 0.6); }}
    .home-header p  {{ color: {NBA_WHITE}; margin: 8px 0 0 0; font-size: 1.25rem; font-weight: 600;
                       text-shadow: 0 2px 6px rgba(0, 0, 0, 0.6); }}
    [data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p {{ color: {NBA_WHITE}; }}
    h1 {{ color: {NBA_BLUE}; }}
    h2, h3 {{ color: {NBA_RED}; }}
    [data-testid="stMetricValue"] {{ color: {NBA_BLUE}; }}
    [data-testid="stDataFrame"] {{ border: 2px solid {NBA_BLUE}; }}
    .stButton > button {{
        background-color: {NBA_RED}; color: {NBA_WHITE};
        border: none; padding: 15px 25px;
        font-weight: bold; border-radius: 10px;
        cursor: pointer; width: 100%;
    }}
    .stButton > button:hover {{ background-color: {NBA_BLUE}; color: {NBA_WHITE}; }}

    /* ── Sidebar navigation: real buttons ── */
    [data-testid="stSidebar"] [data-testid="stVerticalBlock"] {{ gap: 0.6rem; }}
    .sb-brand {{
        color: {NBA_WHITE}; text-align: center; font-size: 1.7rem; font-weight: 800;
        padding: 4px 0 16px 0; margin-bottom: 8px !important;
        border-bottom: 1px solid rgba(255, 255, 255, 0.25);
    }}
    .sb-brand span {{
        display: block; font-size: 0.8rem; font-weight: 500;
        opacity: 0.75; letter-spacing: 0.05em; margin-top: 2px;
    }}
    /* Extra space before each group (Stats, Fantasy, Quiz) — set on the button itself */
    [data-testid="stSidebar"] .st-key-nav_1,
    [data-testid="stSidebar"] .st-key-nav_5,
    [data-testid="stSidebar"] .st-key-nav_quiz {{ margin-top: 18px; }}

    [data-testid="stSidebar"] .stButton button {{
        width: 100%; min-height: 48px; padding: 10px 16px;
        border-radius: 12px; justify-content: flex-start; text-align: left;
        font-weight: 600; cursor: pointer;
        transition: background-color .15s, box-shadow .15s, transform .15s;
    }}
    [data-testid="stSidebar"] .stButton button > div {{ justify-content: flex-start; }}
    /* Label inherits the button color (otherwise the sidebar "p = white" rule wins) */
    [data-testid="stSidebar"] .stButton button p {{
        font-size: 1rem; color: inherit !important; margin: 0; line-height: 1.4;
    }}
    /* Inactive button: frosted, bordered, slight shadow */
    [data-testid="stSidebar"] .stButton button:is([kind="secondary"], [data-testid="stBaseButton-secondary"]) {{
        background-color: rgba(255, 255, 255, 0.12); color: {NBA_WHITE};
        border: 1px solid rgba(255, 255, 255, 0.35);
        box-shadow: 0 2px 6px rgba(0, 0, 0, 0.25);
    }}
    [data-testid="stSidebar"] .stButton button:is([kind="secondary"], [data-testid="stBaseButton-secondary"]):hover {{
        background-color: rgba(255, 255, 255, 0.25); color: {NBA_WHITE};
        border-color: {NBA_WHITE};
        box-shadow: 0 4px 12px rgba(0, 0, 0, 0.35); transform: translateY(-1px);
    }}
    [data-testid="stSidebar"] .stButton button:active {{ transform: translateY(1px); }}
    /* Active button: solid white, blue text, red marker on the left */
    [data-testid="stSidebar"] .stButton button:is([kind="primary"], [data-testid="stBaseButton-primary"]),
    [data-testid="stSidebar"] .stButton button:is([kind="primary"], [data-testid="stBaseButton-primary"]):hover {{
        background-color: {NBA_WHITE} !important; color: {NBA_BLUE} !important;
        border: 1px solid {NBA_WHITE};
        box-shadow: inset 6px 0 0 {NBA_RED}, 0 4px 12px rgba(0, 0, 0, 0.35);
        transform: none;
    }}
    /* Quiz: red button when not active */
    [data-testid="stSidebar"] .st-key-nav_quiz button:is([kind="secondary"], [data-testid="stBaseButton-secondary"]) {{
        background-color: {NBA_RED}; border: 1px solid rgba(255, 255, 255, 0.7);
    }}
    [data-testid="stSidebar"] .st-key-nav_quiz button:is([kind="secondary"], [data-testid="stBaseButton-secondary"]):hover {{
        background-color: #a50d26; border-color: {NBA_WHITE};
    }}
    .sb-footer {{
        color: rgba(255, 255, 255, 0.8); text-align: center; font-size: 0.85rem;
        margin-top: 28px; padding-top: 14px; border-top: 1px solid rgba(255, 255, 255, 0.25);
    }}
    .sb-footer a {{ color: {NBA_WHITE} !important; font-weight: 600; }}

    .stTabs [data-baseweb="tab-list"] {{ gap: 8px; }}
    .stTabs [data-baseweb="tab"] {{
        background-color: {NBA_WHITE}; color: {NBA_BLUE};
        border-radius: 4px 4px 0 0; padding: 10px 20px; font-weight: bold;
    }}
    .stTabs [aria-selected="true"] {{ background-color: {NBA_BLUE}; color: {NBA_WHITE}; }}
</style>
""", unsafe_allow_html=True)

# ─────────────────────────────────────────────
# SESSION STATE
# ─────────────────────────────────────────────

if "page" not in st.session_state:
    st.session_state.page = "🏠 Home"

def go_to(target: str):
    """Single navigation entry point (sidebar menu, home shortcuts)."""
    st.session_state.page = target
    if target != QUIZ_PAGE:
        st.session_state.pop("quiz", None)  # leaving the quiz cancels the current game

# ─────────────────────────────────────────────
# SIDEBAR
# ─────────────────────────────────────────────

with st.sidebar:
    st.markdown(
        "<div class='sb-brand'>🏀 NBA Stats<span>Stats · Fantasy · Quiz</span></div>",
        unsafe_allow_html=True,
    )

    # One real button per page; groups are separated by spacing (see CSS)
    for _, pages in NAV_GROUPS:
        for page in pages:
            st.button(
                page,
                key="nav_quiz" if page == QUIZ_PAGE else f"nav_{PAGES.index(page)}",
                type="primary" if st.session_state.page == page else "secondary",
                use_container_width=True,
                on_click=go_to,
                args=(page,),
            )

    st.markdown(
        "<div class='sb-footer'>Created by <b>Corentin Jay</b><br>"
        "<a href='https://github.com/CorentinJay' target='_blank'>GitHub ↗</a></div>",
        unsafe_allow_html=True,
    )

# ─────────────────────────────────────────────
# DATA LOADING
# ─────────────────────────────────────────────

@st.cache_data(ttl=3600)
def load_parquet(path: str) -> pd.DataFrame:
    return pd.read_parquet(path)

def load_reg_season()         : return load_parquet("stats_clean_reg_season.parquet")
def load_post_season()        : return load_parquet("stats_clean_post_season.parquet")
def load_career()             : return load_parquet("stats_clean_career.parquet")
def load_player_info()        : return load_parquet("players_info.parquet")
def load_season_schedule()    : return load_parquet("season_schedule.parquet")
def load_injury_list()        : return load_parquet("injury_list.parquet")
def load_fantasy_predictions(): return load_parquet("fantasy_daily_predictions.parquet")
def load_team_reg_season()    : return load_parquet("stats_team_reg_season.parquet")

TEAM_POST_SEASON_FILE = "stats_team_post_season.parquet"

def load_team_post_season() -> pd.DataFrame:
    """Empty DataFrame when the post season file does not exist yet."""
    if not os.path.exists(TEAM_POST_SEASON_FILE):
        return pd.DataFrame()
    return load_parquet(TEAM_POST_SEASON_FILE)

# ─────────────────────────────────────────────
# HELPERS
# ─────────────────────────────────────────────

def get_paris_now() -> datetime:
    return datetime.now(pytz.timezone("Europe/Paris"))

def parse_et_to_paris(statut: str, game_date: date):
    try:
        time_str = statut.replace(" ET", "").strip().upper()
        dt_et = datetime.strptime(f"{game_date.strftime('%Y-%m-%d')} {time_str}", "%Y-%m-%d %I:%M %p")
        dt_et = pytz.timezone("US/Eastern").localize(dt_et)
        return dt_et.astimezone(pytz.timezone("Europe/Paris"))
    except Exception:
        return None

def get_today_games() -> pd.DataFrame:
    today = get_paris_now().date()
    if ALL_STAR_START <= today <= ALL_STAR_END:
        return pd.DataFrame()
    try:
        df = load_season_schedule()

        # Normalise la colonne Date sans ambiguïté de format
        df["Date"] = pd.to_datetime(df["Date"], dayfirst=False, utc=False, errors="coerce")
        
        # Retire la timezone si présente pour éviter les décalages
        if df["Date"].dt.tz is not None:
            df["Date"] = df["Date"].dt.tz_localize(None)

        df["Heure_paris"] = df.apply(
            lambda r: parse_et_to_paris(r["Statut"], r["Date"].date()), axis=1
        )

        today_games = df[df["Date"].dt.date == today].copy()
        return today_games.sort_values("Heure_paris")
    except Exception as e:
        st.error(f"❌ Error loading schedule: {e}")
        return pd.DataFrame()

def format_game_display(row) -> str:
    time_str = row["Heure_paris"].strftime("%H:%M") if pd.notna(row.get("Heure_paris")) else "TBD"
    return f"{time_str} — {row['Equipe_Exterieur']} @ {row['Equipe_Domicile']} — {row['Arena']}"

def render_dataframe_with_filters(df: pd.DataFrame, key_prefix: str, height: int = 600):
    """Render a filterable dataframe — filters on PLAYER / TEAM columns."""
    filter_cols = [c for c in df.columns if "PLAYER" in c.upper() or "TEAM" in c.upper()]
    filtered = df.copy()
    if filter_cols:
        cols = st.columns(len(filter_cols))
        for idx, col in enumerate(filter_cols):
            with cols[idx]:
                choice = st.selectbox(col, ["All"] + sorted(df[col].dropna().unique().tolist()), key=f"{key_prefix}_{col}")
            if choice != "All":
                filtered = filtered[filtered[col] == choice]
    st.dataframe(filtered, use_container_width=True, height=height, hide_index=True)

def format_date_columns(df: pd.DataFrame) -> pd.DataFrame:
    """Format date-like columns as YYYY-MM-DD (drops the '00:00:00' time part)."""
    df = df.copy()
    for col in df.columns:
        if pd.api.types.is_datetime64_any_dtype(df[col]):
            df[col] = df[col].dt.strftime("%Y-%m-%d")
        elif pd.api.types.is_object_dtype(df[col]) or pd.api.types.is_string_dtype(df[col]):
            try:
                parsed = pd.to_datetime(df[col], errors="coerce", format="mixed")
                if parsed.notna().sum() > len(df) * 0.5:
                    # Keeps the original text when a value is not a date (e.g. "Out for season")
                    df[col] = parsed.dt.strftime("%Y-%m-%d").where(parsed.notna(), df[col])
            except Exception:
                pass
    return df

def reg_season_qualify(df: pd.DataFrame) -> pd.DataFrame:
    """Keep only players with GP >= 72 % of the season maximum GP."""
    if "GP" not in df.columns:
        return df
    threshold = df["GP"].max() * 0.72
    return df[df["GP"] >= threshold]

def render_season_leaders(df: pd.DataFrame, qualify: bool = False, min_total_min: int = None):
    """Display top-5 leaders for PTS / REB / AST / STL / BLK."""
    STATS = {"PTS": "🏀 Points", "REB": "🔄 Rebounds", "AST": "🎯 Assists", "STL": "🖐️ Steals", "BLK": "🚫 Blocks"}
    source = reg_season_qualify(df) if qualify else df
    if min_total_min is not None and "TOTAL MIN" in source.columns:
        source = source[source["TOTAL MIN"] >= min_total_min]
    player_col = next((c for c in df.columns if "PLAYER" in c.upper() and "ID" not in c.upper()), None)
    cols = st.columns(5)
    for idx, (stat, label) in enumerate(STATS.items()):
        with cols[idx]:
            st.markdown(f"**{label}**")
            if stat in source.columns and player_col:
                top5 = source.nlargest(5, stat)[[player_col, stat]].reset_index(drop=True)
                st.dataframe(top5, use_container_width=True, height=220, hide_index=True)
            else:
                st.warning(f"{stat} not found")

def render_team_leaders(df: pd.DataFrame):
    """Display top-5 teams for PTS / OPP_PTS / FG_PCT / REB / BLK."""
    # (column, label, ascending) — OPP_PTS: fewer points allowed is better
    STATS = [
        ("PTS",     "🏀 Points",            False),
        ("OPP_PTS", "🛡️ Fewest Pts Allowed", True),
        ("FG_PCT",  "🎯 FG %",              False),
        ("REB",     "🔄 Rebounds",          False),
        ("BLK",     "🚫 Blocks",            False),
    ]
    team_col = "TEAM_NAME" if "TEAM_NAME" in df.columns else next(
        (c for c in df.columns if "TEAM" in c.upper()), None)
    cols = st.columns(len(STATS))
    for idx, (stat, label, ascending) in enumerate(STATS):
        with cols[idx]:
            st.markdown(f"**{label}**")
            if stat in df.columns and team_col:
                top5 = (df.sort_values(stat, ascending=ascending)
                          .head(5)[[team_col, stat]]
                          .reset_index(drop=True))
                if stat.endswith("_PCT"):
                    top5[stat] = (top5[stat] * 100).round(1)
                    top5 = top5.rename(columns={stat: stat.replace("_PCT", " %")})
                st.dataframe(top5, use_container_width=True, height=220, hide_index=True)
            else:
                st.warning(f"{stat} not found")

def find_col(df: pd.DataFrame, *keywords, exclude=()):
    """First column whose name contains all keywords (case-insensitive)."""
    for c in df.columns:
        name = c.upper()
        if all(k.upper() in name for k in keywords) and not any(e.upper() in name for e in exclude):
            return c
    return None

def render_best_picks(df: pd.DataFrame):
    """Top-5 TTFL and top-5 SORARE predictions side by side."""
    player_col = find_col(df, "PLAYER", exclude=("ID",))
    team_col = find_col(df, "TEAM", exclude=("ID",))
    cols = st.columns(2)
    for col, game, label in [(cols[0], "TTFL", "🏆 Top 5 TTFL"), (cols[1], "SORARE", "⭐ Top 5 SORARE")]:
        with col:
            st.markdown(f"**{label}**")
            # Prediction column: e.g. TTFL_predict; fallback on any column containing the game name
            pred_col = find_col(df, game, "PRED") or find_col(df, game, exclude=("L10", "ROLLING", "MEAN"))
            if pred_col is None or player_col is None:
                st.warning(f"{game} predictions not found")
                continue
            show = [c for c in (player_col, team_col, pred_col) if c]
            top5 = df.nlargest(5, pred_col)[show].reset_index(drop=True)
            top5[pred_col] = top5[pred_col].round(1)
            st.dataframe(top5, use_container_width=True, height=220, hide_index=True)

def create_radar_chart(
    values1, values2, categories, title,
    name1, name2, is_percentage=False
) -> go.Figure:
    if is_percentage:
        max_range = 100
        tick_vals  = [0, 20, 40, 60, 80, 100]
        suffix     = "%"
    else:
        max_val = max(values1 + values2) if (values1 + values2) else 1
        if   max_val <= 3:  max_range, tick_vals = 3.5,  [i * 0.7   for i in range(6)]
        elif max_val <= 10: max_range, tick_vals = 12,   [i * 2     for i in range(7)]
        elif max_val <= 20: max_range, tick_vals = 25,   [i * 5     for i in range(6)]
        elif max_val <= 30: max_range, tick_vals = 35,   [i * 7     for i in range(6)]
        else:               max_range = int((max_val / 10 + 1.5)) * 10; tick_vals = [i * max_range / 5 for i in range(6)]
        suffix = ""

    fig = go.Figure()
    for vals, name, color, rgba in [
        (values1, name1, NBA_BLUE, "rgba(29, 66, 138, 0.25)"),
        (values2, name2, NBA_RED,  "rgba(200, 16, 46, 0.25)"),
    ]:
        fig.add_trace(go.Scatterpolar(
            r=vals, theta=categories, fill="toself", name=name,
            line=dict(color=color, width=3), fillcolor=rgba,
            hovertemplate="%{theta}: %{r:.1f}" + suffix + "<extra></extra>"
        ))

    fig.update_layout(
        polar=dict(
            radialaxis=dict(
                visible=True, range=[0, max_range],
                tickvals=tick_vals, tickfont=dict(size=11, color="#888"),
                gridcolor="rgba(255,255,255,0.2)"
            ),
            angularaxis=dict(
                tickfont=dict(size=13, color="white", family="Arial Black"),
                gridcolor="rgba(255,255,255,0.2)"
            ),
            bgcolor="rgba(0,0,0,0)"
        ),
        title=dict(text=title, font=dict(size=16, color=NBA_BLUE, family="Arial Black"), x=0.5, xanchor="center"),
        legend=dict(orientation="h", yanchor="bottom", y=-0.12, xanchor="center", x=0.5, font=dict(size=12)),
        height=450,
        showlegend=True,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        margin=dict(t=70, b=60, l=50, r=50)
    )
    return fig

# ─────────────────────────────────────────────
# PAGE — HOME
# ─────────────────────────────────────────────

if st.session_state.page == "🏠 Home":
    now = get_paris_now()
    # Loaded once: drives both the calendar and the fantasy picks (empty during the All-Star break)
    today_games = get_today_games()
    # Header banner: image + dark overlay for readability (plain blue if image missing)
    header_bg = (
        f"background-image: linear-gradient(rgba(0, 0, 0, 0.45), rgba(0, 0, 0, 0.45)), url('{HOME_HEADER_IMG}');"
        if HOME_HEADER_IMG else ""
    )
    st.markdown(
        f"<div class='home-header' style=\"{header_bg}\">"
        f"<h1>🏀 NBA Stats Fantasy</h1>"
        f"<p>📅 {now.strftime('%A, %B %d, %Y')}</p>"
        f"</div>",
        unsafe_allow_html=True
    )
    st.markdown("---")

    # ── Today's games ──
    st.markdown("### 🏀 Today's Games")
    if ALL_STAR_START <= now.date() <= ALL_STAR_END:
        next_date = ALL_STAR_END + timedelta(days=1)
        st.info(f"🌟 ALL STAR GAME IN LOS ANGELES — Next game on {next_date.strftime('%b %d')}.")
    else:
        if not today_games.empty:
            for _, game in today_games.iterrows():
                st.markdown(
                    f"<div style='background:{NBA_WHITE};border:1px solid {NBA_BLUE};border-radius:5px;"
                    f"padding:8px;margin:5px 0;text-align:center;'>"
                    f"<p style='color:{NBA_BLUE};margin:0;font-size:14px;'>{format_game_display(game)}</p></div>",
                    unsafe_allow_html=True
                )
        else:
            st.info("No games scheduled for today.")

    st.markdown("---")

    # ── Regular season leaders ──
    st.markdown("### 📊 Regular Season Leaders")
    try:
        render_season_leaders(load_reg_season(), qualify=False)
    except Exception as e:
        st.error(f"❌ Error loading regular season stats: {e}")

    st.markdown("---")

    # ── Post season leaders ──
    st.markdown("### 🏆 Post Season Leaders")
    try:
        df_post = load_post_season()
        if df_post.empty:
            st.info("🕐 Post season has not started yet.")
        else:
            render_season_leaders(df_post, qualify=False, min_total_min=150)
    except Exception as e:
        st.error(f"❌ Error loading post season stats: {e}")

    st.markdown("---")

    # ── Team leaders ──
    st.markdown("### 🏟️ Team Leaders (regular season, per game)")
    try:
        render_team_leaders(load_team_reg_season())
    except Exception as e:
        st.error(f"❌ Error loading team stats: {e}")

    st.markdown("---")

    # ── Today's best picks ──
    # No games today → no picks, same message as the calendar
    if today_games.empty:
        st.markdown("### 🔮 Today's Best Picks")
        st.info("No games scheduled for today.")
    else:
        # Deadline = first game of the day (Paris time)
        deadline = ""
        if "Heure_paris" in today_games.columns:
            first_time = today_games["Heure_paris"].dropna().min()
            if pd.notna(first_time):
                deadline = f" (deadline {first_time.strftime('%H:%M')})"
        st.markdown(f"### 🔮 Today's Best Picks{deadline}")
        try:
            df_pred = load_fantasy_predictions()
            if df_pred.empty:
                st.info("No predictions available for today.")
            else:
                render_best_picks(df_pred)
        except Exception as e:
            st.error(f"❌ Error loading fantasy predictions: {e}")

    st.markdown("---")

    # ── Navigation shortcuts ──
    st.markdown("### Navigation")
    col1, col2, col3, col4, col5 = st.columns(5)
    shortcuts = [
        (col1, "👤 Players",            "Season, career and player info"),
        (col2, "⚔️ Player VS",          "Compare two players side by side"),
        (col3, "🏟️ Team Stats",         "Regular season and post season team stats"),
        (col4, "🏥 Injuries",           "Latest injury report"),
        (col5, "🔮 Fantasy Predictions","Today's TTFL and Sorare predictions"),
    ]
    for col, target, subtitle in shortcuts:
        with col:
            st.button(target, help=subtitle, use_container_width=True, on_click=go_to, args=(target,))

# ─────────────────────────────────────────────
# PAGE — PLAYERS
# ─────────────────────────────────────────────

elif st.session_state.page == "👤 Players":
    st.title("👤 Player Statistics")
    tab_season, tab_career, tab_info = st.tabs(["📊 Season Stats", "📈 Career Stats", "ℹ️ Players Info"])

    # ── Season Stats ──
    with tab_season:
        st.subheader("📊 Regular Season Statistics")
        try:
            render_dataframe_with_filters(load_reg_season(), key_prefix="reg")
        except Exception as e:
            st.error(f"❌ Error loading regular season stats: {e}")

        st.markdown("---")
        st.subheader("🏆 Post Season Statistics")
        try:
            df_post = load_post_season()
            if df_post.empty:
                st.info("🕐 Post season has not started yet.")
            else:
                render_dataframe_with_filters(df_post, key_prefix="post")
        except Exception as e:
            st.error(f"❌ Error loading post season stats: {e}")

        st.markdown("---")
        st.caption("📊 **Data Source:** NBA Official Stats API | Updated daily")

    # ── Career Stats ──
    with tab_career:
        st.subheader("📈 Career Statistics")
        try:
            render_dataframe_with_filters(load_career(), key_prefix="career")
        except Exception as e:
            st.error(f"❌ Error loading career stats: {e}")
        st.markdown("---")
        st.caption("📈 **Data Source:** NBA Official Stats API | Complete career statistics")

    # ── Players Info ──
    with tab_info:
        st.subheader("ℹ️ Player Information")
        try:
            df_info = format_date_columns(load_player_info())
            render_dataframe_with_filters(df_info, key_prefix="info")
        except Exception as e:
            st.error(f"❌ Error loading player info: {e}")
        st.markdown("---")
        st.caption("ℹ️ **Data Source:** NBA Official Stats API | Player information")

# ─────────────────────────────────────────────
# PAGE — PLAYER VS
# ─────────────────────────────────────────────

elif st.session_state.page == "⚔️ Player VS":
    st.title("⚔️ Player Comparison (regular season)")

    try:
        df_season = load_reg_season()
        player_col = next((c for c in df_season.columns if "PLAYER" in c.upper() and "ID" not in c.upper()), None)

        if player_col is None:
            st.error("❌ Unable to find player names column.")
        else:
            players = sorted(df_season[player_col].dropna().unique().tolist())

            col1, col2 = st.columns(2)
            with col1:
                st.markdown(f"<h3 style='color:{NBA_BLUE};text-align:center;'>Player 1</h3>", unsafe_allow_html=True)
                player1 = st.selectbox("Player 1", players, key="player1", label_visibility="collapsed")
            with col2:
                st.markdown(f"<h3 style='color:{NBA_RED};text-align:center;'>Player 2</h3>", unsafe_allow_html=True)
                player2 = st.selectbox("Player 2", players, key="player2", label_visibility="collapsed")

            p1 = df_season[df_season[player_col] == player1].iloc[0]
            p2 = df_season[df_season[player_col] == player2].iloc[0]

            def extract_stats(stat_names):
                """Extract raw counting stats (no scaling needed)."""
                vals1, vals2, labels = [], [], []
                for stat in stat_names:
                    if stat in df_season.columns:
                        vals1.append(float(p1[stat]) if pd.notna(p1[stat]) else 0.0)
                        vals2.append(float(p2[stat]) if pd.notna(p2[stat]) else 0.0)
                        labels.append(stat)
                return vals1, vals2, labels

            def extract_pct_stats(mapping):
                """Extract percentage stats, converting 0-1 values to 0-100."""
                vals1, vals2, labels = [], [], []
                for display, candidates in mapping:
                    for candidate in candidates:
                        if candidate in df_season.columns:
                            v1 = float(p1[candidate]) if pd.notna(p1[candidate]) else 0.0
                            v2 = float(p2[candidate]) if pd.notna(p2[candidate]) else 0.0
                            if 0 < v1 <= 1: v1 *= 100
                            if 0 < v2 <= 1: v2 *= 100
                            vals1.append(v1); vals2.append(v2); labels.append(display)
                            break
                return vals1, vals2, labels

            # Graph 1 — Global stats
            glb1, glb2, glb_labels = extract_stats(["PTS", "REB", "AST"])

            # Graph 2 — Offensive stats (mix of counting + percentages)
            off_pct_mapping = [
                ("FT PCT",  ["FT PCT",  "FT%"]),
                ("FG PCT",  ["FG PCT",  "FG%"]),
                ("FG3 PCT", ["FG3 PCT", "FG3%", "3P%"]),
                ("eFG PCT", ["eFG PCT", "EFG%", "eFG%"]),
            ]
            off1, off2, off_labels = extract_pct_stats(off_pct_mapping)

            # Graph 3 — Defensive stats
            def1, def2, def_labels = extract_stats(["DREB", "STL", "BLK", "PF"])

            st.markdown("---")
            c1, c2, c3 = st.columns(3)
            charts = [
                (c1, glb1, glb2, glb_labels, "🌐 Global Stats",      False),
                (c2, off1, off2, off_labels, "⚔️ Offensive Stats",   True),
                (c3, def1, def2, def_labels, "🛡️ Defensive Stats",   False),
            ]
            for col, v1, v2, labels, title, pct in charts:
                with col:
                    if labels:
                        st.plotly_chart(create_radar_chart(v1, v2, labels, title, player1, player2, pct), use_container_width=True)
                    else:
                        st.warning(f"{title} not available.")

            st.markdown("---")
            st.subheader("📋 Detailed Comparison")

            all_labels = glb_labels + off_labels + def_labels
            all_v1     = glb1 + off1 + def1
            all_v2     = glb2 + off2 + def2

            df_cmp = pd.DataFrame({"Stat": all_labels, player1: all_v1, player2: all_v2})
            df_cmp["Difference"] = df_cmp[player2] - df_cmp[player1]
            df_cmp["Winner"] = df_cmp.apply(
                lambda r: player1 if r[player1] > r[player2] else (player2 if r[player2] > r[player1] else "Equal"),
                axis=1
            )
            st.dataframe(df_cmp, use_container_width=True, hide_index=True)

    except Exception as e:
        st.error(f"❌ Error loading player data: {e}")

# ─────────────────────────────────────────────
# PAGE — TEAM STATS
# ─────────────────────────────────────────────

elif st.session_state.page == "🏟️ Team Stats":
    st.title("🏟️ Team Statistics")

    st.subheader("📊 Regular Season Statistics")
    try:
        # 30 teams: tall enough to show every row without scrolling
        st.dataframe(load_team_reg_season(), use_container_width=True, height=1100, hide_index=True)
    except Exception as e:
        st.error(f"❌ Error loading regular season team stats: {e}")

    st.markdown("---")
    st.subheader("🏆 Post Season Statistics")
    try:
        df_team_post = load_team_post_season()
        if df_team_post.empty:
            st.info("🕐 Post season has not started yet.")
        else:
            st.dataframe(df_team_post, use_container_width=True, height=600, hide_index=True)
    except Exception as e:
        st.error(f"❌ Error loading post season team stats: {e}")

    st.markdown("---")
    st.caption("📊 **Data Source:** NBA Official Stats API | Per-game averages, percentages from season totals | Updated daily")

# ─────────────────────────────────────────────
# PAGE — INJURIES
# ─────────────────────────────────────────────

elif st.session_state.page == "🏥 Injuries":
    st.title("🏥 Injury List")
    try:
        render_dataframe_with_filters(format_date_columns(load_injury_list()), key_prefix="injury")
        st.markdown("---")
        st.caption("🏥 **Data Source:** ESPN injury report | Updated daily")
    except Exception as e:
        st.error(f"❌ Error loading injury data: {e}")

# ─────────────────────────────────────────────
# PAGE — FANTASY PREDICTIONS
# ─────────────────────────────────────────────

elif st.session_state.page == "🔮 Fantasy Predictions":
    st.title("🔮 Fantasy Predictions")

    today_games = get_today_games()
    if today_games.empty:
        # No games today → no predictions, same message as the calendar
        st.info("No games scheduled for today.")
    else:
        if "Heure_paris" in today_games.columns:
            first_time = today_games["Heure_paris"].dropna().min()
            if pd.notna(first_time):
                st.markdown(f"### ⏰ Deadline: {first_time.strftime('%H:%M')} (first game of the day)")

        try:
            render_dataframe_with_filters(load_fantasy_predictions(), key_prefix="fantasy")
            st.markdown("---")
            st.caption("🔮 **Data Source:** Prediction model based on NBA statistics | Generated daily")
        except Exception as e:
            st.error(f"❌ Error loading fantasy predictions: {e}")

# ─────────────────────────────────────────────
# PAGE — QUIZZ NBA
# ─────────────────────────────────────────────

elif st.session_state.page == QUIZ_PAGE:
    render_quiz_page()