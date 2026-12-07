
# ==========================================
# THUMBNAIL STUDIO - POLLINATIONS Z-IMAGE TURBO
# ==========================================

import streamlit as st
import requests
from urllib.parse import quote

st.markdown("""
<style>
.thumbnail-box {
    background: #080E1D;
    padding: 22px;
    border-radius: 14px;
    border: 1px solid #263B60;
}
.thumbnail-heading {
    color: #F3C66A;
    font-size: 27px;
    font-weight: bold;
}
</style>
""", unsafe_allow_html=True)

st.markdown(
    '<div class="thumbnail-heading">🎬 Thumbnail Studio</div>',
    unsafe_allow_html=True
)

st.write("Create your cinematic movie thumbnail with AI.")

thumbnail_prompt = st.text_area(
    "Thumbnail Prompt",
    placeholder="Describe your complete thumbnail, characters, environment, lighting, camera angle and visual details...",
    height=180,
    key="pollinations_thumbnail_prompt"
)

thumbnail_title = st.text_input(
    "Thumbnail Title",
    placeholder="Enter your movie title...",
    key="pollinations_thumbnail_title"
)


def generate_pollinations_thumbnail(prompt):
    api_key = st.secrets.get("POLLINATIONS_API_KEY", "")

    if not api_key:
        raise ValueError(
            "POLLINATIONS_API_KEY Streamlit Secrets mein nahi mili."
        )

    encoded_prompt = quote(prompt, safe="")

    url = (
        "https://gen.pollinations.ai/image/"
        + encoded_prompt
    )

    headers = {
        "Authorization": f"Bearer {api_key}"
    }

    params = {
        "model": "tongyi-mai/z-image-turbo",
        "width": 1280,
        "height": 720,
        "seed": -1
    }

    response = requests.get(
        url,
        headers=headers,
        params=params,
        timeout=180
    )

    if response.status_code != 200:
        error_message = response.text[:1000]
        raise RuntimeError(
            f"Pollinations API Error ({response.status_code}): "
            f"{error_message}"
        )

    content_type = response.headers.get("Content-Type", "")

    if not content_type.startswith("image/"):
        raise RuntimeError(
            "API ne image return nahi ki. Dobara try karein."
        )

    if not response.content:
        raise RuntimeError("Generated image empty hai.")

    return response.content


if st.button(
    "✨ Generate Thumbnail",
    use_container_width=True,
    type="primary"
):

    if not thumbnail_prompt.strip():
        st.warning("Pehle Thumbnail Prompt enter karein.")

    elif not thumbnail_title.strip():
        st.warning("Thumbnail Title enter karein.")

    else:
        st.session_state.pop(
            "pollinations_thumbnail_image",
            None
        )

        with st.spinner(
            "AI aapka cinematic thumbnail generate kar raha hai..."
        ):
            try:
                image_bytes = generate_pollinations_thumbnail(
                    thumbnail_prompt.strip()
                )

                st.session_state[
                    "pollinations_thumbnail_image"
                ] = image_bytes

                st.session_state[
                    "pollinations_thumbnail_generated_title"
                ] = thumbnail_title.strip()

                st.success("Thumbnail successfully generate ho gaya!")

            except Exception as e:
                st.error(f"Thumbnail generation failed: {e}")


# DISPLAY GENERATED THUMBNAIL

if st.session_state.get("pollinations_thumbnail_image"):

    st.markdown("---")

    st.subheader(
        st.session_state.get(
            "pollinations_thumbnail_generated_title",
            "Generated Thumbnail"
        )
    )

    st.image(
        st.session_state["pollinations_thumbnail_image"],
        use_container_width=True
    )
    
