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

    W, H = image.size

    # LARGE TITLE SETTINGS
    max_width = int(W * 0.43)
    max_height = int(H * 0.55)

    font_path = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"

    font_size = int(W * 0.105)

    try:
        font = ImageFont.truetype(font_path, font_size)
    except Exception:
        font = ImageFont.load_default()

    words = headline.upper().split()
    lines = []
    current_line = ""

    # AUTOMATIC WORD WRAPPING
    for word in words:

        test = (current_line + " " + word).strip()
        box = draw.textbbox((0, 0), test, font=font)

        if box[2] - box[0] <= max_width:
            current_line = test
        else:
            if current_line:
                lines.append(current_line)
            current_line = word

    if current_line:
        lines.append(current_line)

    lines = lines[:3]

    # REDUCE FONT TO FIT
    while font_size > 24:

        try:
            font = ImageFont.truetype(font_path, font_size)
        except Exception:
            break

        line_boxes = [
            draw.textbbox((0, 0), line, font=font)
            for line in lines
        ]

        line_widths = [
            box[2] - box[0] for box in line_boxes
        ]

        line_height = int(font_size * 1.2)
        total_height = len(lines) * line_height

        if (
            max(line_widths, default=0) <= max_width
            and total_height <= max_height
        ):
            break

        font_size -= 3

    # CREATE TRANSPARENT TEXT MASK
    mask = Image.new("L", (W, H), 0)
    mask_draw = ImageDraw.Draw(mask)

    line_height = int(font_size * 1.2)

    total_height = len(lines) * line_height

    x = int(W * 0.045)
    y = (H - total_height) // 2

    # DARK SHADOW AND STRONG OUTLINE
    for index, line in enumerate(lines):

        text_y = y + index * line_height

        mask_draw.text(
            (x, text_y),
            line,
            font=font,
            fill=255
        )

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

    # VIBRANT MULTICOLOR GRADIENT
    gradient = Image.new("RGB", (W, H))
    pixels = gradient.load()

    colors = [
        (255, 224, 75),   # Golden yellow
        (255, 135, 35),   # Orange
        (255, 65, 125),   # Pink
        (110, 220, 255)   # Cyan
    ]

    for px in range(W):
        position = px / max(1, W - 1)
        segment = position * (len(colors) - 1)

        index = min(int(segment), len(colors) - 2)
        blend = segment - index

        c1 = colors[index]
        c2 = colors[index + 1]

        color = tuple(
            int(c1[i] * (1 - blend) + c2[i] * blend)
            for i in range(3)
        )

        for py in range(H):
            pixels[px, py] = color

    # APPLY COLOR ONLY INSIDE TEXT
    image.paste(gradient, (0, 0), mask)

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

    framing_options = {
        "Cinematic Medium Shot (Head and Upper Body)":
            "Medium shot showing complete head, shoulders and upper body.",
        "Full Body Shot":
            "Complete character visible from head to feet.",
        "Close-up Portrait":
            "Close-up portrait with the complete head, hair, face and chin visible.",
        "Wide Cinematic Action Shot":
            "Wide cinematic action shot showing the character and surrounding environment."
    }

    selected_framing = framing_options.get(
        composition,
        "Medium shot showing complete head and upper body."
    )

    title_text = str(movie_title).strip()[:100]
    story_text = str(story).strip()
    character_text = str(characters).strip()

    # FIXED INSTRUCTIONS: NEVER CUT THESE OFF
    prompt_start = f"""
Create a premium photorealistic live-action Hollywood YouTube thumbnail.

MOVIE: {title_text}
GENRE: {genre}
VISUAL STYLE: {style}

STORY MOMENT:
"""

    prompt_middle = """

MAIN CHARACTER APPEARANCE:
"""

    prompt_end = f"""

CAMERA AND COMPOSITION:
16:9 landscape composition.
{selected_framing}
Place the main character on the RIGHT third of the image.
Keep the LEFT third dark, clean and free for a separately added headline.
Keep the complete head, hair, forehead, face and chin inside the frame.
Leave visible space above the character's head.
Do not crop important body parts.

ACTION:
Show one dramatic and visually powerful moment directly from the supplied story.
The character's pose, movement and expression must match that story.
Do not invent unrelated actions or random poses.

VISUAL QUALITY:
Photorealistic live-action cinematography, realistic human anatomy,
natural skin texture, detailed clothing, dramatic cinematic lighting,
professional Hollywood color grading, strong visual depth.

STRICT NO-TEXT RULE:
Absolutely NO TEXT, NO LETTERS, NO WORDS, NO TITLES,
NO CAPTIONS, NO TYPOGRAPHY, NO CREDITS,
NO WATERMARKS AND NO LOGOS.
Do not write the movie title anywhere in the artwork.

Avoid duplicated characters, distorted faces, extra limbs,
cropped heads, cartoon and illustration styles.
"""

    # Calculate available space without cutting fixed instructions.
    available = (
        2000
        - len(prompt_start)
        - len(prompt_middle)
        - len(prompt_end)
    )

    available = max(0, available)

    # Allocate available space between story and character details.
    story_limit = min(
        len(story_text),
        available // 2
    )

    character_limit = min(
        len(character_text),
        available - story_limit
    )

    # Use any remaining space for the story.
    remaining = available - story_limit - character_limit

    extra_story = min(
        remaining,
        len(story_text) - story_limit
    )

    story_limit += extra_story
    remaining -= extra_story

    # Use any remaining space for character details.
    character_limit += min(
        remaining,
        len(character_text) - character_limit
    )

    prompt = (
        prompt_start
        + story_text[:story_limit]
        + prompt_middle
        + character_text[:character_limit]
        + prompt_end
    )

    # Final Cloudflare API length protection.
    if len(prompt) > 2000:
        raise ValueError("Thumbnail prompt exceeded the safe length limit.")

    return prompt.strip()
    
        
        
    


# ==========================================
# GENERATE BUTTON
# ==========================================

 
if st.button(
    "✨ GENERATE CINEMATIC THUMBNAIL",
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

                image = Image.open(
                    io.BytesIO(image_bytes)
                ).convert("RGB")

                # CREATE 16:9 CANVAS WITHOUT CROPPING CHARACTER
                original = image.copy()

                # Background fills the complete thumbnail.
                background = ImageOps.fit(
                    original,
                    (1280, 720),
                    method=Image.Resampling.LANCZOS
                )

                # Resize original artwork without cutting off
                # the character's head or body.
                foreground = original.copy()
                foreground.thumbnail(
                    (1280, 720),
                    Image.Resampling.LANCZOS
                )

                # Center complete artwork over the background.
                x = (1280 - foreground.width) // 2
                y = (720 - foreground.height) // 2

                background.paste(
                    foreground,
                    (x, y)
                )

                image = background.convert("RGB")

                # ADD OPTIONAL HEADLINE
                image = add_headline(image, headline)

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


# DISPLAY GENERATED THUMBNAIL
if st.session_state.get("thumbnail_image"):

    st.markdown("### 🎬 YOUR GENERATED THUMBNAIL")

    st.image(
        st.session_state.thumbnail_image,
        use_container_width=True
    )

    st.download_button(
        "⬇️ DOWNLOAD THUMBNAIL",
        data=st.session_state.thumbnail_image,
        file_name="cinematic_movie_thumbnail.png",
        mime="image/png",
        key="download_cinematic_thumbnail"
                )
    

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
