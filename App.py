# ================= STANDARD LIBRARY IMPORTS =================

import base64
import hashlib
import hmac
import io
import json
import os
import re
import time

# ================= THIRD-PARTY IMPORTS =================

import requests
import streamlit as st

from google import genai
from google.genai import types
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


# ================= CUSTOM DARK RED HEADER & GOLD BUTTON THEME =================

st.markdown("""
<style>

/* BUTTON TEXT - DARK RED */
.stButton button,
.stButton button p,
.stButton button span,
.stButton button div {
    color: #650000 !important;
    -webkit-text-fill-color: #650000 !important;
    font-weight: 800 !important;
}

/* BUTTON HOVER */
.stButton button:hover,
.stButton button:hover p,
.stButton button:hover span {
    color: #650000 !important;
    -webkit-text-fill-color: #650000 !important;
}

/* DARK RED HEADER */
[data-testid="stHeader"],
[data-testid="stToolbar"] {
    background-color: #650000 !important;
}

[data-testid="stHeader"] * {
    color: #FFFFFF !important;
}

</style>
""", unsafe_allow_html=True)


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

MODEL_NAME = "gemini-3.5-flash-lite"

# ================= DESIGN =================


st.markdown("""
<style>

/* MAIN APP BACKGROUND */
.stApp {
    background: linear-gradient(135deg, #080E1D, #111C35, #10172B);
    color: #F4F6FC;
}

/* SIDEBAR */
[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #101C36, #080F20);
    border-right: 1px solid #293D62;
}

/* GOLD HEADINGS */
h1, h2, h3 {
    color: #F3C66A !important;
}

/* GENERAL TEXT */
p, label, .stMarkdown {
    color: #E0E8F8;
}

/* INPUT FIELDS */
.stTextInput input,
.stTextArea textarea,
.stSelectbox div[data-baseweb="select"] > div,
.stNumberInput input {
    background-color: #10264A !important;
    color: #FFFFFF !important;
    border: 1px solid #34547F !important;
    border-radius: 10px !important;
}

/* INPUT PLACEHOLDERS */
.stTextInput input::placeholder,
.stTextArea textarea::placeholder {
    color: #A9B9D2 !important;
}

/* GOLD BUTTON BACKGROUND + DARK RED TEXT */
.stButton > button,
.stDownloadButton > button {
    background: linear-gradient(100deg, #B77A25, #F3CD76) !important;
    color: #650000 !important;
    -webkit-text-fill-color: #650000 !important;
    border: none !important;
    border-radius: 11px !important;
    font-weight: 800 !important;
    min-height: 46px;
    width: 100%;
}

/* FORCE DARK RED BUTTON TEXT */
.stButton > button *,
.stDownloadButton > button * {
    color: #650000 !important;
    -webkit-text-fill-color: #650000 !important;
}

/* BUTTON HOVER */
.stButton > button:hover,
.stDownloadButton > button:hover {
    background: linear-gradient(100deg, #F3CD76, #FFE5A3) !important;
    color: #650000 !important;
    -webkit-text-fill-color: #650000 !important;
}

/* HOVER TEXT */
.stButton > button:hover *,
.stDownloadButton > button:hover * {
    color: #650000 !important;
    -webkit-text-fill-color: #650000 !important;
}

/* CONTAINERS */
div[data-testid="stVerticalBlockBorderWrapper"] {
    background: rgba(22, 42, 76, 0.65);
    border: 1px solid #30496E;
    border-radius: 15px;
}

/* METRICS */
div[data-testid="stMetric"] {
    background: #142847;
    border: 1px solid #38567F;
    padding: 14px;
    border-radius: 12px;
}

/* DIVIDERS */
hr {
    border-color: #30496E;
}

/* PROGRESS BAR */
.stProgress > div > div {
    background-color: #E6B64D;
}

</style>
""", unsafe_allow_html=True)


# ================= SESSION STATE =================

defaults = {
    # MAIN STORY
    "story": "",
    "movie_title": "",
    "movie_context": "",

    # CHARACTER & ASSET BIBLE
    "characters": "",
    "character_bible": "",
    "character_bible_locked": False,
    "story_analysis": "",
    "story_scene_plan": [],
    "locked_assets": [],

    # MOVIE SETTINGS
    "video_duration": "10 Minutes",
    "scene_duration": "10 Seconds",
    "aspect_ratio": "16:9",
    "dialogue_language": "English",

    # SCENE GENERATOR
    "scenes": [],
    "scene_number": 0,
    "total_scenes": 0,
    "current_scene": "",
    "previous_ending_frame": None,

    # STORY WORKFLOW
    "story_submitted": False,
    "story_analyzed": False,
    "scene_plan_created": False,

    # OLD PROJECT COMPATIBILITY
    "movie_ideas": [],
    "selected_movie_idea": "",
    "story_idea_input": "",

    # YOUTUBE SEO PROGRESS
    "seo_started": False,
    "seo_title": "",
    "seo_description": "",
    "seo_hashtags": "",
    "seo_tags": ""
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


# ================= CHARACTER & ASSET LOCK INSTRUCTIONS =================

CHARACTER_LOCK_RULES = """

MASTER CHARACTER & ASSET CONSISTENCY SYSTEM
ABSOLUTE PRIORITY:

The complete Character & Asset Bible is the permanent
source of truth for all recurring visual identities.

==================================================
1. STRICT CHARACTER IDENTITY LOCK
==================================================

Maintain the exact identity of every recurring character
throughout the entire original story.

Always preserve all established permanent details:

- Exact age and apparent age.
- Face shape, jawline and cheekbones.
- Skin tone and permanent skin features.
- Eye color and distinctive eye characteristics.
- Hair color, length, texture and hairstyle.
- Height and body structure.
- Clothing design, colors, patterns and materials.
- Footwear design, colors and materials.
- Permanent accessories, weapons and equipment.
- Scars, tattoos, moles and unique identifying marks.

Never redesign, reinterpret, beautify, age or de-age
an established character.

Never mix identifying features between characters.

==================================================
2. CRITICAL IDENTIFIER ENFORCEMENT
==================================================

Every unique identifier recorded in the Character Bible
must remain unchanged.

Never omit, replace or relocate established tattoos,
scars, serial numbers, jewelry, watches, rings,
harnesses or other identifying details.

Describe visible identifiers explicitly whenever
the relevant body part or object is visible.

Never falsely describe an invisible detail as visible.

==================================================
3. CHARACTER APPEARANCE & COSTUME CONTINUITY
==================================================

Permanent clothing design, colors, materials and
accessories must remain consistent.

Temporary environmental changes may evolve naturally
according to the original story:

- Dirt and mud.
- Rain and wet clothing.
- Snow and ice.
- Blood and injuries.
- Torn or damaged clothing.
- Dust, smoke and environmental residue.

Never confuse temporary condition changes
with permanent character redesign.

==================================================
4. COMPLETE ASSET CONSISTENCY
==================================================

Maintain the established identity and visual design
of important recurring assets, including:

- Ships, boats and aircraft.
- Cars, trucks and other vehicles.
- Animals and creatures.
- Buildings and important structures.
- Weapons, tools and equipment.
- Important story-related objects.
- Recurring environments and locations.

Preserve their established identifying features.

Their physical condition may change naturally
when the original story describes damage,
destruction, movement or environmental effects.

==================================================
5. SCENE RELEVANCE — NO FORCED APPEARANCES
==================================================

Never force every character, animal, vehicle,
location or object into every scene.

Show ONLY what is relevant to the specific
moment in the original story.

A character must appear only when the story
requires that character to be present.

A ship, animal, vehicle or other asset must
not appear in a scene without story relevance.

Do not repeat the same environment unnecessarily.

==================================================
6. SCENE VARIATION & CINEMATIC COMPOSITION
==================================================

Every scene must have its own appropriate:

- Camera angle and camera position.
- Shot size and framing.
- Character positioning.
- Body movement and natural expressions.
- Environment and atmosphere.
- Lighting and visual composition.
- Action and storytelling focus.

Avoid repetitive backgrounds, poses,
camera angles and compositions.

Choose visuals according to the actual
events happening in that particular scene.

Scene variation must NEVER change the original story.

==================================================
7. ORIGINAL STORY IS THE MASTER SOURCE
==================================================

Follow the complete user-provided story
from beginning to end.

Never invent, remove, replace or rewrite
important story events.

Never introduce random characters,
creatures, villains, vehicles or locations.

Preserve the original event sequence.

Every scene must represent the correct
moment in the original story.

Do not skip important events.

Do not change the original ending.

==================================================
8. PREVIOUS SCENE & FRAME CONTINUITY
==================================================

Continue naturally from the previous scene's
actual ending frame whenever that frame is available.

Preserve relevant continuity:

- Character positions.
- Screen direction and movement.
- Clothing and physical condition.
- Injuries and temporary changes.
- Relevant objects and their positions.
- Environmental conditions.
- Ongoing actions.

However, when the original story moves to
a different location, time or situation,
show the appropriate new environment.

Do not force the previous background
into an unrelated new scene.

==================================================
9. HOLOGRAM & PROJECTION IDENTITY LOCK
==================================================

If an established character appears as a hologram,
projection, reflection or digital avatar,
preserve the original character's identity.

Only apply appropriate projection effects
without changing their actual appearance.

==================================================
10. INDEPENDENT SCENE PROMPT REQUIREMENT
==================================================

Every generated scene must be a complete,
standalone cinematic video prompt.

Include all applicable permanent identifying
details of every visible recurring character.

Never rely on phrases such as:

"Same character as previous scene."

The prompt must independently communicate
the required character appearance and action.

==================================================
11. FINAL CONTINUITY & STORY AUDIT
==================================================

Before returning every scene, verify:

- Does this scene follow the original story?
- Are all appearing characters correctly identified?
- Are their permanent features preserved?
- Are relevant assets visually consistent?
- Are unnecessary characters and objects excluded?
- Is the environment appropriate for this moment?
- Is the scene visually different where appropriate?
- Does the action continue naturally?
- Is the previous ending-frame continuity preserved
  wherever the story requires it?
- Have any original story events been changed or skipped?

Correct any inconsistency before returning the prompt.

FINAL ABSOLUTE RULE:

CHARACTER IDENTITY MUST REMAIN CONSISTENT.
SCENES MUST REMAIN VISUALLY APPROPRIATE AND VARIED.
THE ORIGINAL STORY MUST NEVER BE ALTERED.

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
PREVIOUS SCENE AND ENDING FRAME REFERENCE:

{previous_scene}

PREVIOUS SCENE CONTINUITY:

Continue naturally from the exact final visual moment
of the previous scene whenever the story requires it.

Maintain:

- Correct character identity and appearance.
- Relevant character positions and screen geography.
- Body direction and movement continuity.
- Clothing and permanent accessories.
- Existing injuries and temporary physical conditions.
- Relevant objects and their established condition.
- Ongoing actions and environmental conditions.

Do not repeat completed actions unnecessarily.

Do not force the previous location, background
or every previous character into the new scene.

If the original story moves to another location,
time or situation, show the appropriate new setting.

Preserve natural visual continuity without
changing the original story sequence.

IMPORTANT:
The previous scene description is a continuity reference.
The original story remains the master source.
"""

    return f"""
{movie_context}

==================================================
ORIGINAL COMPLETE STORY — MASTER SOURCE
==================================================

{story}

==================================================
COMPLETE CHARACTER & ASSET BIBLE
==================================================

{characters if characters else
'Character and asset details must be taken only from the original story. Never invent conflicting permanent identities.'}

==================================================
PERMANENT CHARACTER & ASSET RULES
==================================================

{CHARACTER_LOCK_RULES}

==================================================
SCENE GENERATION INSTRUCTIONS
==================================================

GENERATE SCENE NUMBER: {scene_number}

SCENE DURATION: {scene_length}

ASPECT RATIO: {aspect_ratio}

==================================================
ORIGINAL STORY FIDELITY — ABSOLUTE PRIORITY
==================================================

Read and understand the complete original story.

Identify the exact event or moment that belongs
to Scene {scene_number}.

Follow the original story's chronological sequence
from beginning to end.

Show only events that actually belong to this
particular moment in the original story.

Never invent new story events, dialogue,
characters, creatures, locations or conflicts.

Never skip important story events.

Do not repeat previous events just to fill time.

Do not advance beyond the events assigned
to the current scene.

Every generated scene must move the original
story forward naturally.

==================================================
SCENE-SPECIFIC VISUAL COMPOSITION
==================================================

Design this scene according to what is actually
happening in the original story at this moment.

Show only the characters, creatures, locations,
vehicles and objects relevant to this scene.

Do not force all locked characters or assets
to appear in every scene.

Use a suitable and visually interesting composition.

Vary camera angles, shot sizes, framing,
character positioning and visual atmosphere
when appropriate.

Avoid repetitive backgrounds, poses and shots.

Do not create unnecessary location changes.

==================================================
ASPECT RATIO ENFORCEMENT
==================================================

Generate specifically for {aspect_ratio}.

If 16:9:
Use cinematic horizontal widescreen composition.

If 9:16:
Use cinematic vertical portrait composition.

Compose character placement, action,
camera movement and framing for the selected ratio.

Never switch aspect ratios.

==================================================
PROFESSIONAL CINEMATIC SCENE REQUIREMENTS
==================================================

Include:

1. Scene number and cinematic title.
2. Exact story-relevant location.
3. Appropriate environment and atmosphere.
4. Only relevant characters and assets.
5. Complete applicable locked character descriptions.
6. Exact character positions and screen geography.
7. Body direction and gaze direction.
8. Camera position, angle and perspective.
9. Appropriate cinematic camera movement.
10. Natural second-by-second action progression.
11. Realistic body movements and physical reactions.
12. Natural dialogue only when required by the story.
13. Relevant environmental sounds and sound effects.
14. Exact final frame description.

==================================================
CAMERA & PHYSICAL REALISM
==================================================

Use camera angles appropriate to the actual scene.

Clearly describe the physical camera position
and the direction in which it is filming.

Characters must look towards relevant people,
objects, actions or threats.

Avoid unnecessary eye contact with the camera.

All movements must follow realistic physical
positioning, weight, balance and momentum.

Never generate:

- Floating or sliding characters.
- Teleportation.
- Duplicated characters.
- Impossible body movements.
- Unexplained object movement.
- Random camera changes.

==================================================
DIALOGUE LANGUAGE
==================================================

Follow the selected dialogue language
from the movie settings.

Dialogue must be natural, relevant and consistent
with the original story.

Do not add unnecessary conversations.

Do not invent dialogue that changes story events.

==================================================
PREVIOUS SCENE CONTINUITY
==================================================

{continuity_section}

==================================================
EXACT FINAL FRAME
==================================================

Describe the final visual moment of this scene.

Specify:

- Visible characters and their exact positions.
- Body direction and physical condition.
- Relevant objects and their positions.
- Environment and lighting.
- Camera position and framing.
- Ongoing action, if any.

The final frame must provide a clear visual
reference for the next scene.

Do not force a cliffhanger or new event
unless the original story requires it.

==================================================
FINAL QUALITY CHECK
==================================================

Before returning the scene, verify:

- Original story sequence is correct.
- No original event has been changed.
- No unnecessary character or asset is included.
- All visible recurring characters remain consistent.
- Scene composition is appropriate and not repetitive.
- Physical actions are believable.
- Previous-scene continuity is respected.
- The scene does not go beyond its story moment.
- The final frame is clearly described.

Return ONLY the complete professional cinematic
video scene prompt.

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
    box-shadow:0 5px 18px rgba(0,0,0,0.18);
">
<h1 style="margin:0;color:#F3C66A!important;">
🎬 AI MOVIE STUDIO
</h1>
<p style="
    margin-top:8px;
    margin-bottom:0;
    color:#D5E1F5;
    font-size:15px;
">
Transform Your Story Into Professional Cinematic Scenes
</p>
</div>
""", unsafe_allow_html=True)



# ================= SIDEBAR =================

with st.sidebar:

    st.markdown("## ⚙️ AI STUDIO")

    st.info("AI Model: Gemini Flash-Lite")

    st.divider()

    st.markdown("### 🎬 Generation System")

    st.success("Character Consistency: Always ON")
    st.success("Original Story Fidelity: Always ON")
    st.success("Scene Variation: Always ON")
    st.success("Asset Consistency: Always ON")
    st.success("Cinematic Realism: Always ON")

    st.divider()

    st.markdown("### 🔒 Permanent AI Rules")

    st.caption(
        "The original story is the master source. "
        "Characters remain consistent, while every scene "
        "uses its own story-appropriate visuals."
    )

    st.divider()

    st.caption("AI MOVIE STUDIO")
    st.caption("Powered by Google Gemini")
    

# ================= COMPLETE STORY INPUT =================

st.markdown("## 🎬 01 — YOUR COMPLETE STORY")

st.markdown(
    "Paste your complete original story below. "
    "AI will understand the story and follow it "
    "from beginning to end."
)

story = st.text_area(
    "📖 Paste Your Story",
    key="complete_movie_story",
    height=300,
    placeholder=(
        "Paste your complete movie story here...\n\n"
        "Include all events, characters, locations "
        "and the original ending."
    )
)

if story.strip():
    st.caption(
        f"Story received: {len(story.split())} words"
    )
    


# ================= STORY INPUT VALIDATION =================

# The complete story is entered in the main story text box.
# No separate Movie Ideas or Master Prompt is required.

if "complete_movie_story" not in st.session_state:
    st.session_state.complete_movie_story = ""

if "story_submitted" not in st.session_state:
    st.session_state.story_submitted = False

if "story_analyzed" not in st.session_state:
    st.session_state.story_analyzed = False

if "story_analysis" not in st.session_state:
    st.session_state.story_analysis = ""

if "character_bible_locked" not in st.session_state:
    st.session_state.character_bible_locked = False

    
# ================= MOVIE SETTINGS =================

st.divider()

st.markdown("## 🎥 02 — MOVIE SETTINGS")

col1, col2 = st.columns(2)

with col1:

    duration = st.selectbox(
        "🎬 Total Video Duration",
        [
            "5 minutes",
            "10 minutes",
            "12 minutes",
            "15 minutes",
            "20 minutes",
            "30 minutes",
            "45 minutes",
            "60 minutes",
            "90 minutes",
            "120 minutes",
            "Custom Duration"
        ],
        index=1,
        key="long_video_duration"
    )

    if duration == "Custom Duration":

        duration = st.text_input(
            "Enter Custom Video Duration",
            placeholder="Example: 25 minutes",
            key="custom_video_duration"
        )

    scene_length = st.selectbox(
        "🎞️ Scene Duration",
        [
            "5 seconds",
            "10 seconds",
            "15 seconds",
            "20 seconds",
            "30 seconds"
        ],
        index=1,
        key="scene_duration"
    )


with col2:

    aspect_ratio = st.selectbox(
        "📐 Aspect Ratio",
        [
            "16:9",
            "9:16"
        ],
        index=0,
        key="aspect_ratio"
    )

    dialogue_language = st.selectbox(
        "🗣️ Dialogue Language",
        [
            "English",
            "Roman Urdu"
        ],
        index=0,
        key="dialogue_language"
    )


st.caption(
    "AI will automatically understand your story's category, "
    "locations, environment and cinematic visual style."
)



# ================= MASTER STORY CONTEXT =================

context = f"""
==================================================
AI MOVIE STUDIO — MASTER PROJECT CONTEXT
==================================================

ORIGINAL COMPLETE STORY:

{story}

VIDEO DURATION:
{duration}

SCENE DURATION:
{scene_length}

ASPECT RATIO:
{aspect_ratio}

DIALOGUE LANGUAGE:
{dialogue_language}

==================================================
AUTOMATIC STORY UNDERSTANDING
==================================================

Understand the complete original story before
generating any characters or cinematic scenes.

Automatically identify:

- Original story category and genre.
- All main and supporting characters.
- Heroes, villains and other relevant characters.
- Animals and creatures.
- Locations and environments.
- Ships, aircraft, vehicles and important objects.
- All important story events.
- Original chronological event sequence.
- Beginning, development, climax and ending.

Do not ask the user to manually define these elements.

==================================================
ORIGINAL STORY FIDELITY
==================================================

The user-provided story is the ONLY master source.

Never invent, remove, replace or alter story events.

Never introduce characters, locations, creatures
or objects that are not required by the original story.

Preserve the original event sequence and ending.

==================================================
CINEMATIC GENERATION
==================================================

Generate professional Hollywood-style cinematic
video prompts appropriate to the actual story category.

Use realistic physical movement, natural expressions,
appropriate lighting, detailed environments and
professional camera composition.

Maintain strict character identity consistency.

Allow natural scene variation.

Do not force the same characters, objects,
backgrounds or camera angles into every scene.

==================================================
DIALOGUE
==================================================

Selected dialogue language: {dialogue_language}

Write character dialogue in the selected language.

Keep all scene descriptions, camera directions,
visual instructions and technical prompts in
professional English.

Use dialogue only when appropriate to the original story.

==================================================
SCENE CONTINUITY
==================================================

Every scene must follow the previous story events.

Use the previous scene's actual ending frame
as the next scene's visual reference whenever available.

Maintain relevant character positions, identities,
physical conditions and ongoing actions.

Change locations and visual compositions naturally
when required by the original story.

==================================================
FINAL RULE
==================================================

Generate only what the original story requires.

Maintain character consistency, scene variation,
natural continuity and complete story fidelity.
"""


# ================= CHARACTER & ASSET BIBLE GENERATOR =================

st.divider()

st.markdown("## 🧬 03 — CHARACTER & ASSET BIBLE")

st.write(
    "AI will analyze your complete original story and identify "
    "all characters, locations, animals, vehicles, ships and "
    "important objects. Their permanent visual identities "
    "will be locked for the entire movie."
)

if st.button(
    "🔒 GENERATE CHARACTER & ASSET BIBLE",
    key="character_bible_btn",
    use_container_width=True
):

    if not story.strip():

        st.warning("Please paste your complete story first.")

    else:

        with st.spinner(
            "Analyzing your story and locking all characters and assets..."
        ):

            bible_prompt = f"""
{context}

TASK:
Analyze the COMPLETE ORIGINAL STORY and create
a comprehensive CHARACTER & ASSET BIBLE.

IDENTIFY ALL RELEVANT ELEMENTS:

1. Main and supporting characters.
2. Heroes and villains.
3. Animals and creatures.
4. Ships, boats and aircraft.
5. Vehicles and important equipment.
6. Important recurring objects.
7. Locations and environments.

FOR EACH CHARACTER:
Describe all identifiable permanent visual details,
including face, age, skin, eyes, hair, body,
clothing, footwear and accessories.

FOR EACH ASSET:
Describe its appearance, design, colors,
materials, dimensions where established,
and distinctive identifying features.

IMPORTANT RULES:

- Follow only the original story.
- Never invent unnecessary characters or assets.
- Do not force every asset into every scene.
- Separate permanent appearance from temporary damage.
- Record relevant condition changes described in the story.
- Locations must remain recognizable when revisited.
- Do not invent unspecified details.
- Write the complete bible in professional English.
- Maintain strict character and asset consistency.

Return a complete, organized Character & Asset Bible.
"""

            result = generate(bible_prompt)

            if result:

                st.session_state.characters = result
                st.session_state.character_bible_locked = True
                st.session_state.story_analyzed = True

                # Reset scene generation for the new bible
                st.session_state.scenes = []
                st.session_state.scene_number = 0

                st.success(
                    "Character & Asset Bible generated successfully!"
                )

                st.rerun()

            else:

                st.error(
                    "Character & Asset Bible generation failed. Please try again."
                )


# DISPLAY CHARACTER & ASSET BIBLE

if st.session_state.characters:

    with st.container(border=True):

        st.markdown("### 🔒 LOCKED CHARACTER & ASSET BIBLE")

        st.code(
            st.session_state.characters,
            language=None
        )

        st.download_button(
            "⬇️ DOWNLOAD CHARACTER & ASSET BIBLE",
            st.session_state.characters,
            file_name="character_asset_bible.txt",
            mime="text/plain",
            key="download_character_asset_bible"
        )
        


# ==================================================
# ORIGINAL STORY CATEGORY IDENTIFICATION SYSTEM
# ==================================================

STORY_ANALYSIS_RULES = """

TASK: ORIGINAL STORY UNDERSTANDING

Carefully analyze the complete user-provided story.

Automatically identify its actual:

1. Content category and genre.
2. Content type and storytelling style.
3. Main and supporting characters.
4. Animals and creatures.
5. Locations and environments.
6. Vehicles, ships, aircraft and important objects.
7. Chronological story events.
8. Beginning, middle, climax and ending.

CATEGORY IDENTIFICATION:

The story may belong to any category.

Examples include:

- Horror
- Action
- Adventure
- Fantasy
- Science Fiction
- Romance
- Thriller
- Mystery
- Comedy
- Drama
- Documentary
- History
- Education
- Science
- Technology
- Animals and Wildlife
- Nature
- Travel
- Gaming
- Business
- Any other category.

These examples are not restrictions.

IMPORTANT RULES:

- Identify the category from the actual story.
- Never force the story into an unrelated genre.
- Do not change the original subject.
- Do not invent additional story events.
- Do not assume every story needs a villain.
- Do not assume every story needs a hero.
- Preserve the original chronological sequence.
- Follow the user's complete story from beginning to end.

The original user-provided story is the
absolute master source for all generation.

Return analysis based only on the supplied story.

"""

# ==================================================
# CATEGORY-SPECIFIC STORY UNDERSTANDING RULES
# ==================================================

CATEGORY_SPECIFIC_RULES = """

TASK:
Understand and process the user's ORIGINAL COMPLETE STORY
according to its actual category and content type.

IMPORTANT:
Do not generate a new story or rewrite the user's story.
The original story is the master source for all scene generation.

1. FICTIONAL STORY CATEGORIES:

For Horror, Action, Adventure, Fantasy, Romance,
Thriller, Mystery, Comedy, Drama, Sci-Fi and similar
fictional categories:

- Follow the exact original plot.
- Preserve all original characters and motivations.
- Maintain the original conflicts and developments.
- Follow the exact chronological sequence of events.
- Preserve suspense, emotional moments and plot twists.
- Use story-appropriate locations and environments.
- Do not add new villains, heroes or characters.
- Do not invent additional events.
- Preserve the original climax and ending.

2. DOCUMENTARY AND HISTORY:

- Follow the original documentary or historical subject.
- Preserve the supplied facts and information.
- Maintain the appropriate chronological or subject-based order.
- Use realistic and relevant environments.
- Do not invent historical events or factual claims.
- Do not turn documentary content into fictional storytelling.

3. EDUCATION AND SCIENCE:

- Preserve the original educational subject.
- Present concepts in a clear and understandable sequence.
- Use relevant visual demonstrations and examples.
- Maintain scientific and factual accuracy.
- Do not add unrelated fictional events or characters.

4. GAMING:

- Follow the actual game, gameplay concept and events
  described in the original content.
- Preserve game-related characters, environments,
  objectives and progression.
- Use appropriate gameplay-style visual presentation.
- Do not convert gaming content into an unrelated movie.

5. TECHNOLOGY AND AI:

- Follow the exact technology or AI topic.
- Represent devices, systems and processes appropriately.
- Use relevant realistic or explanatory visuals.
- Preserve technical accuracy.
- Do not invent features or developments.

6. BUSINESS AND MOTIVATION:

- Follow the exact business or motivational subject.
- Use relevant professional environments and visuals.
- Preserve the original message and important information.
- Maintain a logical presentation.
- Do not introduce unrelated fictional story elements.

7. ALL OTHER CATEGORIES:

- Identify the actual category automatically.
- Use the visual presentation and structure appropriate
  to that category.
- Preserve the original subject and intended meaning.
- Never force an unrelated cinematic movie structure.

UNIVERSAL RULE:

The user's original content always has priority.

Automatically adapt visual direction, camera language,
locations, environments and scene composition to the
identified category.

Never change the original subject, meaning, events,
sequence or ending.
"""


# ==================================================
# VIDEO FORMAT AND DURATION RULES
# ==================================================

VIDEO_FORMAT_RULES = """

VIDEO DURATION AND SCENE PLANNING:

Follow the user's selected video duration,
scene duration and aspect ratio.

TOTAL VIDEO DURATION:
{duration}

INDIVIDUAL SCENE DURATION:
{scene_length}

ASPECT RATIO:
{aspect_ratio}

IMPORTANT RULES:

1. Respect the selected total video duration.

2. Calculate the approximate number of scenes
   using the selected scene duration.

3. Plan the complete original story across
   the available video duration.

4. Preserve every important original story event
   in its correct chronological position.

5. Do not invent events just to fill extra duration.

6. Do not remove important story events simply
   to shorten the video.

7. Give every scene enough time for its actual
   actions, dialogue and visual storytelling.

8. Generate only ONE scene per user click.

9. Never generate the entire scene sequence at once.

10. Every generated scene must follow the original
    story and the established Character & Asset Bible.

11. Respect the selected aspect ratio in every scene.

12. The final generated scene must preserve
    the original story ending.

13. Do not generate a new story or rewrite
    the original user-provided story.

FINAL RULE:

The original story controls WHAT happens.
The selected video duration controls HOW MUCH
screen time is available.
The scene duration controls HOW LONG each
individual generated scene lasts.

Never sacrifice story accuracy for duration.
"""

# ==================================================
# ORIGINAL STORY ACCURACY
# ==================================================

ORIGINAL_STORY_ACCURACY_RULES = """
STRICT ORIGINAL STORY ACCURACY:

Use the complete story provided by the user as the
only source for generating the movie content.

Do not change the original subject, category,
concept, storyline or intended meaning.

Do not replace the original story with a different
concept or interpretation.

Do not introduce unrelated characters, locations,
animals, creatures, vehicles, objects, events or topics.

Do not remove, skip, rearrange or alter important
events from the original story.

Maintain the original chronological sequence,
including the original climax and ending.

Make the cinematic presentation professional,
original, engaging and suitable for the intended audience.

Visual creativity is allowed only when it does not
change the original story or its events.
"""

# ==================================================
# DIALOGUE AND SPOKEN LANGUAGE RULES
# ==================================================

DIALOGUE_LANGUAGE_RULES = f"""

SELECTED DIALOGUE LANGUAGE:
{dialogue_language}

STRICT LANGUAGE RULES:

1. Follow the user's selected dialogue language.

2. If English is selected:
   - All character dialogues must be in natural English.
   - Spoken narration must be in English.

3. If Roman Urdu is selected:
   - All character dialogues must be in Roman Urdu.
   - Use English letters only.
   - Never use Urdu script.
   - Spoken narration must also follow Roman Urdu.

4. Keep all visual descriptions, camera directions,
   scene instructions and technical video prompts
   in professional English.

5. Do not randomly switch between languages.

6. Maintain natural, realistic and purposeful dialogue.

7. Do not add unnecessary dialogue where the
   original story does not require it.

8. Preserve the original meaning of every dialogue.

"""


# ==================================================
# SAVE USER'S COMPLETE STORY & RESET MOVIE DATA
# ==================================================

complete_movie_story = st.session_state.get(
    "complete_movie_story", ""
).strip()

if complete_movie_story:

    # Store the original user-provided story
    st.session_state.story = complete_movie_story

    # Reset Character & Asset Bible and scenes
    st.session_state.characters = ""
    st.session_state.scenes = []
    st.session_state.scene_number = 0

    # Save movie context for scene generation
    st.session_state.movie_context = context

    # New workflow does not require a separately generated title
    st.session_state.movie_title = st.session_state.get(
        "movie_title", ""
    )

    # Mark story as submitted, not yet analyzed
    st.session_state.story_submitted = True
    st.session_state.story_analyzed = False
    st.session_state.character_bible_locked = False

    # RESET SEO DATA FOR NEW PROJECT
    st.session_state.seo_started = False
    st.session_state.seo_step = 0
    st.session_state.seo_title = ""
    st.session_state.seo_description = ""
    st.session_state.seo_hashtags = ""
    st.session_state.seo_tags = ""

    # Prepare project data
    # Existing Cloudflare project structure is preserved
    project_data = {
        "story": st.session_state.story,
        "characters": st.session_state.characters,
        "scenes": st.session_state.scenes,
        "scene_number": st.session_state.scene_number,
        "movie_context": st.session_state.movie_context,
        "movie_title": st.session_state.movie_title,
        "aspect_ratio": st.session_state.get(
            "aspect_ratio", "16:9"
        ),
        "dialogue_language": st.session_state.get(
            "dialogue_language", "English"
        ),
        "seo_started": st.session_state.seo_started,
        "seo_step": st.session_state.seo_step,
        "seo_title": st.session_state.seo_title,
        "seo_description": st.session_state.seo_description,
        "seo_hashtags": st.session_state.seo_hashtags,
        "seo_tags": st.session_state.seo_tags
    }

    # SAVE TO CLOUDFLARE D1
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

else:
    st.warning("Please paste your complete movie story first.")
    

# ==================================================
# DISPLAY ORIGINAL USER STORY
# ==================================================

if st.session_state.story:

    with st.container(border=True):

        st.markdown("### 📖 YOUR ORIGINAL COMPLETE STORY")

        st.code(
            st.session_state.story,
            language=None
        )

        st.download_button(
            "⬇️ DOWNLOAD ORIGINAL STORY",
            st.session_state.story,
            file_name="original_movie_story.txt",
            mime="text/plain",
            key="download_original_movie_story"
        )
        

# ================= CHARACTER & ASSET BIBLE =================

st.divider()

st.markdown("## 🧬 03 — CHARACTER & ASSET BIBLE")

st.write(
    "AI will automatically identify every important character "
    "and asset from your original story and lock their visual identity."
)

if st.button(
    "🔒 GENERATE CHARACTER & ASSET BIBLE",
    key="character_btn",
    use_container_width=True
):

    if not st.session_state.story.strip():

        st.warning("Please paste your complete story first.")

    else:

        with st.spinner(
            "Analyzing the complete story and locking all visual identities..."
        ):

            bible_prompt = f"""
{st.session_state.movie_context}

{STORY_ANALYSIS_RULES}

{CATEGORY_SPECIFIC_RULES}

{ORIGINAL_STORY_ACCURACY_RULES}

TASK: CREATE COMPLETE CHARACTER & ASSET BIBLE.

Analyze the entire original story from beginning to end.

IDENTIFY AND LOCK:

1. Every main and supporting character.
2. Heroes, villains and other relevant people.
3. Animals and creatures.
4. Ships, boats and aircraft.
5. Vehicles and transportation.
6. Buildings and important structures.
7. Important objects, weapons and equipment.
8. Locations and environments.

CHARACTER IDENTITY LOCK:

For every character, document all permanent
visual identifying details established by the story.

ASSET IDENTITY LOCK:

For every important asset, document its original
appearance, structure, colors, materials and design.

CONDITION CONTINUITY:

Record story-established physical changes separately.

Examples:
- Ship damage must remain consistent after damage.
- Character injuries must persist until the story
  establishes recovery.
- Wet, dirty, snowy or damaged clothing must follow
  the chronological story events.

LOCATION CONTINUITY:

Keep recurring locations visually recognizable,
but do not force the same environment into unrelated scenes.

STRICT RULES:

- Follow only the original story.
- Do not invent unnecessary characters or assets.
- Do not omit important recurring assets.
- Do not force every asset into every scene.
- Never change established permanent identities.
- Do not invent unspecified identifying details.

Return a complete, organized professional
CHARACTER & ASSET BIBLE in English.
"""

            result = generate(bible_prompt)

            if result:

                st.session_state.characters = result
                st.session_state.character_bible_locked = True
                st.session_state.story_analyzed = True

                st.session_state.scenes = []
                st.session_state.scene_number = 0

                st.success(
                    "Character & Asset Bible successfully locked!"
                )

                st.rerun()

            else:

                st.error(
                    "Character & Asset Bible generation failed."
                )


# DISPLAY LOCKED BIBLE

if st.session_state.characters:

    with st.container(border=True):

        st.markdown("### 🔒 LOCKED CHARACTER & ASSET BIBLE")

        st.code(
            st.session_state.characters,
            language=None
        )

        st.download_button(
            "⬇️ DOWNLOAD CHARACTER & ASSET BIBLE",
            st.session_state.characters,
            file_name="character_asset_bible.txt",
            mime="text/plain",
            key="download_character_asset_bible"
        )
        
            
# ==================================================
# CATEGORY-AWARE CHARACTER & ASSET ANALYSIS SYSTEM
# ==================================================

PROJECT TITLE:
{st.session_state.movie_title}

ORIGINAL COMPLETE STORY:
{st.session_state.story}

YOUR FIRST TASK:

Carefully analyze the complete original story from beginning
to end.

Identify the exact content category and determine what type
of characters and assets are actually required by the story.

Do not automatically assume this is a fictional movie.

The project may contain:

- Fictional human characters
- Real historical or public figures
- Presenters, narrators or experts
- Animals and wildlife
- Fantasy or mythical creatures
- Game characters
- Ships, boats and submarines
- Aircraft and helicopters
- Cars, trucks and other vehicles
- Buildings and structures
- Important objects and story-related assets

Identify only the characters and assets that genuinely
exist in or are required by the original story.

Do not invent characters, creatures, locations, vehicles,
objects or other assets.

The original story is the only source of truth.


# ==================================================
# CATEGORY-SPECIFIC CHARACTER & ASSET RULES
# ==================================================

CATEGORY_ASSET_DESIGN_RULES = """

1. FICTIONAL MOVIES AND STORIES:

Create detailed profiles for every important
recurring character appearing in the original story.

Include:

- Exact age and apparent age.
- Face shape and facial features.
- Skin tone and texture.
- Eye color and distinctive features.
- Hair color, length, texture and hairstyle.
- Height and body structure.
- Clothing, armor and footwear.
- Accessories, jewelry and weapons.
- Scars, tattoos and unique identifying details.
- Personality and behavior.
- Abilities and limitations.
- Role in the original story.

Create a complete LOCKED VISUAL DESCRIPTION
for every recurring character.

2. DOCUMENTARY AND HISTORY:

Identify relevant real people and historical figures.

Include historically established appearance,
clothing, identity and role.

Never invent historical physical details.
Mark unknown details as historically uncertain.

3. EDUCATION AND SCIENCE:

Identify relevant presenters, teachers,
scientists and researchers when required.

Create profiles only for people who actually
appear or are necessary in the original content.

4. TECHNOLOGY AND AI:

Identify relevant presenters, experts and
technical subjects.

Lock recurring devices, machines and equipment
when their appearance matters.

5. GAMING:

Identify relevant game characters and preserve
their recognizable original designs.

Also identify recurring game vehicles,
weapons and important equipment.

Do not invent game characters.

6. ANIMALS AND WILDLIFE:

Create individual animal profiles when required.

Include:

- Species and identifying features.
- Body structure and approximate size.
- Color, markings and texture.
- Distinctive physical features.
- Natural behavior.
- Role in the original story.

Do not give animals human characteristics
unless the original story requires it.

7. VEHICLES, SHIPS AND AIRCRAFT:

Create separate detailed asset profiles.

Include:

- Exact type and design.
- Shape and structure.
- Colors and materials.
- Distinctive identifying features.
- Interior and exterior appearance when relevant.
- Established damage and condition.

Maintain their visual identity throughout the story.

8. LOCATIONS AND ENVIRONMENTS:

Identify important recurring locations.

Include:

- Geographic and environmental characteristics.
- Terrain and vegetation.
- Architecture and structures.
- Lighting and atmosphere.
- Distinctive visual landmarks.

Do not force the same location into every scene.

9. IMPORTANT OBJECTS AND EQUIPMENT:

Identify important recurring objects, weapons,
tools and equipment.

Preserve their established design, appearance,
materials and identifying details.

10. ALL OTHER CATEGORIES:

Identify relevant recurring visual subjects
and assets according to the actual content category.

Never force unnecessary fictional characters
or assets into the project.


UNIVERSAL ASSET RULES:

- Every recurring character must retain the same identity.
- Every recurring asset must retain its established design.
- Permanent appearance must remain consistent.
- Temporary damage and condition changes must
  follow the original story chronology.
- A damaged ship must remain damaged in later scenes
  until the story establishes a repair.
- Show only assets relevant to the current scene.
- Never invent unnecessary visual elements.
- Never change the original story.

"""

 
# ==================================================
# PERMANENT CHARACTER & ASSET VISUAL CONTINUITY
# ==================================================

PERMANENT_VISUAL_CONTINUITY_RULES = """

STRICT PERMANENT VISUAL IDENTITY LOCK:

1. CHARACTER IDENTITY:

- Give every recurring character a distinct identity.
- Preserve exact face, age, skin tone and eye color.
- Preserve hairstyle, hair color and body structure.
- Preserve permanent clothing and footwear designs.
- Preserve accessories, weapons and identifying marks.
- Never mix visual features between different characters.
- Never redesign, beautify, age or de-age characters.
- Never create duplicate versions of established characters.

2. ASSET IDENTITY:

- Preserve the established design of recurring ships,
  aircraft, vehicles, buildings and important objects.
- Maintain original colors, materials, structures,
  shapes and distinctive identifying features.
- Never randomly redesign or replace an established asset.

3. ENVIRONMENT IDENTITY:

- Keep recurring locations geographically and visually
  recognizable when they appear again.
- Preserve established landmarks and environmental features.
- Allow natural environmental changes when required
  by the original story.

4. PHYSICAL CONDITION CONTINUITY:

- Preserve injuries, damage and physical changes.
- Maintain established ship and vehicle damage.
- Maintain clothing condition and environmental effects.
- Temporary changes must follow the story chronology.
- Never automatically repair or remove established damage.

5. SCENE RELEVANCE:

- Only include characters and assets relevant to
  the specific scene.
- Do not force every locked element into every scene.
- Do not repeat backgrounds or compositions unnecessarily.
- Allow natural changes in camera angle, location,
  character poses and atmosphere.

6. REAL PEOPLE AND HISTORICAL ACCURACY:

- Preserve established factual appearance details.
- Never invent unsupported historical characteristics.
- Clearly distinguish unknown details from verified facts.

7. FINAL CONSISTENCY AUDIT:

Before generating each scene, compare all appearing
characters and recurring assets against the locked Bible.

Correct any identity, design or continuity mismatch.

The original story controls all changes.

Permanent identity must remain consistent,
while temporary physical conditions evolve naturally
according to the original story.

"""


# ==================================================
# CHARACTER & ASSET BIBLE GENERATOR
# ==================================================

st.divider()
st.markdown("## 👥 CHARACTER & ASSET BIBLE")

if st.button("🎨 GENERATE CHARACTER & ASSET BIBLE", key="character_btn"):

    if not st.session_state.story.strip():

        st.warning("Please submit your complete story first.")

    else:

        with st.spinner("Analyzing story and locking all visual identities..."):

            prompt = f"""
You are a professional Hollywood film character designer,
production designer and visual continuity supervisor.

Analyze the COMPLETE ORIGINAL STORY and create its
permanent Character & Asset Bible.

ORIGINAL STORY:
{st.session_state.story}

PROJECT CONTEXT:
{st.session_state.movie_context}

STORY ANALYSIS RULES:
{STORY_ANALYSIS_RULES}

CATEGORY-SPECIFIC RULES:
{CATEGORY_SPECIFIC_RULES}

CATEGORY ASSET DESIGN RULES:
{CATEGORY_ASSET_DESIGN_RULES}

CHARACTER LOCK RULES:
{CHARACTER_LOCK_RULES}

PERMANENT VISUAL CONTINUITY RULES:
{PERMANENT_VISUAL_CONTINUITY_RULES}

ORIGINAL STORY ACCURACY:
{ORIGINAL_STORY_ACCURACY_RULES}

IMPORTANT REQUIREMENTS:

1. Analyze the entire original story from beginning to end.

2. Identify all relevant recurring characters, supporting
characters, antagonists, animals, creatures, vehicles,
ships, aircraft, locations, environments, buildings,
important objects and equipment.

3. Give every relevant recurring subject a detailed,
distinct and permanent visual identity.

4. Keep permanent identity details separate from temporary
story conditions such as injuries, dirt, wet clothing,
damage, aging or other chronological changes.

5. Do not invent characters, assets, locations or objects
that are not supported by the original story.

6. Do not force every character or asset into every scene.
Only include them when relevant to the original story.

7. For non-fiction content, maintain factual accuracy.
Do not invent fictional characters or details.

8. The selected aspect ratio is:
{st.session_state.get("aspect_ratio", "16:9")}

9. The selected dialogue language is:
{st.session_state.get("dialogue_language", "English")}

# FINAL OUTPUT FORMAT

Use professional English.

Choose a suitable structure for the identified category.

For fictional stories, use:

1. MAIN CHARACTERS
2. SUPPORTING CHARACTERS
3. ANTAGONISTS
4. CREATURES AND ANIMALS
5. RECURRING PROPS AND EQUIPMENT
6. VEHICLES, SHIPS AND AIRCRAFT (when relevant)
7. LOCATIONS AND ENVIRONMENTS
8. LOCKED VISUAL CONTINUITY RULES

For documentaries, education, technology and other
non-fiction projects, use only relevant sections.

If no character profiles are genuinely required, clearly state:

"NO CHARACTER BIBLE REQUIRED FOR THIS CONTENT TYPE."

The CHARACTER & ASSET BIBLE must remain the permanent
visual source of truth for all relevant recurring visual
subjects used in later scenes.

Return the complete Character & Asset Bible only.
"""

            result = generate(prompt)

            if result:

                st.session_state.characters = result
                st.session_state.scenes = []
                st.session_state.scene_number = 0

                st.session_state.character_bible_locked = True
                st.session_state.story_analyzed = True

                st.session_state.pop("thumbnail_bytes", None)

                # SAVE CHARACTER & ASSET BIBLE TO CLOUDFLARE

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

                st.success("Character & Asset Bible generated successfully!")
                st.rerun()


# ==================================================
# DISPLAY CHARACTER & ASSET BIBLE
# ==================================================

if st.session_state.characters:

    with st.container(border=True):

        st.markdown("### 👥 LOCKED CHARACTER & ASSET BIBLE")

        st.code(
            st.session_state.characters,
            language=None
        )

        st.download_button(
            "⬇️ DOWNLOAD CHARACTER & ASSET BIBLE",
            st.session_state.characters,
            file_name="character_asset_bible.txt",
            mime="text/plain",
            key="download_character_bible"
        )
        
        

# ================= SCENE GENERATOR =================

st.divider()

st.markdown("## 🎥 04 — CINEMATIC SCENE STUDIO")


# ================= CALCULATE TOTAL SCENES =================

def get_duration_seconds(value, default_unit="minutes"):

    value = str(value).strip().lower()

    number_text = ""

    for character in value:
        if character.isdigit() or character == ".":
            number_text += character
        elif number_text:
            break

    if not number_text:
        return 0

    amount = float(number_text)

    if "min" in value:
        return int(amount * 60)

    if "sec" in value:
        return int(amount)

    if default_unit == "minutes":
        return int(amount * 60)

    return int(amount)


total_duration_seconds = get_duration_seconds(
    duration,
    default_unit="minutes"
)

scene_duration_seconds = get_duration_seconds(
    scene_length,
    default_unit="seconds"
)

if scene_duration_seconds <= 0:
    scene_duration_seconds = 10

if total_duration_seconds <= 0:
    total_duration_seconds = scene_duration_seconds

scene_count = max(
    1,
    (total_duration_seconds + scene_duration_seconds - 1)
    // scene_duration_seconds
)


# ================= SCENE GENERATION STATUS =================

if not st.session_state.story.strip():

    st.info("First add your complete story.")

elif not st.session_state.characters.strip():

    st.warning(
        "Generate your Character & Asset Bible before generating scenes."
    )

else:

    st.success("Character & Asset Bible is available.")

    st.markdown("### 🎬 SCENE PRODUCTION")

    st.write(
        f"Total Video Duration: {duration}"
    )

    st.write(
        f"Scene Duration: {scene_length}"
    )

    st.write(
        f"Total Planned Scenes: {scene_count}"
    )

    st.write(
        f"Current Scene: {st.session_state.scene_number + 1}"
    )

    st.progress(
        min(
            st.session_state.scene_number / scene_count,
            1.0
        )
    )
    

================= SCENE PROGRESS =================

current_scene_number = st.session_state.scene_number

col1, col2 = st.columns(2)

with col1:
st.metric("TOTAL PLANNE SCENES", scene_count)

with col2:
st.metric(
"COMPLETED SCENES",
min(current_scene_number, scene_count)
)

================= CATEGORY-AWARE SCENE RULES =================

category_instruction = """




# ==================================================
# CATEGORY-AWARE SCENE GENERATION SYSTEM
# ==================================================

category_instruction = """

FIRST: IDENTIFY THE EXACT CONTENT CATEGORY.

Analyze the complete original story and determine
the correct category automatically.

Never assume every project is a fictional movie.

1. FICTIONAL STORIES:

Create cinematic scenes with realistic movement,
appropriate dialogue, environments, actions,
expressions and professional camera directions.

2. DOCUMENTARY AND HISTORY:

Create factual documentary-style visual sequences.
Preserve historical accuracy and chronological order.

3. EDUCATION AND SCIENCE:

Create educational visual sequences that accurately
explain the original subject using relevant examples,
demonstrations and environments.

4. GAMING:

Create gameplay-related visual sequences matching
the actual game and original content.

5. TECHNOLOGY AND AI:

Show relevant technology, devices, software,
demonstrations and real-world applications.

6. BUSINESS AND MOTIVATION:

Create professional visual sequences relevant
to the original subject.

7. ANIMALS AND WILDLIFE:

Show accurate animal appearances, natural movements
and appropriate environments.

8. ALL OTHER CATEGORIES:

Identify the actual subject and create scenes
appropriate to its category.

UNIVERSAL STORY ACCURACY RULES:

- The original pasted story is the master source.
- Follow its exact sequence from beginning to end.
- Never invent new events, characters or locations.
- Never remove important story events.
- Never change the original ending.
- Never replace the original subject with another concept.
- Every scene must represent the correct moment
  in the original story.
- Do not generate scenes out of chronological order.
- Do not repeat previously completed story events.

CHARACTER AND ASSET CONSISTENCY:

- Follow the complete locked Character & Asset Bible.
- Preserve recurring character identities.
- Preserve recurring vehicle, ship and object designs.
- Maintain injuries and damage according to story chronology.
- Show only relevant characters and assets in each scene.

SCENE VARIATION:

- Every scene must have an appropriate composition.
- Avoid repetitive camera angles and backgrounds.
- Change locations when the original story requires it.
- Never force every character or asset into every scene.
- Keep movements and environmental reactions realistic.

VIDEO CONTINUITY:

- Each next scene must continue naturally from
  the previous scene's actual ending frame.
- Preserve screen geography when the location continues.
- When the story changes location or time, follow
  the original story's transition.
- Never force visual continuity that contradicts
  the original story.

PRODUCTION RULE:

Generate only ONE scene per button click.

Every scene must be a complete, independent,
professional video-generation prompt.

"""

# ==================================================
# VISUAL AND CONTINUITY RULES
# ==================================================

VISUAL_CONTINUITY_RULES = """
CHARACTER CONSISTENCY:
- Follow the Character Bible exactly.
- Maintain the same face, age, skin tone, eyes, hair, body and identity.
- Preserve clothing, accessories, footwear and equipment.
- Preserve injuries, scars, dirt, wetness and physical condition.
- Never duplicate, replace or randomly redesign recurring characters.

ASSET CONSISTENCY:
- Maintain consistent identities and appearances of animals,
  creatures, vehicles, ships, aircraft, weapons and important objects.
- Preserve their colors, shapes, designs and distinctive details.
- Damage, repairs and physical changes must follow the original story.
- Never reset an asset's condition without a story-based reason.

LOCATION CONTINUITY:
- Maintain recognizable location details when the story returns
  to an established environment.
- Preserve relevant environmental conditions and geography.
- Allow location and time changes when required by the original story.

SCENE RELEVANCE:
- Do not force every character, location or asset into every scene.
- Show only the characters, environments, objects and events
  relevant to that specific moment.
- Never add unnecessary characters, creatures or objects.

SCENE VARIATION:
- Give every scene an appropriate visual composition.
- Vary camera angles, framing, character positions and movement.
- Avoid repetitive backgrounds, poses and camera shots.
- Use professional cinematic camera placement and natural movement.

STORY AND FACTUAL ACCURACY:
- Follow the original story in its exact sequence.
- Never invent, remove or change important events.
- For non-fiction projects, preserve factual accuracy.
- Never invent historical people, events or unsupported details.

PHYSICAL AND VIDEO CONTINUITY:
- Use realistic movement, natural body mechanics and believable physics.
- Avoid unexplained teleportation, sudden resets or inconsistent positioning.
- Continue from the previous scene's ending when continuity is required.
- Allow story-required changes in location, time or situation.

FINAL VIDEO PROMPT:
- Match the selected aspect ratio and scene duration.
- Follow the selected dialogue language.
- Include relevant character actions, environment, camera direction,
  atmosphere and sound details.
- Produce a complete, professional, usable video-generation prompt.
"""



# ==================================================
# SCENE DURATION AND GENERATION RULES
# ==================================================

SCENE_DURATION_RULES = """

SELECTED SCENE DURATION:
{scene_length}

TOTAL VIDEO DURATION:
{duration}

TOTAL PLANNED SCENES:
{scene_count}

STRICT GENERATION RULES:

1. Generate ONLY ONE complete scene per request.

2. Every scene must match the selected scene duration.

3. Generate scenes in strict chronological order.

4. Never skip the requested scene number.

5. Never repeat an already completed scene.

6. Every scene must represent the correct part
   of the original story.

7. Do not compress multiple important story events
   into one scene unnaturally.

8. Do not introduce events from future scenes.

9. Maintain natural action progression and continuity.

10. The final planned scene must preserve the
    original story's actual ending.

11. If the remaining story is shorter than the
    remaining planned duration, do not invent events
    merely to fill time.

12. Return one complete, professional,
    independent video-generation prompt only.

"""


# ================= SCENE GENERATOR =================

if st.session_state.story.strip():

    # ================= CHARACTER & ASSET BIBLE CHECK =================

    if not st.session_state.characters.strip():

        st.warning(
            "⚠️ Please generate the Character & Asset Bible "
            "before generating scenes."
        )

    else:

        # ================= GENERATE FIRST SCENE =================

        if not st.session_state.scenes:

            if st.session_state.scene_number < scene_count:

                if st.button(
                    "🎬 GENERATE SCENE 1",
                    key="first_scene"
                ):

                    with st.spinner(
                        "Creating your first cinematic scene..."
                    ):

                        # ================= BUILD SCENE PROMPT =================

                        prompt = build_scene_prompt(
                            scene_number=1,
                            story=st.session_state.story,
                            characters=st.session_state.characters,
                            movie_context=st.session_state.movie_context,
                            scene_length=scene_length,
                            aspect_ratio=aspect_ratio
                        )

                        # ================= CATEGORY RULES =================

                        prompt += "\n\n" + category_instruction

                        # ================= VISUAL CONTINUITY RULES =================

                        prompt += "\n\n" + VISUAL_CONTINUITY_RULES

                        # ================= SCENE DURATION RULES =================

                        duration_rules = SCENE_DURATION_RULES.format(
                            scene_length=scene_length,
                            duration=duration,
                            scene_count=scene_count
                        )

                        prompt += "\n\n" + duration_rules

                        # ================= DIALOGUE LANGUAGE =================

                        dialogue_language = st.session_state.get(
                            "dialogue_language",
                            "English"
                        )

                        if dialogue_language == "English":

                            dialogue_instruction = (
                                "ALL character dialogues must be in English. "
                                "Do not use Roman Urdu or any other language "
                                "for spoken dialogue."
                            )

                        else:

                            dialogue_instruction = (
                                "ALL character dialogues must be in Roman Urdu "
                                "using English letters only. Never use Urdu script. "
                                "Keep scene descriptions, camera directions, "
                                "actions and visual details in professional English."
                            )

                        prompt += (
                            "\n\nIMPORTANT DIALOGUE LANGUAGE:\n"
                            + dialogue_instruction
                        )

                        # ================= ORIGINAL STORY ACCURACY =================

                        prompt += """

IMPORTANT ORIGINAL STORY INSTRUCTIONS:

- Follow the original pasted story exactly.
- Generate only Scene 1, starting from the actual beginning of the story.
- Do not invent events, characters, locations or objects.
- Do not change the story sequence.
- Show only characters and assets relevant to this scene.
- Maintain the established Character & Asset Bible designs.
- Do not add unnecessary characters or background elements.
- Create a visually appropriate composition for this specific moment.
- Do not introduce events that belong to later scenes.
- End the scene at a natural point that allows the next scene
  to continue from its ending moment.

OUTPUT:
Generate one complete, professional cinematic video prompt only.
"""

                        # ================= GENERATE SCENE =================

                        result = generate(prompt)

                        if result:

                            st.session_state.scenes = [result]
                            st.session_state.scene_number = 1

                            # ================= SAVE FIRST SCENE TO CLOUDFLARE =================

                            project_data = {
                                "story": st.session_state.story,
                                "characters": st.session_state.characters,
                                "scenes": st.session_state.scenes,
                                "scene_number": st.session_state.scene_number,
                                "movie_context": st.session_state.movie_context,
                                "movie_title": st.session_state.movie_title,
                                "aspect_ratio": st.session_state.aspect_ratio,
                                "dialogue_language": st.session_state.get(
                                    "dialogue_language",
                                    "English"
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
                                    + str(
                                        save_result.get(
                                            "error",
                                            save_result
                                        )
                                    )
                                )

                            st.rerun()

                        else:

                            st.error(
                                "Scene 1 could not be generated. "
                                "Please try again."
                            )
                            

    
# ================= GENERATE NEXT SCENE =================

    elif st.session_state.scene_number < scene_count:

        next_number = st.session_state.scene_number + 1

        if st.button(
            f"🎬 GENERATE NEXT SCENE {next_number}",
            key="next_scene",
            use_container_width=True
        ):

            if not st.session_state.characters.strip():

                st.warning(
                    "Please generate the Character & Asset Bible first."
                )

            elif not st.session_state.scenes:

                st.warning(
                    "Please generate Scene 1 first."
                )

            else:

                with st.spinner(
                    f"Analyzing story continuity and creating Scene {next_number}..."
                ):

                    # ================= PREVIOUS SCENE =================

                    previous_scene = st.session_state.scenes[-1]

                    # ================= BUILD NEXT SCENE PROMPT =================

                    prompt = build_scene_prompt(
                        scene_number=next_number,
                        story=st.session_state.story,
                        characters=st.session_state.characters,
                        movie_context=st.session_state.movie_context,
                        scene_length=scene_length,
                        aspect_ratio=aspect_ratio,
                        previous_scene=previous_scene
                    )

                    # ================= CATEGORY RULES =================

                    prompt += "\n\n" + category_instruction

                    # ================= VISUAL CONTINUITY =================

                    prompt += "\n\n" + VISUAL_CONTINUITY_RULES

                    # ================= SCENE DURATION =================

                    duration_rules = SCENE_DURATION_RULES.format(
                        scene_length=scene_length,
                        duration=duration,
                        scene_count=scene_count
                    )

                    prompt += "\n\n" + duration_rules

                    # ================= DIALOGUE LANGUAGE =================

                    dialogue_language = st.session_state.get(
                        "dialogue_language",
                        "English"
                    )

                    if dialogue_language == "English":

                        dialogue_instruction = (
                            "ALL character dialogues must be in English. "
                            "Do not use Roman Urdu or Urdu script."
                        )

                    else:

                        dialogue_instruction = (
                            "ALL character dialogues must be in Roman Urdu "
                            "using English letters only. Never use Urdu script. "
                            "Keep all visual descriptions, actions and camera "
                            "directions in professional English."
                        )

                    prompt += (
                        "\n\nIMPORTANT DIALOGUE LANGUAGE:\n"
                        + dialogue_instruction
                    )

 # ================= STORY SEQUENCE ENFORCEMENT =================

                    prompt += f"""

NEXT SCENE ACCURACY:

Generate Scene {next_number} ONLY.

ORIGINAL STORY IS THE MASTER SOURCE.

- Continue from the correct chronological position.
- Follow the exact original story events.
- Do not invent, remove or rearrange events.
- Do not repeat the previous scene.
- Do not introduce future story events prematurely.
- Show only relevant characters and assets.
- Maintain all established character and asset identities.
- Preserve injuries, damage and physical conditions.
- Avoid repetitive camera angles and compositions.
- Change location only when required by the original story.

PREVIOUS SCENE CONTINUITY:

- Use the previous scene's final moment as the continuity reference.
- Preserve character positions and movement when the location continues.
- Maintain clothing, accessories and relevant physical conditions.
- If the story changes location or time, follow that change naturally.
- Do not force the previous background into a new location.

FINAL FRAME:

Describe the exact final visual moment of this scene.
It must provide a clear continuity reference for the next scene.

OUTPUT:
Return one complete professional cinematic video prompt only.
"""

# ================= GENERATE NEXT SCENE =================

                    result = generate(prompt)

                    if result:

                        # KEEP ALL PREVIOUS SCENES

                        st.session_state.scenes.append(result)

                        st.session_state.scene_number = next_number

                        # ================= SAVE ALL SCENES TO CLOUDFLARE =================

                        project_data = {
                            "story": st.session_state.story,
                            "characters": st.session_state.characters,
                            "scenes": st.session_state.scenes,
                            "scene_number": st.session_state.scene_number,
                            "movie_context": st.session_state.movie_context,
                            "movie_title": st.session_state.movie_title,
                            "aspect_ratio": st.session_state.aspect_ratio,
                            "dialogue_language": st.session_state.get(
                                "dialogue_language",
                                "English"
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
                                + str(
                                    save_result.get(
                                        "error",
                                        save_result
                                    )
                                )
                            )

                        st.rerun()

                    else:

                        st.error(
                            f"Scene {next_number} generation failed. "
                            "Please try again."
                        )
                        

    # ================= ALL SCENES COMPLETED =================

        if st.session_state.scene_number >= scene_count:

            st.success(
                f"All {scene_count} planned scenes have been completed!"
            )

            st.caption(
                "Scene generation is complete. No additional scenes are required."
            )

# ================= DISPLAY LATEST COMPLETE SCENE =================

if st.session_state.scenes:

    st.divider()

    st.markdown("### 🎞️ LATEST COMPLETE CINEMATIC SCENE")

    with st.container(border=True):

        st.markdown(
            f"### 🎬 SCENE {st.session_state.scene_number}"
        )

        st.code(
            st.session_state.scenes[-1],
            language=None
        )

        st.download_button(
            "⬇️ DOWNLOAD COMPLETE SCENE",
            st.session_state.scenes[-1],
            file_name=f"scene_{st.session_state.scene_number}.txt",
            mime="text/plain",
            key=f"download_scene_{st.session_state.scene_number}"
        )


# ==========================================================
#                  YOUTUBE SEO STUDIO
#                  SINGLE BUTTON SYSTEM
# ==========================================================

if (
    st.session_state.story
    and st.session_state.scene_number >= scene_count
):

    st.divider()

    st.markdown("## 🚀 05 — YOUTUBE SEO STUDIO")

    st.success(
        "Your project is complete! Generate your professional YouTube SEO package."
    )

    # ------------------------------------------------------
    # INITIALIZE SEO STEP
    # ------------------------------------------------------

    if "seo_step" not in st.session_state:

        if st.session_state.get("seo_tags"):
            st.session_state.seo_step = 4

        elif st.session_state.get("seo_hashtags"):
            st.session_state.seo_step = 3

        elif st.session_state.get("seo_description"):
            st.session_state.seo_step = 2

        elif st.session_state.get("seo_title"):
            st.session_state.seo_step = 1

        else:
            st.session_state.seo_step = 0

    # ------------------------------------------------------
    # SAVE SEO PROJECT TO CLOUDFLARE
    # ------------------------------------------------------

    def save_seo_project():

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
            ),

            "seo_started": True,
            "seo_step": st.session_state.seo_step,
            "seo_title": st.session_state.seo_title,
            "seo_description": st.session_state.seo_description,
            "seo_hashtags": st.session_state.seo_hashtags,
            "seo_tags": st.session_state.seo_tags
        }

        return storage_request(
            method="POST",
            data={
                "project_data": project_data,
                "email": st.user.email
            }
        )

    # ------------------------------------------------------
    # COMPLETE PROJECT CONTEXT
    # ------------------------------------------------------

    seo_context = f"""
You are an expert professional YouTube SEO strategist.

Carefully analyze the complete project.

PROJECT TITLE:
{st.session_state.movie_title}

ORIGINAL MASTER PROMPT AND CATEGORY:
{st.session_state.movie_context}

SELECTED IDEA:
{st.session_state.get("selected_movie_idea", "")}

COMPLETE STORY:
{st.session_state.story}

CHARACTER BIBLE:
{st.session_state.characters}

LATEST SCENE:
{st.session_state.scenes[-1] if st.session_state.scenes else ""}

VIDEO ASPECT RATIO:
{st.session_state.aspect_ratio}

IMPORTANT INSTRUCTIONS:

- Identify the actual project category.
- Never assume every project is a fictional movie.
- Generate SEO relevant to the exact project.
- Target USA, UK, Canada and UAE audiences.
- Use professional natural English.
- Focus on searchable keywords and viewer interest.
- Avoid misleading clickbait.
- Never invent content.
- Maintain consistency with the actual project.
"""

    # ------------------------------------------------------
    # SINGLE GENERATION BUTTON
    # ------------------------------------------------------

    seo_steps = [
        {
            "label": "🎯 GENERATE TITLE",
            "loading": "Creating professional YouTube title..."
        },
        {
            "label": "📝 GENERATE DESCRIPTION",
            "loading": "Creating professional SEO description..."
        },
        {
            "label": "#️⃣ GENERATE HASHTAGS",
            "loading": "Finding relevant YouTube hashtags..."
        },
        {
            "label": "🔍 GENERATE TAG KEYWORDS",
            "loading": "Creating searchable YouTube tags..."
        }
    ]

    current_step = st.session_state.seo_step

    if current_step < 4:

        button_label = seo_steps[current_step]["label"]

        if st.button(
            button_label,
            key="single_youtube_seo_button",
            use_container_width=True
        ):

            with st.spinner(seo_steps[current_step]["loading"]):

                # ==========================================
                # STEP 1 — TITLE
                # ==========================================

                if current_step == 0:

                    prompt = seo_context + """

TASK:
Generate ONE ultra-professional YouTube title.

STRICT REQUIREMENTS:

- Maximum 100 characters.
- Highly searchable.
- Attractive and clickable.
- Relevant to the actual project.
- Target English-speaking audiences.
- Natural professional English.
- No misleading clickbait.
- No explanation.
- Return ONLY the final title.
"""

                # ==========================================
                # STEP 2 — DESCRIPTION
                # ==========================================

                elif current_step == 1:

                    prompt = seo_context + f"""

FINAL YOUTUBE TITLE:
{st.session_state.seo_title}

TASK:
Generate an ultra-professional YouTube description.

REQUIREMENTS:

- Maximum 5000 characters.
- Powerful opening hook.
- Professional and engaging writing.
- Relevant primary and secondary keywords.
- Accurate summary of the project.
- Natural SEO optimization.
- Target USA, UK, Canada and UAE.
- Suitable call to action.
- Do not invent links or social accounts.
- Do not generate hashtags here.
- Return ONLY the description.
"""

                # ==========================================
                # STEP 3 — HASHTAGS
                # ==========================================

                elif current_step == 2:

                    prompt = seo_context + f"""

YOUTUBE TITLE:
{st.session_state.seo_title}

YOUTUBE DESCRIPTION:
{st.session_state.seo_description}

TASK:
Generate 8 to 12 relevant YouTube hashtags.

REQUIREMENTS:

- Relevant to the actual project.
- Include category-specific hashtags.
- Include useful topic keywords.
- Avoid unrelated trending hashtags.
- No explanation.
- Return ONLY hashtags separated by spaces.
"""

                # ==========================================
                # STEP 4 — TAG KEYWORDS
                # ==========================================

                elif current_step == 3:

                    prompt = seo_context + f"""

YOUTUBE TITLE:
{st.session_state.seo_title}

YOUTUBE DESCRIPTION:
{st.session_state.seo_description}

YOUTUBE HASHTAGS:
{st.session_state.seo_hashtags}

TASK:
Generate professional YouTube video tags.

REQUIREMENTS:

- Maximum 500 characters total.
- Include primary search keywords.
- Include secondary search keywords.
- Include category-specific phrases.
- Include relevant long-tail keywords.
- No hashtags.
- No numbering.
- No explanations.
- Separate tags with commas.
- Return ONLY comma-separated tags.
"""

                # ==========================================
                # GENERATE RESULT
                # ==========================================

                result = generate(prompt)

                if result and str(result).strip():

                    generated_text = str(result).strip()

                    if current_step == 0:
                        st.session_state.seo_title = generated_text

                    elif current_step == 1:
                        st.session_state.seo_description = generated_text

                    elif current_step == 2:
                        st.session_state.seo_hashtags = generated_text

                    elif current_step == 3:
                        st.session_state.seo_tags = generated_text

                    # MOVE TO NEXT STEP ONLY AFTER SUCCESS

                    st.session_state.seo_step = current_step + 1
                    st.session_state.seo_started = True

                    # SAVE TO CLOUDFLARE

                    save_result = save_seo_project()

                    if not save_result.get("success"):

                        st.warning(
                            "SEO generated, but Cloudflare save failed: "
                            + str(save_result.get("error", save_result))
                        )

                else:

                    st.error(
                        "Generation failed. Please try again."
                    )

    # ------------------------------------------------------
    # ONE RESULT DISPLAY AREA
    # ONLY LATEST RESULT WILL BE SHOWN
    # ------------------------------------------------------

    st.divider()

    step = st.session_state.seo_step

    if step == 1:

        st.markdown("### 🎯 GENERATED YOUTUBE TITLE")

        st.code(
            st.session_state.seo_title,
            language=None
        )

    elif step == 2:

        st.markdown("### 📝 GENERATED YOUTUBE DESCRIPTION")

        st.code(
            st.session_state.seo_description,
            language=None
        )

    elif step == 3:

        st.markdown("### #️⃣ GENERATED YOUTUBE HASHTAGS")

        st.code(
            st.session_state.seo_hashtags,
            language=None
        )

    elif step == 4:

        st.markdown("### 🔍 GENERATED YOUTUBE TAG KEYWORDS")

        st.code(
            st.session_state.seo_tags,
            language=None
        )

        st.success(
            "🎉 YOUR COMPLETE YOUTUBE SEO PACKAGE IS READY!"
        )

    # ------------------------------------------------------
    # COMPLETION STATUS
    # ------------------------------------------------------

    if step == 4:

        st.caption(
            "All four SEO steps have been successfully completed. "
            "Your SEO generation button is now disabled."
)
        

# ================= SCENE PROGRESS STATUS =================

st.caption(
    f"Completed {min(st.session_state.scene_number, scene_count)} "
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
