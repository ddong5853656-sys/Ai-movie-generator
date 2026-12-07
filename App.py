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
    st.info("AI Model: Gemini 3.5 Flash-Lite")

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

# ================= MOVIE IDEAS GENERATOR =================

title = st.text_area(
    "Title / Master Prompt",
    placeholder="Enter a movie title or any Master Prompt / category here...",
    key="movie_ideas_master_prompt",
    height=100
)

if "movie_ideas" not in st.session_state:
    st.session_state.movie_ideas = []

if "selected_movie_idea" not in st.session_state:
    st.session_state.selected_movie_idea = ""


def parse_movie_ideas(result):

    parsed_ideas = []

    for line in result.splitlines():

        line = line.strip()

        if not line:
            continue

        match = re.match(
            r"^\s*\d+\s*[.\)\-:]\s*(.+)$",
            line
        )

        if match:
            idea = match.group(1).strip()

            if idea:
                parsed_ideas.append(idea)

    return parsed_ideas[:20]


# ================= GENERATE FIRST 20 IDEAS =================

st.markdown("### 💡 GENERATE 20 IDEAS")

st.write(
    "Enter a title or any Master Prompt. "
    "AI will generate 20 unique ideas related to your exact topic or category."
)

if st.button(
    "✨ GENERATE 20 IDEAS",
    key="ideas_btn",
    use_container_width=True
):

    if not title.strip():

        st.warning("Please enter a Title or Master Prompt first.")

    else:

        with st.spinner("Creating 20 unique ideas..."):

            ideas_prompt = f"""
USER TITLE / MASTER PROMPT:

{title}

TASK:
Create EXACTLY 20 different, original and creative ideas
strictly related to the user's input.

IMPORTANT:
- Understand the exact topic, category and purpose of the input.
- The input can belong to ANY category or subject.
- Do NOT assume every prompt is about a story or movie.
- Generate ideas directly related to the input.
- Every idea must be different and original.
- Explain each idea in 2 to 3 Roman Urdu sentences.
- Use Roman Urdu only, never Urdu script.
- Do not write complete stories.
- Do not generate scenes or character descriptions.

STRICT OUTPUT FORMAT:
Write EXACTLY 20 numbered ideas.
Each idea must be on a separate line.

Return ONLY the 20 ideas.
"""

            result = generate(ideas_prompt)

            if result:

                parsed_ideas = parse_movie_ideas(result)

                if parsed_ideas:

                    st.session_state.movie_ideas = parsed_ideas
                    st.session_state.selected_movie_idea = ""

                    st.success(
                        f"{len(parsed_ideas)} ideas successfully generated!"
                    )

                else:

                    st.error("Could not read the generated ideas.")


# ================= GENERATE 20 MORE IDEAS =================

if len(st.session_state.movie_ideas) >= 20:

    if st.button(
        "🔄 GENERATE 20 MORE IDEAS",
        key="more_ideas_btn",
        use_container_width=True
    ):

        with st.spinner("Creating 20 more unique ideas..."):

            previous_ideas = "\n".join(
                f"- {idea}"
                for idea in st.session_state.movie_ideas
            )

            more_ideas_prompt = f"""
ORIGINAL USER TITLE / MASTER PROMPT:

{title}

PREVIOUSLY GENERATED IDEAS:

{previous_ideas}

TASK:
Generate EXACTLY 20 NEW and original ideas related to
the SAME original user input and category.

STRICT RULES:
- Follow the original Master Prompt and its exact category.
- Do NOT change the subject or category.
- Do NOT assume the topic is a story or movie.
- All 20 ideas must be completely new.
- Do NOT repeat or rephrase previous ideas.
- Explain each idea in 2 to 3 Roman Urdu sentences.
- Use Roman Urdu only, never Urdu script.

OUTPUT:
Write EXACTLY 20 numbered ideas.
Each idea must be on a separate line.

Return ONLY the 20 ideas.
"""

            more_result = generate(more_ideas_prompt)

            if more_result:

                new_ideas = parse_movie_ideas(more_result)

                existing_normalized = {
                    idea.strip().lower()
                    for idea in st.session_state.movie_ideas
                }

                unique_new_ideas = [
                    idea for idea in new_ideas
                    if idea.strip().lower() not in existing_normalized
                ]

                if unique_new_ideas:

                    st.session_state.movie_ideas.extend(
                        unique_new_ideas
                    )

                    st.success(
                        f"{len(unique_new_ideas)} new ideas added!"
                    )

                    st.rerun()

                else:

                    st.warning(
                        "No new unique ideas were received. Please try again."
                    )


# ================= DISPLAY AND SELECT IDEAS =================

st.divider()

st.markdown("### 📋 YOUR GENERATED MOVIE IDEAS")

ideas = st.session_state.movie_ideas

if ideas:

    st.success(f"{len(ideas)} ideas available!")

    selected_idea = st.selectbox(
        "Choose your favourite idea:",
        options=ideas,
        index=None,
        placeholder="Select one of your generated ideas...",
        key="master_prompt_selected_idea_dropdown"
    )

    if st.button(
        "✅ USE SELECTED IDEA",
        key="master_prompt_use_selected_idea",
        use_container_width=True
    ):

        if selected_idea:

            st.session_state.selected_movie_idea = selected_idea
            st.session_state.story_idea_input = selected_idea
            st.session_state.movie_context = selected_idea

            st.success("Your selected idea has been saved!")

            st.rerun()

        else:

            st.warning("Please select an idea first.")

    for index, idea in enumerate(ideas):

        with st.container(border=True):

            st.markdown(f"**IDEA {index + 1}**")
            st.write(idea)

else:

    st.info("Generate 20 ideas to see them here.")


# ================= SELECTED MOVIE IDEA =================

if st.session_state.get("selected_movie_idea"):

    st.divider()

    st.markdown("### 🎬 SELECTED MOVIE IDEA")

    st.write(st.session_state.selected_movie_idea)
     
    
# ================= MOVIE SETTINGS =================


st.divider()

st.markdown("## 🎥 CONTENT SETTINGS")

col1, col2 = st.columns(2)

with col1:

    genre_option = st.selectbox(
        "Content Category / Genre",
        [
            "Based on Master Prompt / Selected Idea",
            "Sci-Fi Action",
            "Fantasy",
            "Adventure",
            "Survival",
            "Horror",
            "Mystery Thriller",
            "Epic War",
            "Romance",
            "Comedy",
            "Gaming",
            "Educational",
            "Documentary",
            "Business",
            "Technology",
            "Animals & Wildlife",
            "Entertainment",
            "Custom"
        ],
        key="content_genre_option"
    )

    if genre_option == "Custom":

        genre = st.text_input(
            "Enter Custom Category / Genre",
            placeholder="Enter your category..."
            ,
            key="custom_content_genre"
        )

    else:

        genre = genre_option

    video_type = st.selectbox(
        "Video Type",
        [
            "Long Video",
            "Short Video"
        ],
        key="video_type"
    )

    if video_type == "Short Video":

        duration = st.selectbox(
            "Short Video Duration",
            [
                "15 seconds",
                "30 seconds",
                "45 seconds",
                "60 seconds",
                "90 seconds",
                "3 minutes"
            ],
            index=1,
            key="short_video_duration"
        )

    else:

        duration = st.selectbox(
            "Long Video Duration",
            [
                "5 minutes",
                "10 minutes",
                "15 minutes",
                "20 minutes",
                "30 minutes",
                "45 minutes",
                "60 minutes",
                "90 minutes",
                "120 minutes"
            ],
            index=4,
            key="long_video_duration"
        )


with col2:

    environment = st.selectbox(
        "Content Environment",
        [
            "Multiple Locations",
            "Single Location",
            "Indoor",
            "Outdoor",
            "Futuristic City",
            "Dense Jungle",
            "Desert",
            "Mountains",
            "Ocean",
            "Ancient Kingdom",
            "Magical World",
            "Gaming Environment",
            "Studio Environment",
            "Real World Environment",
            "Custom Environment"
        ],
        key="content_environment"
    )

    scene_length = st.selectbox(
        "Video Scene Duration",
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

    visual_style = st.selectbox(
        "Visual Quality",
        [
            "Realistic Hollywood Cinematic",
            "Photorealistic",
            "Epic Fantasy Realism",
            "Photorealistic Action",
            "Dark Cinematic Thriller",
            "3D Animation",
            "2D Animation",
            "Anime Style",
            "Documentary Realism",
            "Professional Commercial",
            "Gaming Graphics",
            "Custom Visual Style"
        ],
        key="content_visual_style"
    )


# ==========================================
# TITLE TO IDEAS — SEPARATE SYSTEM
# MASTER PROMPT SYSTEM UNCHANGED
# ==========================================

if "title_movie_ideas" not in st.session_state:
    st.session_state.title_movie_ideas = []

if "title_selected_idea" not in st.session_state:
    st.session_state.title_selected_idea = ""

if "title_ideas_signature" not in st.session_state:
    st.session_state.title_ideas_signature = ""


# Get existing movie title and category
movie_title_for_ideas = st.session_state.get(
    "movie_title_input", ""
).strip()

selected_category_for_ideas = genre.strip() if genre else ""

current_signature = (
    movie_title_for_ideas + "|" + selected_category_for_ideas
)

# Reset only Title-to-Ideas results when title/category changes
if (
    st.session_state.title_ideas_signature
    and st.session_state.title_ideas_signature != current_signature
):
    st.session_state.title_movie_ideas = []
    st.session_state.title_selected_idea = ""

st.session_state.title_ideas_signature = current_signature


def parse_title_ideas(result):
    parsed = []

    for line in result.splitlines():
        line = line.strip()

        if not line:
            continue

        match = re.match(r"^\s*\d+\s*[.)\-:]\s*(.+)$", line)

        if match:
            idea = match.group(1).strip()

            if idea:
                parsed.append(idea)

    return parsed[:20]


st.divider()

st.markdown("## 🎬 TITLE TO IDEAS")

st.write(
    "Generate 20 creative ideas using your movie title "
    "and selected content category."
)

st.info(
    f"Selected Category: {selected_category_for_ideas}"
    if selected_category_for_ideas
    else "Please select a content category above."
)

if st.button(
    "✨ GENERATE 20 IDEAS FROM TITLE",
    key="title_only_generate_btn",
    use_container_width=True
):

    if not movie_title_for_ideas:
        st.warning("Please enter your Movie Story Title first.")

    elif not selected_category_for_ideas:
        st.warning("Please select a Content Category first.")

    else:

        with st.spinner("Creating 20 unique title-based ideas..."):

            title_ideas_prompt = f"""
MOVIE TITLE:
{movie_title_for_ideas}

CONTENT CATEGORY:
{selected_category_for_ideas}

TASK:
Generate EXACTLY 20 original and creative video/movie story ideas.

STRICT RULES:
- Every idea must be directly inspired by the given title.
- Every idea must match the selected content category.
- Keep the central title concept recognizable.
- Do not change the selected category.
- All 20 ideas must be different.
- Do not generate unrelated topics.
- Explain every idea in 2 to 3 Roman Urdu sentences.
- Use Roman Urdu only, never Urdu script.
- Do not write complete stories.
- Do not generate scenes or character descriptions.

OUTPUT:
Return EXACTLY 20 numbered ideas.
Each idea must be on a separate line.
Return ONLY the ideas.
"""

            result = generate(title_ideas_prompt)

            if result:

                parsed = parse_title_ideas(result)

                if parsed:
                    st.session_state.title_movie_ideas = parsed
                    st.session_state.title_selected_idea = ""

                    st.success(
                        f"{len(parsed)} title-based ideas generated!"
                    )

                    st.rerun()

                else:
                    st.error("Could not read the generated ideas.")


# DISPLAY TITLE-BASED IDEAS
title_ideas = st.session_state.title_movie_ideas

if title_ideas:

    st.divider()
    st.markdown("### 📋 YOUR TITLE-BASED IDEAS")

    st.success(f"{len(title_ideas)} ideas available!")

    selected_title_idea = st.selectbox(
        "Choose your favourite idea:",
        options=title_ideas,
        index=None,
        placeholder="Select one of your title-based ideas...",
        key="title_ideas_selection_dropdown"
    )

    if st.button(
        "✅ USE SELECTED TITLE IDEA",
        key="title_ideas_use_btn",
        use_container_width=True
    ):

        if selected_title_idea:

            st.session_state.title_selected_idea = selected_title_idea
            st.session_state.selected_movie_idea = selected_title_idea
            st.session_state.story_idea_input = selected_title_idea
            st.session_state.movie_context = selected_title_idea

            st.success("Selected idea transferred to your Story Idea!")

            st.rerun()

        else:
            st.warning("Please select an idea first.")

    for index, idea in enumerate(title_ideas):

        with st.container(border=True):
            st.markdown(f"**IDEA {index + 1}**")
            st.write(idea)


    # GENERATE 20 MORE TITLE-BASED IDEAS
    if st.button(
        "🔄 GENERATE 20 MORE TITLE IDEAS",
        key="title_ideas_more_btn",
        use_container_width=True
    ):

        with st.spinner("Creating 20 more unique ideas..."):

            previous_ideas = "\n".join(
                f"- {idea}" for idea in title_ideas
            )

            more_title_prompt = f"""
MOVIE TITLE:
{movie_title_for_ideas}

CONTENT CATEGORY:
{selected_category_for_ideas}

PREVIOUS IDEAS:
{previous_ideas}

TASK:
Generate EXACTLY 20 additional original ideas.

RULES:
- Every idea must match the same movie title and category.
- All ideas must be completely new.
- Never repeat or rephrase previous ideas.
- Explain each in 2 to 3 Roman Urdu sentences.
- Use Roman Urdu only, never Urdu script.
- Do not write complete stories or scenes.

Return ONLY 20 numbered ideas.
"""

            more_result = generate(more_title_prompt)

            if more_result:

                new_ideas = parse_title_ideas(more_result)

                existing = {
                    idea.strip().lower()
                    for idea in title_ideas
                }

                unique_ideas = [
                    idea for idea in new_ideas
                    if idea.strip().lower() not in existing
                ]

                if unique_ideas:

                    st.session_state.title_movie_ideas.extend(
                        unique_ideas
                    )

                    st.success(
                        f"{len(unique_ideas)} new ideas added!"
                    )

                    st.rerun()

                else:
                    st.warning(
                        "No new unique ideas received. Please try again."
    )


# ================= ASPECT RATIO =================

st.markdown("### 📐 VIDEO ASPECT RATIO")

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


# ================= DIALOGUE LANGUAGE =================

st.markdown("### 🎙️ DIALOGUE LANGUAGE")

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

        with st.spinner("Analyzing category and creating your complete content..."):

            dialogue_instruction = (
                "Write all character dialogues in English."
                if st.session_state.get("dialogue_language", "English") == "English"
                else "Write all character dialogues in Roman Urdu using English letters only. Do not use Urdu script. Keep all narration, descriptions, headings and action descriptions in professional English."
            )

            prompt = context + """

==================================================
CATEGORY-AWARE CONTENT GENERATION SYSTEM
==================================================

YOUR FIRST TASK:

Carefully analyze the ORIGINAL MASTER PROMPT,
SELECTED IDEA, TITLE, CATEGORY and USER REQUIREMENTS.

Identify the exact category and content type.

The user's input may belong to ANY category, including:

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
- Artificial Intelligence
- Gaming
- Business
- Motivation
- Animals and Wildlife
- Nature
- Travel
- News and Current Affairs
- Health and Fitness
- Lifestyle
- Entertainment
- Or ANY other category.

IMPORTANT:

These are examples only.
Do not restrict the user's input to this list.

You MUST identify the actual category from the user's
Master Prompt and selected idea.

Do not automatically assume that every project is a
fictional movie or Hollywood story.

==================================================
CATEGORY-SPECIFIC CONTENT RULES
==================================================

1. FICTIONAL STORY CATEGORIES:

For Horror, Action, Adventure, Fantasy, Romance,
Thriller, Mystery, Comedy, Drama, Sci-Fi and similar
fictional categories:

Create a complete original cinematic story.

Include:
- Powerful opening hook.
- Main characters and motivations.
- Central conflict.
- Suspense and engaging developments.
- Original plot twists where appropriate.
- Emotional moments where appropriate.
- Interesting and logically connected locations.
- Major climax.
- Satisfying ending.

Maintain strong character and story continuity.

2. DOCUMENTARY AND HISTORY:

Create a complete documentary-style script.

Include:
- Powerful factual opening hook.
- Historical or documentary context.
- Logical chronological or subject-based structure.
- Important events and details.
- Engaging narration.
- Strong conclusion.

Do not invent historical facts or present fiction
as real information.

3. EDUCATION AND SCIENCE:

Create a complete educational script.

Include:
- Engaging introduction.
- Clear explanation of the subject.
- Step-by-step learning structure.
- Relevant examples.
- Important facts and concepts.
- Strong educational conclusion.

Use accurate and understandable explanations.

4. GAMING:

Create a complete gaming video script based on
the actual game or gaming concept.

Include:
- Engaging gaming introduction.
- Gameplay-related structure.
- Challenges, objectives or progression.
- Interesting developments.
- Appropriate commentary.
- Strong ending.

Do not turn gaming content into an unrelated movie.

5. TECHNOLOGY AND AI:

Create a complete technology or AI video script.

Include:
- Powerful introduction.
- Explain the topic clearly.
- Important features and developments.
- Practical examples.
- Benefits and limitations where relevant.
- Engaging conclusion.

6. BUSINESS AND MOTIVATION:

Create a complete professional script matching
the user's exact topic.

Include:
- Strong opening.
- Relevant information and explanation.
- Practical examples.
- Logical progression.
- Useful takeaways.
- Strong conclusion.

7. ALL OTHER CATEGORIES:

Create content in the exact format, style and structure
that naturally belongs to the user's category.

Never force an unrelated movie-story structure
onto a different category.

==================================================
VIDEO FORMAT AND DURATION
==================================================

Follow the user's selected video format and duration
from the original context.

If LONG VIDEO is selected:
Create a complete, detailed script suitable for
the selected duration in minutes.

If SHORT VIDEO is selected:
Create a concise, engaging script suitable for
the selected short-video duration.

Respect the selected duration carefully.

Do not ignore the user's selected duration.
Do not generate individual scenes yet.

==================================================
TITLE AND IDEA ACCURACY
==================================================

Follow the original title, Master Prompt and selected
idea carefully.

Do not change the subject or category.

Do not replace the selected idea with a different concept.

Do not introduce unrelated characters, topics,
events or information.

Make the content original, professional, engaging
and suitable for the intended audience.

==================================================
DIALOGUE LANGUAGE
==================================================

For fictional content containing character dialogues:

""" + dialogue_instruction + """

For documentary, educational, gaming, technology
and other non-fiction scripts, write narration and
spoken commentary in professional English unless
the user explicitly requests another language.

==================================================
FINAL INSTRUCTION
==================================================

Generate the COMPLETE content according to the
identified category, selected video format,
selected duration, title and Master Prompt.

Do not generate individual scenes yet.

Return the complete content only.
"""

            
            result = generate(prompt)

            if result:

                st.session_state.story = result
                st.session_state.characters = ""
                st.session_state.scenes = []
                st.session_state.scene_number = 0
                st.session_state.movie_context = context
                st.session_state.movie_title = title

                # RESET SEO DATA FOR NEW STORY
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
                    "movie_context": st.session_state.movie_context,
                    "movie_title": st.session_state.movie_title,
                    "aspect_ratio": st.session_state.aspect_ratio,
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
        st.warning("Generate the complete content first.")

    else:

        with st.spinner("Analyzing category and designing character profiles..."):

            prompt = st.session_state.movie_context + f"""

==================================================
CATEGORY-AWARE CHARACTER DESIGN SYSTEM
==================================================

PROJECT TITLE:
{st.session_state.movie_title}

ORIGINAL MASTER PROMPT AND SELECTED IDEA:
{st.session_state.movie_context}

COMPLETE GENERATED STORY / SCRIPT:
{st.session_state.story}

YOUR FIRST TASK:

Analyze the original Master Prompt, selected idea
and complete generated content.

Identify the exact category and determine whether
this project actually requires fictional characters,
real people, presenters, experts, game characters,
animals or creatures.

Do not automatically assume this is a fictional movie.

==================================================
CATEGORY-SPECIFIC CHARACTER RULES
==================================================

1. FICTIONAL MOVIES AND STORIES:

For Horror, Action, Adventure, Fantasy, Romance,
Thriller, Mystery, Comedy, Drama, Science Fiction
and other fictional stories:

Create a detailed CHARACTER DESIGN BIBLE.

For every important recurring character include:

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

For each character, write a complete LOCKED VISUAL
DESCRIPTION that can be copied directly into an
independent AI video prompt.

2. DOCUMENTARY AND HISTORY:

Create profiles only for real people or historical
figures who are relevant to the documentary.

Include:
- Name and historical identity.
- Relevant background.
- Verified appearance details when available.
- Clothing and recognizable visual details.
- Role in the documentary.
- Historical period and context.

Never invent physical details of real historical
people and present them as verified facts.

If visual details are unknown, clearly mark them
as unknown or historically uncertain.

3. EDUCATION AND SCIENCE:

Identify whether the content needs a presenter,
teacher, scientist, researcher or other relevant person.

Create profiles only when they are genuinely useful
for the educational content.

Do not invent unnecessary fictional characters.

4. TECHNOLOGY AND AI:

Create profiles for presenters, experts or other
relevant people only if they appear in the content.

Do not create fictional movie characters for
technology explanations.

5. GAMING:

If the project involves a game with characters,
create detailed profiles for the relevant game
characters appearing in the content.

Preserve their recognizable identities and designs.

If the content is gaming commentary or a tutorial
without characters, do not invent any.

6. ANIMALS AND WILDLIFE:

If animals are the main subjects, create separate
species or individual animal profiles as required.

Include:
- Species and identifying features.
- Size and body structure.
- Color and markings.
- Distinctive physical details.
- Natural behavior.
- Role in the content.

Do not give animals human characteristics unless
the original concept specifically requires it.

7. ALL OTHER CATEGORIES:

Identify the actual people, creatures, presenters
or recurring visual subjects required by the content.

Create only relevant profiles.

Do not force a fictional character system onto
a category that does not need one.

==================================================
PERMANENT VISUAL CONTINUITY RULES
==================================================

For projects that require recurring visual characters:

- Give each character a clearly distinct identity.
- Avoid vague descriptions.
- Do not leave important visual details undefined.
- Do not give the same appearance to different characters.
- Keep designs realistic and suitable for the
  selected visual style.
- Describe only characters that exist in the content.
- Include important creatures in separate sections.
- Include recurring props and equipment in a
  separate section when relevant.
- Clearly identify permanent appearance details
  that must never change.
- Never randomly change age, face, hairstyle,
  clothing, body structure or accessories.

For real people, preserve factual accuracy and do
not invent unsupported visual details.

==================================================
FINAL OUTPUT FORMAT
==================================================

Use professional English.

Choose a suitable structure for the identified
category.

For fictional stories, use:

1. MAIN CHARACTERS
2. SUPPORTING CHARACTERS
3. ANTAGONISTS
4. CREATURES AND ANIMALS
5. RECURRING PROPS AND EQUIPMENT
6. LOCKED VISUAL CONTINUITY RULES

For documentaries, education, technology and
other non-fiction projects, use only the relevant
sections and omit unnecessary fictional sections.

If no character profiles are genuinely required,
clearly state:

"NO CHARACTER BIBLE REQUIRED FOR THIS CONTENT TYPE."

Do not invent characters just to fill the output.

The CHARACTER BIBLE must remain the permanent
visual source of truth for all relevant characters
and recurring visual subjects used in later scenes.

Return the complete Character Bible only.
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


# ================= SCENE PROGRESS =================

current_scene_number = st.session_state.scene_number

col1, col2 = st.columns(2)

with col1:
    st.metric("TOTAL PLANNED SCENES", scene_count)

with col2:
    st.metric(
        "COMPLETED SCENES",
        min(current_scene_number, scene_count)
    )


# ================= CATEGORY-AWARE SCENE RULES =================

category_instruction = """

==================================================
CATEGORY-AWARE SCENE GENERATION SYSTEM
==================================================

FIRST, ANALYZE THE ORIGINAL MASTER PROMPT,
SELECTED IDEA AND COMPLETE GENERATED CONTENT.

Identify the exact category and create scenes
that naturally belong to that category.

NEVER assume that every project is a fictional movie.

CATEGORY RULES:

1. FICTIONAL STORIES:
For Horror, Action, Fantasy, Adventure, Romance,
Thriller, Mystery, Comedy, Drama and Sci-Fi:

Create professional cinematic scenes with:
- Visual storytelling.
- Natural character movement.
- Appropriate dialogue.
- Realistic environments.
- Strong visual continuity.
- Appropriate camera directions.

2. DOCUMENTARY AND HISTORY:

Create documentary-style visual sequences.

Show relevant real-world environments, historical
settings, events, people and objects.

Use factual visual representation.
Do not invent historical events or present fictional
details as real history.

3. EDUCATION AND SCIENCE:

Create educational visual sequences that clearly
explain the topic.

Use relevant demonstrations, examples, diagrams,
experiments or real-world environments where useful.

4. GAMING:

Create gameplay-based visual sequences matching
the selected game or gaming concept.

Do not convert gaming commentary into an unrelated
fictional movie.

5. TECHNOLOGY AND AI:

Create technology-focused visual sequences.

Show relevant devices, software interfaces,
workflows, demonstrations and real-world applications
where appropriate.

6. BUSINESS AND MOTIVATION:

Create professional visual sequences matching
the actual subject.

Use relevant workplaces, business environments,
examples and practical situations.

7. ANIMALS AND WILDLIFE:

Create natural wildlife visual sequences.

Maintain the correct animal species, appearance,
movement and environment.

8. ALL OTHER CATEGORIES:

Identify the actual subject and create scenes
in the format and visual style suitable for it.

Do not force unrelated characters, dialogue,
action or movie elements into the content.

==================================================
VISUAL AND CONTINUITY RULES
==================================================

For projects with recurring characters:

- Follow the Character Bible exactly.
- Maintain the same face, age, body and appearance.
- Maintain clothing, accessories and equipment.
- Preserve injuries, scars and physical details.
- Never duplicate characters.
- Never change a character's identity randomly.

For non-fiction projects:

- Preserve factual accuracy.
- Do not invent people or events.
- Keep visual representations relevant to the topic.

For ALL categories:

- Maintain location and object continuity.
- Use natural movement and realistic physics.
- Avoid unexplained teleportation or sudden resets.
- Avoid unnecessary repetitive locations.
- Use professional visual composition.
- Match the selected aspect ratio.
- Create a complete, usable video-generation prompt.

==================================================
SCENE DURATION
==================================================

Each generated scene must match the selected
scene duration.

Generate only ONE complete scene per request.

Do not generate multiple scenes in one response.

Do not skip the requested scene number.

==================================================
"""


# ================= SCENE GENERATOR =================

if st.session_state.story:

    # ================= GENERATE FIRST SCENE =================

    if not st.session_state.scenes:

        if st.session_state.scene_number < scene_count:

            if st.button(
                "🎬 GENERATE SCENE 1",
                key="first_scene"
            ):

                with st.spinner("Creating your complete Scene 1..."):

                    prompt = build_scene_prompt(
                        scene_number=1,
                        story=st.session_state.story,
                        characters=st.session_state.characters,
                        movie_context=st.session_state.movie_context,
                        scene_length=scene_length,
                        aspect_ratio=aspect_ratio
                    )

                    prompt += category_instruction

                    dialogue_instruction = (
                        "ALL character dialogues must be in English."
                        if st.session_state.get(
                            "dialogue_language", "English"
                        ) == "English"
                        else
                        "ALL character dialogues must be in Roman Urdu "
                        "using English letters only. Never use Urdu script. "
                        "Keep scene descriptions, camera directions, action "
                        "and visual details in professional English."
                    )

                    prompt += (
                        "\n\nIMPORTANT DIALOGUE LANGUAGE:\n"
                        + dialogue_instruction
                    )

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
                                "Cloudflare save failed: "
                                + str(save_result.get("error", save_result))
                            )

                        st.rerun()


    # ================= GENERATE NEXT SCENE =================

    elif st.session_state.scene_number < scene_count:

        next_number = st.session_state.scene_number + 1

        if st.button(
            f"🎬 GENERATE SCENE {next_number}",
            key="next_scene"
        ):

            with st.spinner(
                f"Creating your complete Scene {next_number}..."
            ):

                previous_scene = st.session_state.scenes[-1]

                prompt = build_scene_prompt(
                    scene_number=next_number,
                    story=st.session_state.story,
                    characters=st.session_state.characters,
                    movie_context=st.session_state.movie_context,
                    scene_length=scene_length,
                    aspect_ratio=aspect_ratio,
                    previous_scene=previous_scene
                )

                prompt += category_instruction

                dialogue_instruction = (
                    "ALL character dialogues must be in English."
                    if st.session_state.get(
                        "dialogue_language", "English"
                    ) == "English"
                    else
                    "ALL character dialogues must be in Roman Urdu "
                    "using English letters only. Never use Urdu script. "
                    "Keep scene descriptions, camera directions, action "
                    "and visual details in professional English."
                )

                prompt += (
                    "\n\nIMPORTANT DIALOGUE LANGUAGE:\n"
                    + dialogue_instruction
                )

                result = generate(prompt)

                if result:

                    # REPLACE PREVIOUS SCENE WITH LATEST COMPLETE SCENE

                    st.session_state.scenes = [result]
                    st.session_state.scene_number = next_number

                    # SAVE LATEST SCENE TO CLOUDFLARE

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


    # ================= ALL SCENES COMPLETED =================

    if st.session_state.scene_number >= scene_count:

        st.success(
            f"All {scene_count} planned scenes have been completed!"
        )

        st.caption(
            "Scene generation is complete. No additional scenes are required."
        )


else:

    st.info("Generate your complete story first.")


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
