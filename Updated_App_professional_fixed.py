# ================= STANDARD LIBRARY IMPORTS =================

import base64
import hashlib
import difflib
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
    "complete_movie_story": "",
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
    "video_duration": "10 minutes",
    "long_video_duration": "10 minutes",
    "custom_video_duration": "",
    "scene_duration": "10 seconds",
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
    "scene_plan_signature": "",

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
            saved_video_duration = str(saved_data.get("video_duration", "10 minutes"))
            st.session_state.long_video_duration = (
                "Custom Duration"
                if saved_video_duration.lower() == "custom duration"
                else saved_video_duration.lower()
            )
            st.session_state.custom_video_duration = str(
                saved_data.get("custom_video_duration", "")
            )
            st.session_state.scene_duration = str(
                saved_data.get("scene_duration", "10 seconds")
            ).lower()
            if saved_data.get("story"):
                st.session_state.complete_movie_story = saved_data.get("story", "")
                st.session_state._active_story_text = saved_data.get("story", "")

    else:
        st.error(
            "Cloudflare project loading failed: "
            + str(saved_response.get("error", saved_response))
        )

    st.session_state.saved_project_loaded = True


# ================= GEMINI AI =================

def generate(prompt):
    """Generate with bounded retries and a known secondary Gemini model fallback."""
    if client is None:
        st.error(
            "Gemini API Secret missing. "
            "Please add GEMINI_API_KEY in Streamlit Secrets."
        )
        return None

    # The primary model may temporarily return 503 under heavy demand.
    # Fall back to the previously used Flash-Lite model rather than asking
    # the user to click repeatedly. A failed call never changes saved scenes.
    model_candidates = [MODEL_NAME]
    fallback_model = "gemini-3.1-flash-lite"
    if fallback_model != MODEL_NAME:
        model_candidates.append(fallback_model)

    last_error = None
    for model_index, model_name in enumerate(model_candidates):
        attempts = 2 if model_index == 0 else 2
        for attempt in range(attempts):
            try:
                response = client.models.generate_content(
                    model=model_name,
                    contents=prompt
                )
                if response and response.text and response.text.strip():
                    if model_index > 0:
                        st.info(f"Primary model was busy. Scene generated using fallback model {model_name}.")
                    return response.text.strip()
                last_error = "AI returned an empty response."
                break
            except Exception as e:
                last_error = str(e)
                error_message = last_error.upper()
                temporary_error = any(
                    code in error_message
                    for code in ["503", "UNAVAILABLE", "500", "INTERNAL", "504", "DEADLINE_EXCEEDED", "429", "RESOURCE_EXHAUSTED"]
                )
                if not temporary_error:
                    st.error(f"Gemini API Error: {last_error}")
                    return None
                if attempt < attempts - 1:
                    wait_seconds = 3 * (attempt + 1)
                    st.warning(
                        f"AI server is busy. Retrying automatically in {wait_seconds} seconds... "
                        f"Attempt {attempt + 2}/{attempts}."
                    )
                    time.sleep(wait_seconds)
                    continue
                # Move to fallback model after primary model is exhausted.
                break

    st.error(
        "Both available Gemini model attempts are currently unavailable. "
        "No scene was saved or replaced. Please wait a little before trying again. "
        f"Last provider response: {last_error}"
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
    previous_scene=None,
    planned_event=None,
    completed_events=None,
    planned_source_dialogue=None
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

    completed_text = "\n".join(
        f"Scene {item.get('scene', index + 1)}: {item.get('event', '')}"
        for index, item in enumerate(completed_events or [])
    ) or "No scenes completed yet."

    planned_source_dialogue = planned_source_dialogue or []

    return f"""
{movie_context}

==================================================
ASSIGNED CHRONOLOGICAL EVENT — THIS SCENE ONLY
==================================================
Scene {scene_number} must visualize ONLY this assigned event:
{planned_event or "Use the exact next chronological event from the original story."}

ALREADY COMPLETED STORY EVENTS — DO NOT REPEAT:
{completed_text}

The assigned event is the scene's primary story beat. Do not replace it
with a different event, jump ahead, or repeat any completed primary action.

EXACT SOURCE DIALOGUE FOR THIS ASSIGNED EVENT:
{chr(10).join(planned_source_dialogue) if planned_source_dialogue else "The assigned source moment contains no specified dialogue."}

DIALOGUE PRESERVATION:
- If exact source dialogue is listed above, include every listed line in this generated scene.
- Preserve each line's wording exactly. Do not omit it, paraphrase it, translate it, or replace it with NO DIALOGUE.
- Assign each line to the correct speaker as established in the original story.
- Do not add dialogue from later or earlier source events.
- If and only if the list above is empty, use NO DIALOGUE when no natural dialogue is specified by the source.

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

DIALOGUE CONTINUITY — STRICT:
- Read all dialogue already spoken in completed scenes.
- Do not reuse or paraphrase an earlier dialogue line.
- Give a character new dialogue only when the assigned original-story event
  genuinely contains a new spoken line or meaningful new response.
- If the assigned story moment contains no new dialogue, use NO DIALOGUE.
- Never copy a previous scene's dialogue merely to fill the clip.
- Do not make characters repeat the same conversation in a new camera angle.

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
- Unmotivated slow motion, speed ramps or artificial action.
- Unrequested subtitles, captions, logos, watermarks or UI graphics.

PROFESSIONAL VIDEO-GENERATION QUALITY:
- Treat each prompt as one coherent, continuous scene, not a montage.
- Do not insert transitions, crossfades, wipes or unrelated cutaways.
- Use motivated camera movement, stable screen geography and clear subject focus.
- Specify a suitable shot size, lens perspective, depth of field and focus behavior.
- Keep lighting, shadows, reflections, materials, weather and scale physically believable.
- Describe actions in a practical order that can fit the selected scene duration.
- Avoid overcrowding the frame; keep the main action visually readable.
- Preserve natural facial expressions, anatomy, hands, object contact and realistic motion.
- Do not add background music by default. Use story-relevant ambience and sound effects;
  maintain a continuous soundscape when the story continues in the same moment.
- Dialogue, if present, must be brief enough to fit the clip and must not be cut off.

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

# complete_movie_story is a widget-owned key. It is initialized
# in the defaults block before the text_area is created.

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
            "15 minutes",
            "20 minutes",
            "30 minutes",
            "40 minutes",
            "50 minutes",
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
# SAVE USER'S COMPLETE STORY & RESET MOVIE DATA ONLY WHEN IT CHANGES
# ==================================================

complete_movie_story = st.session_state.get("complete_movie_story", "").strip()

if complete_movie_story and complete_movie_story != st.session_state.get("_active_story_text", ""):
    st.session_state.story = complete_movie_story
    st.session_state._active_story_text = complete_movie_story
    st.session_state.characters = ""
    st.session_state.character_bible = ""
    st.session_state.character_bible_locked = False
    st.session_state.story_scene_plan = []
    st.session_state.scene_plan_created = False
    st.session_state.scene_plan_signature = ""
    st.session_state.scenes = []
    st.session_state.scene_number = 0
    st.session_state.current_scene = ""
    st.session_state.previous_ending_frame = None
    st.session_state.movie_context = context
    st.session_state.story_submitted = True
    st.session_state.story_analyzed = False
    st.session_state.seo_started = False
    st.session_state.seo_step = 0
    st.session_state.seo_title = ""
    st.session_state.seo_description = ""
    st.session_state.seo_hashtags = ""
    st.session_state.seo_tags = ""

    project_data = {
        "story": st.session_state.story,
        "characters": st.session_state.characters,
        "scenes": st.session_state.scenes,
        "scene_number": st.session_state.scene_number,
        "story_scene_plan": st.session_state.story_scene_plan,
        "scene_plan_created": st.session_state.scene_plan_created,
        "scene_plan_signature": st.session_state.scene_plan_signature,
        "movie_context": st.session_state.movie_context,
        "movie_title": st.session_state.movie_title,
        "video_duration": st.session_state.get("long_video_duration", "10 minutes"),
        "custom_video_duration": st.session_state.get("custom_video_duration", ""),
        "scene_duration": scene_length,
        "aspect_ratio": st.session_state.get("aspect_ratio", "16:9"),
        "dialogue_language": st.session_state.get("dialogue_language", "English"),
        "seo_started": st.session_state.seo_started,
        "seo_step": st.session_state.seo_step,
        "seo_title": st.session_state.seo_title,
        "seo_description": st.session_state.seo_description,
        "seo_hashtags": st.session_state.seo_hashtags,
        "seo_tags": st.session_state.seo_tags
    }
    save_result = storage_request(
        method="POST",
        data={"project_data": project_data, "email": st.user.email}
    )
    if not save_result.get("success"):
        st.error("Cloudflare save failed: " + str(save_result.get("error", save_result)))

elif not complete_movie_story and not st.session_state.get("story"):
    st.warning("Please paste your complete movie story first.")

if st.session_state.get("story"):
    st.session_state.movie_context = context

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
                st.session_state.story_scene_plan = []
                st.session_state.scene_plan_created = False
                st.session_state.scene_plan_signature = ""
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
                    "story_scene_plan": st.session_state.story_scene_plan,
                    "scene_plan_created": st.session_state.scene_plan_created,
                    "scene_plan_signature": st.session_state.scene_plan_signature,
                    "movie_context": st.session_state.movie_context,
                    "movie_title": st.session_state.movie_title,
                    "video_duration": st.session_state.get("long_video_duration", "10 minutes"),
        "custom_video_duration": st.session_state.get("custom_video_duration", ""),
                    "scene_duration": scene_length,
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
        
        

# ==================================================
# CATEGORY-AWARE SCENE GENERATION RULES
# ==================================================

category_instruction = """

FIRST IDENTIFY THE EXACT CATEGORY OF THE ORIGINAL STORY.
Do not assume every project is a fictional movie. Adapt the visual
language to fiction, documentary, history, education, science, gaming,
technology, business, wildlife or any other category actually present.

STRICT ORIGINAL STORY SEQUENCE — NO INVENTED EVENTS:
- The complete user-provided story is the ONLY source of truth.
- Generate scenes in the exact chronological order of the complete story.
- Before writing each scene, locate its exact event in the original story.
- NEVER invent, assume, predict, accelerate, rearrange, replace, omit or repeat story events.
- NEVER introduce rescue teams, helicopters, boats, search parties, emergency signals, outside help or rescue attempts unless the original story explicitly includes them at this exact point in its chronology.
- NEVER create a premature climax, final battle, escape, rescue, reunion, survival confirmation or ending.
- Scene number does NOT indicate a climax or ending. Scene 10, 20, 50 or any other number must not automatically become a finale.
- Distribute the COMPLETE original story across the selected total video duration and all planned scenes. Maintain the full beginning, middle, important developments and actual ending; do not stop at an early dramatic moment.
- Use the selected scene count as a pacing and production schedule, NOT as permission to invent or prematurely conclude events.
- If the story is still continuing at the current point, continue its next original event. Do not jump to later events to create excitement.
- Previous scene ending frames are visual continuity references ONLY. They must never override the original story chronology.
- If the exact next event cannot be identified from the supplied story, do not make one up; clearly request clarification.
- The AI is a scene visualizer, NOT a story writer. Visualize the supplied story without changing, extending, shortening or completing it early.

ORIGINAL STORY ACCURACY:
- The complete user-provided story is the only master source.
- Follow its exact chronological order from beginning to end.
- Never invent, remove, replace, rearrange or repeat important events.
- Never change the original ending or introduce future events early.
- Do not add unsupported characters, creatures, locations or objects.

CHARACTER AND ASSET CONSISTENCY:
- Follow the complete locked Character & Asset Bible.
- Preserve recurring identities, designs, colors and distinctive features.
- Keep injuries, clothing changes and asset damage consistent with chronology.
- Show only the people, assets and environments relevant to this moment.

SCENE VARIATION AND CONTINUITY:
- Give every scene its own appropriate composition, camera angle and action.
- Avoid repetitive backgrounds, poses and camera framing.
- Continue from the previous actual ending frame when the story continues
  in the same moment or location. Do not force the previous setting when
  the original story changes location, time or situation.
- Generate only ONE scene per button click.
- Return one complete, standalone video-generation prompt.

"""

VISUAL_CONTINUITY_RULES = """
CHARACTER CONSISTENCY:
- Match the locked Bible for every recurring visible character.
- Preserve face, age, skin tone, eyes, hair, body, clothing and accessories.
- Preserve scars, injuries and temporary physical conditions as established.

ASSET AND LOCATION CONSISTENCY:
- Preserve recurring animals, creatures, ships, vehicles, aircraft, props
  and important objects. Damage and repairs follow the original chronology.
- Keep recurring locations recognizable when revisited.
- Do not force every character, asset or location into every scene.

CINEMATIC VARIATION:
- Vary shot size, camera position, angle, framing and movement appropriately.
- Use believable physical movement, natural expressions and realistic physics.
- Avoid duplicate characters, teleportation and unexplained object movement.

FINAL OUTPUT:
- Match the selected aspect ratio and scene duration.
- Keep visual descriptions and camera directions in professional English.
- Use the selected language for dialogue only.
- Describe a precise final frame for continuity with the next scene.
"""

SCENE_DURATION_RULES = """
SELECTED TOTAL VIDEO DURATION: {duration}
SELECTED SCENE DURATION: {scene_length}
TOTAL PLANNED SCENES: {scene_count}

FULL-STORY COVERAGE AND PACING:
- The selected total duration is the runtime target for the COMPLETE supplied story, not merely its opening or a shortened sample.
- Across all {scene_count} planned scenes, cover the original story from its actual beginning through every important chronological development to its actual ending.
- Allocate story events progressively across the full runtime. Do not rush through the middle, skip major events, or use an early scene as the finale.
- Scene {scene_count} is the last planned production slot, but it is NOT automatically the story ending. It may show the actual ending only if the original story reaches its ending at that point.
- If the current scene is not the story's actual ending, do not write an ending, rescue, escape, reunion, victory or survival confirmation.
- Do not add filler events to reach the runtime. Use the original story's actual actions, reactions, consequences and transitions at the appropriate pace.
- Generate exactly ONE scene per request. Keep every scene in strict chronological order.
- The actual ending must remain the ending supplied in the original story, and must not be revealed early.

Return one complete, independent video-generation prompt only.
"""



# ================= CHRONOLOGICAL SCENE PLAN & DUPLICATE GUARD =================

def extract_json_object(raw_text):
    """Safely extract a JSON object from a model response."""
    if not raw_text:
        return None
    cleaned = str(raw_text).strip()
    cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", cleaned, flags=re.I)
    try:
        value = json.loads(cleaned)
        return value if isinstance(value, dict) else None
    except Exception:
        match = re.search(r"\{.*\}", cleaned, flags=re.S)
        if not match:
            return None
        try:
            value = json.loads(match.group(0))
            return value if isinstance(value, dict) else None
        except Exception:
            return None


def create_chronological_scene_plan(story_text, scene_count_value, scene_length_value, duration_value):
    """Map the complete story to concise, ordered, non-overlapping scene events."""
    plan_prompt = f"""
You are a senior film editor, script supervisor and chronological story analyst.
Create a COMPLETE, chronological production plan for the user's supplied story.
Do not write video prompts. Do not add, omit, combine out of order, or invent story events.

SOURCE STORY (the only source of truth):
{story_text}

PRODUCTION SETTINGS:
Total runtime: {duration_value}
Each scene: {scene_length_value}
Required scene slots: {scene_count_value}

Return ONLY valid JSON in this exact structure:
{{
  "scenes": [
    {{
      "scene": 1,
      "event": "One concise sentence describing the exact original event/action assigned to this scene.",
      "source_anchor": "The exact original story scene heading or a precise source passage label.",
      "source_dialogue": ["Exact spoken dialogue line(s) from that source event, preserving the original wording; empty array only when that source event has no dialogue."]
    }}
  ]
}}

MANDATORY PLANNING RULES:
- Return exactly {scene_count_value} scene entries, numbered consecutively from 1.
- Cover the entire source story from its first event through its actual ending.
- Every important event, decision, reaction, consequence, character entrance/exit, location change and ending beat must be represented in its proper chronological position.
- Divide long events across adjacent scenes when needed; never repeat the same main action in multiple scene slots.
- Adjacent scenes may show a natural continuation or consequence, but each must have a distinct primary story beat/action.
- Do not invent filler to occupy scene slots. If the source has fewer distinct beats than slots, use distinct moments, reactions, details or consequences explicitly supported by the source; do not fabricate.
- Do not move rescue, climax, reveal, escape, reunion or ending earlier than its actual place in the source.
- The last scene must represent the actual ending only if the story has reached it there.
- If the story is too short for the number of slots, distribute supported details and moments without inventing events.
- Keep each event concise and specific enough to guide one video clip.
- Preserve the user's explicit SCENE 1, SCENE 2, SCENE 3 headings and their chronological order. Do not treat a later clip number as permission to remain in an earlier source scene.
- For every planned clip, copy the exact spoken line(s) belonging to its assigned source event into source_dialogue. Never omit dialogue that appears in that assigned source passage.
- Do not invent, paraphrase, move forward, or borrow dialogue from another source scene. Use an empty source_dialogue array only when the assigned source moment genuinely has no dialogue.
- If an original source scene has several dialogue lines, distribute them across its chronological clip slots as appropriate, but keep each line attached to that same source scene and do not silently discard it.
"""
    raw = generate(plan_prompt)
    parsed = extract_json_object(raw)
    if not parsed or not isinstance(parsed.get("scenes"), list):
        return None
    items = parsed["scenes"]
    if len(items) != scene_count_value:
        return None
    normalized = []
    for expected, item in enumerate(items, 1):
        if not isinstance(item, dict):
            return None
        event = str(item.get("event", "")).strip()
        anchor = str(item.get("source_anchor", "")).strip()
        try:
            number = int(item.get("scene"))
        except Exception:
            return None
        if number != expected or not event:
            return None
        source_dialogue = item.get("source_dialogue", [])
        if not isinstance(source_dialogue, list):
            return None
        source_dialogue = [
            str(line).strip()
            for line in source_dialogue
            if str(line).strip()
        ]
        normalized.append({
            "scene": expected,
            "event": event,
            "source_anchor": anchor,
            "source_dialogue": source_dialogue
        })
    return normalized


def scene_primary_action(text_value):
    """Extract the scene's primary action section for duplicate comparison."""
    value = str(text_value or "")
    patterns = [
        r"(?is)(?:PRIMARY STORY ACTION|PRIMARY ACTION|MAIN ACTION)\s*[:\-]\s*(.*?)(?=\n\s*(?:CAMERA|DIALOGUE|SOUND|FINAL FRAME|CINEMATOGRAPHY|VISUAL)|\Z)",
        r"(?is)(?:SCENE ACTION|ACTION)\s*[:\-]\s*(.*?)(?=\n\s*(?:CAMERA|DIALOGUE|SOUND|FINAL FRAME|CINEMATOGRAPHY|VISUAL)|\Z)"
    ]
    for pattern in patterns:
        match = re.search(pattern, value)
        if match:
            return match.group(1).strip()[:1800]
    # Fallback: compare a bounded prefix, excluding the repeated master instructions.
    return value[:1800]


def action_similarity(first, second):
    """Token overlap score; used as a conservative duplicate warning, not plot truth."""
    stop = {"scene", "camera", "shot", "cinematic", "character", "characters",
            "shows", "showing", "visual", "frame", "the", "and", "with", "from",
            "into", "while", "then", "this", "that", "their", "they", "are"}
    a = {t for t in re.findall(r"[a-z0-9']+", str(first).lower()) if len(t) > 2 and t not in stop}
    b = {t for t in re.findall(r"[a-z0-9']+", str(second).lower()) if len(t) > 2 and t not in stop}
    if not a or not b:
        return 0.0
    return len(a & b) / max(1, min(len(a), len(b)))


def scene_plan_signature(story_text, scene_count_value, scene_length_value, duration_value):
    payload = f"{story_text}|{scene_count_value}|{scene_length_value}|{duration_value}"
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()



def normalize_dialogue_line(value):
    """Normalize spoken text so punctuation/case changes cannot hide repeats."""
    value = re.sub(r"^\s*[*_`#>-]+", "", str(value or ""))
    value = re.sub(r"[*_`]+$", "", value)
    value = re.sub(r"^[A-Z][A-Z0-9 _-]{1,30}\s*:\s*", "", value.strip())
    value = value.strip().strip("\"'“”‘’")
    value = re.sub(r"[^a-z0-9]+", " ", value.lower())
    return re.sub(r"\s+", " ", value).strip()


def extract_scene_dialogues(scene_text):
    """Extract actual speaker dialogue lines, including speaker labels on separate lines."""
    lines = []
    pending_speaker = False
    for raw_line in str(scene_text or "").splitlines():
        line = raw_line.strip()
        if not line:
            continue

        cleaned = re.sub(r"[*_`]", "", line)

        # Dialogue labels such as EMMA: followed by a quoted line on the next line.
        if re.match(
            r"^[A-Z][A-Z0-9 _-]{1,28}(?:\s*\([^)]*\))?\s*:\s*$",
            cleaned
        ):
            pending_speaker = True
            continue

        # Common inline format: EMMA: "Hello".
        speaker_match = re.match(
            r"^([A-Z][A-Z0-9 _-]{1,28})(?:\s*\([^)]*\))?\s*:\s*(.+)$",
            cleaned
        )
        if speaker_match:
            spoken = speaker_match.group(2).strip()
            quoted = re.findall(r"[\"“](.+?)[\"”]", spoken)
            if quoted:
                lines.extend(quoted)
            elif len(spoken) >= 8:
                lines.append(spoken)
            pending_speaker = False
            continue

        # A quoted line immediately after a speaker label belongs to that speaker.
        if pending_speaker:
            quoted = re.findall(r"[\"“](.+?)[\"”]", cleaned)
            if quoted:
                lines.extend(quoted)
            elif len(cleaned) >= 8 and not cleaned.endswith(":"):
                lines.append(cleaned.strip().strip("\"'“”‘’"))
            pending_speaker = False
            continue

        if re.match(r"^(DIALOGUE|SPOKEN DIALOGUE|DIALOGUE \(.*\))\s*:", cleaned, re.I):
            lines.extend(re.findall(r"[\"“](.+?)[\"”]", cleaned))

    result = []
    seen = set()
    for line in lines:
        normalized = normalize_dialogue_line(line)
        if len(normalized) >= 12 and normalized not in seen:
            seen.add(normalized)
            result.append(normalized)
    return result


def find_repeated_dialogue(candidate_scene, completed_scenes, threshold=0.90):
    """Return an earlier repeated spoken line, if the new scene reuses one."""
    old_lines = []
    for scene in completed_scenes or []:
        old_lines.extend(extract_scene_dialogues(scene))

    for new_line in extract_scene_dialogues(candidate_scene):
        for old_line in old_lines:
            if new_line == old_line:
                return new_line
            if min(len(new_line), len(old_line)) >= 18:
                ratio = difflib.SequenceMatcher(
                    None, new_line, old_line
                ).ratio()
                if ratio >= threshold:
                    return new_line
    return None


# ================= SCENE GENERATOR =================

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
    return int(amount * 60) if default_unit == "minutes" else int(amount)


total_duration_seconds = get_duration_seconds(duration, default_unit="minutes")
scene_duration_seconds = get_duration_seconds(scene_length, default_unit="seconds")
if scene_duration_seconds <= 0:
    scene_duration_seconds = 10
if total_duration_seconds <= 0:
    total_duration_seconds = scene_duration_seconds
scene_count = max(
    1,
    (total_duration_seconds + scene_duration_seconds - 1) // scene_duration_seconds
)

st.divider()
st.markdown("## 🎥 04 — CINEMATIC SCENE STUDIO")

if not st.session_state.story.strip():
    st.info("First add your complete story.")
elif not st.session_state.characters.strip():
    st.warning("Generate your Character & Asset Bible before generating scenes.")
else:
    st.success("Character & Asset Bible is available.")
    st.markdown("### 🎬 SCENE PRODUCTION")
    col_a, col_b = st.columns(2)
    with col_a:
        st.metric("TOTAL PLANNED SCENES", scene_count)
    with col_b:
        st.metric("COMPLETED SCENES", min(st.session_state.scene_number, scene_count))

    st.progress(min(st.session_state.scene_number / scene_count, 1.0))
    st.caption(f"Video: {duration} · Scene: {scene_length} · Aspect ratio: {aspect_ratio}")

    if st.session_state.scene_number < scene_count:
        next_number = st.session_state.scene_number + 1
        button_label = "🎬 GENERATE SCENE 1" if next_number == 1 else f"🎬 GENERATE NEXT SCENE {next_number}"
        button_key = "first_scene" if next_number == 1 else "next_scene"

        if st.button(button_label, key=button_key, use_container_width=True):
            with st.spinner("Checking the complete story and preparing the chronological scene plan..."):
                signature = scene_plan_signature(
                    st.session_state.story, scene_count, scene_length, duration
                )
                plan_signature_changed = bool(
                    st.session_state.get("scene_plan_signature")
                    and st.session_state.get("scene_plan_signature") != signature
                )
                if plan_signature_changed and st.session_state.scene_number > 0:
                    st.error(
                        "Your story or video settings have changed after scene generation began. "
                        "To protect completed scenes from being mismatched or duplicated, "
                        "restore the original settings or reset this project before continuing. "
                        "Your saved scenes have not been changed."
                    )
                    st.stop()

                if (
                    not st.session_state.get("scene_plan_created", False)
                    or st.session_state.get("scene_plan_signature") != signature
                    or len(st.session_state.get("story_scene_plan", [])) != scene_count
                ):
                    planned = create_chronological_scene_plan(
                        st.session_state.story, scene_count, scene_length, duration
                    )
                    if not planned:
                        st.error(
                            "The complete scene plan could not be validated. "
                            "No scene was generated or saved. Please try again."
                        )
                        st.stop()
                    st.session_state.story_scene_plan = planned
                    st.session_state.scene_plan_created = True
                    st.session_state.scene_plan_signature = signature

                plan = st.session_state.story_scene_plan
                assigned = plan[next_number - 1]

                # The chronological plan is the source of truth for duplicate
                # prevention. Reject only if the PLANNED story beat itself
                # duplicates an earlier beat; do not reject a valid scene just
                # because two video prompts share similar descriptive wording.
                assigned_event = str(assigned.get("event", "")).strip()
                earlier_events = [
                    str(item.get("event", "")).strip()
                    for item in plan[:next_number - 1]
                ]
                planned_duplicate_score = max(
                    (action_similarity(assigned_event, old_event) for old_event in earlier_events),
                    default=0.0
                )
                if planned_duplicate_score >= 0.90:
                    st.error(
                        f"Scene plan check stopped at Scene {next_number}: its assigned story event "
                        "appears to repeat an earlier planned event. No scene was generated or saved. "
                        "Regenerate the chronological scene plan after checking the original story."
                    )
                    st.stop()

                previous_scene = (
                    st.session_state.scenes[-1]
                    if st.session_state.scenes else None
                )
                completed_events = plan[:st.session_state.scene_number]

                prompt = build_scene_prompt(
                    scene_number=next_number,
                    story=st.session_state.story,
                    characters=st.session_state.characters,
                    movie_context=st.session_state.movie_context,
                    scene_length=scene_length,
                    aspect_ratio=aspect_ratio,
                    previous_scene=previous_scene,
                    planned_event=assigned["event"],
                    completed_events=completed_events,
                    planned_source_dialogue=assigned.get("source_dialogue", [])
                )
                prompt += "\n\n" + category_instruction
                prompt += "\n\n" + VISUAL_CONTINUITY_RULES
                prompt += "\n\n" + SCENE_DURATION_RULES.format(
                    scene_length=scene_length,
                    duration=duration,
                    scene_count=scene_count
                )
                prompt += "\n\n" + DIALOGUE_LANGUAGE_RULES.format(
                    dialogue_language=dialogue_language
                )
                dialogue_history = []
                for completed_index, completed_scene in enumerate(st.session_state.scenes, 1):
                    for spoken_line in extract_scene_dialogues(completed_scene):
                        dialogue_history.append(
                            f"Scene {completed_index}: {spoken_line}"
                        )

                prompt += f"""

SCENE NUMBER CONTROL:
Generate Scene {next_number} ONLY.
ASSIGNED EVENT: {assigned["event"]}
SOURCE ANCHOR: {assigned.get("source_anchor", "")}
This assigned event is mandatory and must be the primary action.
Do not repeat any earlier scene's primary action or include future events.

PREVIOUSLY SPOKEN DIALOGUE — DO NOT REUSE:
{chr(10).join(dialogue_history) if dialogue_history else "No dialogue has been spoken in earlier scenes."}

DIALOGUE RULE:
Dialogue must belong to the assigned original-story event. Write genuinely new
spoken lines only when the source story calls for them. Do not repeat, paraphrase,
or recycle earlier dialogue. If no new dialogue belongs here, write "NO DIALOGUE".

Include a clearly labelled "PRIMARY STORY ACTION:" section near the start.
Then provide location, relevant subjects, locked visual identity, screen geography,
camera and lens language, natural action progression, dialogue only when needed,
sound design, physical realism and an exact final frame.
Keep visual style cinematic and photorealistic where appropriate to the category.
Return one complete standalone video-generation prompt only.
"""

                result = None
                previous_actions = [
                    scene_primary_action(item) for item in st.session_state.scenes
                ]
                last_rejection = ""
                for attempt in range(3):
                    candidate_prompt = prompt
                    if attempt:
                        candidate_prompt += f"""
AUTOMATIC QUALITY-CONTROL RETRY {attempt}:
The last draft failed duplicate checks:
{last_rejection}

Rewrite the scene from scratch around ONLY the assigned chronological event.
Do not reuse any completed scene's main action or spoken dialogue. Changing
camera angle, wording, framing or shot size does NOT make a repeated event new.
Restore every exact source dialogue line required for this assigned event.
Do not output NO DIALOGUE when source_dialogue is non-empty.
Preserve the source story's exact order. Do not invent a later event.
"""
                    candidate = generate(candidate_prompt)
                    if not candidate:
                        last_rejection = "The model returned no usable scene."
                        continue

                    # Do not use raw prompt-text similarity as a hard rejection:
                    # adjacent clips can share a location/characters while showing
                    # different chronological actions. The plan-level guard above
                    # is the reliable duplicate check.
                    # Restore exact source dialogue deterministically when the model
                    # omits it. The original story remains authoritative.
                    required_source_lines = assigned.get("source_dialogue", [])
                    # Validate required source dialogue against the COMPLETE candidate text.
                    # The dialogue extractor is useful for duplicate detection, but it can
                    # miss valid formats such as bullet lists or speaker labels on separate lines.
                    candidate_normalized_text = normalize_dialogue_line(candidate)
                    missing_source_lines = [
                        line for line in required_source_lines
                        if normalize_dialogue_line(line)
                        and normalize_dialogue_line(line) not in candidate_normalized_text
                    ]

                    if missing_source_lines:
                        restored_lines = "\n".join(
                            "- " + str(line).strip()
                            for line in missing_source_lines
                        )
                        dialogue_heading = re.search(
                            r"(?im)^\s*(?:\*{0,2}\s*)?DIALOGUE(?:\s*\([^\n]*\))?\s*:?\s*$",
                            candidate
                        )
                        if dialogue_heading:
                            insert_at = dialogue_heading.end()
                            candidate = (
                                candidate[:insert_at] + "\n" + restored_lines
                                + candidate[insert_at:]
                            )
                        else:
                            candidate += (
                                "\n\nDIALOGUE — EXACT ORIGINAL-STORY LINES\n"
                                + restored_lines
                            )

                        candidate_normalized_text = normalize_dialogue_line(candidate)
                        still_missing = [
                            line for line in required_source_lines
                            if normalize_dialogue_line(line)
                            and normalize_dialogue_line(line) not in candidate_normalized_text
                        ]
                        if still_missing:
                            last_rejection = (
                                "Could not safely restore required source dialogue: "
                                + " | ".join(still_missing)
                            )
                            continue

                    repeated_line = find_repeated_dialogue(
                        candidate, st.session_state.scenes
                    )
                    if repeated_line:
                        last_rejection = (
                            "Repeated spoken dialogue detected: " + repeated_line
                        )
                        continue

                    result = candidate
                    break

                if not result:
                    st.error(
                        f"Scene {next_number} was not saved after automatic quality checks. "
                        f"Reason: {last_rejection or 'The AI did not return a valid scene.'} "
                        "Your completed scenes remain unchanged. You can retry after the AI service is available."
                    )
                    st.stop()

                # State integrity guard: the next scene must be exactly the next list slot.
                # This prevents reruns or stale Cloudflare state from silently overwriting
                # or duplicating a previously completed scene.
                if len(st.session_state.scenes) != st.session_state.scene_number:
                    st.error(
                        "Scene history is inconsistent (saved scene count does not match "
                        "the completed scene number). No new scene was saved. "
                        "Reload the project or restore its last consistent saved version."
                    )
                    st.stop()

                st.session_state.scenes.append(result)
                st.session_state.scene_number = next_number
                st.session_state.current_scene = result
                st.session_state.previous_ending_frame = None

                project_data = {
                    "story": st.session_state.story,
                    "characters": st.session_state.characters,
                    "scenes": st.session_state.scenes,
                    "scene_number": st.session_state.scene_number,
                    "story_scene_plan": st.session_state.story_scene_plan,
                    "scene_plan_created": True,
                    "scene_plan_signature": signature,
                    "movie_context": st.session_state.movie_context,
                    "movie_title": st.session_state.movie_title,
                    "video_duration": st.session_state.get("long_video_duration", "10 minutes"),
                    "custom_video_duration": st.session_state.get("custom_video_duration", ""),
                    "scene_duration": scene_length,
                    "aspect_ratio": st.session_state.aspect_ratio,
                    "dialogue_language": st.session_state.get("dialogue_language", "English"),
                    "seo_started": st.session_state.get("seo_started", False),
                    "seo_step": st.session_state.get("seo_step", 0),
                    "seo_title": st.session_state.get("seo_title", ""),
                    "seo_description": st.session_state.get("seo_description", ""),
                    "seo_hashtags": st.session_state.get("seo_hashtags", ""),
                    "seo_tags": st.session_state.get("seo_tags", "")
                }
                save_result = storage_request(
                    method="POST",
                    data={"project_data": project_data, "email": st.user.email}
                )
                if not save_result.get("success"):
                    st.warning(
                        "Scene generated, but Cloudflare save failed: "
                        + str(save_result.get("error", save_result))
                    )
                st.rerun()
    else:
        st.success(f"All {scene_count} planned scenes have been completed!")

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
            "video_duration": st.session_state.get("long_video_duration", "10 minutes"),
        "custom_video_duration": st.session_state.get("custom_video_duration", ""),
            "scene_duration": scene_length,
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

def reset_entire_movie_project():
    """Reset project state through the button callback."""
    keys_to_reset = [
        "story",
        "complete_movie_story",
        "_active_story_text",
        "characters",
        "character_bible",
        "character_bible_locked",
        "story_analysis",
        "story_analyzed",
        "story_submitted",
        "story_scene_plan",
        "locked_assets",
        "scene_plan_created",
        "scene_plan_signature",
        "scenes",
        "scene_number",
        "total_scenes",
        "current_scene",
        "previous_ending_frame",
        "movie_context",
        "movie_ideas",
        "selected_movie_idea",
        "story_idea_input",
        "seo_started",
        "seo_step",
        "seo_title",
        "seo_description",
        "seo_hashtags",
        "seo_tags",
    ]

    for key in keys_to_reset:
        if key in st.session_state:
            st.session_state[key] = defaults.get(key, "")

    # Keep widget keys present with their original default values.
    st.session_state["complete_movie_story"] = ""
    st.session_state["story"] = ""
    st.session_state["characters"] = ""
    st.session_state["scenes"] = []
    st.session_state["scene_number"] = 0
    st.session_state["movie_context"] = ""
    st.session_state["movie_ideas"] = []

    localS.setItem(SAVE_KEY, json.dumps({}))

st.divider()
st.markdown("## 🔄 PROJECT CONTROLS")
st.button(
    "🗑️ RESET ENTIRE MOVIE PROJECT",
    key="reset_project",
    on_click=reset_entire_movie_project
)
