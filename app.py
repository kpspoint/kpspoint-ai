import base64
import io
import os
from typing import Optional

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
import google.generativeai as genai
from PIL import Image
from pydantic import BaseModel, EmailStr
import qrcode
import replicate
from supabase import Client, create_client

app = FastAPI(title="kpspoint AI API", version="1.0.0")

# Frontend-ൽ നിന്ന് API വിളിക്കാൻ CORS അനുവദിക്കുന്നു
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # പ്രൊഡക്ഷനിൽ നിങ്ങളുടെ വെബ്‌സൈറ്റ് ഡൊമെയ്ൻ മാത്രം നൽകാം
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- Environment Variables ---
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
REPLICATE_API_TOKEN = os.getenv("REPLICATE_API_TOKEN")
SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_KEY")
GEMINI_MODEL_NAME = os.getenv("GEMINI_MODEL_NAME", "gemini-2.5-flash")

if GEMINI_API_KEY:
    genai.configure(api_key=GEMINI_API_KEY)

if REPLICATE_API_TOKEN:
    os.environ["REPLICATE_API_TOKEN"] = REPLICATE_API_TOKEN


# --- Request Models ---
class CreditRequest(BaseModel):
    email: EmailStr


class ImageGenerateRequest(BaseModel):
    email: EmailStr
    prompt: str


class VideoGenerateRequest(BaseModel):
    email: EmailStr
    prompt: str


# --- Helper Functions ---
def get_supabase() -> Client:
    if not SUPABASE_URL or not SUPABASE_KEY:
        raise HTTPException(
            status_code=500, detail="Supabase environment variables are missing"
        )
    return create_client(SUPABASE_URL, SUPABASE_KEY)


def get_user_credits(email: str) -> int:
    db = get_supabase()
    try:
        response = db.table("users").select("credits").eq("email", email).execute()
        if response.data:
            return int(response.data[0]["credits"])
        db.table("users").insert({"email": email, "credits": 10}).execute()
        return 10
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Database Error: {e}")


def deduct_credits(email: str, amount: int) -> int:
    db = get_supabase()
    current_credits = get_user_credits(email)
    if current_credits < amount:
        raise HTTPException(status_code=402, detail="Insufficient credits")
    new_credits = current_credits - amount
    db.table("users").update({"credits": new_credits}).eq("email", email).execute()
    return new_credits


def extract_media_url(output) -> str:
    item = output[0] if isinstance(output, (list, tuple)) else output
    url = getattr(item, "url", None)
    if callable(url):
        url = url()
    return str(url) if url else str(item)


def generate_upi_qr_base64() -> str:
    upi_id = "shoukathali.kalathingalpalliyali@federal"
    payee_name = "KPSPOINT"
    amount = "100"
    note = "10 Credits"
    upi_link = f"upi://pay?pa={upi_id}&pn={payee_name}&am={amount}&cu=INR&tn={note}"
    qr = qrcode.QRCode(version=1, box_size=10, border=2)
    qr.add_data(upi_link)
    qr.make(fit=True)
    img = qr.make_image(fill_color="black", back_color="white")
    buffer = io.BytesIO()
    img.save(buffer, format="PNG")
    buffer.seek(0)
    return base64.b64encode(buffer.read()).decode("utf-8")


# --- Endpoints ---
@app.get("/")
def health_check():
    return {"status": "ok", "service": "kpspoint-ai-api"}


@app.post("/credits")
def check_credits(req: CreditRequest):
    credits = get_user_credits(req.email)
    return {
        "email": req.email,
        "credits": credits,
        "recharge": {
            "price_inr": 100,
            "credits_added": 10,
            "upi_id": "shoukathali.kalathingalpalliyali@federal",
            "paypal_url": "https://paypal.me/kpyard",
            "whatsapp": "+91 88487 03120",
            "qr_base64_png": generate_upi_qr_base64(),
        },
    }


@app.post("/chat")
async def chat_endpoint(
    prompt: str = Form(...),
    email: Optional[str] = Form(None),
    file: Optional[UploadFile] = File(None),
):
    if not GEMINI_API_KEY:
        raise HTTPException(status_code=500, detail="GEMINI_API_KEY is missing")

    if email:
        current = get_user_credits(email)
        if current < 1:
            raise HTTPException(status_code=402, detail="No credits left")

    try:
        model = genai.GenerativeModel(GEMINI_MODEL_NAME)
        content = [prompt]
        if file:
            raw_bytes = await file.read()
            img = Image.open(io.BytesIO(raw_bytes))
            content.insert(0, img)

        response = model.generate_content(content)
        remaining = deduct_credits(email, 1) if email else None
        return {"reply": response.text, "remaining_credits": remaining}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Chat Error: {e}")


@app.post("/generate-image")
def generate_image(req: ImageGenerateRequest):
    if not REPLICATE_API_TOKEN:
        raise HTTPException(
            status_code=500, detail="REPLICATE_API_TOKEN is missing"
        )

    if get_user_credits(req.email) < 1:
        raise HTTPException(status_code=402, detail="Insufficient credits (1 required)")

    try:
        output = replicate.run(
            "stability-ai/sdxl:39ed52f2a78e934b3ba6e2a89f5b1c712de7dfea535525255b1aa35c5565e08b",
            input={"prompt": req.prompt},
        )
        remaining = deduct_credits(req.email, 1)
        image_url = extract_media_url(output)
        return {"image_url": image_url, "remaining_credits": remaining}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Image Generation Error: {e}")


@app.post("/generate-video")
def generate_video(req: VideoGenerateRequest):
    if not REPLICATE_API_TOKEN:
        raise HTTPException(
            status_code=500, detail="REPLICATE_API_TOKEN is missing"
        )

    if get_user_credits(req.email) < 5:
        raise HTTPException(status_code=402, detail="Insufficient credits (5 required)")

    try:
        output = replicate.run(
            "anotherjesse/zeroscope-v2-xl:9f747673945c62801b13b84701c783929c0ee784e4748ec062204894dda1a351",
            input={"prompt": req.prompt},
        )
        remaining = deduct_credits(req.email, 5)
        video_url = extract_media_url(output)
        return {"video_url": video_url, "remaining_credits": remaining}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Video Generation Error: {e}")
