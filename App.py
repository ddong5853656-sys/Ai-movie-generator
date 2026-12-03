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
        if st.button(
            "🔐 Continue with Google",
            type="primary",
            use_container_width=True
        ):
            st.login()

    st.stop()


# -------------------- CLOUDFLARE CONNECTION --------------------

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
        raw = json.dumps(
            data,
            separators=(",", ":")
        ).encode("utf-8")

        return base64.urlsafe_b64encode(
            raw
        ).decode().rstrip("=")

    encoded_header = encode_part(header)
    encoded_payload = encode_part(payload)

    message = encoded_header + "." + encoded_payload

    signature = hmac.new(
        secret.encode("utf-8"),
        message.encode("utf-8"),
        hashlib.sha256,
    ).digest()

    encoded_signature = base64.urlsafe_b64encode(
        signature
    ).decode().rstrip("=")

    return message + "." + encoded_signature


def cloudflare_request(endpoint, method="GET", data=None):

    try:
        token = create_cloudflare_token()

        worker_url = st.secrets[
            "cloudflare"
        ]["worker_url"].rstrip("/")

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
        return {
            "success": False,
            "error": str(error)
        }


def storage_request(method="GET", data=None):

    try:
        token = create_cloudflare_token()

        worker_url = st.secrets[
            "cloudflare"
        ]["storage_worker_url"].rstrip("/")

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
        return {
            "success": False,
            "error": str(error)
        }


# -------------------- GEMINI --------------------

try:
    client = genai.Client(
        api_key=st.secrets["GEMINI_API_KEY"]
    )
except Exception as error:
    client = None


MODEL_NAME = "gemini-3.1-flash-lite"


def generate(prompt):

    if client is None:
        st.error(
            "Gemini API client could not be initialized. "
            "Please check GEMINI_API_KEY in Streamlit Secrets."
        )
        return None

    if not prompt or not str(prompt).strip():
        st.error("Generation prompt is empty.")
        return None

    for attempt in range(3):

        try:

            response = client.models.generate_content(
                model=MODEL_NAME,
                contents=prompt,
            )

            result = response.text

            if result and result.strip():
                return result.strip()

            if attempt < 2:

                st.warning(
                    "Google AI returned an empty response. "
                    "Retrying..."
                )

                time.sleep(2 ** (attempt + 1))

            else:

                st.error(
                    "Google AI returned an empty response "
                    "after 3 attempts."
                )

                return None

        except Exception as error:

            message = str(error).upper()

            temporary = any(
                code in message
                for code in (
                    "503",
                    "UNAVAILABLE",
                    "500",
                    "INTERNAL",
                    "504",
                    "DEADLINE_EXCEEDED",
                    "429",
                    "RESOURCE_EXHAUSTED",
                    "RATE LIMIT",
                    "TIMEOUT",
                )
            )

            if temporary and attempt < 2:

                wait = 2 ** (attempt + 1)

                st.warning(
                    f"Google AI temporarily unavailable. "
                    f"Retrying in {wait} seconds..."
                )

                time.sleep(wait)

            else:

                st.error(
                    f"Gemini API Error: {error}"
                )

                return None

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

# Load the user's current saved project once.
# Current Cloudflare endpoint stores ONE active project per user.

if not st.session_state.saved_project_loaded:
    loaded = storage_request("GET")

    if loaded.get("success"):
        saved = loaded.get("project")

        if isinstance(saved, dict):
            for key, value in saved.items():
                if key in DEFAULTS or key in st.session_state:
                    st.session_state[key] = value

            st.session_state.studio_category = saved.get(
                "studio_category",
                st.session_state.studio_category
            )

            st.session_state.studio_duration = saved.get(
                "studio_duration",
                st.session_state.studio_duration
            )

            st.session_state.studio_aspect_ratio = saved.get(
                "studio_aspect_ratio",
                st.session_state.studio_aspect_ratio
            )

            st.session_state.studio_dialogue_language = saved.get(
                "studio_dialogue_language",
                saved.get("dialogue_language", "English")
            )

    else:
        st.sidebar.warning(
            "Cloud project could not be loaded: "
            + str(loaded.get("error", loaded))
        )

    st.session_state.saved_project_loaded = True


# -------------------- PROJECT DATA --------------------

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

        "aspect_ratio": (
            "9:16"
            if st.session_state.studio_aspect_ratio.startswith("9:16")
            else "16:9"
        ),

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

    st.error(
        "Cloudflare save failed: "
        + str(result.get("error", result))
    )

    return False


# -------------------- NAVIGATION --------------------

def go(view, tool=None):

    st.session_state.studio_view = view

    if tool:
        st.session_state.studio_selected_tool = tool

    st.rerun()


# -------------------- DURATION CONVERTER --------------------

def duration_seconds(value):

    match = re.search(
        r"(\d+)\s*(second|seconds|sec|minute|minutes|min)",
        str(value).lower()
    )

    if not match:
        return 600

    amount = int(match.group(1))
    unit = match.group(2)

    return amount if unit.startswith("sec") else amount * 60


# -------------------- VISUAL THEME --------------------

st.markdown("""
<style>

.stApp {
  background: radial-gradient(
      ellipse at top left,
      #172747 0%,
      transparent 45%
  ),
  linear-gradient(
      135deg,
      #080E1D 0%,
      #0B1428 55%,
      #101B32 100%
  );
  color:#F4F5F8;
}

[data-testid="stSidebar"] {
  background:linear-gradient(
      180deg,
      #101C36,
      #080F20
  );
  border-right:1px solid #293D62;
}

.block-container {
  max-width:1250px;
  padding-top:1.5rem;
  padding-bottom:3rem;
}

h1,h2,h3,h4 {
  color:#F3C66A !important;
}

p,label {
  color:#D7DFEC;
}

div.stButton>button,
div.stDownloadButton>button {

  background:linear-gradient(
      135deg,
      #F3C66A,
      #C89535
  );

  color:#101827 !important;
  border:1px solid #F5D58A;
  border-radius:10px;
  min-height:43px;
  font-weight:700;
}

div.stButton>button:hover,
div.stDownloadButton>button:hover {

  background:linear-gradient(
      135deg,
      #FFE19A,
      #E0AC4B
  );

  color:#080E1D !important;
}

div[data-testid="stVerticalBlockBorderWrapper"] {

  background:rgba(20,35,61,.72);
  border:1px solid rgba(243,198,106,.22);
  border-radius:14px;
}

.stTextInput input,
.stTextArea textarea,
.stSelectbox div[data-baseweb="select"]>div {

  background:#132541 !important;
  color:white !important;
}

hr {
  border-color:rgba(243,198,106,.2);
}

</style>
""", unsafe_allow_html=True)


# -------------------- HEADER --------------------

def header():

    st.markdown("""
    <div style="padding:20px 8px;text-align:center">

      <div style="
        font-size:12px;
        letter-spacing:5px;
        color:#D6AD58;
        font-weight:700
      ">
        YOUR CREATIVE WORKSPACE
      </div>

      <h1 style="
        font-size:clamp(30px,5vw,46px);
        margin:8px 0
      ">
        🎬 AI MOVIE STUDIO
      </h1>

      <p style="color:#B8C4D6">
        Imagine. Create. Direct. Bring Your Stories to Life.
      </p>

    </div>
    """, unsafe_allow_html=True)


# -------------------- SIDEBAR --------------------

with st.sidebar:

    st.markdown("## ⚙️ AI SETTINGS")

    st.caption(f"Model: {MODEL_NAME}")
    st.caption(f"Signed in: {st.user.email}")

    st.checkbox(
        "Character Consistency Lock",
        key="character_lock"
    )

    st.checkbox(
        "Hollywood Photorealism",
        key="photorealism"
    )

    st.checkbox(
        "Sparse Natural Dialogue",
        key="sparse_dialogue"
    )

    st.divider()

    if st.button(
        "🔗 TEST CLOUDFLARE CONNECTION",
        use_container_width=True
    ):

        result = cloudflare_request("/api/me")

        if result.get("success"):
            st.success("Cloudflare connected.")
        else:
            st.error(str(result.get("error", result)))

    if st.button(
        "🚪 LOG OUT",
        use_container_width=True
    ):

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

Every scene must work independently.
Do not write "same as previous scene".

"""


def dialogue_rule():

    if st.session_state.studio_dialogue_language == "English":

        return "All character dialogue must be in English."

    return (
        "All character dialogue must be in Roman Urdu using English letters only. "
        "Never use Urdu script. Keep narration, scene descriptions, camera directions "
        "and visual details in professional English."
    )


# -------------------- SCENE PROMPT BUILDER --------------------

def build_scene_prompt(scene_number, previous_scene=None):

    previous_text = ""

    if previous_scene:

        previous_text = f"""

PREVIOUS SCENE FINAL OUTPUT:

{previous_scene}

CONTINUITY:

Start from the exact previous final frame.

Preserve screen geography, positions, body direction, movement,
costumes, props, injuries and lighting.

Continue naturally.

Do not repeat events, teleport, create unexplained time jumps
or reset positions.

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

Duration:
{st.session_state.project_scene_length}

Aspect ratio:
{"9:16 portrait" if st.session_state.studio_aspect_ratio.startswith("9:16") else "16:9 widescreen"}.


Create a professional live-action Hollywood cinematic video prompt.

Include:

1. Scene title.
2. Location and atmosphere.
3. Exact visible character descriptions.
4. Screen geography and body direction.
5. Camera position, angle and lens.
6. Camera movement.
7. Second-by-second action progression.
8. Natural physical movement.
9. Purposeful dialogue.
10. Sound atmosphere where useful.
11. Exact final frame for continuity.

No direct camera eye contact unless the story requires it.

Avoid plastic skin, cartoon styling, unexplained teleportation,
duplicated characters and repetitive shots.

Dialogue language:
{dialogue_rule()}

Return only the complete scene prompt.

"""

# ============================================================
# PART 3 — DASHBOARD + PROJECT CREATION + PROJECT CENTER
# ============================================================


# -------------------- STUDIO CATEGORIES --------------------

STUDIO_CATEGORIES = [
    "Movies",
    "Short Films",
    "YouTube Videos",
    "Stories",
    "Documentaries",
    "Animation",
    "Advertisements",
    "Educational Videos",
    "Custom Project",
]


STUDIO_DURATIONS = [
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
    "Custom Duration",
]


STUDIO_TOOLS = [
    ("💡", "AI Idea Studio", "Generate original concepts and story ideas."),
    ("📖", "Story Generator", "Create complete cinematic stories."),
    ("✍️", "Script Generator", "Build scripts with scenes and dialogue."),
    ("👥", "Character Bible", "Create and preserve character identities."),
    ("🌍", "Location & World Builder", "Design locations and fictional worlds."),
    ("🎒", "Object & Asset Generator", "Define important objects and visual assets."),
    ("🎬", "Scene Generator", "Generate cinematic video scenes."),
    ("🖼️", "Thumbnail Studio", "Prepare thumbnail concepts and prompts."),
]


# -------------------- PROJECT RESET --------------------

def start_new_project(
    title,
    category,
    duration,
    aspect_ratio,
    dialogue_language,
):

    # Reset only project content.
    # Keep login, API connections and global app settings intact.

    st.session_state.movie_title = title.strip() or "UNTITLED PROJECT"
    st.session_state.movie_title_input = st.session_state.movie_title

    st.session_state.story = ""
    st.session_state.characters = ""
    st.session_state.scenes = []
    st.session_state.scene_number = 0
    st.session_state.movie_context = ""

    st.session_state.movie_ideas = []
    st.session_state.selected_movie_idea = ""
    st.session_state.story_idea_input = ""

    st.session_state.generated_script = ""
    st.session_state.generated_world = ""
    st.session_state.generated_asset = ""

    st.session_state.studio_category = category
    st.session_state.studio_duration = duration
    st.session_state.studio_aspect_ratio = aspect_ratio
    st.session_state.studio_dialogue_language = dialogue_language

    st.session_state.saved_project_loaded = True
    st.session_state.project_id = ""

    st.session_state.studio_selected_tool = "Story Generator"
    st.session_state.studio_view = "workspace"

    # Save initial project to Cloudflare.
    # Existing endpoint currently supports one active project per user.
    save_project(show_message=False)

    st.rerun()


# -------------------- DASHBOARD --------------------

def show_dashboard():

    header()

    st.markdown("## Welcome to Your Creative Studio")

    st.write(
        "Create movies, short films, stories, documentaries, "
        "YouTube videos and other cinematic projects."
    )

    st.divider()

    left, right = st.columns(2)

    with left:

        st.markdown("### 🚀 Start Creating")

        if st.button(
            "➕ CREATE NEW PROJECT",
            use_container_width=True,
            type="primary",
        ):
            go("new_project")

    with right:

        st.markdown("### 📂 Your Workspace")

        if st.button(
            "📁 MY PROJECT",
            use_container_width=True,
        ):
            go("my_projects")

    st.divider()

    st.markdown("### Continue Working")

    has_content = any([
        bool(st.session_state.story),
        bool(st.session_state.characters),
        bool(st.session_state.scenes),
        bool(st.session_state.generated_script),
        bool(st.session_state.generated_world),
        bool(st.session_state.generated_asset),
    ])

    if has_content:

        st.info(
            f"Your current project: "
            f"**{st.session_state.movie_title}**"
        )

        if st.button(
            "▶️ CONTINUE CURRENT PROJECT",
            use_container_width=True,
        ):
            go("workspace")

    else:

        st.caption(
            "No active project is currently open. "
            "Create a project to begin."
        )

    st.divider()

    st.markdown("### 🎥 Choose a Creative Tool")

    columns = st.columns(2)

    for index, item in enumerate(STUDIO_TOOLS):

        emoji, tool_name, description = item

        with columns[index % 2]:

            with st.container(border=True):

                st.markdown(f"### {emoji} {tool_name}")

                st.caption(description)

                if st.button(
                    f"OPEN {tool_name.upper()}",
                    key=f"dashboard_tool_{index}",
                    use_container_width=True,
                ):

                    if not has_content:
                        st.warning(
                            "Please create a project first."
                        )
                        st.session_state.studio_view = "new_project"
                        st.rerun()

                    else:
                        go("workspace", tool_name)

    st.divider()

    st.markdown("### 🌟 Project Types")

    category_columns = st.columns(3)

    for index, category in enumerate(STUDIO_CATEGORIES):

        with category_columns[index % 3]:

            if st.button(
                category,
                key=f"category_{index}",
                use_container_width=True,
            ):

                st.session_state.studio_category = category
                go("new_project")


# -------------------- NEW PROJECT PAGE --------------------

def show_new_project():

    header()

    st.markdown("## ➕ Create a New Project")

    st.write(
        "Choose your project type and basic settings. "
        "You can change creative settings later."
    )

    st.warning(
        "Cloudflare storage is currently configured for one active "
        "project per account. Starting and saving a new project may "
        "replace the previously saved active project. "
        "Multi-project storage requires a Cloudflare Worker and D1 upgrade."
    )

    with st.form("new_project_form"):

        project_title = st.text_input(
            "Project Title",
            value="",
            placeholder="Enter your movie or video title",
        )

        category = st.selectbox(
            "Project Category",
            STUDIO_CATEGORIES,
            index=(
                STUDIO_CATEGORIES.index(
                    st.session_state.studio_category
                )
                if st.session_state.studio_category in STUDIO_CATEGORIES
                else 0
            ),
        )

        duration = st.selectbox(
            "Project Duration",
            STUDIO_DURATIONS,
            index=(
                STUDIO_DURATIONS.index(
                    st.session_state.studio_duration
                )
                if st.session_state.studio_duration in STUDIO_DURATIONS
                else 6
            ),
        )

        custom_duration = ""

        if duration == "Custom Duration":

            custom_duration = st.text_input(
                "Custom Duration",
                placeholder="Example: 25 minutes or 90 seconds",
            )

        aspect_ratio = st.selectbox(
            "Video Aspect Ratio",
            [
                "16:9 Landscape",
                "9:16 Portrait",
            ],
            index=(
                1
                if st.session_state.studio_aspect_ratio.startswith("9:16")
                else 0
            ),
        )

        dialogue_language = st.selectbox(
            "Dialogue Language",
            [
                "English",
                "Roman Urdu",
            ],
            index=(
                1
                if st.session_state.studio_dialogue_language == "Roman Urdu"
                else 0
            ),
        )

        submitted = st.form_submit_button(
            "🚀 CREATE PROJECT",
            use_container_width=True,
        )

        if submitted:

            if not project_title.strip():

                st.error("Please enter a project title.")

            elif duration == "Custom Duration" and not custom_duration.strip():

                st.error("Please enter your custom duration.")

            else:

                final_duration = (
                    custom_duration.strip()
                    if duration == "Custom Duration"
                    else duration
                )

                start_new_project(
                    title=project_title,
                    category=category,
                    duration=final_duration,
                    aspect_ratio=aspect_ratio,
                    dialogue_language=dialogue_language,
                )

    if st.button(
        "⬅️ BACK TO DASHBOARD",
        use_container_width=True,
    ):
        go("dashboard")


# -------------------- MY PROJECT PAGE --------------------

def show_my_projects():

    header()

    st.markdown("## 📁 My Projects")

    st.caption(
        "Your account's currently stored Cloudflare project."
    )

    result = storage_request("GET")

    if result.get("success"):

        saved_project = result.get("project")

        if isinstance(saved_project, dict):

            saved_title = saved_project.get(
                "movie_title",
                "Untitled Project",
            )

            st.markdown("### 🎬 " + str(saved_title))

            st.write(
                "Category: "
                + str(saved_project.get("studio_category", "Not specified"))
            )

            st.write(
                "Duration: "
                + str(saved_project.get("studio_duration", "Not specified"))
            )

            saved_scenes = saved_project.get("scenes", [])

            st.write(
                "Saved scenes: "
                + str(len(saved_scenes) if isinstance(saved_scenes, list) else 0)
            )

            if st.button(
                "▶️ OPEN SAVED PROJECT",
                use_container_width=True,
            ):

                for key, value in saved_project.items():

                    if key in DEFAULTS or key in st.session_state:
                        st.session_state[key] = value

                st.session_state.saved_project_loaded = True

                go("workspace")

        else:

            st.info(
                "No saved project was returned by Cloudflare."
            )

    else:

        st.error(
            "Could not retrieve your Cloudflare project: "
            + str(result.get("error", result))
        )

    st.divider()

    if st.button(
        "➕ CREATE NEW PROJECT",
        use_container_width=True,
    ):
        go("new_project")

    if st.button(
        "⬅️ BACK TO DASHBOARD",
        use_container_width=True,
    ):
        go("dashboard")


# -------------------- PROJECT SETTINGS PAGE --------------------

def show_project_settings():

    header()

    st.markdown("## ⚙️ Project Settings")

    st.text_input(
        "Project Title",
        key="movie_title_input",
    )

    selected_category = st.selectbox(
        "Project Category",
        STUDIO_CATEGORIES,
        index=(
            STUDIO_CATEGORIES.index(st.session_state.studio_category)
            if st.session_state.studio_category in STUDIO_CATEGORIES
            else 0
        ),
        key="settings_category",
    )

    selected_duration = st.selectbox(
        "Project Duration",
        STUDIO_DURATIONS,
        index=(
            STUDIO_DURATIONS.index(st.session_state.studio_duration)
            if st.session_state.studio_duration in STUDIO_DURATIONS
            else 6
        ),
        key="settings_duration",
    )

    selected_ratio = st.selectbox(
        "Aspect Ratio",
        ["16:9 Landscape", "9:16 Portrait"],
        index=(
            1
            if st.session_state.studio_aspect_ratio.startswith("9:16")
            else 0
        ),
        key="settings_ratio",
    )

    selected_language = st.selectbox(
        "Dialogue Language",
        ["English", "Roman Urdu"],
        index=(
            1
            if st.session_state.studio_dialogue_language == "Roman Urdu"
            else 0
        ),
        key="settings_language",
    )

    if st.button(
        "💾 SAVE PROJECT SETTINGS",
        use_container_width=True,
    ):

        st.session_state.movie_title = (
            st.session_state.movie_title_input.strip()
            or "UNTITLED PROJECT"
        )

        st.session_state.studio_category = selected_category
        st.session_state.studio_duration = selected_duration
        st.session_state.studio_aspect_ratio = selected_ratio
        st.session_state.studio_dialogue_language = selected_language

        if save_project(show_message=True):
            st.success("Project settings updated.")

    if st.button(
        "⬅️ BACK TO WORKSPACE",
        use_container_width=True,
    ):
        go("workspace")

# ============================================================
# PART 4 — AI IDEA STUDIO + STORY + SCRIPT + CHARACTER BIBLE
# ============================================================


# -------------------- IDEA HELPERS --------------------

def parse_idea_list(raw_text):

    ideas = []

    for line in raw_text.splitlines():

        line = line.strip()

        if not line:
            continue

        # Remove common numbering and bullet formats.
        line = re.sub(
            r"^(?:IDEA\s*)?\d{1,2}\s*[\.\:\-\)]\s*",
            "",
            line,
            flags=re.IGNORECASE,
        )

        line = re.sub(
            r"^[-*•]+\s*",
            "",
            line,
        )

        if not line:
            continue

        if line.lower().startswith(
            ("here are", "these are", "20 ideas", "new ideas")
        ):
            continue

        if line not in ideas:
            ideas.append(line)

    return ideas[:20]


def build_idea_prompt(mode, title="", master_prompt="", previous_ideas=None):

    previous_ideas = previous_ideas or []

    previous_text = "\n".join(
        f"- {idea}" for idea in previous_ideas
    )

    if mode == "title":

        creative_input = f"""
PROJECT TITLE:
{title}

Create concepts inspired by this title.
Do not simply repeat the title in every idea.
Explore different possible genres, conflicts, worlds and emotional directions.
"""

    else:

        creative_input = f"""
USER MASTER PROMPT:
{master_prompt}

Respect the user's core concept, requirements, characters,
genre and creative direction.

Explore different interpretations without changing the
essential idea supplied by the user.
"""

    return f"""

You are an elite Hollywood development executive,
screenwriter and original-story concept creator.

TASK:
Generate EXACTLY 20 genuinely different story or video ideas.

{creative_input}

LANGUAGE:
Write the ideas in Roman Urdu using English letters only.
Never use Urdu script.

QUALITY REQUIREMENTS:

1. Every idea must have a different central concept.
2. Avoid repetitive plots, characters, locations and conflicts.
3. Each idea must have a strong hook.
4. Give each idea a memorable title.
5. Add a short but meaningful story concept.
6. Make concepts suitable for professional cinematic production.
7. Avoid generic or predictable ideas.
8. Use a mixture of emotional, suspenseful, adventurous,
   mysterious, dramatic and original concepts where suitable.
9. Do not copy existing famous movie plots.
10. Do not add explanations outside the 20 ideas.

PREVIOUS IDEAS TO AVOID:

{previous_text if previous_text else "None."}

Do not repeat, reword or slightly modify any previous idea.

OUTPUT FORMAT:

IDEA 1: [Unique Title] — [Short Roman Urdu concept]

IDEA 2: [Unique Title] — [Short Roman Urdu concept]

Continue in this exact format until IDEA 20.

Return exactly 20 ideas.

"""


def generate_twenty_ideas(mode, title="", master_prompt=""):

    if mode == "title" and not title.strip():

        st.error("Please enter a project title first.")
        return

    if mode == "master" and not master_prompt.strip():

        st.error("Please enter your Master Prompt first.")
        return

    existing = st.session_state.get("movie_ideas", [])

    prompt = build_idea_prompt(
        mode=mode,
        title=title,
        master_prompt=master_prompt,
        previous_ideas=existing if mode == "more" else [],
    )

    with st.spinner("Creating 20 original cinematic ideas..."):

        result = generate(prompt)

    if not result:
        return

    new_ideas = parse_idea_list(result)

    if len(new_ideas) < 10:

        st.error(
            "AI returned an incomplete idea list. "
            "Please try generating again."
        )
        return

    if mode == "more":

        previous_normalized = {
            str(item).strip().lower()
            for item in existing
        }

        new_ideas = [
            idea
            for idea in new_ideas
            if idea.strip().lower() not in previous_normalized
        ]

        if not new_ideas:

            st.error(
                "AI did not return sufficiently different ideas. "
                "Please try again."
            )
            return

        st.session_state.movie_ideas = existing + new_ideas

    else:

        st.session_state.movie_ideas = new_ideas

    st.session_state.selected_movie_idea = ""

    save_project(show_message=False)

    st.success(
        f"{len(new_ideas)} ideas generated successfully."
    )


# -------------------- IDEA STUDIO PAGE --------------------


def show_idea_studio():

    header()

    st.markdown("## 💡 AI Idea Studio")

    st.write(
        "Generate original concepts in two different ways, "
        "then ask for 20 more fresh ideas whenever you need inspiration."
    )

    mode = st.radio(
        "Choose your idea generation method:",
        [
            "1. Generate from Title",
            "2. Generate from Master Prompt",
        ],
        horizontal=False,
        key="idea_generation_mode",
    )

    if mode == "1. Generate from Title":

        idea_title = st.text_input(
            "Movie / Video Title",
            value=st.session_state.movie_title,
            placeholder="Example: The Last Sunrise",
            key="idea_title_input",
        )

        if st.button(
            "🎬 GENERATE 20 IDEAS FROM TITLE",
            use_container_width=True,
            type="primary",
        ):

            generate_twenty_ideas(
                mode="title",
                title=idea_title,
            )

    else:

        master_prompt = st.text_area(
            "Your Master Prompt",
            height=200,
            placeholder=(
                "Describe your concept, genre, characters, "
                "world, conflict, emotional direction and anything "
                "you want the AI to follow..."
            ),
            key="idea_master_prompt",
        )

        if st.button(
            "✨ GENERATE 20 IDEAS FROM MASTER PROMPT",
            use_container_width=True,
            type="primary",
        ):

            generate_twenty_ideas(
                mode="master",
                master_prompt=master_prompt,
            )

    st.divider()

    st.markdown("### Your Generated Ideas")

    ideas = st.session_state.get("movie_ideas", [])

    if ideas:

        st.caption(
            f"{len(ideas)} ideas currently available."
        )

        for index, idea in enumerate(ideas):

            with st.container(border=True):

                st.markdown(f"**Idea {index + 1}**")

                st.write(idea)

                if st.button(
                    "✅ SELECT THIS IDEA",
                    key=f"select_movie_idea_{index}",
                    use_container_width=True,
                ):

                    st.session_state.selected_movie_idea = idea
                    st.session_state.story_idea_input = idea
                    st.session_state.movie_context = idea

                    # Update Story Generator widget directly.
                    st.session_state["story_generator_idea"] = idea

                    save_project(show_message=False)

                    st.success(
                        "Idea selected and transferred to Story Generator."
                    )

                    go("workspace", "Story Generator")

        st.divider()

        if st.button(
            "🔄 GENERATE 20 MORE DISTINCT IDEAS",
            use_container_width=True,
            type="primary",
        ):

            generate_twenty_ideas(mode="more")

    else:

        st.info(
            "No ideas generated yet. Choose a method above to begin."
        )

    if st.session_state.selected_movie_idea:

        st.divider()

        st.markdown("### Selected Idea")

        st.write(st.session_state.selected_movie_idea)

        if st.button(
            "📖 CONTINUE TO STORY GENERATOR",
            use_container_width=True,
        ):

            selected_idea = st.session_state.selected_movie_idea

            st.session_state.story_idea_input = selected_idea
            st.session_state.movie_context = selected_idea
            st.session_state["story_generator_idea"] = selected_idea

            go("workspace", "Story Generator")

    if st.button(
        "⬅️ BACK TO DASHBOARD",
        use_container_width=True,
    ):

        go("dashboard")
                

# -------------------- STORY GENERATOR --------------------

def show_story_generator():

    header()

    st.markdown("## 📖 Professional Story Generator")

    st.caption(
        "Create a complete cinematic story using your selected idea "
        "or your own original concept."
    )

    title = st.text_input(
        "Story Title",
        value=st.session_state.movie_title,
        key="story_generator_title",
    )

    idea = st.text_area(
        "Story Idea / Master Concept",
        value=(
            st.session_state.story_idea_input
            or st.session_state.movie_context
        ),
        height=160,
        key="story_generator_idea",
        placeholder="Enter your selected idea or describe your story...",
    )

    genre = st.selectbox(
        "Genre",
        [
            "Adventure", "Action", "Sci-Fi", "Fantasy", "Drama",
            "Thriller", "Mystery", "Horror", "Romance", "Comedy",
            "Documentary", "Family", "Custom",
        ],
        key="story_generator_genre",
    )

    extra_direction = st.text_area(
        "Additional Creative Instructions",
        height=100,
        placeholder=(
            "Optional: Describe the main character, villain, "
            "ending, atmosphere or special requirements."
        ),
        key="story_extra_direction",
    )

    if st.button(
        "📖 GENERATE COMPLETE STORY",
        use_container_width=True,
        type="primary",
    ):

        if not title.strip():
            st.error("Please enter a story title.")

        elif not idea.strip():
            st.error("Please provide a story idea or concept.")

        else:

            story_prompt = f"""
You are a professional Hollywood screenwriter.

Write a complete, original, cinematic story.

PROJECT TITLE:
{title}

CATEGORY:
{st.session_state.studio_category}

GENRE:
{genre}

TARGET DURATION:
{st.session_state.studio_duration}

STORY CONCEPT:
{idea}

ADDITIONAL CREATIVE INSTRUCTIONS:
{extra_direction or "Use your professional creative judgment."}

DIALOGUE LANGUAGE:
{dialogue_rule()}

STORY REQUIREMENTS:

- Create a compelling beginning, middle and ending.
- Establish a strong central conflict.
- Give the protagonist clear motivation and character development.
- Create believable supporting characters and an effective antagonist.
- Use cinematic visual storytelling.
- Maintain logical cause and effect.
- Build suspense and emotional engagement.
- Avoid repetitive scenes and unnecessary exposition.
- Avoid unexplained character or location changes.
- Make the ending satisfying and connected to the story.
- Do not write a summary instead of the complete story.
- Keep the story appropriate to the selected project duration.
- Write scene descriptions and narration in professional English.
- Follow the selected dialogue language for all spoken dialogue.

Return the complete story with a title and clear story sections.
"""

            with st.spinner("Writing your complete cinematic story..."):

                result = generate(story_prompt)

            if result and result.strip():

                st.session_state.movie_title = title.strip()
                st.session_state.movie_title_input = title.strip()
                st.session_state.story = result.strip()
                st.session_state.story_idea_input = idea
                st.session_state.movie_context = idea
                st.session_state.characters = ""
                st.session_state.scenes = []
                st.session_state.scene_number = 0

                save_project(show_message=True)

                st.success("Complete story generated and saved.")

            else:
                st.error(
                    "Story was not generated. Please check the Gemini "
                    "error above and try again."
                )

    # ALWAYS DISPLAY THE SAVED STORY

    saved_story = st.session_state.get("story", "")

    if saved_story:

        st.divider()

        st.markdown("### Generated Story")

        st.code(
            saved_story,
            language="text",
        )

        st.download_button(
            "⬇️ DOWNLOAD STORY",
            data=saved_story,
            file_name="AI_Movie_Story.txt",
            mime="text/plain",
            use_container_width=True,
        )

        if st.button(
            "👥 CREATE CHARACTER BIBLE FROM STORY",
            use_container_width=True,
            type="primary",
        ):
            st.session_state["auto_generate_character_bible"] = True
            go("workspace", "Character Bible")

    if st.button(
        "⬅️ BACK TO DASHBOARD",
        use_container_width=True,
    ):
        go("dashboard")
                
 
            
            
# -------------------- SCRIPT GENERATOR --------------------

def show_script_generator():

    header()

    st.markdown("## ✍️ Professional Script Generator")

    st.caption(
        "Convert your story into a structured production script."
    )

    if not st.session_state.story:

        st.warning(
            "Generate a story first before creating its script."
        )

        if st.button(
            "OPEN STORY GENERATOR",
            use_container_width=True,
        ):

            go("workspace", "Story Generator")

        return

    script_style = st.selectbox(
        "Script Format",
        [
            "Cinematic Screenplay",
            "Production Script",
            "Dialogue-Focused Script",
            "Short Video Script",
            "Documentary Script",
        ],
        key="script_format",
    )

    if st.button(
        "🎞️ GENERATE SCRIPT",
        use_container_width=True,
        type="primary",
    ):

        prompt = f"""

You are an expert film and television scriptwriter.

Convert the following complete story into a professional script.

PROJECT:
{st.session_state.movie_title}

FORMAT:
{script_style}

DURATION:
{st.session_state.studio_duration}

STORY:
{st.session_state.story}

DIALOGUE LANGUAGE:
{dialogue_rule()}

REQUIREMENTS:

- Preserve the original story and its ending.
- Do not invent contradictory events.
- Use professional screenplay formatting.
- Clearly identify scenes and locations.
- Identify characters before their dialogue.
- Write visual actions in professional English.
- Keep spoken dialogue in the selected language.
- Make scene transitions logical.
- Maintain character identity and continuity.
- Avoid unnecessary dialogue and repetitive action.
- Do not add production claims or fake technical metadata.

Return the complete script.

"""

        with st.spinner("Creating professional screenplay..."):

            result = generate(prompt)

        if result:

            st.session_state.generated_script = result

            save_project(show_message=True)

            st.success("Script generated and saved.")

    if st.session_state.generated_script:

        st.divider()

        st.markdown("### Generated Script")

        st.code(
            st.session_state.generated_script,
            language="text",
        )

        st.download_button(
            "⬇️ DOWNLOAD SCRIPT",
            data=st.session_state.generated_script,
            file_name="AI_Movie_Script.txt",
            mime="text/plain",
            use_container_width=True,
        )

    if st.button(
        "⬅️ BACK TO DASHBOARD",
        use_container_width=True,
    ):

        go("dashboard")


# -------------------- CHARACTER BIBLE --------------------

def show_character_bible():

    header()

    st.markdown("## 👥 Professional Character Bible")

    st.caption(
        "Create consistent, production-ready character identities "
        "for your cinematic project."
    )

    if not st.session_state.story:

        st.warning(
            "A complete story is required to generate its character bible."
        )

        if st.button(
            "OPEN STORY GENERATOR",
            use_container_width=True,
        ):
            go("workspace", "Story Generator")

        return

    character_instructions = st.text_area(
        "Additional Character Instructions",
        height=110,
        placeholder=(
            "Optional: Mention a specific character, appearance, "
            "age range, costume or personality requirement."
        ),
        key="character_extra_instructions",
    )

    auto_generate = st.session_state.get(
        "auto_generate_character_bible", False
    )

    generate_clicked = st.button(
        "👥 GENERATE CHARACTER BIBLE",
        use_container_width=True,
        type="primary",
    )

    if generate_clicked or auto_generate:

        st.session_state["auto_generate_character_bible"] = False

        prompt = f"""
You are a professional Hollywood character designer,
casting director and visual continuity supervisor.

Create a detailed CHARACTER BIBLE for this project.

PROJECT TITLE:
{st.session_state.movie_title}

COMPLETE STORY:
{st.session_state.story}

ADDITIONAL USER INSTRUCTIONS:
{character_instructions or "Use the story as the source of truth."}

DIALOGUE LANGUAGE:
{dialogue_rule()}

FOR EVERY IMPORTANT CHARACTER INCLUDE:

1. Character name.
2. Exact approximate age as established by the story.
3. Narrative role.
4. Face shape and defining facial features.
5. Skin tone, only where relevant to the story.
6. Eye colour.
7. Hair colour, style and length.
8. Height and body build.
9. Distinctive marks, scars or identifiers.
10. Personality and behaviour.
11. Clothing and footwear.
12. Accessories and important equipment.
13. Voice and speaking style.
14. Character motivation.
15. Relationships with other characters.

STRICT CONTINUITY:

- Never contradict the supplied story.
- Do not invent unnecessary characters.
- Do not change a character's age, face or physical identity.
- Keep clothing and accessories consistent unless the story
  explicitly changes them.
- Distinguish permanent appearance from temporary dirt,
  injuries, wet clothing or damage.
- Give each character a clear and unique visual identity.
- Avoid generic descriptions.
- Make descriptions useful for photorealistic video generation.

Return a complete, clearly organized Character Bible.
"""

        with st.spinner("Building the character identity bible..."):

            result = generate(prompt)

        if result:

            st.session_state.characters = result

            save_project(show_message=True)

            st.success("Character Bible generated and saved.")

        else:

            st.error(
                "Character Bible generation failed. Please try again."
            )

    if st.session_state.characters:

        st.divider()

        st.markdown("### Character Bible")

        st.code(
            st.session_state.characters,
            language="text",
        )

        st.download_button(
            "⬇️ DOWNLOAD CHARACTER BIBLE",
            data=st.session_state.characters,
            file_name="AI_Movie_Character_Bible.txt",
            mime="text/plain",
            use_container_width=True,
        )

    if st.button(
        "⬅️ BACK TO DASHBOARD",
        use_container_width=True,
    ):
        go("dashboard")

# ============================================================
# PART 5 — WORLD BUILDER + ASSET GENERATOR + SCENE GENERATOR
#          + THUMBNAIL STUDIO + COMPLETE WORKSPACE ROUTER
# ============================================================


# -------------------- IDEA STUDIO: MORE IDEAS IMPROVEMENT --------------------
# Preserve the original title or master prompt for future idea batches.

if "idea_source_mode" not in st.session_state:
    st.session_state.idea_source_mode = "title"

if "idea_source_text" not in st.session_state:
    st.session_state.idea_source_text = ""


# Replace the earlier function so More Ideas uses the original input.
def generate_twenty_ideas(mode, title="", master_prompt=""):

    existing = st.session_state.get("movie_ideas", [])

    if mode == "title":

        if not title.strip():
            st.error("Please enter a project title first.")
            return

        st.session_state.idea_source_mode = "title"
        st.session_state.idea_source_text = title.strip()

        prompt = build_idea_prompt(
            mode="title",
            title=title,
        )

    elif mode == "master":

        if not master_prompt.strip():
            st.error("Please enter your Master Prompt first.")
            return

        st.session_state.idea_source_mode = "master"
        st.session_state.idea_source_text = master_prompt.strip()

        prompt = build_idea_prompt(
            mode="master",
            master_prompt=master_prompt,
        )

    else:

        source_mode = st.session_state.idea_source_mode
        source_text = st.session_state.idea_source_text

        if not source_text.strip():
            st.error(
                "Generate your first batch of ideas before asking for more."
            )
            return

        if source_mode == "title":

            prompt = build_idea_prompt(
                mode="title",
                title=source_text,
                previous_ideas=existing,
            )

        else:

            prompt = build_idea_prompt(
                mode="master",
                master_prompt=source_text,
                previous_ideas=existing,
            )

        prompt += """

IMPORTANT:
Return 20 completely new ideas.
Do not repeat previous ideas or use slightly changed versions.
Every new idea must have a different central conflict and concept.
"""

    with st.spinner("Generating 20 original ideas..."):

        result = generate(prompt)

    if not result:
        return

    new_ideas = parse_idea_list(result)

    if len(new_ideas) < 20:

        st.error(
            f"Only {len(new_ideas)} ideas were recognized. "
            "Please try again to get a complete batch of 20."
        )
        return

    if mode == "more":

        previous_normalized = {
            str(item).strip().lower()
            for item in existing
        }

        new_ideas = [
            idea
            for idea in new_ideas
            if idea.strip().lower() not in previous_normalized
        ]

        if len(new_ideas) < 20:

            st.warning(
                "Some ideas were duplicates. "
                "Please generate another batch for 20 fresh ideas."
            )

            if new_ideas:
                st.session_state.movie_ideas = existing + new_ideas
                save_project(show_message=False)

            return

        st.session_state.movie_ideas = existing + new_ideas

    else:

        st.session_state.movie_ideas = new_ideas

    st.session_state.selected_movie_idea = ""

    save_project(show_message=False)

    st.success("20 ideas generated and saved to your project.")


# -------------------- LOCATION & WORLD BUILDER --------------------

def show_world_builder():

    header()

    st.markdown("## 🌍 Location & World Builder")

    st.write(
        "Design the visual world of your project, including "
        "locations, environments, atmosphere and geography."
    )

    world_direction = st.text_area(
        "World / Location Requirements",
        height=150,
        placeholder=(
            "Describe the world you want: modern city, desert planet, "
            "historical kingdom, futuristic civilization, real locations, "
            "climate, architecture or atmosphere..."
        ),
        key="world_builder_direction",
    )

    world_style = st.selectbox(
        "World Design Style",
        [
            "Realistic Hollywood Cinematic",
            "Photorealistic Sci-Fi",
            "Historical Realism",
            "Fantasy Realism",
            "Documentary Realism",
            "Stylized Animation",
            "Custom",
        ],
        key="world_builder_style",
    )

    if st.button(
        "🌍 BUILD PROJECT WORLD",
        use_container_width=True,
        type="primary",
    ):

        if not st.session_state.story:

            st.error(
                "Generate a story first so the world matches your project."
            )

        else:

            prompt = f"""

You are an expert production designer, location scout,
world-building artist and cinematic environment director.

PROJECT:
{st.session_state.movie_title}

COMPLETE STORY:
{st.session_state.story}

USER WORLD REQUIREMENTS:
{world_direction or "Create a world based on the story."}

VISUAL STYLE:
{world_style}

Create a professional WORLD AND LOCATION BIBLE.

Include:

1. Overall world identity and visual language.
2. Geographic structure and important regions.
3. Every important story location.
4. Architecture and environmental details.
5. Weather, climate and natural conditions.
6. Time-of-day possibilities.
7. Lighting and colour atmosphere.
8. Important visual landmarks.
9. How locations connect geographically.
10. Location-specific continuity rules.
11. Distinct visual identity for every location.
12. Practical cinematic environment descriptions.

QUALITY RULES:

- Locations must serve the actual story.
- Do not repeat the same environment unnecessarily.
- Avoid introducing locations that contradict the story.
- Keep geography logical.
- Preserve important location details between scenes.
- Use professional live-action cinematic descriptions.
- Avoid cartoon-like or artificial environments unless requested.
- Do not add characters or story events.

Return a detailed, production-ready World and Location Bible.

"""

            with st.spinner("Designing your cinematic world..."):

                result = generate(prompt)

            if result:

                st.session_state.generated_world = result

                save_project(show_message=True)

                st.success("World and locations generated and saved.")

    if st.session_state.generated_world:

        st.divider()

        st.markdown("### Generated World Bible")

        st.code(
            st.session_state.generated_world,
            language="text",
        )

        st.download_button(
            "⬇️ DOWNLOAD WORLD BIBLE",
            data=st.session_state.generated_world,
            file_name="AI_Movie_World_Bible.txt",
            mime="text/plain",
            use_container_width=True,
        )

    if st.button(
        "⬅️ BACK TO DASHBOARD",
        use_container_width=True,
    ):

        go("dashboard")


# -------------------- OBJECT & ASSET GENERATOR --------------------

def show_asset_generator():

    header()

    st.markdown("## 🎒 Object & Asset Generator")

    st.write(
        "Create a consistent visual reference bible for important "
        "objects, weapons, vehicles, costumes, technology and props."
    )

    asset_requirements = st.text_area(
        "Asset Requirements",
        height=140,
        placeholder=(
            "Describe the important objects or assets. "
            "Example: a futuristic communication device, "
            "a special sword, a damaged vehicle..."
        ),
        key="asset_generator_requirements",
    )

    if st.button(
        "🎒 GENERATE ASSET BIBLE",
        use_container_width=True,
        type="primary",
    ):

        if not st.session_state.story:

            st.error(
                "Generate a story first so the assets match the project."
            )

        else:

            prompt = f"""

You are a professional Hollywood prop designer,
costume department supervisor and visual continuity director.

PROJECT:
{st.session_state.movie_title}

STORY:
{st.session_state.story}

CHARACTER BIBLE:
{st.session_state.characters or "Not generated yet."}

WORLD BIBLE:
{st.session_state.generated_world or "Not generated yet."}

USER REQUIREMENTS:
{asset_requirements or "Identify important assets from the story."}

Create a detailed OBJECT AND ASSET BIBLE.

For every important asset include:

1. Asset name.
2. Purpose in the story.
3. Exact physical appearance.
4. Shape, size and proportions.
5. Materials and surface finish.
6. Colour and distinctive markings.
7. Age, condition and damage.
8. Who owns or uses it.
9. How it is handled.
10. Continuity requirements.
11. Any story-related changes.
12. A professional photorealistic visual prompt.

RULES:

- Preserve the story's established objects.
- Do not invent unnecessary powerful objects or weapons.
- Keep object scale and design consistent.
- Track damage and changes logically.
- Avoid changing an object's appearance between scenes.
- Do not assign an asset to the wrong character.
- Use professional production design language.

Return a structured, production-ready Asset Bible.

"""

            with st.spinner("Designing project assets..."):

                result = generate(prompt)

            if result:

                st.session_state.generated_asset = result

                save_project(show_message=True)

                st.success("Asset Bible generated and saved.")

    if st.session_state.generated_asset:

        st.divider()

        st.markdown("### Generated Asset Bible")

        st.code(
            st.session_state.generated_asset,
            language="text",
        )

        st.download_button(
            "⬇️ DOWNLOAD ASSET BIBLE",
            data=st.session_state.generated_asset,
            file_name="AI_Movie_Asset_Bible.txt",
            mime="text/plain",
            use_container_width=True,
        )

    if st.button(
        "⬅️ BACK TO DASHBOARD",
        use_container_width=True,
    ):

        go("dashboard")


# -------------------- SCENE GENERATOR --------------------

def show_scene_generator():

    header()

    st.markdown("## 🎬 Professional Scene Generator")

    st.caption(
        "Generate one cinematic scene at a time with continuity "
        "and Cloudflare project saving."
    )

    if not st.session_state.story:

        st.warning(
            "A complete story is required before generating scenes."
        )

        if st.button(
            "OPEN STORY GENERATOR",
            use_container_width=True,
        ):

            go("workspace", "Story Generator")

        return

    if not st.session_state.characters:

        st.warning(
            "For stronger character consistency, generate the Character Bible first."
        )

        if st.button(
            "CREATE CHARACTER BIBLE",
            use_container_width=True,
        ):

            go("workspace", "Character Bible")

    st.markdown(
        f"**Project:** {st.session_state.movie_title}"
    )

    st.markdown(
        f"**Latest generated scene:** {st.session_state.scene_number}"
    )

    scene_length = st.selectbox(
        "Scene Duration",
        [
            "5 seconds",
            "8 seconds",
            "10 seconds",
            "12 seconds",
            "15 seconds",
            "20 seconds",
        ],
        index=2,
        key="scene_generator_length",
    )

    st.session_state.project_scene_length = scene_length

    if st.session_state.scenes:

        st.markdown("### Latest Saved Scene")

        st.code(
            st.session_state.scenes[-1],
            language="text",
        )

        st.caption(
            "The next generated scene will use this scene "
            "as its continuity reference."
        )

    else:

        st.info(
            "No scene has been generated yet. "
            "Your first scene will begin the visual sequence."
        )

    generate_label = (
        "🎬 GENERATE SCENE 1"
        if not st.session_state.scenes
        else f"🎬 GENERATE SCENE {st.session_state.scene_number + 1}"
    )

    if st.button(
        generate_label,
        use_container_width=True,
        type="primary",
    ):

        previous_scene = (
            st.session_state.scenes[-1]
            if st.session_state.scenes
            else None
        )

        next_scene_number = (
            st.session_state.scene_number + 1
        )

        prompt = build_scene_prompt(
            scene_number=next_scene_number,
            previous_scene=previous_scene,
        )

        with st.spinner(
            f"Generating cinematic scene {next_scene_number}..."
        ):

            result = generate(prompt)

        if result:

            # Rolling-save behavior:
            # Keep only the latest generated scene in the active scene slot.
            st.session_state.scenes = [result]

            st.session_state.scene_number = next_scene_number

            saved = save_project(show_message=True)

            if saved:

                st.success(
                    f"Scene {next_scene_number} generated and saved."
                )

            else:

                st.warning(
                    "Scene generated in this session, but Cloudflare "
                    "did not confirm the save. Do not close the app "
                    "until you retry saving."
                )

            st.rerun()

    if st.session_state.scenes:

        st.divider()

        st.markdown("### Latest Scene Output")

        st.code(
            st.session_state.scenes[-1],
            language="text",
        )

        st.download_button(
            "⬇️ DOWNLOAD LATEST SCENE",
            data=st.session_state.scenes[-1],
            file_name=f"Scene_{st.session_state.scene_number}.txt",
            mime="text/plain",
            use_container_width=True,
        )

        if st.button(
            "💾 SAVE LATEST SCENE AGAIN",
            use_container_width=True,
        ):

            save_project(show_message=True)

    if st.button(
        "⬅️ BACK TO DASHBOARD",
        use_container_width=True,
    ):

        go("dashboard")


# -------------------- THUMBNAIL STUDIO --------------------

def show_thumbnail_studio():

    header()

    st.markdown("## 🖼️ Thumbnail Studio")

    st.caption(
        "Create professional thumbnail concepts and image-generation prompts."
    )

    if not st.session_state.story:

        st.warning(
            "Generate a story or project concept first."
        )

        if st.button(
            "OPEN STORY GENERATOR",
            use_container_width=True,
        ):

            go("workspace", "Story Generator")

        return

    thumbnail_style = st.selectbox(
        "Thumbnail Style",
        [
            "Hollywood Cinematic",
            "Fantasy Adventure",
            "Sci-Fi Action",
            "Emotional Drama",
            "Mystery Thriller",
            "Documentary",
            "YouTube Viral Style",
        ],
        key="thumbnail_style",
    )

    thumbnail_text = st.text_input(
        "Thumbnail Text (Optional)",
        placeholder="Example: THE FINAL BATTLE",
        key="thumbnail_text",
    )

    if st.button(
        "✨ GENERATE THUMBNAIL PROMPT",
        use_container_width=True,
        type="primary",
    ):

        prompt = f"""

You are an award-winning Hollywood poster artist
and professional YouTube thumbnail art director.

PROJECT TITLE:
{st.session_state.movie_title}

STORY:
{st.session_state.story}

CHARACTERS:
{st.session_state.characters or "Use only characters established in the story."}

STYLE:
{thumbnail_style}

OPTIONAL THUMBNAIL TEXT:
{thumbnail_text or "No mandatory text."}

Create one highly detailed image-generation prompt.

Requirements:

- Strong focal point.
- Clear visual storytelling.
- Professional cinematic composition.
- Dramatic but believable lighting.
- Photorealistic live-action appearance.
- Accurate character appearance.
- Clear separation between foreground and background.
- Strong visual contrast.
- Readable negative space for title text when required.
- Avoid clutter and unnecessary characters.
- Do not create misleading story elements.
- Do not alter character age or identity.
- Use the project's selected aspect ratio:
  {st.session_state.studio_aspect_ratio}

Return only the finished thumbnail image prompt.

"""

        with st.spinner("Creating thumbnail concept..."):

            result = generate(prompt)

        if result:

            st.session_state.thumbnail_prompt = result

            save_project(show_message=False)

            st.success("Thumbnail prompt created.")

    if st.session_state.get("thumbnail_prompt"):

        st.markdown("### Thumbnail Image Prompt")

        st.code(
            st.session_state.thumbnail_prompt,
            language="text",
        )

        st.download_button(
            "⬇️ DOWNLOAD THUMBNAIL PROMPT",
            data=st.session_state.thumbnail_prompt,
            file_name="AI_Movie_Thumbnail_Prompt.txt",
            mime="text/plain",
            use_container_width=True,
        )

        st.info(
            "This tool currently creates a professional image prompt. "
            "It does not render an actual thumbnail image."
        )

    if st.button(
        "⬅️ BACK TO DASHBOARD",
        use_container_width=True,
    ):

        go("dashboard")


# -------------------- WORKSPACE --------------------

def show_workspace():

    header()

    st.markdown(
        f"## 🎬 {st.session_state.movie_title}"
    )

    st.caption(
        f"{st.session_state.studio_category}  |  "
        f"{st.session_state.studio_duration}  |  "
        f"{st.session_state.studio_aspect_ratio}"
    )

    if st.button(
        "💾 SAVE PROJECT TO CLOUDFLARE",
        use_container_width=True,
    ):

        save_project(show_message=True)

    st.divider()

    tool_names = [
        "AI Idea Studio",
        "Story Generator",
        "Script Generator",
        "Character Bible",
        "Location & World Builder",
        "Object & Asset Generator",
        "Scene Generator",
        "Thumbnail Studio",
    ]

    current_tool = st.session_state.studio_selected_tool

    if current_tool not in tool_names:
        current_tool = "Story Generator"

    selected_tool = st.selectbox(
        "Select Studio Tool",
        tool_names,
        index=tool_names.index(current_tool),
        key="workspace_tool_selector",
    )

    st.session_state.studio_selected_tool = selected_tool

    st.divider()

    if selected_tool == "AI Idea Studio":

        show_idea_studio()

    elif selected_tool == "Story Generator":

        show_story_generator()

    elif selected_tool == "Script Generator":

        show_script_generator()

    elif selected_tool == "Character Bible":

        show_character_bible()

    elif selected_tool == "Location & World Builder":

        show_world_builder()

    elif selected_tool == "Object & Asset Generator":

        show_asset_generator()

    elif selected_tool == "Scene Generator":

        show_scene_generator()

    elif selected_tool == "Thumbnail Studio":

        show_thumbnail_studio()

    st.divider()

    nav1, nav2, nav3 = st.columns(3)

    with nav1:

        if st.button(
            "🏠 DASHBOARD",
            use_container_width=True,
        ):

            go("dashboard")

    with nav2:

        if st.button(
            "📁 MY PROJECT",
            use_container_width=True,
        ):

            go("my_projects")

    with nav3:
       if st.button(
            "⚙️ SETTINGS",
            use_container_width=True,
        ):
            go("project_settings")

# -------------------- MAIN APPLICATION ROUTER --------------------

current_view = st.session_state.get(
    "studio_view",
    "dashboard",
)

if current_view == "dashboard":

    show_dashboard()

elif current_view == "new_project":

    show_new_project()

elif current_view == "my_projects":

    show_my_projects()

elif current_view == "project_settings":

    show_project_settings()

elif current_view == "workspace":

    show_workspace()

else:

    st.session_state.studio_view = "dashboard"

    show_dashboard()
