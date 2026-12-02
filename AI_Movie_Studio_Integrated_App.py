import streamlit as st
import time
import json
import hmac
import hashlib
import base64
import re
import requests
from google import genai

# ============================================================
# AI MOVIE STUDIO — INTEGRATED APP
# Preserves Google Login, Gemini Secrets and Cloudflare Workers.
# ============================================================

st.set_page_config(
    page_title="AI Movie Studio",
    page_icon="🎬",
    layout="wide",
    initial_sidebar_state="expanded",
)

# -------------------- AUTH --------------------

if not st.user.is_logged_in:
    st.markdown("""
    <style>
    .stApp {background:#080E1D;}
    .login-wrap {text-align:center;padding-top:90px;}
    .login-wrap h1 {color:#F3C66A;font-size:38px;}
    .login-wrap p {color:#C5CAD5;}
    </style>
    <div class="login-wrap">
      <div style="font-size:65px;">🎬</div>
      <h1>AI MOVIE STUDIO</h1>
      <p>Create Your Own Cinematic Universe</p>
      <p>Sign in to continue to your movie studio.</p>
    </div>
    """, unsafe_allow_html=True)
    c1, c2, c3 = st.columns([1, 2, 1])
    with c2:
        if st.button("🔐 Continue with Google", type="primary", use_container_width=True):
            st.login()
    st.stop()

# -------------------- CLOUDflare CONNECTION --------------------

def create_cloudflare_token():
    secret = st.secrets["cloudflare"]["app_auth_secret"]
    payload = {
        "sub": st.user.sub,
        "email": st.user.email,
        "iat": int(time.time()),
        "exp": int(time.time()) + 900,
    }
    header = {"alg": "HS256", "typ": "JWT"}

    def encode_part(data):
        raw = json.dumps(data, separators=(",", ":")).encode("utf-8")
        return base64.urlsafe_b64encode(raw).decode().rstrip("=")

    encoded_header = encode_part(header)
    encoded_payload = encode_part(payload)
    message = encoded_header + "." + encoded_payload
    signature = hmac.new(
        secret.encode("utf-8"),
        message.encode("utf-8"),
        hashlib.sha256,
    ).digest()
    encoded_signature = base64.urlsafe_b64encode(signature).decode().rstrip("=")
    return message + "." + encoded_signature


def cloudflare_request(endpoint, method="GET", data=None):
    try:
        token = create_cloudflare_token()
        worker_url = st.secrets["cloudflare"]["worker_url"].rstrip("/")
        response = requests.request(
            method=method,
            url=worker_url + endpoint,
            headers={
                "Authorization": f"Bearer {token}",
                "Content-Type": "application/json",
            },
            json=data,
            timeout=30,
        )
        response.raise_for_status()
        return response.json()
    except Exception as error:
        return {"success": False, "error": str(error)}


def storage_request(method="GET", data=None):
    try:
        token = create_cloudflare_token()
        worker_url = st.secrets["cloudflare"]["storage_worker_url"].rstrip("/")
        response = requests.request(
            method=method,
            url=worker_url + "/api/project",
            headers={
                "Authorization": f"Bearer {token}",
                "Content-Type": "application/json",
            },
            json=data,
            timeout=30,
        )
        response.raise_for_status()
        return response.json()
    except Exception as error:
        return {"success": False, "error": str(error)}


# -------------------- GEMINI --------------------

try:
    client = genai.Client(api_key=st.secrets["GEMINI_API_KEY"])
except Exception:
    client = None

MODEL_NAME = "gemini-3.1-flash-lite"


def generate(prompt):
    if client is None:
        st.error("Gemini API Secret missing. Add GEMINI_API_KEY in Streamlit Secrets.")
        return None

    for attempt in range(3):
        try:
            response = client.models.generate_content(
                model=MODEL_NAME,
                contents=prompt,
            )
            if response.text:
                return response.text
            st.error("AI returned an empty response.")
            return None
        except Exception as error:
            message = str(error).upper()
            temporary = any(
                code in message
                for code in (
                    "503", "UNAVAILABLE", "500", "INTERNAL",
                    "504", "DEADLINE_EXCEEDED",
                )
            )
            if temporary and attempt < 2:
                wait = 2 ** (attempt + 1)
                st.warning(f"Google server busy. Retrying in {wait} seconds...")
                time.sleep(wait)
            else:
                st.error(f"Gemini API Error: {error}")
                return None
    st.error("Google AI server is still unavailable. Please try again later.")
    return None


# -------------------- SESSION STATE --------------------

DEFAULTS = {
    "studio_view": "dashboard",
    "studio_selected_tool": "Story Generator",
    "studio_category": "Movies",
    "studio_duration": "10 Minutes",
    "studio_aspect_ratio": "16:9 Landscape",
    "studio_dialogue_language": "English",
    "studio_custom_category": "",
    "movie_title": "THE LAST SUNRISE",
    "movie_title_input": "THE LAST SUNRISE",
    "story": "",
    "characters": "",
    "scenes": [],
    "scene_number": 0,
    "movie_context": "",
    "movie_ideas": [],
    "selected_movie_idea": "",
    "story_idea_input": "",
    "generated_script": "",
    "generated_world": "",
    "generated_asset": "",
    "saved_project_loaded": False,
    "project_id": "",
    "project_genre": "Adventure",
    "project_environment": "Multiple Locations",
    "project_scene_length": "10 seconds",
    "project_visual_style": "Realistic Hollywood Cinematic",
    "project_hero": "",
    "project_villain": "",
    "project_extra": "",
    "character_lock": True,
    "photorealism": True,
    "sparse_dialogue": True,
}
for key, value in DEFAULTS.items():
    if key not in st.session_state:
        st.session_state[key] = value

# Load the user's current saved project once. The current storage endpoint
# is a single active-project record per authenticated user.
if not st.session_state.saved_project_loaded:
    loaded = storage_request("GET")
    if loaded.get("success"):
        saved = loaded.get("project")
        if isinstance(saved, dict):
            for key, value in saved.items():
                if key in DEFAULTS or key in st.session_state:
                    st.session_state[key] = value
            # Restore new dashboard settings if stored in project payload.
            st.session_state.studio_category = saved.get(
                "studio_category", st.session_state.studio_category
            )
            st.session_state.studio_duration = saved.get(
                "studio_duration", st.session_state.studio_duration
            )
            st.session_state.studio_aspect_ratio = saved.get(
                "studio_aspect_ratio", st.session_state.studio_aspect_ratio
            )
            st.session_state.studio_dialogue_language = saved.get(
                "studio_dialogue_language",
                saved.get("dialogue_language", "English"),
            )
    else:
        st.sidebar.warning(
            "Cloud project could not be loaded: "
            + str(loaded.get("error", loaded))
        )
    st.session_state.saved_project_loaded = True


def project_payload():
    return {
        "movie_title": st.session_state.movie_title,
        "story": st.session_state.story,
        "characters": st.session_state.characters,
        "scenes": st.session_state.scenes,
        "scene_number": st.session_state.scene_number,
        "movie_context": st.session_state.movie_context,
        "movie_ideas": st.session_state.movie_ideas,
        "selected_movie_idea": st.session_state.selected_movie_idea,
        "story_idea_input": st.session_state.story_idea_input,
        "aspect_ratio": "9:16" if st.session_state.studio_aspect_ratio.startswith("9:16") else "16:9",
        "dialogue_language": st.session_state.studio_dialogue_language,
        "studio_category": st.session_state.studio_category,
        "studio_duration": st.session_state.studio_duration,
        "studio_aspect_ratio": st.session_state.studio_aspect_ratio,
        "generated_script": st.session_state.generated_script,
        "generated_world": st.session_state.generated_world,
        "generated_asset": st.session_state.generated_asset,
        "project_genre": st.session_state.project_genre,
        "project_environment": st.session_state.project_environment,
        "project_scene_length": st.session_state.project_scene_length,
        "project_visual_style": st.session_state.project_visual_style,
        "project_hero": st.session_state.project_hero,
        "project_villain": st.session_state.project_villain,
        "project_extra": st.session_state.project_extra,
    }


def save_project(show_message=False):
    result = storage_request(
        method="POST",
        data={
            "project_data": project_payload(),
            "email": st.user.email,
        },
    )
    if result.get("success"):
        if show_message:
            st.success("Project saved securely to Cloudflare.")
        return True
    st.error("Cloudflare save failed: " + str(result.get("error", result)))
    return False


def go(view, tool=None):
    st.session_state.studio_view = view
    if tool:
        st.session_state.studio_selected_tool = tool
    st.rerun()


def duration_seconds(value):
    match = re.search(r"(\d+)\s*(second|seconds|sec|minute|minutes|min)", str(value).lower())
    if not match:
        return 600
    amount = int(match.group(1))
    unit = match.group(2)
    return amount if unit.startswith("sec") else amount * 60


# -------------------- VISUAL THEME --------------------

st.markdown("""
<style>
.stApp {
  background: radial-gradient(ellipse at top left,#172747 0%,transparent 45%),
              linear-gradient(135deg,#080E1D 0%,#0B1428 55%,#101B32 100%);
  color:#F4F5F8;
}
[data-testid="stSidebar"] {
  background:linear-gradient(180deg,#101C36,#080F20);
  border-right:1px solid #293D62;
}
.block-container {max-width:1250px;padding-top:1.5rem;padding-bottom:3rem;}
h1,h2,h3,h4 {color:#F3C66A !important;}
p,label {color:#D7DFEC;}
div.stButton>button,div.stDownloadButton>button {
  background:linear-gradient(135deg,#F3C66A,#C89535);
  color:#101827 !important;border:1px solid #F5D58A;
  border-radius:10px;min-height:43px;font-weight:700;
}
div.stButton>button:hover,div.stDownloadButton>button:hover {
  background:linear-gradient(135deg,#FFE19A,#E0AC4B);
  color:#080E1D !important;
}
div[data-testid="stVerticalBlockBorderWrapper"] {
  background:rgba(20,35,61,.72);
  border:1px solid rgba(243,198,106,.22);border-radius:14px;
}
.stTextInput input,.stTextArea textarea,
.stSelectbox div[data-baseweb="select"]>div {
  background:#132541 !important;color:white !important;
}
hr {border-color:rgba(243,198,106,.2);}
</style>
""", unsafe_allow_html=True)


def header():
    st.markdown("""
    <div style="padding:20px 8px;text-align:center">
      <div style="font-size:12px;letter-spacing:5px;color:#D6AD58;font-weight:700">
        YOUR CREATIVE WORKSPACE
      </div>
      <h1 style="font-size:clamp(30px,5vw,46px);margin:8px 0">🎬 AI MOVIE STUDIO</h1>
      <p style="color:#B8C4D6">Imagine. Create. Direct. Bring Your Stories to Life.</p>
    </div>
    """, unsafe_allow_html=True)


# -------------------- SIDEBAR --------------------

with st.sidebar:
    st.markdown("## ⚙️ AI SETTINGS")
    st.caption(f"Model: {MODEL_NAME}")
    st.caption(f"Signed in: {st.user.email}")
    st.checkbox("Character Consistency Lock", key="character_lock")
    st.checkbox("Hollywood Photorealism", key="photorealism")
    st.checkbox("Sparse Natural Dialogue", key="sparse_dialogue")
    st.divider()
    if st.button("🔗 TEST CLOUDFLARE CONNECTION", use_container_width=True):
        result = cloudflare_request("/api/me")
        if result.get("success"):
            st.success("Cloudflare connected.")
        else:
            st.error(str(result.get("error", result)))
    if st.button("🚪 LOG OUT", use_container_width=True):
        st.logout()


# -------------------- PROMPT RULES --------------------

CHARACTER_LOCK_RULES = """
STRICT CHARACTER BIBLE ENFORCEMENT:
The complete Character Bible is the permanent source of truth.
Preserve exact age, face, skin tone, eyes, hair, height, body structure,
clothing, footwear, accessories, weapons, scars, tattoos and unique identifiers.
Never redesign, age, de-age, duplicate or mix characters.
Do not invent permanent details that are not established.
Temporary dirt, wetness, damage and injuries must follow story continuity.
Include only characters who actually appear in the scene.
Every scene must work independently; do not write 'same as previous scene'.
"""

def dialogue_rule():
    if st.session_state.studio_dialogue_language == "English":
        return "All character dialogue must be in English."
    return (
        "All character dialogue must be in Roman Urdu using English letters only. "
        "Never use Urdu script. Keep narration, scene descriptions, camera directions "
        "and visual details in professional English."
    )


def build_scene_prompt(scene_number, previous_scene=None):
    previous_text = ""
    if previous_scene:
        previous_text = f"""
PREVIOUS SCENE FINAL OUTPUT:
{previous_scene}

CONTINUITY:
Start from the exact previous final frame. Preserve screen geography, positions,
body direction, movement, costumes, props, injuries and lighting. Continue naturally.
Do not repeat events, teleport, create unexplained time jumps or reset positions.
"""
    return f"""
PROJECT CONTEXT:
{st.session_state.movie_context}

COMPLETE STORY:
{st.session_state.story}

CHARACTER BIBLE:
{st.session_state.characters or "No character bible exists yet. Use only established story details."}

{CHARACTER_LOCK_RULES}
{previous_text}

GENERATE SCENE {scene_number} ONLY.
Duration: {st.session_state.project_scene_length}
Aspect ratio: {"9:16 portrait" if st.session_state.studio_aspect_ratio.startswith("9:16") else "16:9 widescreen"}.

Create a professional live-action Hollywood cinematic video prompt.
Include scene title, location, atmosphere, exact visible character descriptions,
screen geography, body direction, camera position/angle/lens, camera movement,
second-by-second action progression, natural physical movement, purposeful dialogue,
sound atmosphere where useful, and exact final frame for continuity.
No direct camera eye contact unless story requires it. Avoid plastic skin,
cartoon styling, unexplained teleportation, duplicated characters and repetitive shots.
Dialogue language: {dialogue_rule()}
Return only the complete scene prompt.
"""


# ============================================================
# VIEW: DASHBOARD
# ============================================================

if st.session_state.studio_view == "dashboard":
    header()
    st.markdown("---")
    st.markdown("### ✨ Your Studio")
    c1, c2 = st.columns(2)
    with c1:
        with st.container(border=True):
            st.markdown("### 🎬 Create New Project")
            st.caption("Set up a new movie, short film or creative production.")
            if st.button("＋ CREATE PROJECT", key="dash_create", use_container_width=True):
                go("create")
    with c2:
        with st.container(border=True):
            st.markdown("### 📁 My Projects")
            st.caption("Open the currently saved Cloudflare project.")
            if st.button("OPEN MY PROJECT", key="dash_projects", use_container_width=True):
                go("projects")
    c3, c4 = st.columns(2)
    with c3:
        with st.container(border=True):
            st.markdown("### ▶ Continue Working")
            st.caption("Continue from your saved story, character bible or latest scene.")
            if st.button("CONTINUE", key="dash_continue", use_container_width=True):
                if st.session_state.story and st.session_state.scene_number > 0:
                    go("workspace", "Scene Generator")
                elif st.session_state.story and not st.session_state.characters:
                    go("workspace", "Character Bible")
                elif st.session_state.story:
                    go("workspace", "Story Generator")
                else:
                    go("workspace", "Story Generator")
    with c4:
        with st.container(border=True):
            st.markdown("### 💡 AI Idea Studio")
            st.caption("Generate original ideas for your next project.")
            if st.button("EXPLORE IDEAS", key="dash_ideas", use_container_width=True):
                go("workspace", "AI Idea Studio")

    st.markdown("---")
    st.markdown("### 🎥 Creative Tools")
    tool_items = [
        ("📖 Story Generator", "Create a complete original story."),
        ("📝 Script Generator", "Turn a story into a screenplay."),
        ("👤 Character Bible", "Design locked character identities."),
        ("🌍 Location & World Builder", "Build cinematic worlds and locations."),
        ("🧰 Object & Asset Generator", "Design props, vehicles and story assets."),
        ("🎞️ Scene Generator", "Generate connected scenes one at a time."),
        ("🖼️ Thumbnail Studio", "Open your separate thumbnail page."),
    ]
    for i in range(0, len(tool_items), 2):
        cols = st.columns(2)
        for j, col in enumerate(cols):
            if i + j >= len(tool_items):
                continue
            tool, desc = tool_items[i + j]
            with col:
                with st.container(border=True):
                    st.markdown(f"#### {tool}")
                    st.caption(desc)
                    if st.button("OPEN TOOL", key=f"open_tool_{i+j}", use_container_width=True):
                        if tool == "🖼️ Thumbnail Studio":
                            st.session_state.studio_view = "thumbnail"
                            st.rerun()
                        go("workspace", tool.replace("📖 ", "").replace("📝 ", "").replace("👤 ", "").replace("🌍 ", "").replace("🧰 ", "").replace("🎞️ ", "").replace("🖼️ ", ""))
    st.markdown("---")
    st.markdown("### 📂 Current Project")
    if st.session_state.movie_title and (st.session_state.story or st.session_state.movie_context):
        st.write(f"**{st.session_state.movie_title}**")
        st.caption(
            f"{st.session_state.studio_category} • {st.session_state.studio_duration} • "
            f"{st.session_state.studio_aspect_ratio}"
        )
    else:
        st.info("No active project yet. Select Create Project to begin.")
    st.stop()


# ============================================================
# VIEW: CREATE PROJECT
# ============================================================

if st.session_state.studio_view == "create":
    header()
    if st.button("← DASHBOARD", key="create_back"):
        go("dashboard")
    st.markdown("## 🚀 Create Your New Project")
    categories = [
        "Movies", "Short Films", "YouTube Videos", "Stories",
        "Documentaries", "Animation", "Advertisements",
        "Educational Videos", "Custom Project",
    ]
    category = st.selectbox("Project Category", categories, key="new_category")
    custom_category = ""
    if category == "Custom Project":
        custom_category = st.text_input("Your project category", key="new_custom_category")
    title = st.text_input("Project / Movie Title", value="", placeholder="Example: THE LAST SUNRISE", key="new_project_title")
    durations = [
        "20 Seconds", "30 Seconds", "40 Seconds", "50 Seconds", "60 Seconds",
        "3 Minutes", "5 Minutes", "10 Minutes", "15 Minutes", "20 Minutes",
        "30 Minutes", "45 Minutes", "60 Minutes", "Custom Duration",
    ]
    duration = st.selectbox("Project Duration", durations, index=7, key="new_duration")
    custom_duration = ""
    if duration == "Custom Duration":
        custom_duration = st.text_input("Custom duration (e.g. 90 seconds or 25 minutes)", key="new_custom_duration")
    col1, col2 = st.columns(2)
    with col1:
        aspect = st.selectbox("Aspect Ratio", ["16:9 Landscape", "9:16 Portrait"], key="new_aspect")
    with col2:
        language = st.selectbox("Dialogue Language", ["English", "Roman Urdu"], key="new_language")

    st.markdown("### Production Settings")
    col1, col2 = st.columns(2)
    with col1:
        genre = st.selectbox(
            "Genre",
            ["Sci-Fi Action", "Fantasy Action", "Adventure", "Survival", "Horror",
             "Mystery Thriller", "Epic War", "Romance", "Documentary", "Educational", "Custom"],
            key="new_genre",
        )
        environment = st.selectbox(
            "Environment",
            ["Multiple Locations", "Futuristic City", "Dense Jungle", "Desert",
             "Mountains", "Ocean", "Ancient Kingdom", "Magical World", "Real World"],
            key="new_environment",
        )
    with col2:
        scene_length = st.selectbox(
            "AI Video Clip Length", ["10 seconds", "15 seconds", "20 seconds"], key="new_scene_length"
        )
        visual_style = st.selectbox(
            "Visual Style",
            ["Realistic Hollywood Cinematic", "Epic Fantasy Realism",
             "Photorealistic Action", "Dark Cinematic Thriller", "Documentary Realism"],
            key="new_visual_style",
        )

    hero = st.text_area("Hero / Main Character (optional)", key="new_hero")
    villain = st.text_area("Villain / Antagonist (optional)", key="new_villain")
    extra = st.text_area("Additional creative instructions (optional)", key="new_extra")

    if st.button("🚀 START MY PROJECT", key="create_project_submit", use_container_width=True):
        final_category = custom_category.strip() if category == "Custom Project" else category
        final_duration = custom_duration.strip() if duration == "Custom Duration" else duration
        if not title.strip():
            st.error("Please enter a project title.")
        elif not final_category:
            st.error("Please enter your custom category.")
        elif not final_duration or not re.search(r"\d+", final_duration):
            st.error("Please enter a valid duration, for example 90 seconds or 25 minutes.")
        else:
            # Start a clean in-memory project; the previous cloud project is not deleted.
            st.session_state.movie_title = title.strip()
            st.session_state.movie_title_input = title.strip()
            st.session_state.studio_category = final_category
            st.session_state.studio_duration = final_duration
            st.session_state.studio_aspect_ratio = aspect
            st.session_state.studio_dialogue_language = language
            st.session_state.project_genre = genre
            st.session_state.project_environment = environment
            st.session_state.project_scene_length = scene_length
            st.session_state.project_visual_style = visual_style
            st.session_state.project_hero = hero
            st.session_state.project_villain = villain
            st.session_state.project_extra = extra
            st.session_state.story = ""
            st.session_state.characters = ""
            st.session_state.scenes = []
            st.session_state.scene_number = 0
            st.session_state.movie_ideas = []
            st.session_state.selected_movie_idea = ""
            st.session_state.story_idea_input = ""
            st.session_state.generated_script = ""
            st.session_state.generated_world = ""
            st.session_state.generated_asset = ""
            st.session_state.movie_context = ""
            # The current storage Worker exposes one active project record per user.
            # Save the new project after the first generated artifact, not on setup alone.
            go("workspace", "Story Generator")
    st.stop()


# ============================================================
# VIEW: MY PROJECTS (current D1 endpoint is one project/user)
# ============================================================

if st.session_state.studio_view == "projects":
    header()
    if st.button("← DASHBOARD", key="projects_back"):
        go("dashboard")
    st.markdown("## 📁 My Projects")
    if st.session_state.movie_title and (
        st.session_state.story or st.session_state.movie_context or st.session_state.movie_ideas
    ):
        with st.container(border=True):
            st.markdown(f"### 🎬 {st.session_state.movie_title}")
            st.caption(
                f"{st.session_state.studio_category} • {st.session_state.studio_duration} • "
                f"{st.session_state.studio_aspect_ratio}"
            )
            st.write(f"Story: {'Ready' if st.session_state.story else 'Not generated'}")
            st.write(f"Character Bible: {'Ready' if st.session_state.characters else 'Not generated'}")
            st.write(f"Latest Scene: {st.session_state.scene_number}")
            if st.button("▶ OPEN / CONTINUE PROJECT", key="open_current_project"):
                go("workspace", "Story Generator")
    else:
        st.info("No saved project was returned by your Cloudflare storage endpoint.")
    st.caption(
        "Note: The existing /api/project storage endpoint stores one active project per user. "
        "A true multi-project library needs a project_id-based Worker/D1 API and schema upgrade."
    )
    st.stop()


# ============================================================
# VIEW: THUMBNAIL PAGE HANDOFF
# ============================================================

if st.session_state.studio_view == "thumbnail":
    header()
    if st.button("← DASHBOARD", key="thumbnail_back"):
        go("dashboard")
    st.markdown("## 🖼️ Thumbnail Studio")
    st.info(
        "Your Thumbnail Studio is a separate Streamlit page. "
        "Open it from the Streamlit Pages navigation. Its filename was not included in this App.py, "
        "so this app does not guess a page path."
    )
    st.stop()


# ============================================================
# VIEW: TOOL WORKSPACE
# ============================================================

if st.session_state.studio_view == "workspace":
    header()
    selected_tool = st.session_state.studio_selected_tool
    if st.button("← DASHBOARD", key="workspace_dashboard"):
        go("dashboard")
    st.markdown("---")
    st.markdown(f"## 🛠️ {selected_tool}")
    st.caption(
        f"{st.session_state.movie_title} • {st.session_state.studio_category} • "
        f"{st.session_state.studio_duration} • {st.session_state.studio_aspect_ratio} • "
        f"{st.session_state.studio_dialogue_language}"
    )

    if selected_tool == "AI Idea Studio":
        idea_title = st.text_input("Project title for ideas", value=st.session_state.movie_title, key="idea_title_input")
        idea_category = st.text_input("Category / genre", value=st.session_state.studio_category, key="idea_category_input")
        if st.button("✨ GENERATE 20 ORIGINAL IDEAS", key="idea_studio_generate"):
            prompt = f"""
Generate exactly 20 different original concepts for this project.
Title: {idea_title}
Category: {idea_category}
Write in Roman Urdu only, using English letters. Do not use Urdu script.
Each idea must have a short title and 2-3 sentence description.
Make concepts distinct, cinematic and suitable for the selected duration.
Return exactly 20 numbered ideas and nothing else.
"""
            with st.spinner("Generating 20 original ideas..."):
                result = generate(prompt)
            if result:
                st.session_state.movie_ideas = [
                    line.strip() for line in result.splitlines() if line.strip()
                ]
                save_project()
        if st.session_state.movie_ideas:
            st.code("\n".join(st.session_state.movie_ideas))
            st.download_button("⬇️ DOWNLOAD IDEAS", "\n".join(st.session_state.movie_ideas), "movie_ideas.txt")
        st.stop()

    if selected_tool == "Story Generator":
        st.markdown("### 1. Story Idea Studio")
        if st.button("✨ GENERATE 20 STORY IDEAS", key="workspace_ideas_btn"):
            if not st.session_state.movie_title.strip():
                st.warning("Project title is required.")
            else:
                prompt = f"""
PROJECT TITLE: {st.session_state.movie_title}
CATEGORY: {st.session_state.studio_category}
GENRE: {st.session_state.project_genre}
Create exactly 20 different original story ideas.
Write in Roman Urdu using English letters only. Never use Urdu script.
Each idea must be 2-3 sentences, cinematic, distinct and related to the title.
Return exactly 20 numbered ideas only.
"""
                with st.spinner("Creating 20 story ideas..."):
                    result = generate(prompt)
                if result:
                    st.session_state.movie_ideas = [
                        line.strip() for line in result.splitlines() if line.strip()
                    ]
                    save_project()
        if st.session_state.movie_ideas:
            st.markdown("#### Generated Ideas")
            for i, idea in enumerate(st.session_state.movie_ideas, 1):
                st.write(f"**{i}.** {idea}")
            selected = st.selectbox(
                "Choose an idea",
                ["-- Select --"] + st.session_state.movie_ideas,
                key="workspace_idea_select",
            )
            if st.button("USE SELECTED IDEA", key="workspace_use_idea"):
                if selected != "-- Select --":
                    st.session_state.story_idea_input = selected
                    st.session_state.selected_movie_idea = selected
                    st.success("Idea added to the story brief.")

        story_idea = st.text_area(
            "Story idea / premise",
            height=120,
            key="story_idea_input",
        )
        if st.button("✨ GENERATE COMPLETE STORY", key="workspace_generate_story", use_container_width=True):
            if not story_idea.strip():
                st.warning("Select a generated idea or write your own premise.")
            else:
                st.session_state.story_idea_input = story_idea
                st.session_state.movie_context = f"""
TITLE: {st.session_state.movie_title}
CATEGORY: {st.session_state.studio_category}
DURATION: {st.session_state.studio_duration}
GENRE: {st.session_state.project_genre}
ENVIRONMENT: {st.session_state.project_environment}
VIDEO CLIP LENGTH: {st.session_state.project_scene_length}
VISUAL STYLE: {st.session_state.project_visual_style}
ASPECT RATIO: {st.session_state.studio_aspect_ratio}
HERO: {st.session_state.project_hero or "Create an original protagonist."}
VILLAIN: {st.session_state.project_villain or "Create an original antagonist."}
ADDITIONAL INSTRUCTIONS: {st.session_state.project_extra}
CHARACTER LOCK: {st.session_state.character_lock}
PHOTOREALISM: {st.session_state.photorealism}
SPARSE DIALOGUE: {st.session_state.sparse_dialogue}
STORY IDEA: {story_idea}
"""
                prompt = st.session_state.movie_context + f"""

Write a complete original cinematic story suitable for {st.session_state.studio_duration}.
Include a powerful hook, protagonist motivation, antagonist/conflict, escalating stakes,
distinct locations, emotional development, original twists, climax and satisfying ending.
Keep internal continuity and follow the premise. Do not generate scene prompts yet.
{dialogue_rule()}
Write story narration in professional English.
"""
                with st.spinner("Writing your complete story..."):
                    result = generate(prompt)
                if result:
                    st.session_state.story = result
                    st.session_state.characters = ""
                    st.session_state.scenes = []
                    st.session_state.scene_number = 0
                    save_project()
        if st.session_state.story:
            st.markdown("### 📖 COMPLETE MOVIE STORY")
            st.code(st.session_state.story)
            st.download_button("⬇️ DOWNLOAD STORY", st.session_state.story, "complete_movie_story.txt")
        st.stop()

    if selected_tool == "Script Generator":
        source_story = st.session_state.story
        if not source_story:
            source_story = st.text_area("Paste or write the story", key="script_source_story", height=220)
        else:
            st.success("Using the current project's generated story.")
            st.text_area("Story source", value=source_story, height=220, disabled=True, key="script_existing_story_view")
        if st.button("📝 GENERATE SCREENPLAY", key="script_generate_btn"):
            if not source_story.strip():
                st.warning("Generate or paste a story first.")
            else:
                prompt = f"""
Convert the following story into a professional production-ready screenplay.
Use scene headings (INT./EXT.), time of day, visual action, character names,
natural dialogue, transitions and clear cinematic staging.
Keep story events and character identities consistent.
Dialogue language: {dialogue_rule()}
STORY:
{source_story}
"""
                with st.spinner("Writing screenplay..."):
                    result = generate(prompt)
                if result:
                    st.session_state.generated_script = result
                    save_project()
        if st.session_state.generated_script:
            st.code(st.session_state.generated_script)
            st.download_button("⬇️ DOWNLOAD SCREENPLAY", st.session_state.generated_script, "screenplay.txt")
        st.stop()

    if selected_tool == "Character Bible":
        if not st.session_state.story:
            st.warning("Generate the movie story first in Story Generator.")
        else:
            st.markdown("The Character Bible is generated from the current saved story.")
            if st.button("🎨 GENERATE CHARACTER BIBLE", key="character_generate_btn"):
                prompt = f"""
MOVIE CONTEXT:
{st.session_state.movie_context}
FULL STORY:
{st.session_state.story}

Create a detailed Character Design Bible for every important character and recurring creature.
For each include exact age, face, skin tone, eyes, hair, height, body structure,
clothing, footwear, accessories, weapons, scars, tattoos, personality, motivation,
abilities, limitations and story role. Define a locked visual description that can be
copied into an independent AI video prompt. Keep characters distinct. Do not invent
details that contradict the story. Include recurring props/creatures in separate sections.
Write in professional English.
"""
                with st.spinner("Designing character bible..."):
                    result = generate(prompt)
                if result:
                    st.session_state.characters = result
                    st.session_state.scenes = []
                    st.session_state.scene_number = 0
                    save_project()
            if st.session_state.characters:
                st.code(st.session_state.characters)
                st.download_button("⬇️ DOWNLOAD CHARACTER BIBLE", st.session_state.characters, "character_bible.txt")
        st.stop()

    if selected_tool == "Location & World Builder":
        default_world = st.session_state.movie_context or (
            f"Title: {st.session_state.movie_title}\nStory: {st.session_state.story}"
        )
        world_brief = st.text_area("World / location brief", value=default_world, height=220, key="world_builder_brief")
        if st.button("🌍 BUILD WORLD & LOCATIONS", key="world_builder_generate"):
            prompt = f"""
Create a professional cinematic Location & World Bible from this project brief.
Include world rules, geography, climate, architecture, culture, key locations,
visual identity, atmosphere, practical movement between locations and continuity rules.
Avoid repetitive enclosed settings. Make locations distinct and story-relevant.
PROJECT BRIEF:
{world_brief}
"""
            with st.spinner("Building cinematic world..."):
                result = generate(prompt)
            if result:
                st.session_state.generated_world = result
                save_project()
        if st.session_state.generated_world:
            st.code(st.session_state.generated_world)
            st.download_button("⬇️ DOWNLOAD WORLD BIBLE", st.session_state.generated_world, "world_location_bible.txt")
        st.stop()

    if selected_tool == "Object & Asset Generator":
        asset_brief = st.text_area(
            "Describe the object, prop, weapon, vehicle or asset",
            value=st.session_state.movie_title,
            height=130,
            key="asset_builder_brief",
        )
        if st.button("🧰 GENERATE OBJECT & ASSET BIBLE", key="asset_builder_generate"):
            prompt = f"""
Create a production-ready cinematic asset design bible for:
{asset_brief}

Include name, narrative purpose, exact shape, dimensions/proportions, materials,
surface finish, colors, identifying marks, controls/components, how it is held or used,
wear/damage states, continuity rules and a concise locked visual prompt.
Keep it physically believable and consistent with the project style:
{st.session_state.project_visual_style}
Write in professional English.
"""
            with st.spinner("Designing asset..."):
                result = generate(prompt)
            if result:
                st.session_state.generated_asset = result
                save_project()
        if st.session_state.generated_asset:
            st.code(st.session_state.generated_asset)
            st.download_button("⬇️ DOWNLOAD ASSET BIBLE", st.session_state.generated_asset, "object_asset_bible.txt")
        st.stop()

    if selected_tool == "Scene Generator":
        if not st.session_state.story:
            st.warning("Generate the complete story first.")
            if st.button("OPEN STORY GENERATOR", key="scene_to_story"):
                go("workspace", "Story Generator")
            st.stop()

        total_seconds = duration_seconds(st.session_state.studio_duration)
        clip_seconds = max(1, duration_seconds(st.session_state.project_scene_length))
        scene_count = max(1, total_seconds // clip_seconds)
        c1, c2 = st.columns(2)
        c1.metric("PLANNED SCENES", scene_count)
        c2.metric("LATEST SCENE", st.session_state.scene_number)

        if not st.session_state.scenes:
            if st.button("🎬 GENERATE SCENE 1", key="scene_first_btn", use_container_width=True):
                with st.spinner("Creating cinematic Scene 1..."):
                    result = generate(build_scene_prompt(1))
                if result:
                    st.session_state.scenes = [result]
                    st.session_state.scene_number = 1
                    save_project()
                    st.rerun()
        else:
            st.markdown(f"### 🎞️ SCENE {st.session_state.scene_number}")
            latest = st.session_state.scenes[-1]
            st.code(latest)
            st.download_button(
                "⬇️ DOWNLOAD LATEST SCENE",
                latest,
                f"scene_{st.session_state.scene_number}.txt",
                key="download_latest_scene",
            )
            if st.session_state.scene_number < scene_count:
                if st.button("➡️ GENERATE NEXT SCENE", key=f"scene_next_{st.session_state.scene_number}", use_container_width=True):
                    previous = latest
                    next_number = st.session_state.scene_number + 1
                    with st.spinner(f"Creating continuous Scene {next_number}..."):
                        result = generate(build_scene_prompt(next_number, previous))
                    if result:
                        # Intentional rolling save: only the latest scene remains in this project.
                        st.session_state.scenes = [result]
                        st.session_state.scene_number = next_number
                        save_project()
                        st.rerun()
            else:
                st.success("All planned scenes have been generated.")
        progress = min(st.session_state.scene_number / scene_count, 1.0)
        st.progress(progress)
        st.caption(f"Latest saved scene: {st.session_state.scene_number} / {scene_count}")
        st.stop()

    if selected_tool == "Thumbnail Studio":
        st.info("Thumbnail Studio is a separate page. Open it from Streamlit's Pages navigation.")
        st.stop()

    st.warning("Unknown tool. Return to the dashboard and select a tool.")
    st.stop()


# -------------------- FALLBACK --------------------

header()
st.info("Select a workspace tool from the dashboard.")
if st.button("OPEN DASHBOARD", key="fallback_dashboard"):
    go("dashboard")
