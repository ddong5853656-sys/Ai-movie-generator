
import streamlit as st
import requests
import base64
import io
from PIL import Image, ImageDraw, ImageFont, ImageOps

# ==========================================
# AI MOVIE STUDIO — THUMBNAIL STUDIO
# HOLLYWOOD 16:9 FULL FRAME VERSION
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
    min-height: 40px !important;
    padding: 0px 18px !important;
}

div.stButton > button:hover {
    background: #FFD77A !important;
    color: #080E1D !important;
}

hr {
    border-color: #263957 !important;
}
</style>
""", unsafe_allow_html=True)


st.title("🎬 THUMBNAIL STUDIO")
st.caption(
    "Create clean, photorealistic Hollywood-style "
    "YouTube thumbnails."
)

st.divider()


# ==========================================
# CLOUDFLARE FLUX.2 KLEIN 4B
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

    # FLUX.2 KLEIN USES MULTIPART FORM DATA
    # NOT JSON. WIDTH AND HEIGHT ARE MODEL PARAMETERS.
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
            message = str(error_data.get("errors", error_data))
        except Exception:
            message = response.text[:700]

        raise RuntimeError(
            f"Cloudflare API Error ({response.status_code}): "
            f"{message}"
        )

    content_type = response.headers.get("content-type", "")

    if "image/" in content_type:
        return response.content

    try:
        data = response.json()
    except Exception:
        raise RuntimeError(
            "Cloudflare returned an unexpected image response."
        )

    if data.get("success") is False:
        raise RuntimeError(str(data.get("errors", data)))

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
# FULL FRAME 16:9 IMAGE PROCESSING
# NO CROPPING — NO PANELS — NO STRETCHING
# ==========================================

def prepare_full_thumbnail(image_bytes):

    image = Image.open(
        io.BytesIO(image_bytes)
    ).convert("RGB")

    target_width = 1280
    target_height = 720

    original_width, original_height = image.size

    # If model already returns 16:9, preserve the complete image.
    if original_width * 9 == original_height * 16:
        image = image.resize(
            (target_width, target_height),
            Image.Resampling.LANCZOS
        )
        return image

    # If aspect ratio differs, CONTAIN the complete image.
    # Never crop or stretch the original artwork.
    image.thumbnail(
        (target_width, target_height),
        Image.Resampling.LANCZOS
    )

    canvas = Image.new(
        "RGB",
        (target_width, target_height),
        (8, 14, 29)
    )

    x = (target_width - image.width) // 2
    y = (target_height - image.height) // 2

    canvas.paste(image, (x, y))

    return canvas


# ==========================================
# PROFESSIONAL HEADLINE DESIGN
# ==========================================

def add_headline(image, headline):

    if not headline or not headline.strip():
        return image

    image = image.convert("RGB")
    draw = ImageDraw.Draw(image)

    W, H = image.size

    max_width = int(W * 0.43)
    max_height = int(H * 0.55)

    font_path = (
        "/usr/share/fonts/truetype/dejavu/"
        "DejaVuSans-Bold.ttf"
    )

    words = headline.upper().split()

    if not words:
        return image

    font_size = 112
    lines = []

    # Find line breaks using the available width.
    while font_size >= 28:

        try:
            font = ImageFont.truetype(font_path, font_size)
        except Exception:
            font = ImageFont.load_default()

        test_lines = []
        current_line = ""

        for word in words:

            candidate = (
                current_line + " " + word
            ).strip()

            box = draw.textbbox(
                (0, 0),
                candidate,
                font=font
            )

            if box[2] - box[0] <= max_width:
                current_line = candidate
            else:
                if current_line:
                    test_lines.append(current_line)

                current_line = word

        if current_line:
            test_lines.append(current_line)

        if len(test_lines) > 3:
            font_size -= 3
            continue

        line_height = int(font_size * 1.2)

        if len(test_lines) * line_height <= max_height:
            lines = test_lines
            break

        font_size -= 3

    if not lines:
        return image

    font = ImageFont.truetype(font_path, font_size)

    line_height = int(font_size * 1.2)
    total_height = len(lines) * line_height

    x = int(W * 0.045)
    y = (H - total_height) // 2

    # Create text mask for gradient fill.
    mask = Image.new("L", (W, H), 0)
    mask_draw = ImageDraw.Draw(mask)

    for index, line in enumerate(lines):

        text_y = y + index * line_height

        mask_draw.text(
            (x, text_y),
            line,
            font=font,
            fill=255
        )

        # Dark shadow and outline.
        draw.text(
            (x + 5, text_y + 6),
            line,
            font=font,
            fill=(0, 0, 0),
            stroke_width=10,
            stroke_fill=(0, 0, 0)
        )

        draw.text(
            (x, text_y),
            line,
            font=font,
            fill=(255, 255, 255),
            stroke_width=5,
            stroke_fill=(8, 12, 25)
        )

    # Premium gold-orange gradient.
    gradient = Image.new("RGB", (W, H), (0, 0, 0))
    gradient_draw = ImageDraw.Draw(gradient)

    colors = [
        (255, 225, 100),
        (255, 165, 45),
        (255, 105, 55)
    ]

    for px in range(W):

        position = px / max(1, W - 1)
        segment = position * (len(colors) - 1)

        index = min(
            int(segment),
            len(colors) - 2
        )

        blend = segment - index

        c1 = colors[index]
        c2 = colors[index + 1]

        color = tuple(
            int(
                c1[channel] * (1 - blend)
                + c2[channel] * blend
            )
            for channel in range(3)
        )

        gradient_draw.line(
            (px, 0, px, H),
            fill=color
        )

    image.paste(gradient, (0, 0), mask)

    return image


# ==========================================
# MOVIE DETAILS
# ==========================================

st.markdown("## 🎥 MOVIE DETAILS")

movie_title = st.text_input(
    "Movie Title",
    placeholder="Enter your movie title..."
)

story = st.text_area(
    "Movie Story / Summary",
    placeholder=(
        "Paste your movie story or a short summary. "
        "Mention the important action and creatures."
    ),
    height=160
)

characters = st.text_area(
    "Main Character Description",
    placeholder=(
        "Describe exact face, hairstyle, age, clothing, "
        "body appearance and accessories."
    ),
    height=130
)

headline = st.text_input(
    "Thumbnail Headline (Optional)",
    placeholder="Example: THE MOTHER OF THE DRAGON"
)

st.divider()


# ==========================================
# THUMBNAIL DESIGN SETTINGS
# ==========================================

st.markdown("## 🎨 THUMBNAIL DESIGN")

genre = st.selectbox(
    "Movie Genre",
    [
        "Fantasy Adventure",
        "Sci-Fi Action",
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
        "Cinematic Medium Shot",
        "Full Body Shot",
        "Close-up Portrait",
        "Wide Cinematic Action Shot"
    ]
)

st.info(
    "Output: 1280 × 720 | 16:9 Landscape | "
    "Full-frame composition | No cropping"
)

st.divider()


# ==========================================
# BUILD HOLLYWOOD THUMBNAIL PROMPT
# ==========================================

def build_prompt():

    framing_options = {
        "Cinematic Medium Shot":
            "Medium shot showing complete head, shoulders and upper body.",

        "Full Body Shot":
            "Full body visible from head to feet, with sufficient space around the subject.",

        "Close-up Portrait":
            "Close-up portrait with the entire head, hair, forehead, face and chin visible.",

        "Wide Cinematic Action Shot":
            "Wide cinematic shot showing the main character, important creatures and environment."
    }

    selected_framing = framing_options.get(
        composition,
        "Medium cinematic shot."
    )

    title_text = movie_title.strip()
    story_text = story.strip()
    character_text = characters.strip()

    prompt = f"""
Create ONE premium Hollywood blockbuster movie thumbnail.

MOVIE TITLE: {title_text}

GENRE: {genre}

VISUAL STYLE: {style}

STORY AND IMPORTANT STORY EVENTS:
{story_text}

EXACT MAIN CHARACTER APPEARANCE:
{character_text}

CHARACTER FRAMING:
{selected_framing}

IMPORTANT STORY ACCURACY:
Study the supplied story and show its most visually powerful,
emotionally engaging and recognizable moment.

Preserve the supplied character appearance.
Do not replace the main character with random people.

Include important creatures, animals, dragons, villains
or other characters ONLY when they are actually relevant
to the supplied story.

If the story contains a baby dragon and a giant dragon,
both must be clearly recognizable and visible.

Do not invent unrelated soldiers, warriors, villains,
creatures or extra characters.

HOLLYWOOD COMPOSITION:
One single continuous full-bleed cinematic scene.
Main character positioned slightly to the RIGHT.
Keep the LEFT side visually clean for a headline.
Keep every important subject fully inside the image.
Leave safe margins around heads, faces and bodies.
Show a clear foreground, middle ground and background.
Every important subject must be recognizable at thumbnail size.

CINEMATIC ENVIRONMENT:
Create a breathtaking environment directly related
to the supplied story.
Use realistic atmosphere, environmental depth,
dramatic skies, natural textures and cinematic lighting.

IMAGE QUALITY:
Extremely detailed photorealistic live-action appearance.
Professional Hollywood blockbuster cinematography.
Natural human skin texture.
Realistic eyes, hair and facial anatomy.
Physically believable creatures and anatomy.
Detailed clothing, armor and environmental materials.
Rich cinematic color grading.
Dramatic but balanced lighting.
Sharp main subjects.
Professional visual hierarchy.
Premium movie-poster quality.

STRICT IMAGE FORMAT:
Exact landscape aspect ratio 16:9.
Requested image resolution 1280 x 720.
Fill the complete frame with ONE scene.
No cropping of important subjects.
No split panels.
No vertical strips.
No collage.
No triptych.
No side-by-side images.
No borders.
No frames.
No blurred side extensions.
No duplicated scenes.
No artificial mirrored panels.

STRICT NO-TEXT RULE:
Do not generate any words, letters, titles,
captions, logos, credits or watermarks.
Keep the left side clean for separately added typography.

The final result must look like a professionally
designed Hollywood fantasy or action movie thumbnail,
not an ordinary portrait or a random AI illustration.
"""

    return prompt.strip()


# ==========================================
# GENERATE BUTTON
# ==========================================

if st.button(
    "✨ GENERATE HOLLYWOOD THUMBNAIL",
    key="generate_cinematic_thumbnail"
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

                image = prepare_full_thumbnail(image_bytes)

                # Add optional headline after image generation.
                image = add_headline(
                    image,
                    headline
                )

                output = io.BytesIO()

                image.save(
                    output,
                    format="PNG",
                    optimize=True
                )

                st.session_state.thumbnail_image = (
                    output.getvalue()
                )

            st.success("Your thumbnail is ready!")

        except Exception as e:

            st.error(
                f"Thumbnail generation failed: {e}"
            )


# ==========================================
# DISPLAY AND DOWNLOAD
# ==========================================

if st.session_state.get("thumbnail_image"):

    st.divider()

    st.markdown("## 🖼️ YOUR HOLLYWOOD THUMBNAIL")

    st.image(
        st.session_state.thumbnail_image,
        use_container_width=True
    )

    st.caption(
        "Resolution: 1280 × 720 | "
        "Aspect Ratio: 16:9 | "
        "Format: PNG | Full frame, no crop"
    )

    st.download_button(
        label="⬇️ DOWNLOAD THUMBNAIL",
        data=st.session_state.thumbnail_image,
        file_name="AI_Movie_Thumbnail.png",
        mime="image/png",
        use_container_width=True,
        key="download_cinematic_thumbnail"
    )
    
