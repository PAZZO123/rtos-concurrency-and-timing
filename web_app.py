"""Serve the three interactive web pages through Streamlit, looking exactly as they do on their own.

Run:   streamlit run web_app.py
Open:  http://localhost:8501/            -> list of the three projects
       http://localhost:8501/race        -> 3.1 Race conditions and synchronization
       http://localhost:8501/deadlock    -> 3.2 Producer-consumer deadlock
       http://localhost:8501/latency     -> 3.3 Interrupt latency

Each page is the project's own web/index.html, shown unchanged and full-window: Streamlit's
header, menu and margins are hidden, so it looks and behaves the same as opening the file
directly. The pages show a live model of each problem (it runs in the browser) next to the
numbers measured by the Python code in each project's code/ folder.
"""
from pathlib import Path

import streamlit as st

ROOT = Path(__file__).resolve().parent
PROJECTS = [  # (url path, title, folder)
    ("race", "3.1 Race conditions and synchronization", "race-conditions-and-synchronization"),
    ("deadlock", "3.2 Producer-consumer deadlock", "producer-consumer-deadlock"),
    ("latency", "3.3 Interrupt latency", "interrupt-latency"),
]

st.set_page_config(page_title="RTOS concurrency and timing", layout="wide",
                   initial_sidebar_state="collapsed")

# Hide everything that belongs to Streamlit, and let the page fill the whole window.
st.markdown("""
<style>
  header[data-testid="stHeader"], [data-testid="stToolbar"], [data-testid="stDecoration"],
  [data-testid="stStatusWidget"], [data-testid="stSidebar"], [data-testid="stSidebarCollapsedControl"],
  [data-testid="stSkillsNudge"], [data-testid="stSkillsNudgeAnchor"],
  footer, #MainMenu { display: none !important; }
  html, body, .stApp, [data-testid="stAppViewContainer"], [data-testid="stMain"] { overflow: hidden !important; }
  .block-container, [data-testid="stMainBlockContainer"] { padding: 0 !important; max-width: 100% !important; }
  [data-testid="stVerticalBlock"] { gap: 0 !important; }
  iframe { position: fixed; inset: 0; width: 100vw !important; height: 100vh !important; border: 0; }
</style>
""", unsafe_allow_html=True)


def show(folder):
    def render():
        # the project's own page file, embedded unchanged (our own trusted file)
        st.iframe(ROOT / folder / "web" / "index.html", height=800)
    return render


def home():
    # drawn directly in the app (not in a frame) so the links can open the project pages
    links = "".join(f'<a class="card" href="/{path}" target="_self">{title}</a>' for path, title, _ in PROJECTS)
    st.markdown(f"""
      <style>
        .home {{ position:fixed; inset:0; overflow:auto; background:#12313f; color:#fff; padding:56px 64px;
                 font-family:Overpass,"Segoe UI",Arial,sans-serif; }}
        .home h1 {{ font-size:44px; margin:0 0 10px; color:#fff; padding:0; }}
        .home p {{ font-size:18px; margin:0 0 32px; color:#d7e3ea; }}
        .home a.card {{ display:block; max-width:560px; margin:0 0 16px; padding:20px 24px; border-radius:14px;
                        background:#183b4b; color:#fff !important; text-decoration:none; font-size:22px;
                        font-weight:700; border:1px solid #24505f; }}
        .home a.card:hover {{ background:#f0469b; border-color:#f0469b; }}
      </style>
      <div class="home">
        <h1>RTOS concurrency and timing</h1>
        <p>CE80763 Real-Time Systems · Group 2 · choose a project</p>
        {links}
      </div>""", unsafe_allow_html=True)


pages = [st.Page(home, title="Projects", url_path="home", default=True)]
pages += [st.Page(show(folder), title=title, url_path=path) for path, title, folder in PROJECTS]
st.navigation(pages, position="hidden").run()
