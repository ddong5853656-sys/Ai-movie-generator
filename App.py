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
except Exception:
    client = None


MODEL_NAME = "gemini-3.1-flash-lite"


def generate(prompt):

    if client is None:
        st.error(
            "Gemini API Secret missing. "
            "Add GEMINI_API_KEY in Streamlit Secrets."
        )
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
                    "503",
                    "UNAVAILABLE",
                    "500",
                    "INTERNAL",
                    "504",
                    "DEADLINE_EXCEEDED",
                )
            )

            if temporary and attempt < 2:

                wait = 2 ** (attempt + 1)

                st.warning(
                    f"Google server busy. "
                    f"Retrying in {wait} seconds..."
                )

                time.sleep(wait)

            else:
                st.error(f"Gemini API Error: {error}")
                return None

    st.error(
        "Google AI server is still unavailable. "
        "Please try again later."
    )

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
