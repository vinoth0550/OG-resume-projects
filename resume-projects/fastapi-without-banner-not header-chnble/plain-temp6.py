

# plain-temp6.py

from fastapi import FastAPI, Form, HTTPException, File, UploadFile
from fastapi.responses import FileResponse
from starlette.background import BackgroundTask # Import BackgroundTask
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
import os, tempfile, uuid, re, shutil
import language_tool_python
from reportlab.lib.utils import ImageReader
from typing import Optional

app = FastAPI(title="Resume PDF Generator")

# FONT SETUP 

FONTS_DIR = r"C:\Windows\Fonts" # Ensure this path is correct for your environment
FONT_MAP = {
    "Helvetica": "arial.ttf",
    "Helvetica-Bold": "arialbd.ttf",
}

def register_all_fonts():
    for font_name, file_name in FONT_MAP.items():
        font_path = os.path.join(FONTS_DIR, file_name)
        if os.path.exists(font_path):
            pdfmetrics.registerFont(TTFont(font_name, font_path))
        else:
            print(f"Warning: Font file not found: {font_path}") # Added warning for debugging missing fonts

register_all_fonts()

# TEMPLATE SETTINGS

TEMPLATES = {
    "plain resume":{
        "primary": colors.HexColor("#2E2E2E"),
        "secondary": colors.HexColor("#4F4F4F"),
        "text": colors.black,
        "font_name": "Helvetica",
        "font_name_bold": "Helvetica-Bold",
        "font_sizes": {"title": 20, "header": 13, "body": 11},
        "spacing": {"section": 14, "paragraph": 5}
    }
}

# Validation functions

EMAIL_REGEX = r'^[\w\.-]+@[\w\.-]+\.\w+$'
def is_valid_email(email): return re.match(EMAIL_REGEX, email) is not None



def is_valid_email(email: str) -> bool:
    return re.match(EMAIL_REGEX, email or "") is not None

def is_valid_phone(phone: str) -> bool:
    phone = (phone or "").strip()
    
    # Allow only digits, spaces, hyphens, and an optional +

    if not re.match(r'^\+?[\d\s-]+$', phone):
        return False
    
    # Remove non-digit characters

    digits_only = re.sub(r'\D', '', phone)
    
    # Require 10–15 digits
    
    return 10 <= len(digits_only) <= 15

# TEXT WRAPPING

def wrap_text_dynamic(c, text, font_name, font_size, max_width):
    c.setFont(font_name, font_size)
    lines = []
    for paragraph in text.split("\n"):
        if not paragraph.strip():
            lines.append("")
            continue
        words = paragraph.split(" ")
        line = ""
        for word in words:
            if c.stringWidth((line + " " + word).strip(), font_name, font_size) <= max_width:
                line = (line + " " + word).strip()
            else:
                lines.append(line)
                line = word
        if line:
            lines.append(line)
    return lines

# PAGE HANDLING LOGIC

def ensure_space(c, y, needed, height, margin):
    """If not enough vertical space remains, start a new page"""
    if y - needed < margin:
        c.showPage()
        register_all_fonts()  
        return height - margin 
    return y

# DRAW RESUME

def draw_resume(c, style, data, banner_path: Optional[str] = None):
    width, height = A4
    margin = 50 # Standard margin for text content

    font_name = style["font_name"]
    font_bold = style["font_name_bold"]

    title_size = style["font_sizes"]["title"]
    header_size = style["font_sizes"]["header"]
    body_size = style["font_sizes"]["body"]
    section_gap = style["spacing"]["section"]
    paragraph_gap = style["spacing"]["paragraph"]

    # Banner Drawing Logic

    banner_drawn_height = 0
    if banner_path:
        try:
            img = ImageReader(banner_path)
            iw, ih = img.getSize()

            max_h = 180  # Maximum height for the banner  
            
            # Calculate scaled dimensions to fit width, while respecting max_h

            scaled_w = width
            scaled_h = ih * (scaled_w / iw)

            if scaled_h > max_h:

                # If scaling to full width makes it too tall, scale to max_h instead

                scaled_h = max_h
                scaled_w = iw * (scaled_h / ih)
                x = (width - scaled_w) / 2.0 
            else:
      
                x = 0

            # Y coordinate for the bottom of the banner (top of page is 'height')

            y_banner_bottom = height - scaled_h
            c.drawImage(img, x, y_banner_bottom, width=scaled_w, height=scaled_h, mask='auto')
            banner_drawn_height = scaled_h
            print(f"Banner drawn with height: {banner_drawn_height} at y: {y_banner_bottom}") # Debug print
        except Exception as e:
            print(f"Error drawing banner: {e}") # Log banner drawing errors
            banner_drawn_height = 0

   

    # Initialize 'y' for main text content AFTER banner is considered

    if banner_drawn_height > 0:

        # Start text below the banner, with a section_gap as separator

        y = height - banner_drawn_height - section_gap

        # Ensure that even with a tiny banner, text doesn't start above the normal top margin

        # y = min(y, height - margin)

        y = height - banner_drawn_height - section_gap - body_size - paragraph_gap
        y = min(y, height - margin)
    else:

        # No banner, so start from the normal top margin

        y = height - margin

    #  End y Initialization 


    # Name

    c.setFont(font_bold, title_size)
    c.setFillColor(style["primary"])
    c.drawCentredString(width / 2, y, data["full_name"].upper())
    y -= title_size + 8

    # Job Role

    if data["job_role"]:
        c.setFont(font_name, header_size)
        c.setFillColor(style["secondary"])
        c.drawCentredString(width / 2, y, data["job_role"])
        y -= header_size + 15

    # Contact Info

    c.setFont(font_name, body_size)
    c.setFillColor(style["text"])
    contact_line = f"{data['phone']}  |  {data['email']}"
    c.drawCentredString(width / 2, y, contact_line)
    y -= body_size + (section_gap * 2)

    # Sections

    sections = [
        ("Profile Summary", data["profile_summary"]),
        ("Work Experience", data["work_experience"]),
        ("Education", data["education"]),
        ("Skills", data["skills"]),
        ("Languages", data["languages"]),
        ("Certifications", data["certifications"]),
        ("Awards", data["awards"]),
        ("Interests", data["interests"])
    ]

    for title, content in sections:
        if not content:
            continue

        # Header

        c.setFont(font_bold, header_size)
        c.setFillColor(style["primary"])
        needed_height = header_size + paragraph_gap
        y = ensure_space(c, y, needed_height, height, margin) # Update y with returned value
        c.drawString(margin, y, title.upper())
        y -= header_size + (paragraph_gap * 2)

        # Body text

        c.setFont(font_name, body_size)
        c.setFillColor(style["text"])
        lines = wrap_text_dynamic(c, content, font_name, body_size, width - 2 * margin)
        for line in lines:
            needed_height = body_size + paragraph_gap
            y = ensure_space(c, y, needed_height, height, margin) # Update y with returned value
            c.drawString(margin, y, line)
            y -= body_size + paragraph_gap

        y -= section_gap

# Grammar tool

tool = language_tool_python.LanguageTool('en-US')

def auto_correct_text(text: str, skip_fields=()):
    if not text:
        return text

    if text in skip_fields:
        return text
    try:
        matches = tool.check(text)
        corrected = language_tool_python.utils.correct(text, matches)

        # Attempt to capitalize first letter after punctuation, if it's lowercase

        corrected = re.sub(r'([.!?]\s*)([a-z])', lambda m: m.group(1) + m.group(2).upper(), corrected)
        return corrected
    except Exception as e:
        print(f"Error during auto-correction: {e}") # Log correction errors
        return text

# API ENDPOINT

@app.post("/plain-resume")
async def generate_resume(
    full_name: str = Form(...),
    job_role: str = Form(""),
    email: str = Form(...),
    phone: str = Form(...), 
    profile_summary: str = Form(""),
    work_experience: str = Form(""),
    education: str = Form(""),
    skills: str = Form(""),
    languages: str = Form(""),
    certifications: str = Form(""),
    awards: str = Form(""),
    interests: str = Form(""),
    banner: Optional[UploadFile] = File(None)
):
    
    # Validation

    if not full_name.strip() or not email.strip() or not phone.strip():
        raise HTTPException(status_code=400, detail="Name, Email and Phone are required")
    if not is_valid_email(email):
        raise HTTPException(status_code=400, detail="Invalid email format")
    
    # Updated phone validation regex to allow spaces/dashes, then check length for 10 digits

    phone_cleaned = re.sub(r'[\s-]+', '', phone)
    if not phone_cleaned.isdigit() or len(phone_cleaned) != 10:
        raise HTTPException(status_code=400, detail="Invalid phone number format. Please enter a 10-digit number.")

    # Auto-correct longer fields

    profile_summary = auto_correct_text(profile_summary)
    education = auto_correct_text(education)
    skills = auto_correct_text(skills)
    work_experience = auto_correct_text(work_experience)
    certifications = auto_correct_text(certifications)
    interests = auto_correct_text(interests)
    languages = auto_correct_text(languages)

    data = {
        "full_name": full_name,
        "job_role": job_role,
        "email": email,
        "phone": phone,
        "profile_summary": profile_summary,
        "work_experience": work_experience,
        "education": education,
        "skills": skills,
        "languages": languages,
        "certifications": certifications,
        "awards": awards,
        "interests": interests,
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
        style = TEMPLATES['plain resume']
        draw_resume(c, style, data, banner_path=banner_path)
        c.save()
    except HTTPException:

  
        shutil.rmtree(temp_dir, ignore_errors=True)
        raise
    except Exception as e:
        # For any other PDF generation error, clean up
        shutil.rmtree(temp_dir, ignore_errors=True)
        print(f"PDF generation failed unexpectedly: {e}") # Debug print for general errors
        raise HTTPException(status_code=500, detail=f"PDF generation failed: {e}")

    # Corrected cleanup: Use BackgroundTask to delete the directory AFTER the response is sent.
    return FileResponse(
        path=file_path,
        filename=file_name,
        media_type='application/pdf',
        background=BackgroundTask(shutil.rmtree, temp_dir, ignore_errors=True)
    )

