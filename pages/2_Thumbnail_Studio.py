
import streamlit as st
import requests
import base64
import io
import textwrap
from PIL import Image, ImageDraw, ImageFont, ImageOps

# ==========================================
# AI MOVIE STUDIO — THUMBNAIL STUDIO
# ==========================================


st.markdown("""
<style>
.stApp {
    background-color: #080E1D;
}

/* GOLD HEADINGS */
h1, h2, h3 {
    color: #F3C66A !important;
}

/* INPUT FIELDS */
.stTextInput input,
.stTextArea textarea {
    background-color: #10264A !important;
    color: white !important;
    border: 1px solid #30466B !important;
    border-radius: 8px !important;
}

/* NORMAL SIZE GOLD BUTTONS */
div.stButton > button {
    background: linear-gradient(135deg, #F3C66A, #C89535) !important;
    color: #080E1D !important;
    font-weight: 600 !important;
    border: none !important;
    border-radius: 7px !important;
    min-height: 38px !important;
    height: 38px !important;
    padding: 0px 18px !important;
    width: auto !important;
    font-size: 14px !important;
    box-shadow: none !important;
}

/* BUTTON HOVER */
div.stButton > button:hover {
    background: #FFD77A !important;
    color: #080E1D !important;
    border: none !important;
}

/* DIVIDER */
hr {
    border-color: #263957 !important;
}
</style>
""", unsafe_allow_html=True)

st.title("🎬 THUMBNAIL STUDIO")
st.caption("Create cinematic Hollywood-style YouTube thumbnails with AI.")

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

    model = "@cf/black-forest-labs/flux-1-schnell"

    url = (
        f"https://api.cloudflare.com/client/v4/accounts/"
        f"{account_id}/ai/run/{model}"
    )

    headers = {
        "Authorization": f"Bearer {api_token}",
        "Content-Type": "application/json"
    }

    payload = {
        "prompt": prompt,
        "steps": 4
    }

    response = requests.post(
        url,
        headers=headers,
        json=payload,
        timeout=180
    )

    if response.status_code != 200:
        try:
            error_data = response.json()
            message = str(error_data.get("errors", error_data))
        except Exception:
            message = response.text[:500]

        raise RuntimeError(
            f"Cloudflare API Error ({response.status_code}): {message}"
        )

    content_type = response.headers.get("content-type", "")

    if "image/" in content_type:
        return response.content

    data = response.json()

    if data.get("success") is False:
        raise RuntimeError(str(data.get("errors", data)))

    image_base64 = data.get("result", {}).get("image")

    if not image_base64:
        image_base64 = data.get("image")

    if not image_base64:
        raise RuntimeError(
            "Image data was not returned by Cloudflare."
        )

    return base64.b64decode(image_base64)


# ==========================================
# ADD HEADLINE TO THUMBNAIL
# ==========================================

def add_headline(image, headline):

    if not headline.strip():
        return image

    image = image.convert("RGB")
    draw = ImageDraw.Draw(image)

    try:
        font = ImageFont.truetype(
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
            66
        )
    except Exception:
        font = ImageFont.load_default()

    max_width = 520
    words = headline.upper().split()
    lines = []
    current_line = ""

    for word in words:
        test_line = (
            current_line + " " + word
        ).strip()

        box = draw.textbbox(
            (0, 0), test_line, font=font
        )

        if box[2] - box[0] <= max_width:
            current_line = test_line
        else:
            if current_line:
                lines.append(current_line)
            current_line = word

    if current_line:
        lines.append(current_line)

    lines = lines[:3]

    line_height = 82
    total_height = len(lines) * line_height

    x = 55
    y = max(55, (image.height - total_height) // 2)

    # Dark text background
    draw.rounded_rectangle(
        (30, y - 25, 620, y + total_height + 15),
        radius=18,
        fill=(5, 10, 22)
    )

    for line in lines:
        draw.text(
            (x, y),
            line,
            font=font,
            fill=(255, 255, 255),
            stroke_width=3,
            stroke_fill=(0, 0, 0)
        )
        y += line_height

    return image


# ==========================================
# USER INPUTS
# ==========================================

st.markdown("## 🎥 MOVIE DETAILS")

movie_title = st.text_input(
    "Movie Title",
    placeholder="Enter your movie title..."
)

story = st.text_area(
    "Movie Story / Summary",
    placeholder="Paste your movie story or a short summary...",
    height=150
)

characters = st.text_area(
    "Main Character Description",
    placeholder="Describe the main character's face, clothes, age and appearance...",
    height=120
)

headline = st.text_input(
    "Thumbnail Headline (Optional)",
    placeholder="Example: THE LAST SURVIVOR"
)

st.divider()

# ==========================================
# THUMBNAIL STYLE
# ==========================================

st.markdown("## 🎨 THUMBNAIL DESIGN")

genre = st.selectbox(
    "Movie Genre",
    [
        "Sci-Fi Action",
        "Fantasy Adventure",
        "Action",
        "Horror",
        "Thriller",
        "Romance",
        "Drama",
        "Mystery"
    ]
)

style = st.selectbox(
    "Visual Style",
    [
        "Hollywood Photorealistic",
        "Dark Cinematic",
        "Epic Fantasy",
        "Futuristic Sci-Fi",
        "Dramatic Action",
        "Emotional Cinematic"
    ]
)

st.info(
    "Output: 16:9 YouTube thumbnail. "
    "AI artwork is adapted to 1280 × 720."
)

st.divider()

# ==========================================
# BUILD PROFESSIONAL PROMPT
# ==========================================

def build_prompt():

    prompt = f"""
Create an ultra professional Hollywood movie thumbnail artwork.

MOVIE TITLE: {movie_title}

GENRE: {genre}

VISUAL STYLE: {style}

STORY:
{story[:650]}

MAIN CHARACTER APPEARANCE:
{characters[:550]}

COMPOSITION:
Wide cinematic landscape composition designed for a YouTube
thumbnail. Main character prominently positioned on the right
side of the frame. Leave clean dark negative space on the left
for a headline to be added later.

The character must match the supplied appearance description.
Powerful emotional facial expression, dramatic cinematic lighting,
realistic skin texture, detailed clothing, rich atmospheric depth,
professional color grading, strong visual contrast,
epic Hollywood movie-poster quality.

Make the image visually striking and immediately understandable.

IMPORTANT:
Photorealistic live-action appearance.
No cartoon, no illustration, no watermark, no logos,
no random letters, no text, no duplicated characters,
no distorted faces, no extra limbs.
"""

    return prompt[:2000]


# ==========================================
# GENERATE BUTTON
# ==========================================

if st.button(
    "✨ GENERATE CINEMATIC THUMBNAIL",
    use_container_width=True
):

    if not movie_title.strip():
        st.warning("Please enter your movie title.")

    elif not story.strip():
        st.warning("Please enter your movie story.")

    elif not characters.strip():
        st.warning("Please enter the main character description.")

    else:

        try:
            with st.spinner(
                "🎬 Creating your Hollywood thumbnail..."
            ):

                prompt = build_prompt()

                image_bytes = generate_thumbnail(prompt)

                image = Image.open(
                    io.BytesIO(image_bytes)
                ).convert("RGB")

                # Convert square artwork into 16:9.
                image = ImageOps.fit(
                    image,
                    (1280, 720),
                    method=Image.Resampling.LANCZOS,
                    centering=(0.5, 0.5)
                )

                image = add_headline(image, headline)

                output = io.BytesIO()
                image.save(output, format="PNG")

                st.session_state.thumbnail_image = (
                    output.getvalue()
                )

            st.success("Your thumbnail is ready!")

        except Exception as e:
            st.error(f"Thumbnail generation failed: {e}")


# ==========================================
# DISPLAY AND DOWNLOAD
# ==========================================

if st.session_state.get("thumbnail_image"):

    st.divider()

    st.markdown("## 🖼️ YOUR GENERATED THUMBNAIL")

    st.image(
        st.session_state.thumbnail_image,
        use_container_width=True
    )

    st.download_button(
        label="⬇️ DOWNLOAD THUMBNAIL (PNG)",
        data=st.session_state.thumbnail_image,
        file_name="AI_Movie_Thumbnail.png",
        mime="image/png",
        use_container_width=True
    )

    st.caption("Resolution: 1280 × 720 | Format: PNG")
