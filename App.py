import io
import os
import streamlit as st
from google import genai
from google.genai import types
import time
import re
import json
import hmac
import hashlib
import base64
import requests
from streamlit_local_storage import LocalStorage


# =====================================
# CLOUDFLARE SECURE API CONNECTION
# =====================================

def create_cloudflare_token():

    secret = st.secrets["cloudflare"]["app_auth_secret"]

    payload = {
        "sub": st.user.sub,
        "email": st.user.email,
        "iat": int(time.time()),
        "exp": int(time.time()) + 900
    }

    header = {
        "alg": "HS256",
        "typ": "JWT"
    }

    def encode_part(data):
        raw = json.dumps(
            data,
            separators=(",", ":")
        ).encode("utf-8")

        return base64.urlsafe_b64encode(raw).decode().rstrip("=")

    encoded_header = encode_part(header)
    encoded_payload = encode_part(payload)

    message = encoded_header + "." + encoded_payload

    signature = hmac.new(
        secret.encode("utf-8"),
        message.encode("utf-8"),
        hashlib.sha256
    ).digest()

    encoded_signature = (
        base64.urlsafe_b64encode(signature)
        .decode()
        .rstrip("=")
    )

    return message + "." + encoded_signature



def cloudflare_request(endpoint, method="GET", data=None):

    token = create_cloudflare_token()

    worker_url = st.secrets["cloudflare"]["worker_url"]

    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json"
    }

    try:
        response = requests.request(
            method=method,
            url=worker_url + endpoint,
            headers=headers,
            json=data,
            timeout=30
        )

        return response.json()

    except Exception as error:
        return {
            "success": False,
            "error": str(error)
        }


def storage_request(method="GET", data=None):

    token = create_cloudflare_token()

    worker_url = st.secrets["cloudflare"]["storage_worker_url"]

    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json"
    }

    try:
        response = requests.request(
            method=method,
            url=worker_url + "/api/project",
            headers=headers,
            json=data,
            timeout=30
        )

        return response.json()

    except Exception as error:
        return {
            "success": False,
            "error": str(error)
    }
        

# =====================================
# END CLOUDFLARE CONNECTION
# =====================================

st.set_page_config(
    page_title="AI Movie Studio",
    page_icon="🎬",
    layout="wide",
    initial_sidebar_state="expanded"
)


# =====================================
# GOOGLE LOGIN SYSTEM
# =====================================

if not st.user.is_logged_in:

    st.markdown("""
    <style>
    .stApp {
        background: #080E1D;
    }
    .login-heading {
        text-align: center;
        padding-top: 100px;
    }
    .login-heading h1 {
        color: #F3C66A;
        font-size: 38px;
    }
    .login-heading p {
        color: #C5CAD5;
        font-size: 16px;
    }
    </style>

    <div class="login-heading">
        <div style="font-size:65px;">🎬</div>
        <h1>AI MOVIE STUDIO</h1>
        <p>Create Your Own Cinematic Universe</p>
        <p>Sign in to continue to your movie studio.</p>
    </div>
    """, unsafe_allow_html=True)

    col1, col2, col3 = st.columns([1, 2, 1])

    with col2:
        if st.button(
            "🔐 Continue with Google",
            type="primary",
            use_container_width=True
        ):
            st.login()

    st.stop()


# =====================================
# TEST CLOUDFLARE CONNECTION
# =====================================

if st.sidebar.button("🔗 TEST CLOUDFLARE CONNECTION"):

    with st.spinner("Connecting to Cloudflare..."):

        result = cloudflare_request("/api/me")

    if result.get("success"):
        st.sidebar.success("Cloudflare Connected Successfully!")
        st.sidebar.write("User:", result["user"]["email"])

    else:
        st.sidebar.error("Connection Failed")
        st.sidebar.write(result.get("error", "Unknown error"))
        
# =====================================
# LOGGED-IN USER
# =====================================

st.sidebar.success("You are logged in")
st.sidebar.caption(st.user.name)

if st.sidebar.button("🚪 LOG OUT", use_container_width=True):
    st.logout()


# ============================================================
# AI MOVIE STUDIO — PROFESSIONAL DASHBOARD
# ============================================================

import streamlit as st

# ---------- DASHBOARD STATE ----------
if "studio_view" not in st.session_state:
    st.session_state.studio_view = "dashboard"

if "studio_category" not in st.session_state:
    st.session_state.studio_category = "Movies"

if "studio_duration" not in st.session_state:
    st.session_state.studio_duration = "10 Minutes"

if "studio_aspect_ratio" not in st.session_state:
    st.session_state.studio_aspect_ratio = "16:9 Landscape"

if "studio_dialogue_language" not in st.session_state:
    st.session_state.studio_dialogue_language = "English"

if "studio_custom_category" not in st.session_state:
    st.session_state.studio_custom_category = ""

if "studio_selected_tool" not in st.session_state:
    st.session_state.studio_selected_tool = ""

# ---------- PROFESSIONAL THEME ----------
st.markdown("""
<style>
.stApp {
    background:
        radial-gradient(ellipse at top left, #172747 0%, transparent 45%),
        linear-gradient(135deg, #080E1D 0%, #0B1428 55%, #101B32 100%);
    color: #F4F5F8;
}

.block-container {
    max-width: 1250px;
    padding-top: 2rem;
    padding-bottom: 3rem;
}

h1, h2, h3 {
    color: #F3C66A !important;
}

.stMarkdown p {
    color: #C5CDDA;
}

div.stButton > button {
    background: linear-gradient(135deg, #F3C66A, #C89535);
    color: #101827 !important;
    border: 1px solid #F5D58A;
    border-radius: 10px;
    min-height: 43px;
    font-weight: 700;
    transition: 0.2s ease;
}

div.stButton > button:hover {
    background: linear-gradient(135deg, #FFE19A, #E0AC4B);
    border-color: #FFE19A;
    color: #080E1D !important;
    transform: translateY(-2px);
}

div[data-testid="stVerticalBlockBorderWrapper"] {
    background: rgba(20, 35, 61, 0.75);
    border: 1px solid rgba(243, 198, 106, 0.22);
    border-radius: 14px;
}

.stTextInput input, .stSelectbox div[data-baseweb="select"] {
    background-color: #132541 !important;
    color: white !important;
    border-radius: 8px;
}

label {
    color: #E7C77F !important;
    font-weight: 600 !important;
}

hr {
    border-color: rgba(243, 198, 106, 0.2);
}

.stCaption {
    color: #9DAABD !important;
}

@media (max-width: 700px) {
    .block-container {
        padding-left: 1rem;
        padding-right: 1rem;
    }
}
</style>
""", unsafe_allow_html=True)


# ---------- DASHBOARD HEADER ----------
def studio_header():
    st.markdown("""
    <div style="
        padding: 22px 10px 15px 10px;
        text-align: center;
    ">
        <div style="
            font-size: 13px;
            letter-spacing: 5px;
            color: #D6AD58;
            font-weight: 700;
        ">YOUR CREATIVE WORKSPACE</div>

        <h1 style="
            font-size: clamp(30px, 5vw, 48px);
            margin: 10px 0 5px 0;
            color: #F3C66A;
            font-weight: 800;
        ">🎬 AI MOVIE STUDIO</h1>

        <p style="
            color: #B8C4D6;
            font-size: 15px;
        ">Imagine. Create. Direct. Bring Your Stories to Life.</p>
    </div>
    """, unsafe_allow_html=True)


# ---------- NAVIGATION ----------
def studio_card(title, description, button_text, view, key):
    with st.container(border=True):
        st.markdown(f"### {title}")
        st.caption(description)

        if st.button(button_text, key=key, use_container_width=True):
            st.session_state.studio_view = view
            st.rerun()


# ============================================================
# VIEW 1 — MAIN DASHBOARD
# ============================================================

if st.session_state.studio_view == "dashboard":

    studio_header()

    st.markdown("---")
    st.markdown("### ✨ Your Studio")

    col1, col2 = st.columns(2)

    with col1:
        studio_card(
            "🎬 Create New Project",
            "Start a brand-new movie, short film or creative project.",
            "＋ CREATE PROJECT",
            "create",
            "studio_create_project"
        )

    with col2:
        studio_card(
            "📁 My Projects",
            "View and manage your saved projects.",
            "OPEN MY PROJECTS",
            "projects",
            "studio_my_projects"
        )

    col3, col4 = st.columns(2)

    with col3:
        studio_card(
            "▶ Continue Working",
            "Return to your existing movie creation workflow.",
            "CONTINUE",
            "workspace",
            "studio_continue"
        )

    with col4:
        studio_card(
            "💡 AI Idea Studio",
            "Explore new ideas for movies, videos and stories.",
            "EXPLORE IDEAS",
            "workspace",
            "studio_idea_studio"
        )

    st.markdown("---")
    st.markdown("### 🎥 Creative Tools")

    tools = [
        ("📖 Story Generator", "Create complete original stories."),
        ("📝 Script Generator", "Create scripts and dialogues."),
        ("👤 Character Bible", "Design consistent characters."),
        ("🌍 Location & World Builder", "Build locations and fictional worlds."),
        ("🧰 Object & Asset Generator", "Create props, objects and assets."),
        ("🎞️ Scene Generator", "Generate cinematic scene prompts."),
        ("🖼️ Thumbnail Studio", "Create professional thumbnails.")
    ]

    for start in range(0, len(tools), 2):
        cols = st.columns(2)

        for index, col in enumerate(cols):
            tool_index = start + index

            if tool_index < len(tools):
                name, description = tools[tool_index]

                with col:
                    with st.container(border=True):
                        st.markdown(f"#### {name}")
                        st.caption(description)

                        if st.button(
                            "OPEN TOOL",
                            key=f"studio_tool_{tool_index}",
                            use_container_width=True
                        ):
                            st.session_state.studio_selected_tool = name
                            st.session_state.studio_view = "workspace"
                            st.rerun()

    st.markdown("---")
    st.markdown("### 📂 Recent Projects")

    st.info(
        "Your saved project cards will appear here. "
        "They will be connected to your existing Cloudflare D1 "
        "project storage in the project-library integration step."
    )

    st.markdown("---")

    st.caption(
        "AI MOVIE STUDIO  •  Your Complete Creative Production Workspace"
    )

    # Dashboard ke neeche existing generator display nahi hoga.
    st.stop()


# ============================================================
# VIEW 2 — CREATE NEW PROJECT
# ============================================================

if st.session_state.studio_view == "create":

    studio_header()

    if st.button("← BACK TO DASHBOARD", key="studio_back_create"):
        st.session_state.studio_view = "dashboard"
        st.rerun()

    st.markdown("---")
    st.markdown("## 🚀 Create Your New Project")
    st.caption("Choose your project type and production settings.")

    categories = [
        "Movies",
        "Short Films",
        "YouTube Videos",
        "Stories",
        "Documentaries",
        "Animation",
        "Advertisements",
        "Educational Videos",
        "Custom Project"
    ]

    st.markdown("### 1. Project Category")

    selected_category = st.selectbox(
        "Choose a category",
        categories,
        key="studio_category_select"
    )

    custom_category = ""

    if selected_category == "Custom Project":
        custom_category = st.text_input(
            "Enter your own category",
            placeholder="Example: Wildlife Adventure, Space Exploration...",
            key="studio_custom_category_input"
        )

    st.markdown("---")
    st.markdown("### 2. Video Duration")

    durations = [
        "20 Seconds",
        "30 Seconds",
        "40 Seconds",
        "50 Seconds",
        "60 Seconds",
        "3 Minutes",
        "5 Minutes",
        "10 Minutes",
        "15 Minutes",
        "20 Minutes",
        "30 Minutes",
        "45 Minutes",
        "60 Minutes",
        "Custom Duration"
    ]

    selected_duration = st.selectbox(
        "Select video duration",
        durations,
        key="studio_duration_select"
    )

    custom_duration = ""

    if selected_duration == "Custom Duration":
        custom_duration = st.text_input(
            "Enter custom duration",
            placeholder="Example: 90 seconds or 25 minutes",
            key="studio_custom_duration_input"
        )

    st.markdown("---")
    st.markdown("### 3. Design Settings")

    col1, col2 = st.columns(2)

    with col1:
        aspect_ratio = st.selectbox(
            "Video Aspect Ratio",
            ["16:9 Landscape", "9:16 Portrait"],
            key="studio_aspect_select"
        )

    with col2:
        dialogue_language = st.selectbox(
            "Dialogue Language",
            ["English", "Roman Urdu"],
            key="studio_dialogue_select"
        )

    st.markdown("---")

    if st.button(
        "🚀 START MY PROJECT",
        key="studio_start_project",
        use_container_width=True
    ):

        if selected_category == "Custom Project" and not custom_category.strip():
            st.error("Please enter your custom project category.")

        elif selected_duration == "Custom Duration" and not custom_duration.strip():
            st.error("Please enter your custom video duration.")

        else:
            st.session_state.studio_category = (
                custom_category.strip()
                if selected_category == "Custom Project"
                else selected_category
            )

            st.session_state.studio_duration = (
                custom_duration.strip()
                if selected_duration == "Custom Duration"
                else selected_duration
            )

            st.session_state.studio_aspect_ratio = aspect_ratio
            st.session_state.studio_dialogue_language = dialogue_language

            st.session_state.studio_view = "workspace"
            st.rerun()

    st.stop()


# ============================================================
# VIEW 3 — MY PROJECTS
# ============================================================

if st.session_state.studio_view == "projects":

    studio_header()

    if st.button("← BACK TO DASHBOARD", key="studio_back_projects"):
        st.session_state.studio_view = "dashboard"
        st.rerun()

    st.markdown("---")
    st.markdown("## 📁 My Projects")

    st.info(
        "The project library will display your real saved projects "
        "with thumbnails, titles, categories, durations, last-updated "
        "dates and Open / Continue controls when connected to the "
        "existing D1 project-loading function."
    )

    st.stop()


        # ============================================================
# WORKSPACE ROUTER — SEPARATE TOOL PAGES
# ============================================================

if "studio_selected_tool" not in st.session_state:
    st.session_state.studio_selected_tool = "Story Generator"

if "studio_view" not in st.session_state:
    st.session_state.studio_view = "dashboard"


def open_studio_tool(tool_name):
    st.session_state.studio_selected_tool = tool_name
    st.session_state.studio_view = "workspace"


# ---------- WORKSPACE ROUTER ----------

if st.session_state.studio_view == "workspace":

    tool = st.session_state.studio_selected_tool

    st.markdown("## 🎬 AI MOVIE STUDIO")
    st.markdown(f"### {tool}")

    if st.button("← DASHBOARD", key="router_dashboard"):
        st.session_state.studio_view = "dashboard"
        st.rerun()

    st.markdown("---")

    # PROJECT SETTINGS
    category = st.session_state.get("studio_category", "Movies")
    duration = st.session_state.get("studio_duration", "10 Minutes")
    aspect = st.session_state.get(
        "studio_aspect_ratio", "16:9 Landscape"
    )
    dialogue = st.session_state.get(
        "studio_dialogue_language", "English"
    )

    st.session_state["aspect_ratio"] = (
        "9:16" if aspect.startswith("9:16") else "16:9"
    )
    st.session_state["dialogue_language"] = dialogue
    st.session_state["movie_category"] = category
    st.session_state["studio_project_duration"] = duration

    st.caption(
        f"Category: {category} | Duration: {duration} | "
        f"Format: {aspect} | Dialogue: {dialogue}"
    )

    # ---------- TOOL ROUTES ----------

    if tool == "Story Generator":
        st.info("Create your complete movie story.")
        # Existing STORY GENERATOR section goes here.

    elif tool == "Script Generator":
        st.info("Convert your story into a professional screenplay.")
        st.text_area("Story input", key="script_story_input")
        if st.button("GENERATE SCRIPT", key="generate_script"):
            if not st.session_state.script_story_input.strip():
                st.warning("Please enter a story first.")
            else:
                with st.spinner("Generating screenplay..."):
                    script = generate(
                        "Convert this story into a professional screenplay "
                        "with scene headings, action and dialogue:\n\n"
                        + st.session_state.script_story_input
                    )
                    if script:
                        st.session_state["generated_script"] = script
        if st.session_state.get("generated_script"):
            st.code(st.session_state.generated_script)

    elif tool == "Character Bible":
        st.info("Create detailed, consistent character profiles.")
        # Existing CHARACTER BIBLE section goes here.

    elif tool == "Location & World Builder":
        st.text_area("Describe your world", key="world_description")
        if st.button("BUILD WORLD", key="build_world"):
            with st.spinner("Building your world..."):
                result = generate(
                    "Create a detailed cinematic world and location bible. "
                    "Include geography, architecture, atmosphere and locations:\n"
                    + st.session_state.world_description
                )
                if result:
                    st.session_state["generated_world"] = result
        if st.session_state.get("generated_world"):
            st.code(st.session_state.generated_world)

    elif tool == "Object & Asset Generator":
        st.text_area("Describe object or asset", key="asset_description")
        if st.button("GENERATE ASSET DESCRIPTION", key="build_asset"):
            with st.spinner("Creating asset details..."):
                result = generate(
                    "Create a professional cinematic asset design bible "
                    "with appearance, materials, dimensions and continuity:\n"
                    + st.session_state.asset_description
                )
                if result:
                    st.session_state["generated_asset"] = result
        if st.session_state.get("generated_asset"):
            st.code(st.session_state.generated_asset)

    elif tool == "Scene Generator":
        st.info("Generate your movie scenes one by one.")
        # Existing SCENE GENERATOR section goes here.

    elif tool == "AI Idea Studio":
        st.text_input("Project title", key="idea_studio_title")
        if st.button("GENERATE IDEAS", key="idea_studio_generate"):
            with st.spinner("Generating ideas..."):
                result = generate(
                    "Generate 20 original creative project ideas in Roman Urdu "
                    "for: " + st.session_state.idea_studio_title
                )
                if result:
                    st.session_state["idea_studio_results"] = result
        if st.session_state.get("idea_studio_results"):
            st.code(st.session_state.idea_studio_results)

    elif tool == "Thumbnail Studio":
        st.info("Thumbnail Studio is maintained in your separate page file.")
        st.warning("Use your existing Thumbnail Studio page.")

    st.stop()
    
# =====================================
# CLOUDFLARE DATABASE TEST
# =====================================


with st.expander("☁️ CLOUD DATABASE TEST"):

    test_title = st.text_input(
        "Test Project Title",
        value="Cloudflare Test Movie"
    )

    if st.button("💾 SAVE TEST PROJECT"):

        result = cloudflare_request(
            "/api/projects",
            method="POST",
            data={
                "movie_title": test_title,
                "movie_ideas": [],
                "selected_movie_idea": "",
                "dialogue_language": "English",
                "aspect_ratio": "16:9",
                "story": "Cloudflare database test",
                "character_bible": "",
                "latest_scene": "",
                "scene_number": 0
            }
        )

        if result.get("success"):
            st.success(
                "Project saved! ID: " +
                result.get("project_id", "")
            )
        else:
            st.error(str(result))

    st.divider()

    if st.button("📂 LOAD TEST PROJECTS"):

        result = cloudflare_request("/api/projects")

        if result.get("success"):

            projects = result.get("projects", [])

            st.success(
                f"Total Projects Found: {len(projects)}"
            )

            for project in projects:
                st.write(
                    "Movie:",
                    project.get("movie_title", "Untitled")
                )

                st.caption(
                    "Project ID: " + project.get("id", "")
                )

        else:
            st.error(str(result))
        
            
# ================= GEMINI SECRET KEY =================

try:
    API_KEY = st.secrets["GEMINI_API_KEY"]
    client = genai.Client(api_key=API_KEY)
except Exception:
    client = None

MODEL_NAME = "gemini-3.1-flash-lite"

# ================= DESIGN =================

st.markdown("""
<style>
.stApp {
    background: linear-gradient(135deg, #080E1D, #111C35, #10172B);
    color: #F4F6FC;
}
[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #101C36, #080F20);
    border-right: 1px solid #293D62;
}
h1, h2, h3 {
    color: #F3C66A !important;
}
p, label, .stMarkdown {
    color: #E0E8F8;
}
.stTextInput input, .stTextArea textarea,
.stSelectbox div[data-baseweb="select"] > div,
.stNumberInput input {
    background-color: #10264A !important;
    color: white !important;
    border: 1px solid #34547F !important;
    border-radius: 10px !important;
}
.stTextInput input::placeholder,
.stTextArea textarea::placeholder {
    color: #A9B9D2 !important;
}
.stButton > button, .stDownloadButton > button {
    background: linear-gradient(100deg, #B77A25, #F3CD76) !important;
    color: #10172B !important;
    border: none !important;
    border-radius: 11px !important;
    font-weight: 800 !important;
    min-height: 46px;
    width: 100%;
}
.stButton > button:hover,
.stDownloadButton > button:hover {
    background: linear-gradient(100deg, #F3CD76, #FFE5A3) !important;
    color: #080E1D !important;
}
div[data-testid="stVerticalBlockBorderWrapper"] {
    background: rgba(22, 42, 76, 0.65);
    border: 1px solid #30496E;
    border-radius: 15px;
}
div[data-testid="stMetric"] {
    background: #142847;
    border: 1px solid #38567F;
    padding: 14px;
    border-radius: 12px;
}
hr {
    border-color: #30496E;
}
.stProgress > div > div {
    background-color: #E6B64D;
}
</style>
""", unsafe_allow_html=True)

# ================= SESSION STATE =================

defaults = {
    "story": "",
    "characters": "",
    "scenes": [],
    "scene_number": 0,
    "movie_context": "",
    "movie_title": "THE LAST SUNRISE",
    "aspect_ratio": "16:9",
    "dialogue_language": "English",
    "movie_ideas": [],
    "selected_movie_idea": "",
    "story_idea_input": ""
}

for key, value in defaults.items():
    if key not in st.session_state:
        st.session_state[key] = value

# ================= AUTO SAVE SYSTEM =================

def get_local_storage():
    return LocalStorage()

localS = get_local_storage()

SAVE_KEY = "ai_movie_studio_projects"

# ================= LOAD SAVED PROJECT =================


if "saved_project_loaded" not in st.session_state:
    st.session_state.saved_project_loaded = False

if not st.session_state.saved_project_loaded:

    saved_response = storage_request(method="GET")

    if saved_response.get("success"):

        saved_data = saved_response.get("project")

        if isinstance(saved_data, dict):

            for key, value in saved_data.items():
                if key in st.session_state:
                    st.session_state[key] = value

            st.session_state.dialogue_language = saved_data.get(
                "dialogue_language", "English"
            )

    else:
        st.error(
            "Cloudflare project loading failed: "
            + str(saved_response.get("error", saved_response))
        )

    st.session_state.saved_project_loaded = True
    

# ================= GEMINI AI =================

def generate(prompt):

    if client is None:
        st.error(
            "Gemini API Secret missing. "
            "Please add GEMINI_API_KEY in Streamlit Secrets."
        )
        return None

    max_attempts = 3

    for attempt in range(max_attempts):

        try:
            response = client.models.generate_content(
                model=MODEL_NAME,
                contents=prompt
            )

            if response.text:
                return response.text

            st.error("AI returned an empty response.")
            return None

        except Exception as e:

            error_message = str(e).upper()

            temporary_error = any(
                code in error_message
                for code in [
                    "503",
                    "UNAVAILABLE",
                    "500",
                    "INTERNAL",
                    "504",
                    "DEADLINE_EXCEEDED"
                ]
            )

            if temporary_error and attempt < max_attempts - 1:

                wait_seconds = 2 ** (attempt + 1)

                st.warning(
                    f"Google server busy. "
                    f"Retrying in {wait_seconds} seconds... "
                    f"Attempt {attempt + 2}/{max_attempts}"
                )

                time.sleep(wait_seconds)
                continue

            st.error(f"Gemini API Error: {e}")
            return None

    st.error(
        "Google AI server is still unavailable. "
        "Please try again later."
    )
    return None


# ================= CHARACTER LOCK INSTRUCTIONS =================



CHARACTER_LOCK_RULES = """
STRICT CHARACTER BIBLE ENFORCEMENT — ABSOLUTE PRIORITY:

The complete CHARACTER BIBLE is the permanent source of truth.
Never sacrifice character consistency for shorter prompts.

FOR EVERY SCENE:

1. Identify every character and creature visibly appearing.
2. Retrieve their complete description from the Character Bible.
3. Include ALL permanent identifying details in the scene prompt.
4. Never shorten, summarize, skip or silently omit any permanent detail.
5. Do not assume that a detail is optional just because it is not important to the action.

PERMANENT IDENTITY LOCK:

Always preserve:
- Exact age and apparent age.
- Face shape, jawline and cheekbones.
- Skin tone and permanent skin features.
- Eye color and distinctive eye characteristics.
- Hair color, length, texture and hairstyle.
- Exact height and body structure.
- Clothing design, colors, patterns and materials.
- Footwear design, colors and materials.
- Every permanent accessory, weapon and equipment item.
- Every scar, mole, mark, tattoo and unique identifying feature.

CRITICAL IDENTIFIER ENFORCEMENT:

Every unique identifier in the Character Bible is mandatory.
Never omit tattoos, scars, serial numbers, jewelry, watches,
rings, harnesses, interface ports or other identifying details.

Example:
If Elara has a small "01" serial tattoo on her inner right wrist,
this detail must remain part of her locked identity.
Whenever her right wrist is visible, explicitly describe the tattoo.
Never replace it with a different number or location.

If a body part is not visible in a particular shot,
do not falsely describe it as visible.
However, do not change or forget its permanent design.

ACCESSORY ENFORCEMENT:

Never silently remove, replace or redesign established accessories,
weapons, equipment or clothing components.

UNDEFINED DETAILS:

Never invent permanent character details that are not specified.
Keep undefined details neutral and consistent.

COSTUME AND WEATHERING CONTINUITY:

Separate permanent clothing design from temporary dirt, snow,
ice, blood, damage, wetness and environmental effects.

Temporary changes must follow the story and previous scenes.
Never change original clothing colors, materials or design.

CHARACTER IDENTITY:

Never redesign, reinterpret, beautify, age or de-age a character.
Never change facial features, body proportions or identity.
Never create duplicate versions or mix features between characters.

HOLOGRAM AND PROJECTION LOCK:

If an established character appears as a hologram, projection,
reflection or digital avatar, preserve their established identity.
Do not invent a new face, hairstyle, eye design or appearance.
Only apply projection effects such as transparency, flickering
or distortion without changing the character's actual design.

SCENE RELEVANCE:

Include only characters and creatures actually appearing in the scene.
Do not introduce random characters, creatures or villains.
For every appearing character, include all applicable locked details.

FINAL CHARACTER BIBLE AUDIT:

Before returning each scene prompt, compare every appearing
character against the complete Character Bible.

Check every permanent identifier individually.
If any applicable detail is missing, add it before returning the prompt.

Every scene must work independently in an AI video generator.
Never rely on phrases such as "same character as previous scene".

Expressions, poses, movement and temporary environmental effects
may change naturally. Permanent visual identity must never change.
"""


# ================= SCENE PROMPT BUILDER =================

def build_scene_prompt(
    scene_number,
    story,
    characters,
    movie_context,
    scene_length,
    aspect_ratio,
    previous_scene=None
):

    continuity_section = ""

    if previous_scene:

        continuity_section = f"""
PREVIOUS SCENE:
{previous_scene}

CONTINUITY REQUIREMENTS:

- Begin from the exact final frame of the previous scene.
- Maintain the established screen geography.
- Preserve character positions, body direction and movement continuity.
- Preserve costumes, weapons, accessories, injuries and carried objects.
- Continue the action naturally from the previous final moment.
- Do not repeat the previous scene's events.
- Advance the story meaningfully.
- Change location only when the story naturally requires it.
- Do not create an unexplained time jump.
- Make the transition physically and visually believable.
"""

    return f"""
{movie_context}

MOVIE STORY:
{story}

COMPLETE CHARACTER DESIGN BIBLE:
{characters if characters else
'No character bible has been generated yet. Use only established story details and do not invent conflicting character appearances.'}

{CHARACTER_LOCK_RULES}

{continuity_section}

GENERATE SCENE {scene_number} ONLY.

SCENE DURATION: {scene_length}

ASPECT RATIO: {aspect_ratio}

ASPECT RATIO RULES:

- Generate specifically for {aspect_ratio}.
- If 16:9, use horizontal widescreen composition.
- If 9:16, use vertical portrait composition.
- Compose character positions, action and camera framing for the selected ratio.
- Never switch to another aspect ratio.

SCENE REQUIREMENTS:

1. Scene number and cinematic title.
2. Exact location and atmosphere.
3. Relevant locked character appearances.
4. Exact character positions and screen geography.
5. Body direction and gaze direction.
6. Camera position, angle and lens perspective.
7. Camera movement.
8. Second-by-second action progression.
9. Realistic physical movements and reactions.
10. Natural dialogue only when important.
11. Environmental details and sound atmosphere when useful.
12. Exact final frame for continuity.

CAMERA AND MOVEMENT RULES:

- Use cinematic camera angles appropriate to the action.
- Specify whether the camera is front-facing, side-facing,
  three-quarter, overhead, low-angle or over-the-shoulder.
- Explain the camera's physical position.
- Characters must focus on the action, other characters or threats,
  not randomly stare into the camera.
- Avoid repetitive camera angles.
- Keep movement physically believable.
- Avoid unnatural floating, sliding, teleporting or duplicated movements.

FINAL FRAME:

Describe the exact final positions, body directions, expressions,
environment and camera framing.

The final frame must be suitable for the next scene.

Return only the complete professional cinematic video scene prompt.
Do not add explanations outside the scene.
"""


# ================= HEADER =================

st.markdown("""
<div style="
    background:linear-gradient(110deg,#172B50,#263C60);
    border:1px solid #49668F;
    border-radius:18px;
    padding:24px;
    margin-bottom:20px;
">
<h1 style="margin:0;color:#F3C66A!important;">
🎬 AI MOVIE STUDIO
</h1>
<p style="margin-top:8px;color:#D5E1F5;">
Create Hollywood Stories • Design Characters • Generate Cinematic Scenes
</p>
</div>
""", unsafe_allow_html=True)


# ================= SIDEBAR =================

with st.sidebar:

    st.markdown("## ⚙️ AI SETTINGS")
    st.info("AI Model: Gemini 3.1 Flash-Lite")

    st.divider()

    st.markdown("### 🎥 Movie Settings")

    lock = st.checkbox(
        "Character Consistency Lock",
        value=True
    )

    realistic = st.checkbox(
        "Hollywood Photorealism",
        value=True
    )

    dialogue = st.checkbox(
        "Sparse Natural Dialogue",
        value=True
    )

    st.divider()

    st.caption("AI MOVIE STUDIO")
    st.caption("Powered by Google Gemini")


# ================= MOVIE TITLE =================

st.markdown("## 🎞️ 01 — START YOUR MOVIE")

title = st.text_input(
    "🎬 Enter Your Movie Story Title",
    key="movie_title_input",
    placeholder="Example: THE LAST DRAGON"
)


# ================= 20 MOVIE IDEAS =================

st.markdown("### 💡 GENERATE 20 STORY IDEAS")

st.write(
    "Pehle apni movie ka title likhein. "
    "AI isi title ke mutabiq 20 different story ideas Roman Urdu mein banayega."
)

if st.button("✨ GENERATE 20 MOVIE IDEAS", key="ideas_btn"):

    if not title.strip():
        st.warning("Please enter your movie title first.")

    else:

        with st.spinner("Creating 20 unique movie ideas in Roman Urdu..."):

            ideas_prompt = f"""
MOVIE TITLE: {title}

Create EXACTLY 20 different and original movie story ideas
based on this exact movie title.

IMPORTANT LANGUAGE RULE:
- Write everything in Roman Urdu.
- Use Urdu language written with English/Roman letters.
- Do NOT use Urdu script.
- Do NOT write the ideas in English.

IDEA REQUIREMENTS:
- Every idea must have a different storyline.
- All 20 ideas must relate strongly to the given title.
- Give each idea a short, interesting title or concept.
- Explain each idea in 2 to 3 Roman Urdu sentences.
- Make ideas cinematic, exciting and suitable for a Hollywood movie.
- Use variety in suspense, emotion, action, adventure and twists.
- Do not repeat the same plot with slightly changed wording.
- Do not write the complete movie story.
- Do not generate scenes or character descriptions.

STRICT OUTPUT FORMAT:
Write exactly 20 numbered ideas.
Each idea must be on a separate line.

Return ONLY the 20 ideas.
"""

            result = generate(ideas_prompt)

            if result:

                parsed_ideas = []

                for line in result.splitlines():

                    line = line.strip()

                    if not line:
                        continue

                    match = re.match(
                        r"^\s*\d+\s*[\.\)\-:]\s*(.+)$",
                        line
                    )

                    if match:
                        idea = match.group(1).strip()

                        if idea:
                            parsed_ideas.append(idea)

                if len(parsed_ideas) >= 20:
                    parsed_ideas = parsed_ideas[:20]

                elif len(parsed_ideas) == 0:
                    parsed_ideas = [
                        line.strip()
                        for line in result.splitlines()
                        if line.strip()
                    ]

                st.session_state.movie_ideas = parsed_ideas
                st.session_state.selected_movie_idea = ""

                st.success(
                    f"{len(parsed_ideas)} movie ideas generated!"
                )


# ================= DISPLAY AND SELECT IDEAS =================

if st.session_state.movie_ideas:

    with st.container(border=True):

        st.markdown("### 🎬 YOUR MOVIE IDEAS")

        for index, idea in enumerate(
            st.session_state.movie_ideas,
            start=1
        ):
            st.markdown(f"**{index}.** {idea}")

        st.divider()

        st.markdown("### 👇 CHOOSE YOUR FAVORITE IDEA")

        selected_idea = st.selectbox(
            "Select one story idea:",
            options=["-- Select an idea --"] +
            st.session_state.movie_ideas,
            key="idea_selector"
        )

        if st.button(
            "✅ USE SELECTED IDEA",
            key="use_idea_btn"
        ):

            if selected_idea == "-- Select an idea --":
                st.warning("Please select an idea first.")

            else:
                st.session_state["story_idea_input"] = selected_idea
                st.session_state.selected_movie_idea = selected_idea

                st.success(
                    "Your selected idea has been added to Movie Story Idea!"
                )

        st.download_button(
            "⬇️ DOWNLOAD ALL 20 IDEAS",
            "\n".join(
                f"{i}. {idea}"
                for i, idea in enumerate(
                    st.session_state.movie_ideas,
                    start=1
                )
            ),
            file_name="20_movie_ideas.txt"
        )


# ================= MOVIE SETTINGS =================

st.divider()

st.markdown("## 🎥 MOVIE SETTINGS")

col1, col2 = st.columns(2)

with col1:

    genre = st.selectbox(
        "Movie Genre",
        [
            "Sci-Fi Action",
            "Fantasy Action",
            "Adventure",
            "Survival",
            "Horror",
            "Mystery Thriller",
            "Epic War",
            "Romance",
            "Custom"
        ]
    )

    duration = st.selectbox(
        "Movie Duration",
        [
            "5 minutes",
            "10 minutes",
            "15 minutes",
            "20 minutes",
            "30 minutes",
            "45 minutes",
            "60 minutes"
        ],
        index=4
    )

with col2:

    environment = st.selectbox(
        "Movie Environment",
        [
            "Multiple Locations",
            "Futuristic City",
            "Dense Jungle",
            "Desert",
            "Mountains",
            "Ocean",
            "Ancient Kingdom",
            "Magical World"
        ]
    )

    scene_length = st.selectbox(
        "Video Scene Duration",
        ["10 seconds", "15 seconds", "20 seconds"]
    )

    visual_style = st.selectbox(
        "Visual Quality",
        [
            "Realistic Hollywood Cinematic",
            "Epic Fantasy Realism",
            "Photorealistic Action",
            "Dark Cinematic Thriller"
        ]
    )


# ================= ASPECT RATIO =================

st.markdown("### 📐 SCENE ASPECT RATIO")

aspect_ratio = st.radio(
    "Select your video format:",
    options=["16:9", "9:16"],
    format_func=lambda x: (
        "16:9 — Landscape (YouTube)"
        if x == "16:9"
        else "9:16 — Portrait (Shorts / TikTok)"
    ),
    horizontal=True,
    key="aspect_ratio"
)


st.markdown("### 🎙️ MOVIE DIALOGUE LANGUAGE")

dialogue_language = st.radio(
    "Select dialogue language:",
    options=["English", "Roman Urdu"],
    horizontal=True,
    key="dialogue_language"
)



# ================= STORY IDEA =================

story_idea = st.text_area(
    "💡 Movie Story Idea",
    placeholder="Your selected idea will appear here. You can also write your own idea...",
    height=110,
    key="story_idea_input"
)


# ================= HERO AND VILLAIN =================

col1, col2 = st.columns(2)

with col1:
    hero = st.text_area(
        "🦸 Hero / Heroine Details",
        placeholder="Age, face, hair, clothes, abilities...",
        height=100
    )

with col2:
    villain = st.text_area(
        "👹 Villain Details",
        placeholder="Appearance, powers, motivation...",
        height=100
    )

extra = st.text_area(
    "📝 Additional Instructions",
    placeholder="Any special requirements for your movie...",
    height=80
)


# ================= CONTEXT =================

context = f"""
MOVIE TITLE: {title}
GENRE: {genre}
DURATION: {duration}
ENVIRONMENT: {environment}
SCENE LENGTH: {scene_length}
VISUAL STYLE: {visual_style}
ASPECT RATIO: {aspect_ratio}

STORY IDEA:
{story_idea}

HERO:
{hero or 'Create an original protagonist.'}

VILLAIN:
{villain or 'Create an original antagonist.'}

ADDITIONAL RULES:
{extra}

CHARACTER LOCK:
{lock}. Maintain exact face, age, body, hair,
clothing, accessories and appearance.

VISUAL REALISM:
{realistic}. Use realistic lighting, natural textures
and physically believable movements.

DIALOGUE:
{dialogue}. Keep dialogue purposeful and natural.

Write prompts in professional English.
"""


# ================= STORY GENERATOR =================


st.divider()

st.markdown("## 📖 02 — STORY GENERATOR")

if st.button("✨ GENERATE COMPLETE MOVIE STORY", key="story_btn"):

    if not title.strip():
        st.warning("Please enter your movie title first.")

    elif not story_idea.strip():
        st.warning("Please select a movie idea or write your own story idea.")

    else:

        with st.spinner("Creating your Hollywood movie story..."):

            dialogue_instruction = (
                "Write all character dialogues in English."
                if st.session_state.get("dialogue_language", "English") == "English"
                else "Write all character dialogues in Roman Urdu using English letters only. Do not use Urdu script. Keep all narration, story descriptions, headings and action descriptions in professional English."
            )

            prompt = context + """

Create a complete original Hollywood movie story.

Include:

1. Powerful opening hook.
2. Main characters and motivations.
3. Central conflict.
4. Suspense and action.
5. Original plot twists.
6. Emotional moments.
7. Multiple interesting locations.
8. Major climax.
9. Satisfying ending.

Create a detailed story structure suitable
for the selected movie duration.

Follow the selected movie title and story idea carefully.
Do not replace the selected idea with a different story.

Keep the story internally consistent.
Do not introduce random characters or villains.

IMPORTANT DIALOGUE LANGUAGE:
""" + dialogue_instruction + """

Do not generate individual scenes yet.
"""

            result = generate(prompt)

            if result:

                st.session_state.story = result
                st.session_state.characters = ""
                st.session_state.scenes = []
                st.session_state.scene_number = 0
                st.session_state.movie_context = context
                st.session_state.movie_title = title

                project_data = {
                    "story": st.session_state.story,
                    "characters": st.session_state.characters,
                    "scenes": st.session_state.scenes,
                    "scene_number": st.session_state.scene_number,
                    "movie_context": st.session_state.movie_context,
                    "movie_title": st.session_state.movie_title,
                    "aspect_ratio": st.session_state.aspect_ratio,
                    "dialogue_language": st.session_state.get(
                        "dialogue_language", "English"
                    )
                }

                save_result = storage_request(
                    method="POST",
                    data={
                        "project_data": project_data,
                        "email": st.user.email
                    }
                )

                if not save_result.get("success"):
                    st.error(
                        "Cloudflare save failed: "
                        + str(save_result.get("error", save_result))
                    )

                st.rerun()

            else:
                st.error("Story generation failed. Please try again.")


# DISPLAY GENERATED MOVIE STORY

if st.session_state.story:

    with st.container(border=True):

        st.markdown("### 📖 COMPLETE MOVIE STORY")

        st.code(
            st.session_state.story,
            language=None
        )

        st.download_button(
            "⬇️ DOWNLOAD COMPLETE MOVIE STORY",
            st.session_state.story,
            file_name="complete_movie_story.txt",
            mime="text/plain",
            key="download_complete_movie_story"
            )
            

# ================= CHARACTER BIBLE =================

st.divider()

st.markdown("## 👥 03 — CHARACTER DESIGN STUDIO")

if st.button("🎨 GENERATE CHARACTER BIBLE", key="character_btn"):

    if not st.session_state.story:
        st.warning("Generate the movie story first.")

    else:

        with st.spinner("Designing movie characters..."):

            prompt = st.session_state.movie_context + f"""

MOVIE STORY:
{st.session_state.story}

Create a detailed and highly specific CHARACTER DESIGN BIBLE.

For every important character include:

1. Exact age and apparent age.
2. Face shape and facial features.
3. Skin tone and texture.
4. Exact eye color and distinctive eye features.
5. Hair color, length, texture and hairstyle.
6. Exact height and body structure.
7. Clothing, armor and footwear.
8. Accessories, jewelry and weapons.
9. Scars, marks, tattoos or unique physical details.
10. Personality and behavior.
11. Abilities and limitations.
12. Character purpose in the story.

For each character, write a complete LOCKED VISUAL DESCRIPTION
that can be copied directly into an independent AI video prompt.

IMPORTANT CHARACTER BIBLE RULES:

- Give each character a clearly distinct identity.
- Avoid vague descriptions.
- Do not leave important visual details undefined.
- Do not give the same appearance to different characters.
- Keep the design realistic and suitable for the selected visual style.
- Describe only characters that exist in the movie story.
- Include important creatures and recurring props in separate sections.
- Clearly identify permanent appearance details that must never change.

The CHARACTER BIBLE will be the permanent visual source of truth
for every scene generated later.

Write in professional English.
"""

            result = generate(prompt)

            if result:

                st.session_state.characters = result
                st.session_state.scenes = []
                st.session_state.scene_number = 0

                st.session_state.pop("thumbnail_bytes", None)

                # SAVE CHARACTER BIBLE TO CLOUDFLARE
                project_data = {
                    "story": st.session_state.story,
                    "characters": st.session_state.characters,
                    "scenes": st.session_state.scenes,
                    "scene_number": st.session_state.scene_number,
                    "movie_context": st.session_state.movie_context,
                    "movie_title": st.session_state.movie_title,
                    "aspect_ratio": st.session_state.aspect_ratio,
                    "dialogue_language": st.session_state.get(
                        "dialogue_language", "English"
                    )
                }

                save_result = storage_request(
                    method="POST",
                    data={
                        "project_data": project_data,
                        "email": st.user.email
                    }
                )

                if not save_result.get("success"):
                    st.error(
                        "Cloudflare save failed: "
                        + str(save_result.get("error", save_result))
                    )

                st.rerun()


# DISPLAY CHARACTER BIBLE

if st.session_state.characters:

    with st.container(border=True):

        st.markdown("### 👤 CHARACTER BIBLE")

        st.code(
            st.session_state.characters,
            language=None
        )

        st.download_button(
            "⬇️ DOWNLOAD CHARACTER BIBLE",
            st.session_state.characters,
            file_name="character_bible.txt",
            mime="text/plain",
            key="download_character_bible"
        )
        
 

        

# ================= SCENE GENERATOR =================

                
st.divider()

st.markdown("## 🎥 04 — CINEMATIC SCENE STUDIO")

scene_count = (
    int(duration.split()[0]) * 60
    // int(scene_length.split()[0])
)

col1, col2 = st.columns(2)

with col1:
    st.metric("TOTAL MOVIE SCENES", scene_count)

with col2:
    st.metric(
        "GENERATED SCENES",
        len(st.session_state.scenes)
    )


if st.session_state.story:

    # GENERATE FIRST SCENE
    if not st.session_state.scenes:

        if st.button("🎬 GENERATE SCENE 1", key="first_scene"):

            with st.spinner("Creating cinematic Scene 1..."):

                prompt = build_scene_prompt(
                    scene_number=1,
                    story=st.session_state.story,
                    characters=st.session_state.characters,
                    movie_context=st.session_state.movie_context,
                    scene_length=scene_length,
                    aspect_ratio=aspect_ratio
                )

                dialogue_instruction = (
                    "ALL character dialogues must be in English."
                    if st.session_state.get("dialogue_language", "English") == "English"
                    else "ALL character dialogues must be in Roman Urdu using English letters only. Never use Urdu script. Keep scene descriptions, camera directions, action and visual details in professional English."
                )

                prompt += "\n\nIMPORTANT DIALOGUE LANGUAGE:\n" + dialogue_instruction

                result = generate(prompt)

                if result:
                    st.session_state.scenes = [result]
                    st.session_state.scene_number = 1

                        
                    # SAVE FIRST SCENE TO CLOUDFLARE
                    project_data = {
                        "story": st.session_state.story,
                        "characters": st.session_state.characters,
                        "scenes": st.session_state.scenes,
                        "scene_number": st.session_state.scene_number,
                        "movie_context": st.session_state.movie_context,
                        "movie_title": st.session_state.movie_title,
                        "aspect_ratio": st.session_state.aspect_ratio,
                        "dialogue_language": st.session_state.get(
                            "dialogue_language", "English"
                        )
                    }

                    save_result = storage_request(
                        method="POST",
                        data={
                            "project_data": project_data,
                            "email": st.user.email
                        }
                    )

                    if not save_result.get("success"):
                        st.error(
                            "Cloudflare save failed: " + str(save_result)
                        )

                    time.sleep(1.5)
                    st.rerun()

    # DISPLAY LATEST SCENE
    if st.session_state.scenes:

        current = st.session_state.scenes[-1]

        with st.container(border=True):

            st.markdown(
                f"### 🎞️ SCENE {st.session_state.scene_number}"
            )

            st.code(
                current,
                language=None
            )

            st.download_button(
                "⬇️ DOWNLOAD THIS SCENE",
                current,
                file_name=f"scene_{st.session_state.scene_number}.txt"
            )

        # GENERATE NEXT SCENE
        if st.session_state.scene_number < scene_count:

            if st.button(
                "➡️ GENERATE NEXT SCENE",
                key=f"next_{st.session_state.scene_number}"
            ):

                previous = st.session_state.scenes[-1]

                with st.spinner("Creating next continuous scene..."):

                    prompt = build_scene_prompt(
                        scene_number=st.session_state.scene_number + 1,
                        story=st.session_state.story,
                        characters=st.session_state.characters,
                        movie_context=st.session_state.movie_context,
                        scene_length=scene_length,
                        aspect_ratio=aspect_ratio,
                        previous_scene=previous
                    )

                    dialogue_instruction = (
                        "ALL character dialogues must be in English."
                        if st.session_state.get(
                            "dialogue_language", "English"
                        ) == "English"
                        else "ALL character dialogues must be in Roman Urdu using English letters only. Never use Urdu script. Keep scene descriptions, camera directions, action and visual details in professional English."
                    )

                    prompt += (
                        "\n\nIMPORTANT DIALOGUE LANGUAGE:\n"
                        + dialogue_instruction
                    )

                    result = generate(prompt)

                    if result:

                        # REPLACE PREVIOUS SCENE
                        st.session_state.scenes = [result]
                        st.session_state.scene_number += 1

                        # SAVE NEXT SCENE TO CLOUDFLARE
                        project_data = {
                            "story": st.session_state.story,
                            "characters": st.session_state.characters,
                            "scenes": st.session_state.scenes,
                            "scene_number": st.session_state.scene_number,
                            "movie_context": st.session_state.movie_context,
                            "movie_title": st.session_state.movie_title,
                            "aspect_ratio": st.session_state.aspect_ratio,
                            "dialogue_language": st.session_state.get(
                                "dialogue_language", "English"
                            )
                        }

                        save_result = storage_request(
                            method="POST",
                            data={
                                "project_data": project_data,
                                "email": st.user.email
                            }
                        )

                        if not save_result.get("success"):
                            st.error(
                                "Cloudflare save failed: "
                                + str(save_result)
                            )

                        time.sleep(1.5)
                        st.rerun()

                    else:
                        st.error(
                            "Scene generation failed. Please try again."
                        )

    # DOWNLOAD ALL GENERATED SCENES

all_scenes_text = ""

for index, scene in enumerate(st.session_state.scenes, start=1):
    all_scenes_text += (
        f"================ SCENE {index} ================\n\n"
        f"{scene}\n\n"
    )

st.download_button(
    label="⬇️ DOWNLOAD ALL GENERATED SCENES",
    data=all_scenes_text,
    file_name="all_movie_scenes.txt",
    mime="text/plain",
    key="download_all_generated_scenes"
)


# ================= PROJECT PROGRESS =================

if st.session_state.story:

    st.divider()
    st.markdown("### 📊 MOVIE PROJECT PROGRESS")

    progress = min(
        len(st.session_state.scenes) / max(scene_count, 1),
        1.0
    )

    st.progress(progress)

    st.write(
        f"Generated {len(st.session_state.scenes)} "
        f"out of {scene_count} planned scenes."
    )


# ================= RESET PROJECT =================

st.divider()

st.markdown("## 🔄 PROJECT CONTROLS")

if st.button("🗑️ RESET ENTIRE MOVIE PROJECT", key="reset_project"):

    keys_to_reset = [
        "story",
        "characters",
        "scenes",
        "scene_number",
        "movie_context",
        "movie_ideas",
        "selected_movie_idea",
        "story_idea_input"
    ]

    # Reset project data
    st.session_state.story = ""
    st.session_state.characters = ""
    st.session_state.scenes = []
    st.session_state.scene_number = 0
    st.session_state.movie_context = ""
    st.session_state.movie_ideas = []

    # Remove widget states safely
    for key in keys_to_reset:
        if key in st.session_state:
            del st.session_state[key]

    # Clear saved project from Local Storage
    localS.setItem(SAVE_KEY, json.dumps({}))

    st.rerun()
        
