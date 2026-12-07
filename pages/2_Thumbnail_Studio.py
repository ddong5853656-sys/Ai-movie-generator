import streamlit as st
import requests
import base64

# ==========================================
# AI MOVIE STUDIO — SIMPLE THUMBNAIL STUDIO
# ==========================================

st.markdown("""
<style>
.stApp {
    background-color: #080E1D;
}

h1, h2, h3 {
    color: #F3C66A !important;
}

.stTextInput input,
.stTextArea textarea {
    background-color: #10264A !important;
    color: white !important;
    border: 1px solid #30466B !important;
    border-radius: 8px !important;
}

div.stButton > button {
    background: linear-gradient(135deg, #F3C66A, #C89535) !important;
    color: #080E1D !important;
    font-weight: 600 !important;
    border: none !important;
    border-radius: 7px !important;
    min-height: 45px !important;
}

div.stButton > button:hover {
    background: #FFD77A !important;
}
</style>
""", unsafe_allow_html=True)


st.title("🎬 THUMBNAIL STUDIO")
st.caption("Create professional AI movie thumbnails.")

st.divider()


# ==========================================
# INPUT 1 — THUMBNAIL PROMPT
# ==========================================

thumbnail_prompt = st.text_area(
    "Thumbnail Prompt",
    placeholder="Paste your complete thumbnail generation prompt here...",
    height=220,
    key="simple_thumbnail_prompt"
)


# ==========================================
# INPUT 2 — THUMBNAIL TITLE
# ==========================================

thumbnail_title = st.text_input(
    "Thumbnail Title",
    placeholder="Enter your thumbnail title...",
    key="simple_thumbnail_title"
)


st.divider()


# ==========================================
# CLOUDFLARE IMAGE GENERATION
# ==========================================

def generate_thumbnail(prompt):

    api_token = st.secrets.get("CLOUDFLARE_API_TOKEN")
    account_id = st.secrets.get("CLOUDFLARE_ACCOUNT_ID")

    if not api_token or not account_id:
        raise ValueError(
            "Cloudflare API Token or Account ID is missing "
            "from Streamlit Secrets."
        )

    model = "@cf/black-forest-labs/flux-2-klein-4b"

    url = (
        f"https://api.cloudflare.com/client/v4/accounts/"
        f"{account_id}/ai/run/{model}"
    )

    headers = {
        "Authorization": f"Bearer {api_token}",
        "Accept": "application/json"
    }

    files = {
        "prompt": (None, prompt),
        "width": (None, "1280"),
        "height": (None, "720")
    }

    response = requests.post(
        url,
        headers=headers,
        files=files,
        timeout=240
    )

    if not response.ok:

        try:
            error_data = response.json()
            message = str(
                error_data.get("errors", error_data)
            )
        except Exception:
            message = response.text[:700]

        raise RuntimeError(
            f"Cloudflare API Error ({response.status_code}): "
            f"{message}"
        )

    content_type = response.headers.get(
        "content-type", ""
    )

    if "image/" in content_type:
        return response.content

    try:
        data = response.json()
    except Exception:
        raise RuntimeError(
            "Cloudflare returned an unexpected response."
        )

    if data.get("success") is False:
        raise RuntimeError(
            str(data.get("errors", data))
        )

    image_base64 = (
        data.get("result", {}).get("image")
        or data.get("image")
    )

    if not image_base64:
        raise RuntimeError(
            "Image data was not returned by Cloudflare."
        )

    return base64.b64decode(image_base64)


# ==========================================
# GENERATE THUMBNAIL BUTTON
# ==========================================

if st.button(
    "✨ GENERATE THUMBNAIL",
    use_container_width=True,
    key="simple_generate_thumbnail"
):

    if not thumbnail_prompt.strip():

        st.warning("Please enter your thumbnail prompt.")

    elif not thumbnail_title.strip():

        st.warning("Please enter your thumbnail title.")

    else:

        st.session_state.pop(
            "thumbnail_image",
            None
        )

        st.session_state.pop(
            "thumbnail_generated_title",
            None
        )

        try:

            with st.spinner(
                "Creating your thumbnail..."
            ):

                image_bytes = generate_thumbnail(
                    thumbnail_prompt.strip()
                )

                st.session_state.thumbnail_image = image_bytes

                st.session_state.thumbnail_generated_title = (
                    thumbnail_title.strip()
                )

            st.success("Thumbnail generated successfully!")

        except Exception as e:

            st.error(
                f"Thumbnail generation failed: {e}"
            )


# ==========================================
# GENERATED THUMBNAIL DISPLAY
# ==========================================

if st.session_state.get("thumbnail_image"):

    st.divider()

    generated_title = st.session_state.get(
        "thumbnail_generated_title",
        "Generated Thumbnail"
    )

    st.subheader(generated_title)

    st.image(
        st.session_state.thumbnail_image,
        use_container_width=True
    )
    
