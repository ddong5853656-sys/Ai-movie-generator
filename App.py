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
