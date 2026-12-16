
import base64
import io
import os
import json
import asyncio
import httpx

from typing import Optional

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from google import genai
from PIL import Image
from pydantic import BaseModel, EmailStr
import qrcode
import replicate
from supabase import Client, create_client


# CREATE FASTAPI APP
app = FastAPI(title="kpspoint AI API", version="1.0.0")


# CORS CONFIGURATION
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "https://ai.kpspoint.com",
        "http://localhost:3000",
    ],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


# API KEYS
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
REPLICATE_API_TOKEN = os.getenv("REPLICATE_API_TOKEN")
KIE_API_KEY = os.getenv("KIE_API_KEY")

SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_KEY")

GEMINI_MODEL_NAME = os.getenv(
    "GEMINI_MODEL_NAME",
    "gemini-2.5-flash"
)


if REPLICATE_API_TOKEN:
    os.environ["REPLICATE_API_TOKEN"] = REPLICATE_API_TOKEN


# REQUEST MODELS

class CreditRequest(BaseModel):
    email: EmailStr


class ImageGenerateRequest(BaseModel):
    email: EmailStr
    prompt: str


class VideoGenerateRequest(BaseModel):
    email: EmailStr
    prompt: str


class NanoBananaRequest(BaseModel):
    email: EmailStr
    prompt: str
    resolution: str = "1K"
    aspect_ratio: str = "1:1"
    background: str = "auto"
    class ConversationCreateRequest(BaseModel):
    email: EmailStr
    title: Optional[str] = "New Chat"


class MemoryUpdateRequest(BaseModel):
    email: EmailStr
    memory_text: str


# GEMINI CLIENT

def get_gemini_client() -> genai.Client:
    if not GEMINI_API_KEY:
        raise HTTPException(
            status_code=500,
            detail="GEMINI_API_KEY is missing"
        )

    return genai.Client(api_key=GEMINI_API_KEY)


# SUPABASE CLIENT

def get_supabase() -> Client:
    if not SUPABASE_URL or not SUPABASE_KEY:
        raise HTTPException(
            status_code=500,
            detail="Supabase environment variables are missing"
        )

    return create_client(SUPABASE_URL, SUPABASE_KEY)


# USER CREDITS

def get_user_credits(email: str) -> int:
    db = get_supabase()

    try:
        response = (
            db.table("users")
            .select("credits")
            .eq("email", email)
            .execute()
        )

        if response.data:
            return int(response.data[0]["credits"])

        db.table("users").insert({
            "email": email,
            "credits": 10
        }).execute()

        return 10

    except HTTPException:
        raise

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Database Error: {e}"
        )


def deduct_credits(email: str, amount: int) -> int:
    db = get_supabase()

    current_credits = get_user_credits(email)

    if current_credits < amount:
        raise HTTPException(
            status_code=402,
            detail="Insufficient credits"
        )

    new_credits = current_credits - amount

    db.table("users").update({
        "credits": new_credits
    }).eq("email", email).execute()

    return new_credits


# MEDIA URL HELPER

def extract_media_url(output) -> str:
    item = output[0] if isinstance(output, (list, tuple)) else output

    url = getattr(item, "url", None)

    if callable(url):
        url = url()

    return str(url) if url else str(item)


# UPI QR

def generate_upi_qr_base64() -> str:
    upi_id = "shoukathali.kalathingalpalliyali@federal"
    payee_name = "KPSPOINT"
    amount = "100"
    note = "10 Credits"

    upi_link = (
        f"upi://pay?pa={upi_id}"
        f"&pn={payee_name}"
        f"&am={amount}"
        f"&cu=INR"
        f"&tn={note}"
    )

    qr = qrcode.QRCode(
        version=1,
        box_size=10,
        border=2
    )

    qr.add_data(upi_link)
    qr.make(fit=True)

    img = qr.make_image(
        fill_color="black",
        back_color="white"
    )

    buffer = io.BytesIO()
    img.save(buffer, format="PNG")
    buffer.seek(0)

    return base64.b64encode(
        buffer.read()
    ).decode("utf-8")


# HEALTH CHECK

@app.get("/")
def health_check():
    return {
        "status": "ok",
        "service": "kpspoint-ai-api"
    }


# CREDITS API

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
            "qr_base64_png": generate_upi_qr_base64()
        }
    }


# GEMINI CHAT API

@app.post("/chat")
async def chat_endpoint(
    prompt: str = Form(...),
    email: Optional[str] = Form(None),
    file: Optional[UploadFile] = File(None)
):
    client = get_gemini_client()

    if email:
        current = get_user_credits(email)

        if current < 1:
            raise HTTPException(
                status_code=402,
                detail="No credits left"
            )

    try:
        contents = [prompt]

        if file:
            raw_bytes = await file.read()
            img = Image.open(io.BytesIO(raw_bytes))
            contents.insert(0, img)

        response = client.models.generate_content(
            model=GEMINI_MODEL_NAME,
            contents=contents
        )

        remaining = (
            deduct_credits(email, 1)
            if email else None
        )

        return {
            "reply": response.text,
            "remaining_credits": remaining
        }

    except HTTPException:
        raise

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Chat Error: {e}"
        )


# REPLICATE IMAGE GENERATION

@app.post("/generate-image")
def generate_image(req: ImageGenerateRequest):

    if not REPLICATE_API_TOKEN:
        raise HTTPException(
            status_code=500,
            detail="REPLICATE_API_TOKEN is missing"
        )

    if get_user_credits(req.email) < 1:
        raise HTTPException(
            status_code=402,
            detail="Insufficient credits (1 required)"
        )

    try:
        output = replicate.run(
            "stability-ai/sdxl:39ed52f2a78e934b3ba6e2a89f5b1c712de7dfea535525255b1aa35c5565e08b",
            input={
                "prompt": req.prompt
            }
        )

        image_url = extract_media_url(output)
        remaining = deduct_credits(req.email, 1)

        return {
            "image_url": image_url,
            "remaining_credits": remaining
        }

    except HTTPException:
        raise

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Image Generation Error: {e}"
        )


# KIE AI - NANO BANANA 3 IMAGE GENERATION

@app.post("/generate-image-kie")
async def generate_image_kie(req: NanoBananaRequest):

    if not KIE_API_KEY:
        raise HTTPException(
            status_code=500,
            detail="KIE_API_KEY is missing"
        )

    if get_user_credits(req.email) < 1:
        raise HTTPException(
            status_code=402,
            detail="Insufficient credits"
        )

    if req.resolution not in ["1K", "2K", "4K", "8K"]:
        raise HTTPException(
            status_code=400,
            detail="Invalid resolution"
        )

    if req.background not in ["auto", "transparent", "opaque"]:
        raise HTTPException(
            status_code=400,
            detail="Invalid background"
        )

    allowed_ratios = [
        "auto",
        "1:1",
        "2:3",
        "3:2",
        "1:4",
        "4:1",
        "3:4",
        "4:3",
        "4:5",
        "5:4",
        "1:8",
        "8:1",
        "9:16",
        "16:9",
        "21:9"
    ]

    if req.aspect_ratio not in allowed_ratios:
        raise HTTPException(
            status_code=400,
            detail="Invalid aspect ratio"
        )

    headers = {
        "Authorization": f"Bearer {KIE_API_KEY}",
        "Content-Type": "application/json"
    }

    payload = {
        "model": "nano-banana-3",
        "input": {
            "prompt": req.prompt,
            "aspect_ratio": req.aspect_ratio,
            "resolution": req.resolution,
            "background": req.background
        }
    }

    try:
        async with httpx.AsyncClient(timeout=60.0) as client:

            # CREATE TASK

            create_response = await client.post(
                "https://api.kie.ai/api/v1/jobs/createTask",
                headers=headers,
                json=payload
            )

            create_data = create_response.json()

            if (
                create_response.status_code != 200
                or create_data.get("code") != 200
            ):
                raise HTTPException(
                    status_code=502,
                    detail=f"Kie API Error: {create_data}"
                )

            task_id = create_data.get(
                "data", {}
            ).get("taskId")

            if not task_id:
                raise HTTPException(
                    status_code=502,
                    detail="Kie API did not return task ID"
                )

            # CHECK TASK STATUS

            for attempt in range(60):

                await asyncio.sleep(3)

                status_response = await client.get(
                    "https://api.kie.ai/api/v1/jobs/recordInfo",
                    headers=headers,
                    params={
                        "taskId": task_id
                    }
                )

                status_data = status_response.json()

                if status_data.get("code") != 200:
                    raise HTTPException(
                        status_code=502,
                        detail=f"Kie status error: {status_data}"
                    )

                task_data = status_data.get("data", {})
                state = task_data.get("state")

                # SUCCESS

                if state == "success":

                    result_json = task_data.get(
                        "resultJson", {}
                    )

                    if isinstance(result_json, str):
                        result_json = json.loads(result_json)

                    image_urls = result_json.get(
                        "resultUrls", []
                    )

                    if not image_urls:
                        raise HTTPException(
                            status_code=502,
                            detail="No image URL returned"
                        )

                    remaining = deduct_credits(
                        req.email,
                        1
                    )

                    return {
                        "success": True,
                        "model": "nano-banana-3",
                        "image_url": image_urls[0],
                        "remaining_credits": remaining
                    }

                # FAILED

                if state == "fail":
                    raise HTTPException(
                        status_code=502,
                        detail=f"Image generation failed: {task_data}"
                    )

            raise HTTPException(
                status_code=504,
                detail=(
                    "Image generation timed out. "
                    "Check task status before retrying."
                )
            )

    except HTTPException:
        raise

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Nano Banana Error: {str(e)}"
        )


# REPLICATE VIDEO GENERATION

@app.post("/generate-video")
def generate_video(req: VideoGenerateRequest):

    if not REPLICATE_API_TOKEN:
        raise HTTPException(
            status_code=500,
            detail="REPLICATE_API_TOKEN is missing"
        )

    if get_user_credits(req.email) < 5:
        raise HTTPException(
            status_code=402,
            detail="Insufficient credits (5 required)"
        )

    try:
        output = replicate.run(
            "anotherjesse/zeroscope-v2-xl:9f747673945c62801b13b84701c783929c0ee784e4748ec062204894dda1a351",
            input={
                "prompt": req.prompt
            }
        )

        video_url = extract_media_url(output)
        remaining = deduct_credits(req.email, 5)

        return {
            "video_url": video_url,
            "remaining_credits": remaining
        }

    except HTTPException:
        raise

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Video Generation Error: {e}"
        )
