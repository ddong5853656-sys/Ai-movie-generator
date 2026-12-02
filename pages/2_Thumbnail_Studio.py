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

    if not headline or not headline.strip():
        return image

    image = image.convert("RGB")
    draw = ImageDraw.Draw(image)

    image_width, image_height = image.size

    # RESPONSIVE HEADLINE SETTINGS
    max_width = min(650, int(image_width * 0.52))
    max_text_height = int(image_height * 0.32)

    font_size = max(28, int(image_width * 0.055))

    try:
        font_path = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
        font = ImageFont.truetype(font_path, font_size)
    except Exception:
        font = ImageFont.load_default()

    words = headline.upper().split()
    lines = []
    current_line = ""

    # AUTOMATIC TEXT WRAPPING
    for word in words:

        test_line = (current_line + " " + word).strip()

        box = draw.textbbox((0, 0), test_line, font=font)
        text_width = box[2] - box[0]

        if text_width <= max_width:
            current_line = test_line
        else:
            if current_line:
                lines.append(current_line)

            current_line = word

    if current_line:
        lines.append(current_line)

    # MAXIMUM 3 LINES
    lines = lines[:3]

    # REDUCE FONT IF REQUIRED
    while font_size > 24:

        line_height = int(font_size * 1.25)
        total_height = len(lines) * line_height

        if total_height <= max_text_height:
            break

        font_size -= 2

        try:
            font = ImageFont.truetype(font_path, font_size)
        except Exception:
            break

    line_height = int(font_size * 1.25)
    total_height = len(lines) * line_height

    # CALCULATE ACTUAL BACKGROUND WIDTH
    text_widths = []

    for line in lines:
        box = draw.textbbox((0, 0), line, font=font)
        text_widths.append(box[2] - box[0])

    background_width = max(text_widths) + 50
    background_height = total_height + 35

    # PLACE HEADLINE ON LEFT SIDE
    x = max(20, int(image_width * 0.04))
    y = max(25, (image_height - background_height) // 2)

    # KEEP BACKGROUND INSIDE IMAGE
    background_width = min(
        background_width,
        image_width - x - 20
    )

    draw.rounded_rectangle(
        (
            x - 12,
            y - 12,
            x + background_width,
            y + background_height
        ),
        radius=16,
        fill=(5, 10, 22)
    )

    # DRAW HEADLINE
    text_y = y

    for line in lines:

        draw.text(
            (x, text_y),
            line,
            font=font,
            fill=(255, 255, 255),
            stroke_width=2,
            stroke_fill=(0, 0, 0)
        )

        text_y += line_height

    return image
    
            


# ==========================================
# USER INPUTS
# ==========================================


st.markdown("## 🎥 MOVIE DETAILS")

movie_title = st.text_input(
    "Movie Title",
    placeholder="Enter your movie title...",
    help="Enter the exact title of your movie."
)

story = st.text_area(
    "Movie Story / Summary",
    placeholder="Paste your movie story or a short summary...",
    height=150,
    help="Describe the actual story, important events and the main action."
)

characters = st.text_area(
    "Main Character Description",
    placeholder=(
        "Describe the character's exact face, hairstyle, "
        "age, clothing, body appearance and accessories..."
    ),
    height=130,
    help="Detailed character descriptions help maintain visual consistency."
)

headline = st.text_input(
    "Thumbnail Headline (Optional)",
    placeholder="Example: THE LAST SURVIVOR",
    help="Keep the headline short and powerful for better readability."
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

composition = st.selectbox(
    "Character Framing",
    [
        "Cinematic Medium Shot (Head and Upper Body)",
        "Full Body Shot",
        "Close-up Portrait",
        "Wide Cinematic Action Shot"
    ]
)

st.info(
    "Output: 16:9 YouTube thumbnail, 1280 × 720. "
    "Character framing will follow your selected composition."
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
