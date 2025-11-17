


# Refined_Garamond-temp-5.py


from reportlab.lib.utils import ImageReader

from typing import Optional
from reportlab.lib.utils import ImageReader

from fastapi import FastAPI, Form, File, UploadFile, HTTPException, Request
from fastapi.responses import HTMLResponse, FileResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
import re, os, tempfile, uuid, shutil
import language_tool_python

app = FastAPI(title="Resume Builder API")

# Allow local browser access from any origin for testing

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Font detection & register

FONTS_DIR = r"C:\Windows\Fonts"

FONT_MAP ={
    "Arial": "arial.ttf",
    "Arial-Bold": "arialbd.ttf",
    "Calibri": "calibri.ttf",
    "Calibri-Bold": "calibrib.ttf",
    "Times-Roman": "times.ttf",
    "Times-Bold": "timesbd.ttf",
    "Cambria": "cambria.ttf",
    "Cambria-Bold": "cambriab.ttf",
    "Garamond": "garamond.ttf",
    "Garamond-Bold": "garamond-bold.ttf",
    "Georgia": "georgia.ttf",
    "Georgia-Bold": "georgiab.ttf",
    "Tahoma": "tahoma.ttf",
    "Tahoma-Bold": "tahomabd.ttf",
    "Verdana": "verdana.ttf",
    "Verdana-Bold": "verdanab.ttf",
    "TrebuchetMS": "trebuc.ttf",
    "TrebuchetMS-Bold": "trebucbd.ttf"
}

def register_all_fonts():
    for font_name, file_name in FONT_MAP.items():
        font_path = os.path.join(FONTS_DIR, file_name)
        if not os.path.exists(font_path):
            continue
        try:
            pdfmetrics.registerFont(TTFont(font_name, font_path))
        except Exception:
         
            pass

register_all_fonts()


# Templates definition

TEMPLATES ={

    "Refined Garamond": {
        "primary": colors.HexColor("#2E2E2E"),
        "secondary": colors.HexColor("#4F4F4F"),
        "text": colors.black,
        "sidebar_bg": colors.HexColor("#FDFDFD"),
        "sidebar_width": 0.25,  # 25
        "font_name": "Garamond",
        "font_name_bold": "Garamond-Bold",
        "font_sizes": {"title": 20, "header": 13, "body": 11},
        "spacing": {"section": 12, "paragraph": 4}
    },
  
    }

# validation & text wrapping

EMAIL_REGEX = r'^[\w\.-]+@[\w\.-]+\.\w+$'

def is_valid_email(email: str) -> bool:
    return re.match(EMAIL_REGEX, email or "") is not None

def is_valid_phone(phone: str) -> bool:

    # Accepts 10 digit numeric

    phone = (phone or "").strip()
    return phone.isdigit() and len(phone) == 10







def wrap_text_dynamic(c, text, font_name, font_size, max_width):
    c.setFont(font_name, font_size)
    lines = []
    for paragraph in (text or "").split("\n"):
        if not paragraph.strip():
            lines.append("")
            continue

        words = paragraph.split(" ")
        line = ""
        for word in words:
            test_line = (line + " " + word).strip()
            if c.stringWidth(test_line, font_name, font_size) <= max_width:
                line = test_line
            else:
                # Force break for long unbreakable words (like email addresses)
                if c.stringWidth(word, font_name, font_size) > max_width:
                    subword = ""
                    for ch in word:
                        if c.stringWidth(subword + ch, font_name, font_size) <= max_width:
                            subword += ch
                        else:
                            if subword:
                                lines.append(subword)
                            subword = ch
                    if subword:
                        line = subword
                    else:
                        line = ""
                else:
                    if line:
                        lines.append(line)
                    line = word
        if line:
            lines.append(line)
    return lines




# PDF generation functions


def draw_resume(c, style, data, banner_path: Optional[str] = None):
    width, height = A4
    margin = 40
    bottom_margin = 0
    sidebar_width = width * style["sidebar_width"]
    font_name = style["font_name"]
    font_name_bold = style["font_name_bold"]
    if font_name not in pdfmetrics.getRegisteredFontNames():
        font_name = "Helvetica"
    if font_name_bold not in pdfmetrics.getRegisteredFontNames():
        font_name_bold = "Helvetica-Bold"
    title_size = style["font_sizes"]["title"]
    header_size = style["font_sizes"]["header"]
    body_size = style["font_sizes"]["body"]
    section_gap = style["spacing"]["section"]
    paragraph_gap = style["spacing"]["paragraph"]

    def start_new_page():
        c.showPage()

        # For subsequent pages, no banner space — draw sidebar background full height

        c.setFillColor(style["sidebar_bg"])
        c.rect(0, 0, sidebar_width, height, fill=True, stroke=False)
        return height - margin - 0   ###




    def draw_content(y_position, sidebar_data, main_data, start_sidebar_idx=0, start_main_idx=0, start_sidebar_line=0, start_main_line=0):
        sx = margin / 2
        mx = sidebar_width + margin
        sidebar_y = y_position
        main_y = y_position
        max_content_height = y_position - bottom_margin

        # Draw title only on the first page

        if start_sidebar_idx == 0 and start_main_idx == 0:
            c.setFont(font_name_bold, title_size)
            c.setFillColor(style["primary"])
            c.drawString(mx, main_y, (data.get("full_name") or "").upper())
            main_y -= title_size + section_gap

        sidebar_idx = start_sidebar_idx
        main_idx = start_main_idx
        sidebar_line = start_sidebar_line
        main_line = start_main_line
        sidebar_lines = {}
        main_lines = {}

        for i, section in enumerate(sidebar_data):
            if data.get(section):
                sidebar_lines[i] = wrap_text_dynamic(c, data[section], font_name, body_size, sidebar_width - sx - 10)
        for i, section in enumerate(main_data):
            if data.get(section):
                main_lines[i] = wrap_text_dynamic(c, data[section], font_name, body_size, width - sidebar_width - 2 * margin)


        while sidebar_idx < len(sidebar_data) or main_idx < len(main_data):
          drew_anything = False  # track if we wrote anything this cycle


        # Sidebar 

          if sidebar_idx < len(sidebar_data) and data.get(sidebar_data[sidebar_idx]):

    
            # If starting a new section

            if sidebar_line == 0:

                # Sidebar header
                # Check before drawing header

                if sidebar_y - (header_size + section_gap) <= bottom_margin:
                    break
                c.setFont(font_name_bold, header_size)
                c.setFillColor(style["primary"])
                c.drawString(sx, sidebar_y, sidebar_data[sidebar_idx].replace("*", "").upper())
                sidebar_y -= header_size + section_gap

            if sidebar_line < len(sidebar_lines.get(sidebar_idx, [])):

                # Check before drawing text

                if sidebar_y - (body_size + paragraph_gap) <= bottom_margin:
                    break
                c.setFont(font_name, body_size)
                c.setFillColor(style["text"])
                line = sidebar_lines[sidebar_idx][sidebar_line]
                c.drawString(sx, sidebar_y, line)
                sidebar_y -= body_size + paragraph_gap
                sidebar_line += 1
                drew_anything = True

                # Section finished

                if sidebar_line >= len(sidebar_lines.get(sidebar_idx, [])):
                    sidebar_line = 0
                    sidebar_idx += 1
                    if sidebar_idx < len(sidebar_data):
                        sidebar_y -= section_gap

        # Main column 

            if main_idx < len(main_data) and data.get(main_data[main_idx]):
               if main_line == 0:
                if main_y - (header_size + section_gap) <= bottom_margin:
                    break
                c.setFont(font_name_bold, header_size)
                c.setFillColor(style["primary"])
                c.drawString(mx, main_y, main_data[main_idx].upper())
                main_y -= header_size + section_gap

            if main_line < len(main_lines.get(main_idx, [])):
                if main_y - (body_size + paragraph_gap) <= bottom_margin:
                    break
                c.setFont(font_name, body_size)
                c.setFillColor(style["text"])
                line = main_lines[main_idx][main_line]
                c.drawString(mx, main_y, line)
                main_y -= body_size + paragraph_gap
                main_line += 1
                drew_anything = True

                if main_line >= len(main_lines.get(main_idx, [])):
                    main_line = 0
                    main_idx += 1
                    if main_idx < len(main_data):
                        main_y -= section_gap

        # If nothing was drawn, stop loop
            if not drew_anything:
               break
 
        # Track lowest Y position
        y_position = min(sidebar_y, main_y)
        return y_position, sidebar_idx, sidebar_line, main_idx, main_line



    # Draw sidebar background FIRST 

    width, height = A4
    c.setFillColor(style["sidebar_bg"])
    c.rect(0, 0, sidebar_width, height, fill=True, stroke=False)

    # Then draw the banner image on top

    y_position_top = height - margin
    banner_drawn_height = 0

    if banner_path:
        try:
            img = ImageReader(banner_path)
            iw, ih = img.getSize()

            # Scale to fit width with a max height (e.g., 180)
            max_h = 180
            scale_w = width / iw
            scaled_h = ih * scale_w

            if scaled_h <= max_h:
                scaled_w = width
                x = 0
                y = height - scaled_h  
            else:
                scaled_h = max_h
                scale_h = scaled_h / ih
                scaled_w = iw * scale_h
                x = (width - scaled_w) / 2.0
                y = height - scaled_h  

            # draw banner on top of sidebar
            c.drawImage(img, x, y, width=scaled_w, height=scaled_h, mask='auto')
            banner_drawn_height = scaled_h
        except Exception:
            banner_drawn_height = 0  # If image fails, fall back to no banner

    # Starting Y position (below banner if present)

    if banner_drawn_height > 0:
        y_position = height - banner_drawn_height - margin
    else:
        y_position = height - margin
        c.setFillColor(style["sidebar_bg"])

    if banner_drawn_height > 0:

        # Sidebar background should start below banner

        c.rect(0, 0, sidebar_width, y_position_top - banner_drawn_height, fill=True, stroke=False)
         
         # small gap after banner

        y_position = y_position_top - banner_drawn_height - 0
    else:
        c.rect(0, 0, sidebar_width, height, fill=True, stroke=False)
        y_position = height - margin

    sidebar_sections = ["email", "phone", "skills", "languages", "certifications"]
    main_sections = ["profile_summary", "work_experience", "education", "interests"]

    sidebar_idx = main_idx = sidebar_line = main_line = 0
    while sidebar_idx < len(sidebar_sections) or main_idx < len(main_sections):
        y_position, sidebar_idx, sidebar_line, main_idx, main_line = draw_content(
            y_position, sidebar_sections, main_sections, sidebar_idx, main_idx, sidebar_line, main_line
        )
        if sidebar_idx < len(sidebar_sections) or main_idx < len(main_sections):
            y_position = start_new_page()


# Grammar tool (server-side auto-correct)



tool = language_tool_python.LanguageTool('en-US')

def auto_correct_text(text: str, skip_fields=()):
    if not text:
        return text
    
    # Do not run correction on certain short fields

    if text in skip_fields:
        return text
    try:
        matches = tool.check(text)
        corrected = language_tool_python.utils.correct(text, matches)
        corrected = re.sub(r'([^\w\s]\s*)([a-z])', lambda m: m.group(1) + m.group(2).upper(), corrected)
        return corrected
    except Exception:
        return text



@app.post("/Refined_Garamond-temp-5")
async def generate(
    full_name: str = Form(...),
    email: str = Form(...),
    phone: str = Form(...),
    profile_summary: str = Form(""),
    education: str = Form(""),
    skills: str = Form(""),
    work_experience: str = Form(""),
    languages: str = Form(""),
    certifications: str = Form(""),
    interests: str = Form(""),
    banner: Optional[UploadFile] = File(None)
):
    
    # Validation
    
    if not full_name.strip() or not email.strip() or not phone.strip():
        raise HTTPException(status_code=400, detail="Name, Email and Phone are required")
    if not is_valid_email(email):
        raise HTTPException(status_code=400, detail="Invalid email format")
    if not is_valid_phone(phone):
        raise HTTPException(status_code=400, detail="Invalid phone. Must be 10 digits")

    # Auto-correct longer fields

    profile_summary = auto_correct_text(profile_summary)
    education = auto_correct_text(education)
    skills = auto_correct_text(skills)
    work_experience = auto_correct_text(work_experience)
    certifications = auto_correct_text(certifications)
    interests = auto_correct_text(interests)
    languages = auto_correct_text(languages)

    data = {
        'full_name': full_name.strip(),
        'email': email.strip(),
        'phone': phone.strip(),
        'profile_summary': profile_summary.strip(),
        'education': education.strip(),
        'skills': skills.strip(),
        'work_experience': work_experience.strip(),
        'languages': languages.strip(),
        'certifications': certifications.strip(),
        'interests': interests.strip()
    }

    # Create temp PDF (and optionally banner image)

    temp_dir = tempfile.mkdtemp()
    file_name = f"{re.sub(r'\\W+', '_', full_name)}_{uuid.uuid4().hex[:8]}.pdf"
    file_path = os.path.join(temp_dir, file_name)

    banner_path = None
    try:
        if banner and banner.filename:
            if banner.content_type not in ("image/png", "image/jpeg"):
                raise HTTPException(status_code=400, detail="Banner must be PNG or JPEG")
            # Save banner
            ext = ".png" if banner.content_type == "image/png" else ".jpg"
            banner_path = os.path.join(temp_dir, f"banner{ext}")
            with open(banner_path, "wb") as bf:
                bf.write(await banner.read())

        c = canvas.Canvas(file_path, pagesize=A4)
        style = TEMPLATES['Refined Garamond']
        draw_resume(c, style, data, banner_path=banner_path)
        c.save()
    except HTTPException:
        shutil.rmtree(temp_dir, ignore_errors=True)
        raise
    except Exception as e:
        shutil.rmtree(temp_dir, ignore_errors=True)
        raise HTTPException(status_code=500, detail=f"PDF generation failed: {e}")

    return FileResponse(path=file_path, filename=file_name, media_type='application/pdf')






