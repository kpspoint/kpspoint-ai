import asyncio
import base64
import hashlib
from datetime import datetime, timezone
from email.message import EmailMessage
import io
import json
import logging
import os
import re
import smtplib
import ssl
from typing import Optional

from fastapi import (
    BackgroundTasks,
    Depends,
    FastAPI,
    File,
    Form,
    HTTPException,
    UploadFile,
)
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from google import genai
from google.genai import types
import httpx
from pydantic import BaseModel, EmailStr, Field
import qrcode
import replicate
from supabase import Client, create_client

# ==================================================
# APP / CONFIG
# ==================================================

app = FastAPI(title="kpspoint AI API", version="1.4.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "https://ai.kpspoint.com",
        "https://www.ai.kpspoint.com",
        "http://localhost:3000",
    ],
    allow_credentials=False,
    allow_methods=["GET", "POST", "PUT", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type"],
)

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
REPLICATE_API_TOKEN = os.getenv("REPLICATE_API_TOKEN")
KIE_API_KEY = os.getenv("KIE_API_KEY")
FAL_KEY = os.getenv("FAL_KEY")
SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_KEY")
META_PIXEL_ID = os.getenv("META_PIXEL_ID", "1494610486118073").strip()
META_CAPI_ACCESS_TOKEN = os.getenv("META_CAPI_ACCESS_TOKEN")
META_GRAPH_API_VERSION = os.getenv("META_GRAPH_API_VERSION", "v24.0").strip()
META_CAPI_TEST_EVENT_CODE = os.getenv("META_CAPI_TEST_EVENT_CODE", "").strip()
if not META_CAPI_TEST_EVENT_CODE:
    META_CAPI_TEST_EVENT_CODE = None
logger = logging.getLogger(__name__)

UPI_ID = os.getenv("UPI_ID", "kalathingalpalliyali@federal")
PAYEE_NAME = os.getenv("PAYEE_NAME", "ai.kpspoint")

RECHARGE_PRICE_INR = 100
RECHARGE_CREDITS_ADDED = 100
MIN_RECHARGE_INR = 100


# ==================================================
# KPS POINT AI - MODEL PRICING & CREDIT MAPPING (INR)
# ==================================================

IMAGE_MODEL_PRICING = {
    "nano-banana-pro": {"1k": 12.83, "2k": 12.83, "4k": 17.10},
    "google/nano-banana-edit": 3.80,
    "nano-banana-3": {"1k": 3.80, "2k": 5.70, "4k": 8.55, "8k": 17.10},
    "nano-banana-3-layer-decomposition": {"1k": 3.80, "2k": 5.70, "4k": 8.55, "8k": 17.10},
    "nano-banana-3-upscale": {"1k": 3.80, "2k": 5.70, "4k": 8.55, "8k": 17.10},
    "nano-banana-3-segment": {"1k": 3.80, "2k": 5.70, "4k": 8.55, "8k": 17.10},
    "black-forest-labs/flux-1.1-pro": {"any": 5.70},
    "openai/gpt-image-2.6": 15.00,
}

VIDEO_MODEL_PRICING = {
    "bytedance/seedance-2-6-flash": {
        "with_video": {"720p": 38.48, "1080p": 95.48, "4k": 157.23},
        "without_video": {"720p": 63.18, "1080p": 159.13, "4k": 253.65},
    },
    "pixverse-v7": {
        "480p": {"5s": 25.00, "10s": 50.00},
        "720p": {"5s": 45.00, "10s": 90.00},
        "1080p": {"5s": 85.00, "10s": 170.00},
    },
    "kling-4.5-preview": {
        "480p": {"5s": 47.03, "10s": 94.06},
        "1080p": {"5s": 175.28, "10s": 350.56},
    },
    "meta/muse-video-2": {
        "5s": 64.00,
        "10s": 127.00,
        "30s": 380.00,
    },
    "wavespeedai/wan-2.1": {
        "720p": {"5s": 178.13, "10s": 356.25},
    },
}

# --------------------------------------------------
# COST CALCULATION HELPER FUNCTIONS
# --------------------------------------------------
def calculate_video_cost(model_name: str, resolution: str, duration_sec: int, has_video_input: bool = False) -> float:
    """Calculates the cost in INR for video generation based on model and parameters."""
    if model_name not in VIDEO_MODEL_PRICING:
        return 50.00 # Default fallback cost
    
    model_pricing = VIDEO_MODEL_PRICING[model_name]
    
    # For Seedance 2.6 Flash
    if model_name == "bytedance/seedance-2-6-flash":
        mode = "with_video" if has_video_input else "without_video"
        rate_per_sec = model_pricing.get(mode, {}).get(resolution, 50.00)
        return rate_per_sec * duration_sec
        
    # For other standard video models
    if resolution in model_pricing:
        res_pricing = model_pricing[resolution]
        if isinstance(res_pricing, dict):
            key = f"{duration_sec}s"
            return res_pricing.get(key, 50.00)
        return float(res_pricing)
        
    return 50.00

# ==================================================
# EMAIL CONFIG
# ==================================================

SMTP_HOST = os.getenv("SMTP_HOST", "smtpout.secureserver.net")
SMTP_PORT = int(os.getenv("SMTP_PORT", "465"))
SMTP_USERNAME = os.getenv("SMTP_USERNAME")
SMTP_PASSWORD = os.getenv("SMTP_PASSWORD")
SMTP_FROM_EMAIL = os.getenv("SMTP_FROM_EMAIL", "info@kpspoint.com")
SMTP_FROM_NAME = os.getenv("SMTP_FROM_NAME", "KPS POINT AI Studio")

# ==================================================
# ADMIN CONFIG
# ==================================================

ADMIN_EMAILS = {
    e.strip().lower()
    for e in os.getenv("ADMIN_EMAILS", "").split(",")
    if e.strip()
}

ADMIN_EMAILS.add("houseyardcontact@gmail.com")


def is_admin_email(email: str) -> bool:
    return email.strip().lower() in ADMIN_EMAILS


# ==================================================
# GEMINI CONFIG
# ==================================================

GEMINI_MODEL_NAME = os.getenv(
    "GEMINI_MODEL_NAME",
    "gemini-3.5-flash-lite",
)

ALLOWED_GEMINI_MODELS = {
    "gemini-3.5-flash-lite",
    "gemini-3.8-flash",
    "gemini-4-carbon",
    "gemini-4-neon",
    "gemini-neon",
    "gemini-helium",
}

SUPPORTED_CHAT_LANGUAGES = {
    "Malayalam": "Malayalam",
    "English": "English",
    "Tamil": "Tamil",
    "Hindi": "Hindi",
    "Arabic": "Arabic",
    "Urdu": "Urdu",
    "Kannada": "Kannada",
    "Telugu": "Telugu",
}

if REPLICATE_API_TOKEN:
    os.environ["REPLICATE_API_TOKEN"] = REPLICATE_API_TOKEN

# ==================================================
# REQUEST MODELS
# ==================================================


class EmailRequest(BaseModel):
    email: EmailStr


class VideoGenerateRequest(EmailRequest):
    prompt: str = Field(min_length=1, max_length=32000)


class ImageGenerateRequest(EmailRequest):
    prompt: str = Field(min_length=1, max_length=20000)


class VideoStudioGenerateRequest(EmailRequest):
    prompt: str = Field(min_length=1, max_length=32000)
    model: str
    duration: float = 5
    resolution: Optional[str] = None
    aspect_ratio: Optional[str] = "16:9"
    generate_audio: bool = True
    video_url: Optional[str] = None
    image_url: Optional[str] = None
    end_image_url: Optional[str] = None
    audio_url: Optional[str] = None


class MusicGenerateRequest(EmailRequest):
    prompt: str = Field(default="", max_length=5000)
    instrumental: bool = False
    model: str = "V6"
    custom_mode: bool = False
    max_mode: bool = False
    title: Optional[str] = Field(default=None, max_length=80)
    style: Optional[str] = Field(default=None, max_length=1000)
    lyrics: Optional[str] = Field(default=None, max_length=5000)
    negative_tags: Optional[str] = Field(default=None, max_length=1000)
    duration: Optional[int] = Field(default=None, ge=10, le=360)
    persona_id: Optional[str] = None
    vocal_gender: Optional[str] = None
    audio_weight: Optional[float] = Field(default=None, ge=0, le=1)
    style_weight: Optional[float] = Field(default=None, ge=0, le=1)
    weirdness_constraint: Optional[float] = Field(default=None, ge=0, le=1)
    variety: Optional[float] = Field(default=None, ge=0, le=4)


class MusicToolRequest(EmailRequest):
    model: str
    parameters: dict = Field(default_factory=dict)


class AudioGenerateRequest(EmailRequest):
    model: str
    prompt: str = Field(default="", max_length=5000)
    source_url: Optional[str] = None
    duration_seconds: int = Field(default=30, ge=1, le=600)
    track_count: int = Field(default=2, ge=1, le=8)
    target_language: str = Field(default="en", min_length=2, max_length=16)


class NanoBananaRequest(EmailRequest):
    prompt: str = Field(default="", max_length=20000)
    model: str = "nano-banana-3"
    resolution: str = "1K"
    aspect_ratio: str = "1:1"
    background: str = "auto"
    image_url: Optional[str] = None
    image_count: int = Field(default=1, ge=1, le=10)
    num_layers: int = Field(default=4, ge=2, le=10)
    long_image_length: str = "medium"


class ConversationCreateRequest(EmailRequest):
    title: Optional[str] = "New Chat"


class MemoryUpdateRequest(EmailRequest):
    memory_text: str = Field(max_length=50000)



class UtrSubmitRequest(EmailRequest):
    utr: str = Field(min_length=6, max_length=64)
    amount_inr: int = Field(ge=100)
    meta_marketing_consent: bool = False
    meta_fbp: Optional[str] = Field(default=None, max_length=255)
    meta_fbc: Optional[str] = Field(default=None, max_length=255)



class UpiQrRequest(EmailRequest):
    amount_inr: int = Field(ge=100, le=100000)

class ApproveUtrRequest(BaseModel):
    utr: str = Field(min_length=6, max_length=64)

class AdminNotificationRequest(BaseModel):
    user_email: Optional[EmailStr] = None
    title: str = Field(min_length=1, max_length=150)
    message: str = Field(min_length=1, max_length=5000)
    type: str = "general"
    send_email: bool = True


# ==================================================
# CLIENTS / AUTH
# ==================================================


def get_gemini_client() -> genai.Client:
    if not GEMINI_API_KEY:
        raise HTTPException(status_code=500, detail="GEMINI_API_KEY is missing")
    return genai.Client(api_key=GEMINI_API_KEY)


def get_supabase() -> Client:
    if not SUPABASE_URL or not SUPABASE_KEY:
        raise HTTPException(
            status_code=500, detail="Supabase environment variables are missing"
        )
    return create_client(SUPABASE_URL, SUPABASE_KEY)


security = HTTPBearer(auto_error=True)


def get_authenticated_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
):
    try:
        user = get_supabase().auth.get_user(credentials.credentials).user
        if not user or not user.email:
            raise HTTPException(status_code=401, detail="Invalid authentication")
        return user
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=401, detail="Authentication failed. Please login again."
        )


def verify_email(request_email: str, auth_user) -> str:
    verified_email = (auth_user.email or "").strip().lower()
    if not verified_email or request_email.strip().lower() != verified_email:
        raise HTTPException(status_code=403, detail="Account email mismatch")
    return verified_email




# ==================================================
# CREDITS - FRACTIONAL BILLING
# 1 credit = ₹1
# ==================================================

from decimal import Decimal, ROUND_HALF_UP

GEMINI_CHAT_MINIMUM_CHARGE = 0.01
GEMINI_CHAT_TOKEN_RATES_PER_MILLION = {
    "gemini-3.5-flash-lite": {"input": 100.00, "output": 600.00},
    "gemini-3.8-flash": {"input": 500.00, "output": 1500.00},
    "gemini-4-neon": {"input": 5000.00, "output": 5000.00},
}
GEMINI_CHAT_MAX_OUTPUT_TOKENS = 2048


def money(value) -> float:
    return float(
        Decimal(str(value)).quantize(
            Decimal("0.01"),
            rounding=ROUND_HALF_UP,
        )
    )


def calculate_gemini_chat_charge(model: str, usage_metadata) -> float:
    rates = GEMINI_CHAT_TOKEN_RATES_PER_MILLION.get(model)
    if not rates:
        raise HTTPException(
            status_code=500,
            detail="Gemini chat pricing is not configured for this model.",
        )
    if usage_metadata is None:
        raise HTTPException(
            status_code=502,
            detail="Gemini did not return token usage for billing.",
        )

    input_tokens = getattr(usage_metadata, "prompt_token_count", None)
    output_tokens = getattr(usage_metadata, "candidates_token_count", None)
    thinking_tokens = getattr(usage_metadata, "thoughts_token_count", 0) or 0
    if input_tokens is None or output_tokens is None:
        raise HTTPException(
            status_code=502,
            detail="Gemini returned incomplete token usage for billing.",
        )

    charge = money(
        (
            int(input_tokens) * rates["input"]
            + (int(output_tokens) + int(thinking_tokens)) * rates["output"]
        )
        / 1_000_000
    )
    return max(GEMINI_CHAT_MINIMUM_CHARGE, charge)


def get_user_credits(email: str) -> float:
    db = get_supabase()
    email = email.strip().lower()

    try:
        result = (
            db.table("users")
            .select("credits")
            .eq("email", email)
            .limit(1)
            .execute()
        )

        if result.data:
            return max(
                0.0,
                money(result.data[0].get("credits", 0)),
            )

        db.table("users").insert(
            {
                "email": email,
                "credits": 100.00,
            }
        ).execute()

        return 100.00

    except HTTPException:
        raise

    except Exception:
        try:
            result = (
                db.table("users")
                .select("credits")
                .eq("email", email)
                .limit(1)
                .execute()
            )

            if result.data:
                return max(
                    0.0,
                    money(result.data[0].get("credits", 0)),
                )

            raise

        except HTTPException:
            raise

        except Exception as exc:
            raise HTTPException(
                status_code=500,
                detail=f"Credits database error: {exc}",
            )


def deduct_credits(email: str, amount: float) -> float:
    amount = money(amount)
    email = email.strip().lower()

    if amount <= 0:
        raise HTTPException(
            status_code=400,
            detail="Invalid credit amount",
        )

    db = get_supabase()

    try:
        result = db.rpc(
            "deduct_user_credits",
            {
                "p_email": email,
                "p_amount": amount,
            },
        ).execute()

        data = result.data

        if data is None:
            raise HTTPException(
                status_code=402,
                detail="Insufficient credits",
            )

        if isinstance(data, list):
            if not data:
                raise HTTPException(
                    status_code=402,
                    detail="Insufficient credits",
                )
            data = data[0]

        if isinstance(data, dict):
            value = data.get(
                "remaining_credits",
                data.get("credits"),
            )
        else:
            value = data

        if value is None:
            raise HTTPException(
                status_code=402,
                detail="Insufficient credits",
            )

        return money(value)

    except HTTPException:
        raise

    except Exception as exc:
        message = str(exc).lower()

        if "insufficient" in message or "no rows" in message:
            raise HTTPException(
                status_code=402,
                detail="Insufficient credits",
            )

        raise HTTPException(
            status_code=500,
            detail=f"Credit deduction error: {exc}",
        )



# ==================================================
# HELPERS & LANGUAGE LOCK
# ==================================================


def extract_media_url(output) -> str:
    item = output[0] if isinstance(output, (list, tuple)) and output else output
    url = getattr(item, "url", None)
    if callable(url):
        url = url()
    if not url:
        url = str(item)
    if not str(url).startswith(("https://", "http://")):
        raise HTTPException(
            status_code=502, detail="Provider did not return a valid media URL"
        )
    return str(url)


def generate_upi_qr_base64(
    amount_inr: int = RECHARGE_PRICE_INR,
    credits_added: int = RECHARGE_CREDITS_ADDED,
) -> str:

    upi_link = generate_upi_link(amount_inr)

    qr = qrcode.QRCode(version=None, box_size=10, border=2)
    qr.add_data(upi_link)
    qr.make(fit=True)

    image = qr.make_image(fill_color="black", back_color="white")
    buffer = io.BytesIO()
    image.save(buffer, format="PNG")

    return base64.b64encode(buffer.getvalue()).decode("utf-8")


def detect_language_override(text: str, current_language: str) -> str:
    lowered = text.lower()
    asks_to_switch = re.search(
        r"\b(in|to|into|speak|reply|answer|write|continue|switch|change|"
        r"parayu|parayuka|samsarikkoo|bolo|likho|jawab|baat|mein|me|"
        r"il|aayi|ayi|sollu|sollunga|heli|heliri|cheppu|cheppandi|"
        r"matladu|matladi)\b|പറ|മലയാള|ഇംഗ്ലീഷ്|हिन्दी|हिंदी|اردو|"
        r"العربية|தமிழ்|ಕನ್ನಡ|తెలుగు",
        lowered,
    )
    if not asks_to_switch:
        return current_language

    if re.search(r"\b(malayalam|malayalathil|മലയാളം|മലയാളത്തിൽ)\b", lowered):
        return "Malayalam"
    if re.search(r"\b(english|englishil|in english)\b|ഇംഗ്ലീഷ്", lowered):
        return "English"
    if re.search(r"\b(tamil|tamilil|tamil la)\b|தமிழ்", lowered):
        return "Tamil"
    if re.search(r"\b(hindi|hindi mein|hindi me|हिन्दी|हिंदी)\b", lowered):
        return "Hindi"
    if re.search(r"\b(arabic|العربية)\b", lowered):
        return "Arabic"
    if re.search(r"\b(urdu|اردو)\b", lowered):
        return "Urdu"
    if re.search(
        r"\b(kannada|kannadadalli|kannada dalli)\b|ಕನ್ನಡ|ಕನ್ನಡದಲ್ಲಿ",
        lowered,
    ):
        return "Kannada"
    if re.search(r"\b(telugu|telugulo|telugu lo)\b|తెలుగు|తెలుగులో", lowered):
        return "Telugu"
    return current_language


def detect_script_language(text: str) -> Optional[str]:
    if re.search(r"[\u0D00-\u0D7F]", text):
        return "Malayalam"
    if re.search(r"[\u0B80-\u0BFF]", text):
        return "Tamil"
    if re.search(r"[\u0C00-\u0C7F]", text):
        return "Telugu"
    if re.search(r"[\u0C80-\u0CFF]", text):
        return "Kannada"
    if re.search(r"[\u0900-\u097F]", text):
        return "Hindi"
    if re.search(r"[\u0600-\u06FF]", text):
        if re.search(r"[ٹڈڑںھہے]", text):
            return "Urdu"
        return "Arabic"

    lowered = text.lower()
    malayalam_tokens = {
        "njan", "ente", "ningal", "sukhamano", "sukham", "entha",
        "evide", "venam", "cheyyam", "cheyyuka", "parayu", "aannu",
        "aanu", "undo", "ille", "alla", "engane", "kurichu", "ithellam",
        "itheel", "enth", "cheyyanam", "aakkanam", "kaananam", "tharu",
        "nirthanam", "mobileil", "pattum", "paranjathu", "parayan",
        "enikku", "ella", "kodukkanam", "cheyyu", "mathi",
        "eathanu", "poyi", "mukalil", "kurachu", "pakshe", "ithu",
        "ithil", "aayi", "alle",
    }
    hindi_tokens = {
        "namaste", "kaise", "hain", "mera", "mujhe", "aap", "kya",
        "kyun", "kripya", "batao", "chahiye", "karna",
    }
    tamil_tokens = {
        "vanakkam", "naan", "enakku", "ungalukku", "enna", "eppadi",
        "vendum", "sollunga", "tamilil", "irukku",
    }
    kannada_tokens = {
        "namaskara", "nimage", "nanage", "hege", "yenu", "heli",
        "beku", "kannadadalli", "ide",
    }
    telugu_tokens = {
        "namaskaram", "meeru", "nenu", "naaku", "ela", "enti",
        "cheppandi", "kavali", "telugulo",
    }
    words = set(re.findall(r"[a-z]+", lowered))
    if len(words & malayalam_tokens) >= 2:
        return "Malayalam"
    if len(words & hindi_tokens) >= 2:
        return "Hindi"
    if len(words & tamil_tokens) >= 2:
        return "Tamil"
    if len(words & kannada_tokens) >= 2:
        return "Kannada"
    if len(words & telugu_tokens) >= 2:
        return "Telugu"
    return None


def extract_locked_language(memory_text: str) -> Optional[str]:
    match = re.search(r"Preferred Language:\s*([A-Za-z]+)", memory_text or "")
    if match:
        lang = match.group(1).strip().title()
        if lang in SUPPORTED_CHAT_LANGUAGES:
            return lang
    return None


def upsert_language_in_memory(memory_text: str, language: str) -> str:
    cleaned = re.sub(
        r"Preferred Language:\s*[A-Za-z]+\n?", "", memory_text or ""
    ).strip()
    return f"Preferred Language: {language}\n{cleaned}".strip()[:50000]



def build_sticky_language_instruction(language: str) -> str:
    target = SUPPORTED_CHAT_LANGUAGES.get(language, "Malayalam")

    if target.lower() == "malayalam":
        return (
            "You are KPS POINT AI Assistant. "
            "STRICT LANGUAGE LOCK: Reply ONLY in Malayalam language "
            "using proper Malayalam script (മലയാളം ലിപി) in every turn. "
            "You MUST write all Malayalam words in Malayalam characters. "
            "NEVER use Manglish, Malayalam transliteration, or Malayalam "
            "written with English letters. "
            "If the user asks in Manglish, understand the question and "
            "reply in Malayalam script only. "
            "Use natural, grammatically correct Malayalam. "
            "English is allowed only for technical terms, code, URLs, "
            "brand names, and when the user explicitly requests English. "
            "Do not drift into English or Manglish in future turns. "
            "Switch language ONLY if the user explicitly asks to change it."
        )

    native_scripts = {
        "Tamil": "Tamil",
        "Hindi": "Devanagari",
        "Arabic": "Arabic",
        "Urdu": "Urdu",
        "Kannada": "Kannada",
        "Telugu": "Telugu",
    }
    script_instruction = (
        f" Use the native {native_scripts[target]} script; do not write "
        "the language using English-letter transliteration."
        if target in native_scripts
        else ""
    )

    return (
        "You are KPS POINT AI Assistant. "
        f"STRICT LANGUAGE LOCK: Reply ONLY in {target} for every single turn "
        "in this conversation and future conversations. "
        f"{script_instruction} "
        "Never drift back to English just because the user types English "
        "words, numbers, code, or brand names. "
        "Switch language ONLY if the user explicitly asks to change the language."
    )


def db_error(label: str, exc: Exception):
    print(f"{label}: {type(exc).__name__}: {exc}")
    raise HTTPException(status_code=500, detail=label)


# ==================================================
# EMAIL NOTIFICATION
# ==================================================


def send_notification_email(email: str, title: str, message: str):
    if not SMTP_USERNAME or not SMTP_PASSWORD:
        print("Email notification skipped: SMTP credentials missing")
        return

    try:
        msg = EmailMessage()
        msg["Subject"] = title
        msg["From"] = f"{SMTP_FROM_NAME} <{SMTP_FROM_EMAIL}>"
        msg["To"] = email
        msg.set_content(f"{title}\n\n{message}\n\nKPS POINT AI Studio")

        context = ssl.create_default_context()
        with smtplib.SMTP_SSL(
            SMTP_HOST, SMTP_PORT, context=context, timeout=20
        ) as server:
            server.login(SMTP_USERNAME, SMTP_PASSWORD)
            server.send_message(msg)
    except Exception as exc:
        print(f"Email notification error: {type(exc).__name__}: {exc}")


def create_notification(
    email: str,
    title: str,
    message: str,
    notification_type: str = "general",
    send_email: bool = False,
    background_tasks: Optional[BackgroundTasks] = None,
):
    db = get_supabase()
    result = (
        db.table("notifications")
        .insert(
            {
                "user_email": email.lower(),
                "title": title,
                "message": message,
                "type": notification_type,
                "is_read": False,
            }
        )
        .execute()
    )

    if send_email and background_tasks:
        background_tasks.add_task(send_notification_email, email, title, message)

    return result.data[0] if result.data else None


# ==================================================
# BACKGROUND MEMORY UPDATE
# ==================================================


def update_user_memory_background(
    email: str,
    existing_memory: str,
    prompt: str,
    reply: str,
    model: str,
):
    try:
        client = get_gemini_client()
        db = get_supabase()
        locked_language = extract_locked_language(existing_memory)
        memory_without_language = re.sub(
            r"(?im)^Preferred Language:\s*[^\r\n]*\r?\n?",
            "",
            existing_memory or "",
        ).strip()

        memory_prompt = (
            "You are the long-term memory manager for KPS POINT AI. "
            "Review existing memory and the latest exchange. "
            "Preserve stable preferences, ongoing projects, goals, "
            "useful non-sensitive details and explicit remember requests. "
            "Do not invent facts. Do not save passwords, API keys, "
            "financial secrets or sensitive personal information. "
            "Remove outdated information. "
            "Keep the most useful information. "
            "Maximum 50000 characters. "
            "Return only updated memory text, or NO_UPDATE.\n\n"
            f"EXISTING MEMORY:\n{memory_without_language[:30000]}\n\n"
            f"LATEST USER MESSAGE:\n{prompt[:5000]}\n\n"
            f"LATEST AI RESPONSE:\n{reply[:5000]}"
        )

        response = client.models.generate_content(
            model=model,
            contents=memory_prompt,
        )

        updated_memory = (response.text or "").strip()
      
        if updated_memory and updated_memory != "NO_UPDATE":
            final_memory = re.sub(
                r"(?im)^Preferred Language:\s*[^\r\n]*\r?\n?",
                "",
                updated_memory,
            ).strip()
            current_memory_result = (
                db.table("user_memories")
                .select("memory_text")
                .eq("user_email", email)
                .limit(1)
                .execute()
            )
            if current_memory_result.data:
                locked_language = (
                    extract_locked_language(
                        current_memory_result.data[0].get("memory_text", "")
                    )
                    or locked_language
                )
            if locked_language:
                final_memory = upsert_language_in_memory(
                    final_memory, locked_language
                )

            db.table("user_memories").upsert(
                {
                    "user_email": email,
                    "memory_text": final_memory[:50000],
                    "updated_at": datetime.now(timezone.utc).isoformat(),
                }
            ).execute()

    except Exception as exc:
        print(f"Background memory update error: {type(exc).__name__}: {exc}")


# ==================================================
# HEALTH & CREDITS API
# ==================================================


@app.get("/")
def health_check():
    return {
        "status": "ok",
        "service": "kpspoint-ai-api",
        "version": app.version,
    }


@app.get("/models")
def list_models():
    return {
        "success": True,
        "models": [
            {"id": "nano-banana-3", "name": "Nano Banana 3", "category": "image", "available": True},
            {"id": "seedance-2-6-flash", "name": "Seedance 2.6 Flash", "category": "video", "available": True},
            {"id": "pixverse-v7", "name": "PixVerse V7", "category": "video", "available": True},
            {"id": "kling-4-5-preview", "name": "Kling 4.5 Preview", "category": "video", "available": True},
            {"id": "kling-4.5-preview/image-to-video", "name": "Kling 4.5 Preview Image-to-Video", "category": "video", "available": True},
            {"id": "muse-video-2", "name": "Meta Muse Video 2", "category": "video", "available": True},
            {"id": "h3-max", "name": "MiniMax H3 Max", "category": "video", "available": True},
            {"id": "ai-music-api/generate", "name": "KIE AI Music V6", "category": "music", "available": True},
            {"id": "bytedance/seed-audio-1-5-text-to-audio", "name": "Seed Audio Text to Audio", "category": "audio", "available": True},
            {"id": "bytedance/seed-audio-1-5-video-to-audio", "name": "Seed Audio Video to Audio", "category": "audio", "available": True},
            {"id": "bytedance/seed-audio-1-5-video-dubbing", "name": "Seed Audio Video Dubbing", "category": "audio", "available": True},
            {"id": "bytedance/seed-audio-1-5-audio-separation", "name": "Seed Audio Separation", "category": "audio", "available": True},
            {"id": "nano-banana-pro", "name": "Nano Banana Pro", "category": "image", "available": True},
            {"id": "nano-banana-3-layer-decomposition", "name": "Nano Banana 3 Layer Decomposition", "category": "image", "available": True},
            {"id": "nano-banana-3-upscale", "name": "Nano Banana 3 Upscale", "category": "image", "available": True},
            {"id": "nano-banana-3-segment", "name": "Nano Banana 3 Segment", "category": "image", "available": False},
            {"id": "kling-4-0/image", "name": "Kling Image 4.0", "category": "image", "available": True},
            {"id": "kling-4-0/long-image", "name": "Kling Long Image", "category": "image", "available": True},
            {"id": "black-forest-labs/flux-1.1-pro", "name": "FLUX 1.1 Pro", "category": "image", "available": True},
            {"id": "bytedance/seedance-2.6/flash/text-to-video", "name": "Seedance 2.6 Flash fal.ai", "category": "video", "available": False},
            {"id": "bytedance/seedance-2.6/reference-to-video", "name": "Seedance Reference-to-Video (image input)", "category": "video", "available": True},
            {"id": "kling/v4.5-preview/text-to-video", "name": "Kling 4.5 fal.ai", "category": "video", "available": False},
            {"id": "kling/v4.5-preview/image-to-video", "name": "Kling 4.5 Image-to-Video fal.ai", "category": "video", "available": True},
            {"id": "kling/v4.5-preview/draft-to-video", "name": "Kling 4.5 Draft Conversion", "category": "video", "available": False},
            {"id": "ltx/2-5-fast-image-to-video", "name": "LTX Fast Image-to-Video", "category": "video", "available": True},
            {"id": "ltx/2-5-fast-audio-to-video", "name": "LTX Fast Audio-to-Video", "category": "video", "available": True},
            {"id": "ltx/2-5-pro-text-to-video", "name": "LTX Pro Text-to-Video", "category": "video", "available": True},
            {"id": "ltx/2-5-pro-image-to-video", "name": "LTX Pro Image-to-Video", "category": "video", "available": True},
            {"id": "meta/muse-video-2/image-to-video", "name": "Muse 2 Image-to-Video", "category": "video", "available": True},
            {"id": "meta/muse-video-2/video-to-video", "name": "Muse 2 Video-to-Video", "category": "video", "available": False},
            {"id": "meta/muse-video-2/continue-video", "name": "Muse 2 Continue Video", "category": "video", "available": False},
            {"id": "wavespeedai/wan-2.1-i2v-720p", "name": "WAN 2.1 Image-to-Video 720p", "category": "video", "available": False},
            {"id": "wavespeedai/wan-2.1-i2v-480p", "name": "WAN 2.1 Image-to-Video 480p", "category": "video", "available": True},
            {"id": "google/gemini-3-8-flash-tts", "name": "Gemini Flash TTS", "category": "audio", "available": False},
            {"id": "google/gemini-3-8-flash-lite-tts", "name": "Gemini Flash-Lite TTS", "category": "audio", "available": False},
            {"id": "gemini-live-1", "name": "Gemini Live Voice", "category": "audio", "available": False},
            {"id": "gemini-3.5-flash-lite", "name": "Gemini 3.5 Flash-Lite", "category": "ai", "available": True},
            {"id": "gemini-3.8-flash", "name": "Gemini 3.8 Flash", "category": "ai", "available": True},
            {"id": "gemini-4-neon", "name": "Gemini 4 Neon", "category": "ai", "available": True},
            {"id": "fal-ai/workflow-utilities/auto-subtitle", "name": "Auto Subtitle", "category": "video", "available": False},
            {"id": "ai-music-api/generate-voice", "name": "KIE Generate Voice", "category": "music", "available": False},
            {"id": "ai-music-api/remove-fx", "name": "KIE Remove FX", "category": "music", "available": True},
            {"id": "ai-music-api/speech", "name": "KIE Speech", "category": "music", "available": True},
            {"id": "ai-music-api/extend", "name": "KIE Extend Music", "category": "music", "available": True},
            {"id": "ai-music-api/sounds", "name": "KIE Sound Effects", "category": "music", "available": True},
            {"id": "ai-music-api/generate-persona", "name": "KIE Generate Persona", "category": "music", "available": True},
            {"id": "ai-music-api/timeStamped-lyrics", "name": "KIE Timestamped Lyrics", "category": "music", "available": True},
            {"id": "ai-music-api/check-voice", "name": "KIE Check Voice", "category": "music", "available": True},
            {"id": "ai-music-api/replace-section", "name": "KIE Replace Section", "category": "music", "available": True},
            {"id": "ai-music-api/cover-generate", "name": "KIE Cover Generate", "category": "music", "available": True},
            {"id": "ai-music-api/generate-lyrics", "name": "KIE Generate Lyrics", "category": "music", "available": True},
            {"id": "ai-music-api/boost-music-style", "name": "KIE Boost Music Style", "category": "music", "available": True},
            {"id": "ai-music-api/add-vocals", "name": "KIE Add Vocals", "category": "music", "available": True},
            {"id": "ai-music-api/separate-vocals", "name": "KIE Separate Vocals", "category": "music", "available": True},
            {"id": "ai-music-api/generate-midi-from-audio", "name": "KIE Generate MIDI", "category": "music", "available": True},
            {"id": "ai-music-api/mashup", "name": "KIE Mashup", "category": "music", "available": False},
            {"id": "ai-music-api/create-music-video", "name": "KIE Create Music Video", "category": "music", "available": True},
            {"id": "ai-music-api/upload-and-extend-audio", "name": "KIE Upload and Extend Audio", "category": "music", "available": True},
            {"id": "ai-music-api/upload-and-cover-audio", "name": "KIE Upload and Cover Audio", "category": "music", "available": True},
            {"id": "ai-music-api/add-instrumental", "name": "KIE Add Instrumental", "category": "music", "available": True},
            {"id": "ai-music-api/convert-to-wav-format", "name": "KIE Convert to WAV", "category": "music", "available": True},
            {"id": "ai-music-api/validation-phrase", "name": "KIE Validation Phrase", "category": "music", "available": False},
            {"id": "ai-music-api/regenerate-phrase", "name": "KIE Regenerate Phrase", "category": "music", "available": False},
            {"id": "ai-music-api/create-voice", "name": "KIE Create Voice", "category": "music", "available": True},
        ],
    }


@app.get("/pricing")
def list_pricing():
    return {
        "success": True,
        "pricing": [
            {"category": "image", "model": "nano-banana-3", "unit": "per_image", "generation_enabled": True, "rates": {"1K": 3.80, "2K": 5.70, "4K": 8.55, "8K": 17.10}},
            {"category": "video", "model": "seedance-2-6-flash", "unit": "per_second", "rates": {"720p": {"with_video": 38.48, "without_video": 63.18}, "1080p": {"with_video": 95.48, "without_video": 159.13}, "4k": {"with_video": 157.23, "without_video": 253.65}}},
            {"category": "video", "model": "pixverse-v7", "unit": "per_second", "rates": {"480p": 7.00, "720p": 14.00, "1080p": 27.00, "2k": 51.00}},
            {"category": "video", "model": "kling-4-5-preview", "unit": "per_second", "rates": {"480p": 8.42, "1080p": 31.50}},
            {"category": "video", "model": "kling-4.5-preview/image-to-video", "unit": "per_second", "generation_enabled": True, "rates": {"480p": 8.42, "1080p": 31.50}},
            {"category": "video", "model": "kling/v4.5-preview/image-to-video", "unit": "per_second", "generation_enabled": True, "rates": {"480p": 9.00, "1080p": 35.00}},
            {"category": "video", "model": "muse-video-2", "unit": "per_second", "rates": {"720p": 15.20}},
            {"category": "video", "model": "h3-max", "unit": "per_second", "rates": {"480P": 9.50, "768P": 15.20, "1080P": 30.40}},
            {"category": "music", "model": "ai-music-api/generate", "unit": "per_request", "rates": {"V6": 8.55, "max": 17.10}},
            {"category": "audio", "model": "bytedance/seed-audio-1-5-text-to-audio", "unit": "per_second", "rates": {"any": 0.33}},
            {"category": "audio", "model": "bytedance/seed-audio-1-5-video-to-audio", "unit": "per_second", "rates": {"any": 1.93}},
            {"category": "audio", "model": "bytedance/seed-audio-1-5-video-dubbing", "unit": "per_second", "rates": {"any": 1.29}},
            {"category": "audio", "model": "bytedance/seed-audio-1-5-audio-separation", "unit": "per_minute_per_track", "rates": {"any": 6.42}},
            {"category": "image", "model": "nano-banana-pro", "unit": "per_image", "generation_enabled": True, "rates": {"1K": 12.83, "2K": 12.83, "4K": 17.10}},
            {"category": "image", "model": "nano-banana-3-layer-decomposition", "unit": "per_image", "generation_enabled": True, "rates": {"1K": 3.80, "2K": 5.70, "4K": 8.55, "8K": 17.10}},
            {"category": "image", "model": "nano-banana-3-upscale", "unit": "per_image", "generation_enabled": True, "rates": {"1K": 3.80, "2K": 5.70, "4K": 8.55, "8K": 17.10}},
            {"category": "image", "model": "nano-banana-3-segment", "unit": "per_image", "generation_enabled": False, "rates": {"1K": 3.80, "2K": 5.70, "4K": 8.55, "8K": 17.10}},
            {"category": "image", "model": "kling-4-0/image", "unit": "per_image", "generation_enabled": True, "rates": {"2K": 10.74, "4K": 16.15, "8K": 26.89}, "reference_image_rate": 0.48},
            {"category": "image", "model": "kling-4-0/long-image", "unit": "per_image", "generation_enabled": True, "rates": {"webpage_1K": 94.05, "webpage_2K": 102.13, "product_short_1K": 40.38, "product_short_2K": 48.45, "product_medium_1K": 80.28, "product_medium_2K": 94.05, "product_long_1K": 133.95, "product_long_2K": 147.25}, "rate_notes": "Webpage-generation schema not supplied; only ecommerce product-page generation is enabled.", "reference_image_rate": 0.48},
            {"category": "image", "model": "black-forest-labs/flux-1.1-pro", "unit": "per_image", "generation_enabled": True, "rates": {"any": 5.70}},
            {"category": "video", "model": "bytedance/seedance-2.6/flash/text-to-video", "unit": "per_second", "generation_enabled": False, "rates": {"720p": 28.93, "1080p": 58.17}},
            {"category": "video", "model": "bytedance/seedance-2.6/reference-to-video", "unit": "per_second", "generation_enabled": True, "rates": {"720p": 71.93, "1080p": 177.39, "4K": 287.71}, "rate_note": "Image-reference generation is enabled; video-reference input is not enabled."},
            {"category": "video", "model": "kling/v4.5-preview/text-to-video", "unit": "per_second", "generation_enabled": False, "rates": {"480p_draft": 9.00, "1080p": 35.00}},
            {"category": "video", "model": "kling/v4.5-preview/draft-to-video", "unit": "per_second", "generation_enabled": False, "rates": {"1080p_conversion": 41.99}},
            {"category": "video", "model": "ltx/2-5-fast-image-to-video", "unit": "per_second", "generation_enabled": True, "rates": {"1080p": 41.99}},
            {"category": "video", "model": "ltx/2-5-fast-audio-to-video", "unit": "per_second", "generation_enabled": True, "rates": {"720p": 10.26, "1080p": 14.82, "1440p": 21.66}, "rate_note": "Enter the source-audio length used for billing."},
            {"category": "video", "model": "ltx/2-5-pro-text-to-video", "unit": "per_second", "generation_enabled": True, "rates": {"720p": 13.68, "1080p": 19.38}},
            {"category": "video", "model": "ltx/2-5-pro-image-to-video", "unit": "per_second", "generation_enabled": True, "rates": {"720p": 13.68, "1080p": 19.38}},
            {"category": "video", "model": "meta/muse-video-2/image-to-video", "unit": "per_second", "generation_enabled": True, "rates": {"720p": 11.40}},
            {"category": "video", "model": "meta/muse-video-2/video-to-video", "unit": "per_second", "generation_enabled": False, "rate_note": "Supplied duration examples range ₹114–₹684"},
            {"category": "video", "model": "meta/muse-video-2/continue-video", "unit": "per_second", "generation_enabled": False, "rate_note": "Supplied duration examples range ₹102.60–₹684"},
            {"category": "video", "model": "wavespeedai/wan-2.1-i2v-720p", "unit": "per_second", "generation_enabled": False, "rates": {"720p": 35.625}},
            {"category": "video", "model": "wavespeedai/wan-2.1-i2v-480p", "unit": "per_second", "generation_enabled": True, "rates": {"480p": 12.825}, "rate_note": "The supplied Replicate schema has no duration input; generator uses the provider-default 5-second output (₹64.13)."},
            {"category": "audio", "model": "google/gemini-3-8-flash-tts", "unit": "estimated_per_minute", "generation_enabled": False, "rates": {"audio_minute": 1.80}, "rate_note": "Approximate usage-token estimate; input tokens extra"},
            {"category": "audio", "model": "google/gemini-3-8-flash-lite-tts", "unit": "estimated_per_minute", "generation_enabled": False, "rates": {"audio_minute": 1.20}, "rate_note": "Approximate usage-token estimate; input tokens extra"},
            {"category": "audio", "model": "gemini-live-1", "unit": "per_minute", "generation_enabled": False, "rates": {"audio": 5.00, "audio_video": 8.00}},
            {"category": "ai", "model": "gemini-3.5-flash-lite", "unit": "per_1k_tokens", "generation_enabled": True, "rates": {"input": 0.10, "output": 0.60}, "rate_note": "Token-based billing; ₹0.70 per 1,000 input + 1,000 output tokens."},
            {"category": "ai", "model": "gemini-3.8-flash", "unit": "per_1k_tokens", "generation_enabled": True, "rates": {"input": 0.50, "output": 1.50}, "rate_note": "Token-based billing; ₹2 per 1,000 input + 1,000 output tokens."},
            {"category": "ai", "model": "gemini-4-neon", "unit": "per_1k_tokens", "generation_enabled": True, "rates": {"input": 5.00, "output": 5.00}, "rate_note": "Paid Gemini API tier required; ₹10 per 1,000 input + 1,000 output tokens."},
            {"category": "video", "model": "fal-ai/workflow-utilities/auto-subtitle", "unit": "per_second", "generation_enabled": False, "rates": {"any": 0.071}},
            {"category": "music", "model": "ai-music-api/generate-voice", "unit": "per_request", "generation_enabled": False, "rates": {"normal": 8.55, "max": 17.10}, "rate_note": "The KIE playground does not publish an API schema for this separate voice-generation tool."},
            {"category": "music", "model": "ai-music-api/remove-fx", "unit": "per_request", "generation_enabled": True, "rates": {"normal": 8.55, "max": 17.10}, "rate_note": "As listed in supplied notes"},
            {"category": "music", "model": "ai-music-api/speech", "unit": "per_request", "generation_enabled": True, "rates": {"any": 8.55}},
            {"category": "music", "model": "ai-music-api/extend", "unit": "per_request", "generation_enabled": True, "rates": {"normal": 8.55, "max": 17.10}},
            {"category": "music", "model": "ai-music-api/sounds", "unit": "per_request", "generation_enabled": True, "rates": {"any": 1.78}},
            {"category": "music", "model": "ai-music-api/generate-persona", "unit": "per_request", "generation_enabled": True, "rates": {"any": 0.00}},
            {"category": "music", "model": "ai-music-api/timeStamped-lyrics", "unit": "per_request", "generation_enabled": True, "rates": {"any": 0.36}},
            {"category": "music", "model": "ai-music-api/check-voice", "unit": "per_request", "generation_enabled": True, "rates": {"any": 0.00}},
            {"category": "music", "model": "ai-music-api/replace-section", "unit": "per_request", "generation_enabled": True, "rates": {"normal": 3.56, "max": 7.13}},
            {"category": "music", "model": "ai-music-api/cover-generate", "unit": "per_request", "generation_enabled": True, "rates": {"any": 0.00}},
            {"category": "music", "model": "ai-music-api/generate-lyrics", "unit": "per_request", "generation_enabled": True, "rates": {"any": 1.00}},
            {"category": "music", "model": "ai-music-api/boost-music-style", "unit": "per_request", "generation_enabled": True, "rates": {"any": 1.00}},
            {"category": "music", "model": "ai-music-api/add-vocals", "unit": "per_request", "generation_enabled": True, "rates": {"normal": 8.55, "max": 17.10}},
            {"category": "music", "model": "ai-music-api/separate-vocals", "unit": "per_request", "generation_enabled": True, "rates": {"vocal": 7.13, "advanced_split": 14.25, "multi_stem": 35.63}},
            {"category": "music", "model": "ai-music-api/generate-midi-from-audio", "unit": "per_request", "generation_enabled": True, "rates": {"any": 0.00}},
            {"category": "music", "model": "ai-music-api/mashup", "unit": "per_request", "generation_enabled": False, "rates": {"normal": 8.55, "max": 17.10}},
            {"category": "music", "model": "ai-music-api/create-music-video", "unit": "per_request", "generation_enabled": True, "rates": {"any": 1.43}},
            {"category": "music", "model": "ai-music-api/upload-and-extend-audio", "unit": "per_request", "generation_enabled": True, "rates": {"normal": 8.55, "max": 17.10}},
            {"category": "music", "model": "ai-music-api/upload-and-cover-audio", "unit": "per_request", "generation_enabled": True, "rates": {"normal": 8.55, "max": 17.10}},
            {"category": "music", "model": "ai-music-api/add-instrumental", "unit": "per_request", "generation_enabled": True, "rates": {"normal": 8.55, "max": 17.10}},
            {"category": "music", "model": "ai-music-api/convert-to-wav-format", "unit": "per_request", "generation_enabled": True, "rates": {"any": 1.00}},
            {"category": "music", "model": "ai-music-api/mashup", "unit": "per_request", "generation_enabled": False, "rates": {"normal": 8.55, "max": 17.10}, "rate_note": "Not enabled until the endpoint's exact upload schema is verified."},
            {"category": "music", "model": "ai-music-api/validation-phrase", "unit": "per_request", "generation_enabled": False, "rates": {"any": 0.00}},
            {"category": "music", "model": "ai-music-api/regenerate-phrase", "unit": "per_request", "generation_enabled": False, "rates": {"any": 0.00}},
            {"category": "music", "model": "ai-music-api/create-voice", "unit": "per_request", "generation_enabled": True, "rates": {"any": 0.00}},
        ],
    }


def generate_upi_link(amount_inr: int) -> str:
    from urllib.parse import quote

    note = f"{amount_inr} INR KPS POINT AI Credits"

    return (
        f"upi://pay?pa={UPI_ID}"
        f"&pn={quote(PAYEE_NAME)}"
        f"&am={amount_inr}"
        f"&cu=INR"
        f"&tn={quote(note)}"
    )


@app.post("/credits")
def check_credits(
    req: EmailRequest,
    auth_user=Depends(get_authenticated_user),
):
    email = verify_email(str(req.email), auth_user)

    upi_link = generate_upi_link(RECHARGE_PRICE_INR)

    return {
        "email": email,
        "credits": get_user_credits(email),
        "is_admin": is_admin_email(email),
        "recharge": {
            "price_inr": RECHARGE_PRICE_INR,
            "credits_added": RECHARGE_CREDITS_ADDED,
            "upi_id": UPI_ID,
            "upi_link": upi_link,
            "paypal_url": "https://paypal.me/kpyard",
            "whatsapp": "+91 88487 03120",
            "qr_base64_png": generate_upi_qr_base64(),
        },
    }


@app.post("/upi-qr")
def get_upi_qr(
    req: UpiQrRequest,
    auth_user=Depends(get_authenticated_user),
):
    email = verify_email(str(req.email), auth_user)

    amount = req.amount_inr

    if amount < MIN_RECHARGE_INR:
        raise HTTPException(
            status_code=400,
            detail="Minimum recharge amount is ₹100",
        )
    credits = money(
        amount * RECHARGE_CREDITS_ADDED / RECHARGE_PRICE_INR
    )

    return {
        "success": True,
        "email": email,
        "amount_inr": amount,
        "credits_added": credits,
        "upi_id": UPI_ID,
        "payee_name": PAYEE_NAME,
        "upi_link": generate_upi_link(amount),
        "qr_base64_png": generate_upi_qr_base64(amount, credits),
    }


    def send_approved_upi_purchase_event(db, transaction: dict, utr: str) -> dict:
    event_id = transaction.get("meta_purchase_event_id") or (
        "kpspoint_upi_"
        + hashlib.sha256(utr.encode("utf-8")).hexdigest()
    )

    def save_result(status: str, error: Optional[str] = None) -> dict:
        db.table("upi_transactions").update(
            {
                "meta_purchase_event_status": status,
                "meta_purchase_event_id": event_id,
                "meta_purchase_event_error": error,
            }
        ).eq("utr", utr).execute()
        return {
            "status": status,
            "event_id": event_id,
            "error": error,
        }

    if transaction.get("meta_purchase_event_status") == "sent":
        return {
            "status": "sent",
            "event_id": event_id,
            "error": None,
        }

    if not transaction.get("meta_marketing_consent", False):
        return save_result("skipped_consent")

    if not META_CAPI_ACCESS_TOKEN:
        return save_result(
            "not_configured",
            "META_CAPI_ACCESS_TOKEN is not configured in the backend.",
        )

    amount_paid = int(transaction["amount_inr"])
    email = transaction["email"].strip().lower()
    user_data = {
        "em": [
            hashlib.sha256(email.encode("utf-8")).hexdigest(),
        ],
    }
    if transaction.get("meta_fbp"):
        user_data["fbp"] = transaction["meta_fbp"]
    if transaction.get("meta_fbc"):
        user_data["fbc"] = transaction["meta_fbc"]

    payload = {
        "data": [
            {
                "event_name": "Purchase",
                "event_time": int(datetime.now(timezone.utc).timestamp()),
                "event_id": event_id,
                "action_source": "website",
                "event_source_url": "https://ai.kpspoint.com/",
                "user_data": user_data,
                "custom_data": {
                    "currency": "INR",
                    "value": amount_paid,
                    "content_name": "KPS POINT credits",
                },
            }
        ]
    }
    if META_CAPI_TEST_EVENT_CODE:
        payload["test_event_code"] = META_CAPI_TEST_EVENT_CODE

    db.table("upi_transactions").update(
        {
            "meta_purchase_event_status": "sending",
            "meta_purchase_event_id": event_id,
            "meta_purchase_event_error": None,
        }
    ).eq("utr", utr).execute()

    endpoint = (
        f"https://graph.facebook.com/{META_GRAPH_API_VERSION}/"
        f"{META_PIXEL_ID}/events"
    )
    try:
        response = httpx.post(
            endpoint,
            json=payload,
            headers={"Authorization": f"Bearer {META_CAPI_ACCESS_TOKEN}"},
            timeout=10.0,
        )
        response.raise_for_status()
    except httpx.HTTPError as exc:
        logger.error(
            "Meta Conversions API request failed for event %s (%s).",
            event_id,
            type(exc).__name__,
        )
        return save_result(
            "failed",
            "Meta Conversions API request failed. Check backend logs.",
        )

    try:
        result = response.json()
    except ValueError:
        logger.error("Meta returned invalid JSON for event %s.", event_id)
        return save_result(
            "failed",
            "Meta returned an invalid response. Check backend logs.",
        )

    if not isinstance(result, dict) or result.get("events_received") != 1:
        logger.error("Meta did not accept purchase event %s.", event_id)
        return save_result(
            "failed",
            "Meta did not accept the Purchase event. Check backend logs.",
        )

    return save_result("sent")


        @app.post("/submit-upi-utr")
    def submit_upi_utr(
       req: UtrSubmitRequest,
       background_tasks: BackgroundTasks,
       auth_user=Depends(get_authenticated_user),
     ):
       verified_email = verify_email(str(req.email), auth_user)
       clean_utr = req.utr.strip().upper()
       db = get_supabase()

       existing = (
        db.table("upi_transactions")
        .select("id,status")
        .eq("utr", clean_utr)
        .limit(1)
        .execute()
    )
    if existing.data:
        raise HTTPException(
            status_code=409, detail="This UTR has already been submitted."
        )

    db.table("upi_transactions").insert(
        {
            "email": verified_email,
            "utr": clean_utr,
            "amount_inr": req.amount_inr,
            "status": "pending",
            "meta_marketing_consent": req.meta_marketing_consent,
            "meta_fbp": req.meta_fbp if req.meta_marketing_consent else None,
            "meta_fbc": req.meta_fbc if req.meta_marketing_consent else None,
            "created_at": datetime.now(timezone.utc).isoformat(),
        }
    ).execute()

    create_notification(
        verified_email,
        "UPI Payment Received for Verification",
        f"We received your UTR {clean_utr} (INR {req.amount_inr}). Credits will be added after admin approval.",
        notification_type="payment",
        send_email=True,
        background_tasks=background_tasks,
    )

    return {"success": True, "status": "pending", "utr": clean_utr}


       @app.post("/admin/approve-upi")
    def approve_upi_utr(
       req: ApproveUtrRequest,
       background_tasks: BackgroundTasks,
       auth_user=Depends(get_authenticated_user),
  ):
       admin_email = (auth_user.email or "").strip().lower()
    if not is_admin_email(admin_email):
        raise HTTPException(status_code=403, detail="Admin access required")

       clean_utr = req.utr.strip().upper()
       db = get_supabase()

       tx_res = (
        db.table("upi_transactions")
        .select("*")
        .eq("utr", clean_utr)
        .limit(1)
        .execute()
    )
    if not tx_res.data:
        raise HTTPException(status_code=404, detail="UTR not found")

    tx = tx_res.data[0]
    if tx.get("status") == "approved":
        meta_result = send_approved_upi_purchase_event(db, tx, clean_utr)
        return {
            "success": True,
            "status": "already_approved",
            "utr": clean_utr,
            "meta_purchase_status": meta_result["status"],
            "meta_purchase_error": meta_result["error"],
        }

    if tx.get("status") != "pending":
        raise HTTPException(
            status_code=400,
            detail="This payment is not pending approval",
        )

    amount_paid = int(tx["amount_inr"])

    if amount_paid < MIN_RECHARGE_INR:
        raise HTTPException(
            status_code=400,
            detail="Invalid recharge amount",
        )

    credits_to_add = money(
        amount_paid * RECHARGE_CREDITS_ADDED / RECHARGE_PRICE_INR
    )
    user_email = tx["email"].strip().lower()
    current_credits = get_user_credits(user_email)
    new_credits = money(current_credits + credits_to_add)

    db.table("users").update({"credits": new_credits}).eq("email", user_email).execute()
    db.table("upi_transactions").update({"status": "approved"}).eq(
        "utr", clean_utr
    ).execute()
    tx["status"] = "approved"
    meta_result = send_approved_upi_purchase_event(db, tx, clean_utr)

    create_notification(
        user_email,
        "Credits Approved",
        f"Your UTR {clean_utr} is approved. {credits_to_add} credits added (Total: {new_credits}).",
        notification_type="payment",
        send_email=True,
        background_tasks=background_tasks,
    )

    return {
        "success": True,
        "utr": clean_utr,
        "email": user_email,
        "new_credits": new_credits,
        "meta_purchase_status": meta_result["status"],
        "meta_purchase_error": meta_result["error"],
    }


      # ==================================================
      # CONVERSATIONS & MEMORY
      # ==================================================


       @app.get("/conversations")
    def list_conversations(
       email: EmailStr,
       auth_user=Depends(get_authenticated_user),
    ):
       verified_email = verify_email(str(email), auth_user)
       db = get_supabase()
    try:
        result = (
            db.table("chat_conversations")
            .select("id,title,summary,created_at,updated_at")
            .eq("user_email", verified_email)
            .order("updated_at", desc=True)
            .limit(50)
            .execute()
        )
        return {"success": True, "conversations": result.data or []}
     except Exception as exc:
        db_error("Chat history error", exc)


        @app.post("/conversations")
    def create_conversation(
        req: ConversationCreateRequest,
        auth_user=Depends(get_authenticated_user),
    ):
    verified_email = verify_email(str(req.email), auth_user)

    db = get_supabase()
    try:
        get_user_credits(verified_email)

        result = (
            db.table("chat_conversations")
            .insert(
                {
                    "user_email": verified_email,
                    "title": (req.title or "New Chat")[:100],
                }
            )
            .execute()
        )

        if not result.data:
            raise HTTPException(
                status_code=500,
                detail="Could not create conversation",
            )

        return {"success": True, "conversation": result.data[0]}

    except HTTPException:
        raise
    except Exception as exc:
        db_error("Create conversation error", exc)

         @app.get("/conversations/{conversation_id}/messages")
    def get_conversation_messages(
         conversation_id: str,
         email: EmailStr,
         auth_user=Depends(get_authenticated_user),
    ):
         verified_email = verify_email(str(email), auth_user)
         db = get_supabase()
    try:
        owner = (
            db.table("chat_conversations")
            .select("id")
            .eq("id", conversation_id)
            .eq("user_email", verified_email)
            .limit(1)
            .execute()
        )
    if not owner.data:
            raise HTTPException(status_code=404, detail="Conversation not found")

        result = (
            db.table("chat_messages")
            .select("id,role,content,model,created_at")
            .eq("conversation_id", conversation_id)
            .eq("user_email", verified_email)
            .order("created_at")
            .execute()
        )
    return {"success": True, "messages": result.data or []}
    except HTTPException:
    raise
    except Exception as exc:
        db_error("Messages error", exc)


         @app.get("/memory")
   def get_user_memory(
         email: EmailStr,
         auth_user=Depends(get_authenticated_user),
    ):
         verified_email = verify_email(str(email), auth_user)
         db = get_supabase()
    try:
         result = (
            db.table("user_memories")
            .select("memory_text,updated_at")
            .eq("user_email", verified_email)
            .limit(1)
            .execute()
           )
            memory = (
            result.data[0]
            if result.data
            else {"memory_text": "", "updated_at": None}
        )
        return {"success": True, "memory": memory}
    except Exception as exc:
        db_error("Memory read error", exc)


        @app.put("/memory")
def update_user_memory(
       req: MemoryUpdateRequest,
       auth_user=Depends(get_authenticated_user),
    ):
       verified_email = verify_email(str(req.email), auth_user)
       db = get_supabase()
 try:
        get_user_credits(verified_email)
        result = (
            db.table("user_memories")
            .upsert(
                {
                    "user_email": verified_email,
                    "memory_text": req.memory_text,
                    "updated_at": datetime.now(timezone.utc).isoformat(),
                }
            )
            .execute()
        )
        return {"success": True, "memory": result.data[0] if result.data else None}
    except HTTPException:
        raise
    except Exception as exc:
        db_error("Memory update error", exc)


# ==================================================
# GEMINI CHAT
# ==================================================


@app.post("/chat")
async def chat_endpoint(
    background_tasks: BackgroundTasks,
    prompt: str = Form(...),
    email: EmailStr = Form(...),
    conversation_id: Optional[str] = Form(None),
    language: str = Form("English"),
    language_change: bool = Form(False),
    model: Optional[str] = Form(None),
    file: Optional[UploadFile] = File(None),
    auth_user=Depends(get_authenticated_user),
):
    verified_email = verify_email(str(email), auth_user)
    prompt = prompt.strip()

    if not prompt:
        raise HTTPException(status_code=400, detail="Please enter a message.")

    if len(prompt) > 100000:
        raise HTTPException(
            status_code=400,
            detail="Message is too long. Maximum 100000 characters.",
        )

    if language not in SUPPORTED_CHAT_LANGUAGES:
        raise HTTPException(status_code=400, detail="Unsupported language.")

    default_model = (
        GEMINI_MODEL_NAME
        if GEMINI_MODEL_NAME in ALLOWED_GEMINI_MODELS
        else "gemini-3.5-flash-lite"
    )
    selected_model = model or default_model

    
    if selected_model not in ALLOWED_GEMINI_MODELS:
        raise HTTPException(
            status_code=400, detail="This Gemini model is not available."
        )

    if selected_model not in GEMINI_CHAT_TOKEN_RATES_PER_MILLION:
        raise HTTPException(
            status_code=500,
            detail="Gemini chat pricing is not configured for this model.",
        )
    if get_user_credits(verified_email) < GEMINI_CHAT_MINIMUM_CHARGE:
        raise HTTPException(
            status_code=402,
            detail="Insufficient credits. Please recharge to continue.",
        )

    client = get_gemini_client()
    db = get_supabase()


    try:
        if conversation_id:
            owner = (
                db.table("chat_conversations")
                .select("id")
                .eq("id", conversation_id)
                .eq("user_email", verified_email)
                .limit(1)
                .execute()
            )
            if not owner.data:
                raise HTTPException(
                    status_code=404, detail="Conversation not found."
                )
            current_conversation_id = conversation_id
        else:
            created = (
                db.table("chat_conversations")
                .insert(
                    {
                        "user_email": verified_email,
                        "title": prompt[:80] or "New Chat",
                    }
                )
                .execute()
            )
            if not created.data:
                raise HTTPException(
                    status_code=500, detail="Could not create conversation."
                )
            current_conversation_id = created.data[0]["id"]

        def _fetch_memory():
            return (
                db.table("user_memories")
                .select("memory_text")
                .eq("user_email", verified_email)
                .limit(1)
                .execute()
            )

        def _fetch_history():
            return (
                db.table("chat_messages")
                .select("role,content")
                .eq("conversation_id", current_conversation_id)
                .eq("user_email", verified_email)
                .order("created_at", desc=True)
                .limit(12)
                .execute()
            )

        memory_result, history_result = await asyncio.gather(
            asyncio.to_thread(_fetch_memory),
            asyncio.to_thread(_fetch_history),
        )

        raw_memory_text = (
            memory_result.data[0].get("memory_text", "")
            if memory_result.data
            else ""
        )

        locked_language = extract_locked_language(raw_memory_text)
        language_override = detect_language_override(
            prompt, locked_language or language
        )
        if language_change and language_override == (locked_language or language):
            active_language = language
        elif locked_language:
            active_language = language_override
        else:
            active_language = (
                language_override
                if language_override != language
                else detect_script_language(prompt) or "English"
            )

        if active_language not in SUPPORTED_CHAT_LANGUAGES:
            active_language = language

        if locked_language != active_language:
            raw_memory_text = upsert_language_in_memory(
                raw_memory_text, active_language
            )
            await asyncio.to_thread(
                lambda: db.table("user_memories")
                .upsert(
                    {
                        "user_email": verified_email,
                        "memory_text": raw_memory_text,
                        "updated_at": datetime.now(timezone.utc).isoformat(),
                    }
                )
                .execute()
            )

        memory_text = re.sub(
            r"(?im)^Preferred Language:\s*[^\r\n]*\r?\n?",
            "",
            raw_memory_text or "",
        ).strip()

        history = list(reversed(history_result.data or []))
        history_text = "\n".join(
            f"{'User' if item.get('role') == 'user' else 'Assistant'}: "
            f"{str(item.get('content', ''))[:1200]}"
            for item in history
        )

        context_payload = (
            f"Saved user memory:\n{memory_text[:16000]}\n\n"
            f"Recent conversation:\n{history_text}\n\n"
            f"Current user message:\n{prompt}"
        )

        contents = [context_payload]

        if file and file.filename:
            allowed_types = {
                "application/pdf",
                "image/jpeg",
                "image/png",
                "image/webp",
            }
            mime_type = file.content_type or ""
            if mime_type not in allowed_types:
                raise HTTPException(
                    status_code=415,
                    detail="Only PDF, JPEG, PNG and WebP files are supported.",
                )

            raw_bytes = await file.read()
            if len(raw_bytes) > 20 * 1024 * 1024:
                raise HTTPException(
                    status_code=413, detail="Maximum upload size is 20 MB."
                )

            contents.append(
                types.Part.from_bytes(data=raw_bytes, mime_type=mime_type)
            )

        system_instruction = build_sticky_language_instruction(active_language)
        generation_config = {
            "system_instruction": system_instruction,
            "temperature": 0.3,
        }
        if selected_model in GEMINI_CHAT_TOKEN_RATES_PER_MILLION:
            rates = GEMINI_CHAT_TOKEN_RATES_PER_MILLION[selected_model]
            token_count = await asyncio.to_thread(
                client.models.count_tokens,
                model=selected_model,
                contents=[system_instruction, *contents],
            )
            input_tokens = getattr(token_count, "total_tokens", None)
            if input_tokens is None:
                raise HTTPException(
                    status_code=502,
                    detail="Gemini did not return an input token estimate.",
                )

            max_output_tokens = GEMINI_CHAT_MAX_OUTPUT_TOKENS
            available_credits = await asyncio.to_thread(
                get_user_credits,
                verified_email,
            )
            input_charge = money(
                int(input_tokens) * rates["input"] / 1_000_000
            )
            output_budget = available_credits - input_charge - 0.01
            max_output_tokens = min(
                GEMINI_CHAT_MAX_OUTPUT_TOKENS,
                int(output_budget * 1_000_000 / rates["output"]),
            )
            if max_output_tokens < 1:
                raise HTTPException(
                    status_code=402,
                    detail="Insufficient credits for this Gemini model.",
                )

            generation_config["max_output_tokens"] = max_output_tokens

        response = await asyncio.to_thread(
            client.models.generate_content,
            model=selected_model,
            contents=contents,
            config=types.GenerateContentConfig(**generation_config),
        )

        reply = (response.text or "").strip()
        if not reply:
            raise HTTPException(
                status_code=502, detail="Gemini returned an empty response."
            )

        chat_charge = calculate_gemini_chat_charge(
            selected_model,
            getattr(response, "usage_metadata", None),
        )

       
        await asyncio.to_thread(get_user_credits, verified_email)

        def _complete_chat_transaction():
            return db.rpc(
                "complete_chat_and_deduct_credits",
                {
                    "p_email": verified_email,
                    "p_conversation_id": current_conversation_id,
                    "p_prompt": prompt,
                    "p_reply": reply,
                    "p_model": selected_model,
                    "p_amount": chat_charge,
                    "p_deduct": True,
                },
            ).execute()

        try:
            transaction_result = await asyncio.to_thread(
                _complete_chat_transaction
            )

            if transaction_result.data is None:
                raise HTTPException(
                    status_code=500,
                    detail="Chat transaction returned no result.",
                )

            remaining = money(transaction_result.data)

        except HTTPException:
            raise

        except Exception as exc:
            error_message = str(exc).lower()

            if "insufficient credits" in error_message:
                raise HTTPException(
                    status_code=402,
                    detail="Insufficient credits. Please recharge to continue.",
                )

            print(
                f"Chat transaction error: {type(exc).__name__}: {exc}"
            )

            raise HTTPException(
                status_code=500,
                detail="Could not save chat or update credits.",
            )



        background_tasks.add_task(
            update_user_memory_background,
            verified_email,
            raw_memory_text,
            prompt,
            reply,
            selected_model,
        )

        return {
            "success": True,
            "reply": reply,
            "language": active_language,
            "model": selected_model,
            "conversation_id": current_conversation_id,
            "charged_credits": chat_charge,
            "remaining_credits": remaining,
        }
    except HTTPException:
        raise
    except Exception as exc:
        print(f"Chat error: {type(exc).__name__}: {exc}")
        raise HTTPException(
            status_code=500, detail="Chat request failed. Check backend logs."
        )


# ==================================================
# IMAGE PRICING
# API cost + 50% markup
# USD/INR conversion assumption: ₹95
# ==================================================

USD_TO_INR = 95.0
PROFIT_MARKUP = 1.50

SDXL_API_COST_USD = 0.0012

NANO_BANANA_API_COST_USD = {
    "1K": 0.02,
    "2K": 0.03,
    "4K": 0.045,
    "8K": 0.09,
}

NANO_BANANA_CUSTOMER_PRICES = {
    "1K": 3.80,
    "2K": 5.70,
    "4K": 8.55,
    "8K": 17.10,
}

IMAGE_MODEL_CUSTOMER_PRICES = {
    "nano-banana-3": NANO_BANANA_CUSTOMER_PRICES,
    "nano-banana-pro": {"1K": 12.83, "2K": 12.83, "4K": 17.10},
    "nano-banana-3-layer-decomposition": NANO_BANANA_CUSTOMER_PRICES,
    "nano-banana-3-upscale": NANO_BANANA_CUSTOMER_PRICES,
    "kling-4-0/image": {"2K": 10.74, "4K": 16.15, "8K": 26.89},
    "black-forest-labs/flux-1.1-pro": {"1K": 5.70},
}

KLING_LONG_IMAGE_CUSTOMER_PRICES = {
    "short": {"1K": 40.38, "2K": 48.45},
    "medium": {"1K": 80.28, "2K": 94.05},
    "long": {"1K": 133.95, "2K": 147.25},
}

IMAGE_REFERENCE_CUSTOMER_CHARGE = 0.48


def calculate_image_charge(api_cost_usd: float) -> float:
    return money(
        api_cost_usd * USD_TO_INR * PROFIT_MARKUP
    )




# ==================================================
# IMAGE GENERATION - REPLICATE & KIE AI
# API COST + 50% MARKUP
# ==================================================


@app.post("/generate-image")
def generate_image(
    req: ImageGenerateRequest,
    auth_user=Depends(get_authenticated_user),
):
    verified_email = verify_email(str(req.email), auth_user)

    if not REPLICATE_API_TOKEN:
        raise HTTPException(
            status_code=500,
            detail="REPLICATE_API_TOKEN is missing",
        )

    charge = calculate_image_charge(SDXL_API_COST_USD)

    if get_user_credits(verified_email) < charge:
        raise HTTPException(
            status_code=402,
            detail=f"Insufficient credits ({charge} required)",
        )

    try:
        output = replicate.run(
            "stability-ai/sdxl:39ed52f2a78e934b3ba6e2a89f5b1c712de7dfea535525255b1aa35c5565e08b",
            input={"prompt": req.prompt},
        )

        image_url = extract_media_url(output)

        remaining = deduct_credits(
            verified_email,
            charge,
        )

        return {
            "success": True,
            "image_url": image_url,
            "charged_credits": charge,
            "remaining_credits": remaining,
        }

    except HTTPException:
        raise

    except Exception as exc:
        print(
            f"Replicate image error: {type(exc).__name__}: {exc}"
        )

        raise HTTPException(
            status_code=502,
            detail="Image generation failed. Check backend logs.",
        )


@app.post("/generate-image-kie")
async def generate_image_kie(
    req: NanoBananaRequest,
    auth_user=Depends(get_authenticated_user),
):
    verified_email = verify_email(str(req.email), auth_user)

    model = req.model
    supported_models = {
        "nano-banana-3",
        "nano-banana-pro",
        "nano-banana-3-layer-decomposition",
        "nano-banana-3-upscale",
        "kling-4-0/image",
        "kling-4-0/long-image",
        "black-forest-labs/flux-1.1-pro",
    }
    if model not in supported_models:
        raise HTTPException(status_code=400, detail="Unsupported image model")

    if model == "black-forest-labs/flux-1.1-pro":
        if not REPLICATE_API_TOKEN:
            raise HTTPException(
                status_code=500,
                detail="REPLICATE_API_TOKEN is missing",
            )
    elif not KIE_API_KEY:
        raise HTTPException(
            status_code=500,
            detail="KIE_API_KEY is missing",
        )

    image_url = (req.image_url or "").strip()
    if image_url and not image_url.startswith("https://"):
        raise HTTPException(status_code=400, detail="Image URL must use HTTPS")

    prompt_required = model != "nano-banana-3-upscale"
    if prompt_required and not req.prompt.strip():
        raise HTTPException(status_code=400, detail="Prompt is required")

    reference_required_models = {
        "nano-banana-3-layer-decomposition",
        "nano-banana-3-upscale",
        "kling-4-0/long-image",
    }
    if model in reference_required_models and not image_url:
        raise HTTPException(
            status_code=400,
            detail="A public HTTPS image URL is required for this model",
        )

    if req.aspect_ratio not in {
        "1:1", "16:9", "9:16", "4:3", "3:4", "3:2", "2:3",
        "5:4", "4:5", "21:9", "auto",
    }:
        raise HTTPException(status_code=400, detail="Invalid aspect ratio")
    if model == "nano-banana-3" and req.background not in {
        "auto", "transparent", "opaque",
    }:
        raise HTTPException(status_code=400, detail="Invalid background")

    if model == "nano-banana-3":
        valid_resolutions = {"1K", "2K", "4K", "8K"}
    elif model == "nano-banana-pro":
        valid_resolutions = {"1K", "2K", "4K"}
    elif model == "black-forest-labs/flux-1.1-pro":
        valid_resolutions = {"1K"}
    elif model == "kling-4-0/image":
        valid_resolutions = {"2K", "4K", "8K"}
    elif model == "kling-4-0/long-image":
        valid_resolutions = {"1K", "2K"}
    else:
        valid_resolutions = {"1K", "2K", "4K", "8K"}

    if req.resolution not in valid_resolutions:
        raise HTTPException(status_code=400, detail="Invalid resolution for image model")

    if model == "black-forest-labs/flux-1.1-pro":
        unit_price = IMAGE_MODEL_CUSTOMER_PRICES[model][req.resolution]
    elif model == "kling-4-0/long-image":
        if req.long_image_length not in KLING_LONG_IMAGE_CUSTOMER_PRICES:
            raise HTTPException(status_code=400, detail="Invalid product page length")
        unit_price = KLING_LONG_IMAGE_CUSTOMER_PRICES[req.long_image_length][req.resolution]
    else:
        unit_price = IMAGE_MODEL_CUSTOMER_PRICES[model][req.resolution]

    if model != "kling-4-0/image" and req.image_count != 1:
        raise HTTPException(
            status_code=400,
            detail="Multiple outputs are only supported by Kling Image 4.0",
        )

    requested_count = req.image_count if model == "kling-4-0/image" else 1
    reference_charge = (
        IMAGE_REFERENCE_CUSTOMER_CHARGE
        if image_url and model in {"kling-4-0/image", "kling-4-0/long-image"}
        else 0
    )
    estimated_charge = money(unit_price * requested_count + reference_charge)

    if get_user_credits(verified_email) < estimated_charge:
        raise HTTPException(
            status_code=402,
            detail=f"Insufficient credits ({estimated_charge} required)",
        )

    if model == "black-forest-labs/flux-1.1-pro":
        try:
            output = await asyncio.to_thread(
                replicate.run,
                model,
                input={
                    "prompt": req.prompt.strip(),
                    "aspect_ratio": req.aspect_ratio,
                    "output_format": "webp",
                    "output_quality": 80,
                    "safety_tolerance": 2,
                    "prompt_upsampling": True,
                },
            )
            image_url = extract_media_url(output)
        except HTTPException:
            raise
        except Exception as exc:
            print(f"Replicate FLUX image error: {type(exc).__name__}: {exc}")
            raise HTTPException(
                status_code=502,
                detail="FLUX image generation failed. Check backend logs.",
            )

        charge = money(unit_price)
        remaining = deduct_credits(verified_email, charge)
        return {
            "success": True,
            "model": model,
            "resolution": None,
            "image_url": image_url,
            "image_urls": [image_url],
            "charged_credits": charge,
            "remaining_credits": remaining,
        }

    if model in {"nano-banana-3", "nano-banana-pro"}:
        input_data = {
            "prompt": req.prompt.strip(),
            "image_input": [image_url] if image_url else [],
            "aspect_ratio": req.aspect_ratio,
            "resolution": req.resolution,
        }
        if model == "nano-banana-3":
            input_data["background"] = req.background
        else:
            input_data["output_format"] = "png"
    elif model == "nano-banana-3-layer-decomposition":
        input_data = {
            "image_url": image_url,
            "prompt": req.prompt.strip(),
            "resolution": req.resolution,
            "num_layers": req.num_layers,
        }
    elif model == "nano-banana-3-upscale":
        input_data = {
            "image_url": image_url,
            "resolution": req.resolution,
            "output_format": "png",
        }
    elif model == "kling-4-0/image":
        input_data = {
            "prompt": req.prompt.strip(),
            "mode": "default",
            "resolution": req.resolution.lower(),
            "aspect_ratio": req.aspect_ratio,
            "count": requested_count,
        }
        if image_url:
            input_data["image_urls"] = [image_url]
    else:
        input_data = {
            "skill": "ecommerce",
            "prompt": req.prompt.strip(),
            "image_urls": [image_url],
            "length": req.long_image_length,
            "resolution": req.resolution.lower(),
        }

    headers = {
        "Authorization": f"Bearer {KIE_API_KEY}",
        "Content-Type": "application/json",
    }

    try:
        async with httpx.AsyncClient(timeout=30) as client:
            create_response = await client.post(
                "https://api.kie.ai/api/v1/jobs/createTask",
                headers=headers,
                json={"model": model, "input": input_data},
            )

            create_response.raise_for_status()
            create_data = create_response.json()
            if create_data.get("code") not in (None, 200):
                raise HTTPException(
                    status_code=502,
                    detail=create_data.get("msg") or "KIE task creation failed",
                )

            task_id = (
                create_data.get("data", {}).get("taskId")
                or create_data.get("taskId")
            )

            if not task_id:
                raise HTTPException(
                    status_code=502,
                    detail="KIE task ID missing",
                )

            for _ in range(60):
                await asyncio.sleep(3)

                status_response = await client.get(
                    "https://api.kie.ai/api/v1/jobs/recordInfo",
                    headers=headers,
                    params={"taskId": task_id},
                )

                status_response.raise_for_status()
                status_data = status_response.json()
                task_data = status_data.get("data", {})
                state = str(task_data.get("state", "")).lower()

                if state == "success":
                    image_urls = extract_kie_media_urls(task_data)
                    if not image_urls:
                        raise HTTPException(
                            status_code=502,
                            detail="Generated image URL missing",
                        )

                    delivered_urls = image_urls[:requested_count]
                    charge = money(
                        unit_price * len(delivered_urls) + reference_charge
                    )

                    remaining = deduct_credits(
                        verified_email,
                        charge,
                    )

                    return {
                        "success": True,
                        "model": model,
                        "resolution": req.resolution,
                        "image_url": delivered_urls[0],
                        "image_urls": delivered_urls,
                        "charged_credits": charge,
                        "remaining_credits": remaining,
                    }

                if state in {"fail", "failed", "error"}:
                    raise HTTPException(
                        status_code=502,
                        detail="KIE image generation failed",
                    )

            raise HTTPException(
                status_code=504,
                detail="Image generation timed out",
            )

    except HTTPException:
        raise

    except httpx.HTTPError as exc:
        print(
            f"KIE HTTP error: {type(exc).__name__}: {exc}"
        )

        raise HTTPException(
            status_code=502,
            detail="KIE API request failed",
        )

    except Exception as exc:
        print(
            f"KIE image error: {type(exc).__name__}: {exc}"
        )

        raise HTTPException(
            status_code=502,
            detail="KIE image generation failed",
        )


# ==================================================
# KIE MUSIC & AUDIO GENERATION
# ==================================================

async def run_kie_task(model_id: str, input_data: dict) -> dict:
    if not KIE_API_KEY:
        raise HTTPException(status_code=500, detail="KIE_API_KEY is missing")

    headers = {
        "Authorization": f"Bearer {KIE_API_KEY}",
        "Content-Type": "application/json",
    }

    async with httpx.AsyncClient(timeout=45) as client:
        create_response = await client.post(
            "https://api.kie.ai/api/v1/jobs/createTask",
            headers=headers,
            json={"model": model_id, "input": input_data},
        )
        create_response.raise_for_status()
        create_data = create_response.json()
        if create_data.get("code") not in (None, 200):
            raise HTTPException(status_code=502, detail="KIE task creation failed")

        task_id = (create_data.get("data") or {}).get("taskId") or create_data.get("taskId")
        if not task_id:
            if "isAvailable" in (create_data.get("data") or {}):
                return {
                    "taskId": None,
                    "state": "success",
                    "resultJson": json.dumps(create_data["data"]),
                }
            raise HTTPException(status_code=502, detail="KIE task ID missing")

        for _ in range(120):
            await asyncio.sleep(5)
            status_response = await client.get(
                "https://api.kie.ai/api/v1/jobs/recordInfo",
                headers=headers,
                params={"taskId": task_id},
            )
            status_response.raise_for_status()
            task_data = status_response.json().get("data") or {}
            state = str(task_data.get("state", "")).lower()
            if state == "success":
                task_data["taskId"] = task_id
                return task_data
            if state in {"fail", "failed", "error"}:
                raise HTTPException(status_code=502, detail="KIE generation failed")

    raise HTTPException(status_code=504, detail="KIE generation timed out")


def extract_kie_media_urls(task_data: dict) -> list[str]:
    result = task_data.get("resultJson") or {}
    if isinstance(result, str):
        try:
            result = json.loads(result)
        except json.JSONDecodeError as exc:
            raise HTTPException(status_code=502, detail="KIE returned invalid result data") from exc

    urls: list[str] = []
    url_keys = {
        "url", "audioUrl", "audio_url", "videoUrl", "video_url",
        "imageUrl", "image_url", "resultUrl", "result_url",
        "streamAudioUrl", "stream_audio_url", "midiUrl", "midi_url",
        "downloadUrl", "download_url", "wavUrl", "wav_url",
        "coverUrl", "cover_url", "mediaUrl", "media_url",
    }

    def visit(value):
        if isinstance(value, dict):
            for key, child in value.items():
                if key in url_keys and isinstance(child, str) and child.startswith("https://"):
                    if child not in urls:
                        urls.append(child)
                elif isinstance(child, (dict, list)):
                    visit(child)
        elif isinstance(value, list):
            for child in value:
                if isinstance(child, str) and child.startswith("https://"):
                    if child not in urls:
                        urls.append(child)
                else:
                    visit(child)

    visit(result)
    return urls


MUSIC_TOOL_SCHEMAS = {
    "ai-music-api/generate": {
        "required": {"custom_mode", "instrumental", "model"},
        "allowed": {
            "custom_mode", "max_mode", "instrumental", "model", "prompt",
            "title", "style", "negative_tags", "duration", "persona_id",
            "persona_model", "lyrics", "vocal_gender", "audio_weight",
            "style_weight", "weirdness_constraint", "variety",
        },
        "price": 8.55,
    },
    "ai-music-api/create-voice": {
        "required": {"task_id", "verify_url"},
        "allowed": {
            "task_id", "verify_url", "voice_name", "description", "style",
            "singer_skill_level",
        },
        "price": 0,
    },
    "ai-music-api/remove-fx": {
        "required": {"taskId", "audioId"},
        "allowed": {"taskId", "audioId"},
        "price": 8.55,
    },
    "ai-music-api/speech": {
        "required": {"model", "custom_mode", "prompt"},
        "allowed": {
            "model", "custom_mode", "prompt", "title", "style",
            "lyrics", "instrumental",
        },
        "price": 8.55,
    },
    "ai-music-api/extend": {
        "required": {"audioId", "model", "continueAt"},
        "allowed": {
            "taskId", "audioId", "model", "max_mode", "instrumental",
            "lyrics", "style", "title", "continueAt", "vocal_gender",
            "style_weight", "weirdness_constraint", "audio_weight", "variety",
            "negative_tags", "persona_id", "persona_model",
        },
        "price": 8.55,
    },
    "ai-music-api/sounds": {
        "required": {"model", "prompt"},
        "allowed": {
            "model", "prompt", "grabLyrics", "sound_loop", "sound_tempo",
            "sound_key",
        },
        "price": 1.78,
    },
    "ai-music-api/generate-persona": {
        "required": {
            "taskId", "audioId", "name", "description", "vocalStart", "vocalEnd",
        },
        "allowed": {
            "taskId", "audioId", "name", "description", "vocalStart", "vocalEnd",
            "style",
        },
        "price": 0,
    },
    "ai-music-api/timeStamped-lyrics": {
        "required": {"taskId", "audioId"},
        "allowed": {"taskId", "audioId"},
        "price": 0.36,
    },
    "ai-music-api/check-voice": {
        "required": {"task_id"},
        "allowed": {"task_id"},
        "price": 0,
    },
    "ai-music-api/replace-section": {
        "required": {
            "taskId", "audioId", "prompt", "tags", "title", "infillStartS",
            "infillEndS", "fullLyrics",
        },
        "allowed": {
            "taskId", "audioId", "max_mode", "prompt", "tags", "title",
            "infillStartS", "infillEndS", "negative_tags", "fullLyrics",
            "lyrics", "vocal_gender", "style_weight", "weirdness_constraint",
            "audio_weight", "variety", "persona_id",
        },
        "price": 3.56,
    },
    "ai-music-api/cover-generate": {
        "required": {"taskId"},
        "allowed": {"taskId"},
        "price": 0,
    },
    "ai-music-api/generate-lyrics": {
        "required": {"prompt"},
        "allowed": {"prompt"},
        "price": 1,
    },
    "ai-music-api/boost-music-style": {
        "required": {"content"},
        "allowed": {"content"},
        "price": 1,
    },
    "ai-music-api/add-vocals": {
        "required": {"model", "uploadUrl", "title", "style"},
        "allowed": {
            "model", "max_mode", "uploadUrl", "title", "style", "lyrics",
            "negative_tags", "vocal_gender", "style_weight",
            "weirdness_constraint", "audio_weight", "variety", "persona_id",
            "persona_model",
        },
        "price": 8.55,
    },
    "ai-music-api/separate-vocals": {
        "required": {"taskId", "audioId", "type"},
        "allowed": {"taskId", "audioId", "type", "stem_name"},
        "price": 7.13,
    },
    "ai-music-api/generate-midi-from-audio": {
        "required": {"taskId"},
        "allowed": {"taskId", "audioId"},
        "price": 0,
    },
    "ai-music-api/create-music-video": {
        "required": {"taskId", "audioId"},
        "allowed": {"taskId", "audioId", "author", "domainName"},
        "price": 1.43,
    },
    "ai-music-api/upload-and-extend-audio": {
        "required": {"model", "uploadUrl"},
        "allowed": {
            "model", "max_mode", "uploadUrl", "instrumental", "lyrics", "title",
            "style", "continueAt", "vocal_gender", "style_weight",
            "weirdness_constraint", "audio_weight", "variety", "negative_tags",
            "persona_id", "persona_model",
        },
        "price": 8.55,
    },
    "ai-music-api/upload-and-cover-audio": {
        "required": {"model", "uploadUrl", "title", "style"},
        "allowed": {
            "model", "max_mode", "uploadUrl", "title", "style", "lyrics",
            "negative_tags", "vocal_gender", "style_weight",
            "weirdness_constraint", "audio_weight", "variety", "persona_id",
            "persona_model",
        },
        "price": 8.55,
    },
    "ai-music-api/add-instrumental": {
        "required": {"taskId", "audioId", "model"},
        "allowed": {
            "taskId", "audioId", "model", "max_mode", "title", "style",
            "duration", "instrumental", "lyrics", "negative_tags",
            "vocal_gender", "style_weight", "weirdness_constraint",
            "audio_weight", "variety", "persona_id", "persona_model",
        },
        "price": 8.55,
    },
    "ai-music-api/convert-to-wav-format": {
        "required": {"taskId", "audioId"},
        "allowed": {"taskId", "audioId"},
        "price": 1,
    },
}


@app.post("/music-tool")
async def run_music_tool(
    req: MusicToolRequest,
    auth_user=Depends(get_authenticated_user),
):
    email = verify_email(str(req.email), auth_user)
    schema = MUSIC_TOOL_SCHEMAS.get(req.model)
    if schema is None:
        raise HTTPException(status_code=400, detail="Unsupported music tool")

    params = req.parameters
    unknown = set(params) - schema["allowed"]
    if unknown:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported input field: {sorted(unknown)[0]}",
        )

    missing = [
        field for field in schema["required"]
        if params.get(field) is None or params.get(field) == ""
    ]
    if missing:
        raise HTTPException(
            status_code=400,
            detail=f"Required input missing: {', '.join(sorted(missing))}",
        )

    for key, value in params.items():
        if isinstance(value, str) and not value.strip():
            raise HTTPException(status_code=400, detail=f"{key} cannot be empty")
        if key in {"uploadUrl", "verify_url"} and (
            not isinstance(value, str) or not value.startswith("https://")
        ):
            raise HTTPException(status_code=400, detail=f"{key} must be an HTTPS URL")
        if key in {
            "duration", "continueAt", "infillStartS", "infillEndS",
            "vocalStart", "vocalEnd", "sound_tempo", "audio_weight",
            "style_weight", "weirdness_constraint", "variety",
        }:
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                raise HTTPException(status_code=400, detail=f"{key} must be numeric")
        elif key in {"custom_mode", "max_mode", "instrumental", "grabLyrics", "sound_loop"}:
            if not isinstance(value, bool):
                raise HTTPException(status_code=400, detail=f"{key} must be a boolean")
        elif not isinstance(value, str):
            raise HTTPException(status_code=400, detail=f"{key} must be text")

    text_limits = {
        "prompt": 5000,
        "content": 3000,
        "title": 100,
        "style": 1000,
        "lyrics": 5000,
        "negative_tags": 1000,
        "fullLyrics": 5000,
        "tags": 1000,
        "name": 100,
        "description": 2000,
        "voice_name": 100,
        "singer_skill_level": 100,
        "stem_name": 100,
        "author": 50,
        "domainName": 50,
        "sound_key": 32,
    }
    for key, limit in text_limits.items():
        if isinstance(params.get(key), str) and len(params[key]) > limit:
            raise HTTPException(status_code=400, detail=f"{key} exceeds {limit} characters")

    for key, minimum, maximum in (
        ("duration", 10, 360),
        ("continueAt", 0.01, 360),
        ("infillStartS", 0, 360),
        ("infillEndS", 0.01, 360),
        ("vocalStart", 0, 360),
        ("vocalEnd", 0.01, 360),
        ("sound_tempo", 1, 300),
        ("audio_weight", 0, 1),
        ("style_weight", 0, 1),
        ("weirdness_constraint", 0, 1),
        ("variety", 0, 4),
    ):
        value = params.get(key)
        if value is not None and not minimum <= value <= maximum:
            raise HTTPException(
                status_code=400,
                detail=f"{key} must be between {minimum} and {maximum}",
            )

    if "model" in params and params["model"] not in {"V6", "V6_MINI", "V6_WILD"}:
        raise HTTPException(status_code=400, detail="Unsupported KIE music model")
    if "vocal_gender" in params and params["vocal_gender"] not in {"m", "f"}:
        raise HTTPException(status_code=400, detail="vocal_gender must be m or f")
    if "singer_skill_level" in params and params["singer_skill_level"] not in {
        "beginner", "intermediate", "advanced", "professional",
    }:
        raise HTTPException(status_code=400, detail="Unsupported singer skill level")
    if (
        req.model == "ai-music-api/replace-section"
        and params["infillEndS"] <= params["infillStartS"]
    ):
        raise HTTPException(status_code=400, detail="infillEndS must be after infillStartS")
    if (
        req.model == "ai-music-api/generate-persona"
        and params["vocalEnd"] <= params["vocalStart"]
    ):
        raise HTTPException(status_code=400, detail="vocalEnd must be after vocalStart")
    if req.model == "ai-music-api/generate-lyrics" and len(params["prompt"]) > 200:
        raise HTTPException(status_code=400, detail="Lyrics prompt must be 200 characters or fewer")
    if req.model == "ai-music-api/sounds" and len(params["prompt"]) > 500:
        raise HTTPException(status_code=400, detail="Sound prompt must be 500 characters or fewer")

    if req.model == "ai-music-api/separate-vocals":
        separation_prices = {
            "separate_vocal": 7.13,
            "split_stem_advanced": 14.25,
            "split_stem": 35.63,
        }
        if params["type"] not in separation_prices:
            raise HTTPException(status_code=400, detail="Unsupported separation type")
        if params["type"] == "split_stem_advanced" and not params.get("stem_name"):
            raise HTTPException(status_code=400, detail="stem_name is required for advanced split")
        charge = separation_prices[params["type"]]
    else:
        charge = schema["price"]
        if params.get("max_mode") is True:
            charge = 7.13 if req.model == "ai-music-api/replace-section" else 17.10

    if req.model == "ai-music-api/generate":
        custom_mode = params.get("custom_mode", False)
        if custom_mode:
            if not params.get("title") or not any(
                params.get(field) for field in ("style", "lyrics", "negative_tags")
            ):
                raise HTTPException(
                    status_code=400,
                    detail="Custom mode needs a title and at least one of style, lyrics, or negative_tags",
                )
        elif not params.get("prompt"):
            raise HTTPException(status_code=400, detail="Prompt is required")

    charge = money(charge)
    if charge > 0 and get_user_credits(email) < charge:
        raise HTTPException(status_code=402, detail=f"Insufficient credits ({charge} required)")

    input_data = {
        key: value.strip() if isinstance(value, str) else value
        for key, value in params.items()
    }

    try:
        task_data = await run_kie_task(req.model, input_data)
        media_urls = extract_kie_media_urls(task_data)
        result = task_data.get("resultJson") or {}
        if isinstance(result, str):
            try:
                result = json.loads(result)
            except json.JSONDecodeError as exc:
                raise HTTPException(status_code=502, detail="KIE returned invalid result data") from exc

        audio_ids = []
        if isinstance(result, dict):
            for item in result.get("data", []) if isinstance(result.get("data"), list) else []:
                if isinstance(item, dict) and item.get("id") is not None:
                    audio_ids.append(str(item["id"]))

        remaining = deduct_credits(email, charge) if charge > 0 else get_user_credits(email)
        return {
            "success": True,
            "model": req.model,
            "task_id": task_data.get("taskId"),
            "audio_ids": audio_ids,
            "media_urls": media_urls,
            "audio_url": media_urls[0] if media_urls else None,
            "result": result,
            "charged_credits": charge,
            "remaining_credits": remaining,
        }
    except HTTPException:
        raise
    except httpx.HTTPError as exc:
        print(f"KIE music-tool HTTP error: {type(exc).__name__}: {exc}")
        raise HTTPException(status_code=502, detail="KIE music request failed")


@app.post("/generate-music")
async def generate_music(
    req: MusicGenerateRequest,
    auth_user=Depends(get_authenticated_user),
):
    email = verify_email(str(req.email), auth_user)
    if req.model not in {"V6", "V6.1", "V6 Wild", "V6.1 Wild", "V6 Mini"}:
        raise HTTPException(status_code=400, detail="Unsupported music model")

    if req.custom_mode:
        if not req.title or not any((req.style, req.lyrics, req.negative_tags)):
            raise HTTPException(
                status_code=400,
                detail="Custom mode needs a title and at least one of style, lyrics, or negative_tags",
            )
    elif not req.prompt.strip():
        raise HTTPException(status_code=400, detail="Prompt is required")

    charge = 8.55 * (2 if req.max_mode else 1)
    if get_user_credits(email) < charge:
        raise HTTPException(status_code=402, detail="Insufficient credits")

    try:
        input_data = {
            "custom_mode": req.custom_mode,
            "instrumental": req.instrumental,
            "model": req.model,
        }
        if req.max_mode:
            input_data["max_mode"] = True
        if req.custom_mode:
            input_data.update({
                "title": req.title,
                "style": req.style,
                "lyrics": req.lyrics,
                "negative_tags": req.negative_tags,
                "duration": req.duration,
                "persona_id": req.persona_id,
                "vocal_gender": req.vocal_gender,
                "audio_weight": req.audio_weight,
                "style_weight": req.style_weight,
                "weirdness_constraint": req.weirdness_constraint,
                "variety": req.variety,
            })
        else:
            input_data["prompt"] = req.prompt.strip()
        task_data = await run_kie_task(
            "ai-music-api/generate",
            {key: value for key, value in input_data.items() if value is not None},
        )
        media_urls = extract_kie_media_urls(task_data)
        if not media_urls:
            raise HTTPException(status_code=502, detail="KIE returned no audio URL")

        result = task_data.get("resultJson") or {}
        if isinstance(result, str):
            try:
                result = json.loads(result)
            except json.JSONDecodeError as exc:
                raise HTTPException(status_code=502, detail="KIE returned invalid result data") from exc
        audio_ids = [
            str(item["id"])
            for item in result.get("data", [])
            if isinstance(item, dict) and item.get("id") is not None
        ] if isinstance(result, dict) and isinstance(result.get("data"), list) else []
        remaining = deduct_credits(email, charge)
        return {
            "success": True,
            "model": req.model,
            "task_id": task_data.get("taskId"),
            "audio_ids": audio_ids,
            "audio_url": media_urls[0],
            "audio_urls": media_urls,
            "charged_credits": charge,
            "remaining_credits": remaining,
        }
    except HTTPException:
        raise
    except httpx.HTTPError as exc:
        print(f"KIE music HTTP error: {type(exc).__name__}: {exc}")
        raise HTTPException(status_code=502, detail="KIE music request failed")


AUDIO_MODEL_PRICES = {
    "bytedance/seed-audio-1-5-text-to-audio": 0.33,
    "bytedance/seed-audio-1-5-video-to-audio": 1.93,
    "bytedance/seed-audio-1-5-video-dubbing": 1.29,
}


@app.post("/generate-audio")
async def generate_audio(
    req: AudioGenerateRequest,
    auth_user=Depends(get_authenticated_user),
):
    email = verify_email(str(req.email), auth_user)
    model_id = req.model

    if model_id == "bytedance/seed-audio-1-5-text-to-audio":
        if not req.prompt.strip():
            raise HTTPException(status_code=400, detail="Prompt is required")
        input_data = {
            "prompt": f"{req.prompt.strip()} Create about {req.duration_seconds} seconds of audio.",
            "output_format": "mp3",
        }
        charge = money(req.duration_seconds * AUDIO_MODEL_PRICES[model_id])
    elif model_id in {
        "bytedance/seed-audio-1-5-video-to-audio",
        "bytedance/seed-audio-1-5-video-dubbing",
    }:
        if not req.source_url or not req.source_url.startswith("https://"):
            raise HTTPException(status_code=400, detail="A public HTTPS video URL is required")
        if model_id.endswith("video-to-audio"):
            if not req.prompt.strip():
                raise HTTPException(status_code=400, detail="Prompt is required")
            input_data = {
                "prompt": req.prompt.strip(),
                "video_url": req.source_url,
                "output_format": "mp3",
            }
        else:
            input_data = {
                "video_url": req.source_url,
                "target_language": req.target_language,
                "output_format": "mp3",
            }
        charge = money(req.duration_seconds * AUDIO_MODEL_PRICES[model_id])
    elif model_id == "bytedance/seed-audio-1-5-audio-separation":
        if not req.source_url or not req.source_url.startswith("https://"):
            raise HTTPException(status_code=400, detail="A public HTTPS audio URL is required")
        input_data = {
            "audio_url": req.source_url,
            "output_format": "mp3",
        }
        charge = money(req.duration_seconds * req.track_count * 6.42 / 60)
    else:
        raise HTTPException(status_code=400, detail="Unsupported audio model")

    if get_user_credits(email) < charge:
        raise HTTPException(status_code=402, detail=f"Insufficient credits ({charge} required)")

    try:
        task_data = await run_kie_task(model_id, input_data)
        media_urls = extract_kie_media_urls(task_data)
        if not media_urls:
            raise HTTPException(status_code=502, detail="KIE returned no audio URL")

        remaining = deduct_credits(email, charge)
        return {
            "success": True,
            "model": model_id,
            "audio_url": media_urls[0],
            "audio_urls": media_urls,
            "charged_credits": charge,
            "remaining_credits": remaining,
        }
    except HTTPException:
        raise
    except httpx.HTTPError as exc:
        print(f"KIE audio HTTP error: {type(exc).__name__}: {exc}")
        raise HTTPException(status_code=502, detail="KIE audio request failed")


# ==================================================
# VIDEO STUDIO - KIE AI + FAL.AI
# 1 CREDIT = ₹1
# Charge only after successful generation
# ==================================================

VIDEO_MODEL_PRICES = {
    "seedance-2-6-flash": {
        "provider": "kie",
        "model_id": "bytedance/seedance-2-6-flash",
        "prices": {
            "720p": {"with_video": 38.48, "without_video": 63.18},
            "1080p": {"with_video": 95.48, "without_video": 159.13},
            "4k": {"with_video": 157.23, "without_video": 253.65},
        },
    },
    "pixverse-v7": {
        "provider": "kie",
        "model_id": "pixverse-v7/text-to-video",
        "prices": {"480p": 7.00, "720p": 14.00, "1080p": 27.00, "2k": 51.00},
    },
    "kling-4-5-preview": {
        "provider": "kie",
        "model_id": "kling-4.5-preview/text-to-video",
        "prices": {
            "480p": 8.42,
            "1080p": 31.50,
        },
    },
    "kling-4.5-preview/image-to-video": {
        "provider": "kie",
        "model_id": "kling-4.5-preview/image-to-video",
        "prices": {"480p": 8.42, "1080p": 31.50},
    },

    "muse-video-2": {
        "provider": "fal",
        "model_id": "meta/muse-video-2/text-to-video",
        "prices": {"720p": 15.20},
    },
    "meta/muse-video-2/image-to-video": {
        "provider": "fal",
        "model_id": "meta/muse-video-2/image-to-video",
        "prices": {"720p": 11.40},
    },
    "bytedance/seedance-2.6/reference-to-video": {
        "provider": "fal",
        "model_id": "bytedance/seedance-2.6/reference-to-video",
        "prices": {"720p": 71.93, "1080p": 177.39, "4k": 287.71},
    },
    "kling/v4.5-preview/image-to-video": {
        "provider": "fal",
        "model_id": "kling/v4.5-preview/image-to-video",
        "prices": {"480p": 9.00, "1080p": 35.00},
    },
    "h3-max": {
        "provider": "fal",
        "model_id": "minimax/h3-max/text-to-video",
        "prices": {
            "480P": 9.50,
            "768P": 15.20,
            "1080P": 30.40,
        },
    },
    "ltx/2-5-fast-image-to-video": {
        "provider": "kie",
        "model_id": "ltx/2-5-fast-image-to-video",
        "prices": {"1080p": 41.99},
    },
    "ltx/2-5-fast-audio-to-video": {
        "provider": "kie",
        "model_id": "ltx/2-5-fast-audio-to-video",
        "prices": {"720p": 10.26, "1080p": 14.82, "1440p": 21.66},
    },
    "ltx/2-5-pro-text-to-video": {
        "provider": "kie",
        "model_id": "ltx/2-5-pro-text-to-video",
        "prices": {"720p": 13.68, "1080p": 19.38},
    },
    "ltx/2-5-pro-image-to-video": {
        "provider": "kie",
        "model_id": "ltx/2-5-pro-image-to-video",
        "prices": {"720p": 13.68, "1080p": 19.38},
    },
    "wavespeedai/wan-2.1-i2v-480p": {
        "provider": "replicate",
        "model_id": "wavespeedai/wan-2.1-i2v-480p",
        "prices": {"480p": 12.825},
    },
}


VIDEO_ASPECT_RATIOS = {
    "16:9", "9:16", "1:1", "4:3", "3:4", "21:9"
}


def get_video_charge(
    model: str,
    duration: float,
    resolution: str,
    has_video_input: bool,
) -> float:

    config = VIDEO_MODEL_PRICES.get(model)

    if not config:
        raise HTTPException(
            status_code=400,
            detail="Unsupported video model",
        )

    price = config["prices"].get(resolution)
    if isinstance(price, dict):
        price = price.get("with_video" if has_video_input else "without_video")

    if price is None:
        raise HTTPException(status_code=400, detail="Unsupported resolution or input mode for this model")

    return money(duration * price)


def validate_video_settings(req: VideoStudioGenerateRequest):

    if req.model not in VIDEO_MODEL_PRICES:
        raise HTTPException(
            status_code=400,
            detail="Unsupported video model",
        )

    if req.model == "seedance-2-6-flash":
        if not 4 <= req.duration <= 30:
            raise HTTPException(
                status_code=400,
                detail="Seedance duration must be 4–30 seconds",
            )
        if req.duration != int(req.duration):
            raise HTTPException(
                status_code=400,
                detail="Seedance duration must be a whole number",
            )
        resolution = (req.resolution or "720p").lower()
        if resolution not in {"720p", "1080p", "4k"}:
            raise HTTPException(status_code=400, detail="Invalid Seedance resolution")

    elif req.model == "pixverse-v7":
        if not 3 <= req.duration <= 60 or req.duration != int(req.duration):
            raise HTTPException(status_code=400, detail="PixVerse duration must be 3–60 whole seconds")
        resolution = (req.resolution or "720p").lower()
        if resolution not in {"480p", "720p", "1080p", "2k"}:
            raise HTTPException(status_code=400, detail="Invalid PixVerse resolution")

    elif req.model in {
        "kling-4-5-preview",
        "kling-4.5-preview/image-to-video",
    }:
        if not 3 <= req.duration <= 45:
            raise HTTPException(
                status_code=400,
                detail="Kling duration must be 3–45 seconds",
            )
        if req.duration != int(req.duration):
            raise HTTPException(
                status_code=400,
                detail="Kling duration must be a whole number",
            )
        resolution = (req.resolution or "1080p").lower()
        if resolution not in {"480p", "1080p"}:
            raise HTTPException(status_code=400, detail="Invalid Kling resolution")

    elif req.model == "muse-video-2":
        if not 4 <= req.duration <= 30 or req.duration != int(req.duration):
            raise HTTPException(
                status_code=400,
                detail="Muse Video 2 duration must be 4–30 whole seconds",
            )
        resolution = "720p"

    elif req.model == "meta/muse-video-2/image-to-video":
        if not 4 <= req.duration <= 30 or req.duration != int(req.duration):
            raise HTTPException(
                status_code=400,
                detail="Muse Video 2 Image-to-Video duration must be 4–30 whole seconds",
            )
        resolution = (req.resolution or "720p").lower()
        if resolution != "720p":
            raise HTTPException(status_code=400, detail="Muse Video 2 supports 720p only")

    elif req.model == "bytedance/seedance-2.6/reference-to-video":
        if not 4 <= req.duration <= 30 or req.duration != int(req.duration):
            raise HTTPException(
                status_code=400,
                detail="Seedance Reference-to-Video duration must be 4–30 whole seconds",
            )
        resolution = (req.resolution or "720p").lower()
        if resolution not in {"720p", "1080p", "4k"}:
            raise HTTPException(
                status_code=400,
                detail="Invalid Seedance Reference-to-Video resolution",
            )

    elif req.model == "kling/v4.5-preview/image-to-video":
        if not 3 <= req.duration <= 45 or req.duration != int(req.duration):
            raise HTTPException(
                status_code=400,
                detail="Kling 4.5 Image-to-Video duration must be 3–45 whole seconds",
            )
        resolution = (req.resolution or "1080p").lower()
        if resolution not in {"480p", "1080p"}:
            raise HTTPException(status_code=400, detail="Invalid Kling 4.5 resolution")

    elif req.model == "h3-max":
        if not 0.92 <= req.duration <= 15:
            raise HTTPException(
                status_code=400,
                detail="H3 Max duration must be 0.92–15 seconds",
            )
        resolution = (req.resolution or "768P").upper()
        if resolution not in {"480P", "768P", "1080P"}:
            raise HTTPException(status_code=400, detail="Invalid H3 Max resolution")

    elif req.model == "ltx/2-5-fast-image-to-video":
        if not 1 <= req.duration <= 10 or req.duration != int(req.duration):
            raise HTTPException(status_code=400, detail="LTX Fast duration must be 1–10 whole seconds")
        resolution = (req.resolution or "1080p").lower()
        if resolution != "1080p":
            raise HTTPException(status_code=400, detail="LTX Fast Image-to-Video supports 1080p only")

    elif req.model == "ltx/2-5-fast-audio-to-video":
        if not 1 <= req.duration <= 50 or req.duration != int(req.duration):
            raise HTTPException(status_code=400, detail="LTX audio duration must be 1–50 whole seconds")
        resolution = (req.resolution or "720p").lower()
        if resolution not in {"720p", "1080p", "1440p"}:
            raise HTTPException(status_code=400, detail="Invalid LTX Audio-to-Video resolution")

    elif req.model in {
        "ltx/2-5-pro-text-to-video",
        "ltx/2-5-pro-image-to-video",
    }:
        if not 1 <= req.duration <= 10 or req.duration != int(req.duration):
            raise HTTPException(status_code=400, detail="LTX Pro duration must be 1–10 whole seconds")
        resolution = (req.resolution or "1080p").lower()
        if resolution not in {"720p", "1080p"}:
            raise HTTPException(status_code=400, detail="Invalid LTX Pro resolution")

    elif req.model == "wavespeedai/wan-2.1-i2v-480p":
        if req.duration != 5:
            raise HTTPException(
                status_code=400,
                detail="WAN 2.1 Image-to-Video uses its provider-default 5-second output.",
            )
        resolution = (req.resolution or "480p").lower()
        if resolution != "480p":
            raise HTTPException(
                status_code=400,
                detail="WAN 2.1 Image-to-Video supports 480p only.",
            )
        if req.aspect_ratio not in {"16:9", "9:16"}:
            raise HTTPException(
                status_code=400,
                detail="WAN 2.1 Image-to-Video supports 16:9 or 9:16.",
            )

    else:
        raise HTTPException(status_code=400, detail="Unsupported model")

    if req.aspect_ratio not in VIDEO_ASPECT_RATIOS:
        raise HTTPException(status_code=400, detail="Invalid aspect ratio")

    return resolution


def extract_kie_video_url(task_data: dict) -> Optional[str]:
    urls = extract_kie_media_urls(task_data)
    return urls[0] if urls else None


async def generate_video_kie(
    client: httpx.AsyncClient,
    req: VideoStudioGenerateRequest,
    resolution: str,
):

    config = VIDEO_MODEL_PRICES[req.model]

    headers = {
        "Authorization": f"Bearer {KIE_API_KEY}",
        "Content-Type": "application/json",
    }

    if req.model == "seedance-2-6-flash":
        input_data = {
            "prompt": req.prompt,
            "resolution": resolution,
            "duration": int(req.duration),
            "aspect_ratio": req.aspect_ratio,
            "generate_audio": req.generate_audio,
        }
        if req.video_url:
            input_data["video_url"] = req.video_url

    elif req.model == "kling-4-5-preview":
        input_data = {
            "prompt": req.prompt,
            "resolution": resolution,
            "duration": int(req.duration),
            "aspect_ratio": req.aspect_ratio,
        }

    elif req.model == "kling-4.5-preview/image-to-video":
        input_data = {
            "prompt": req.prompt,
            "first_frame_url": req.image_url,
            "resolution": resolution,
            "duration": int(req.duration),
        }

    elif req.model == "pixverse-v7":
        input_data = {
            "prompt": req.prompt,
            "quality": resolution,
            "duration": int(req.duration),
            "aspect_ratio": req.aspect_ratio,
            "generate_audio_switch": req.generate_audio,
        }

    elif req.model == "ltx/2-5-fast-image-to-video":
        input_data = {
            "image_url": req.image_url,
            "prompt": req.prompt,
            "resolution": resolution,
            "fps": 24,
            "duration": int(req.duration),
        }

    elif req.model == "ltx/2-5-fast-audio-to-video":
        input_data = {
            "audio_url": req.audio_url,
            "image_url": req.image_url,
            "prompt": req.prompt,
            "resolution": resolution,
            "fps": 24,
        }

    elif req.model == "ltx/2-5-pro-text-to-video":
        input_data = {
            "prompt": req.prompt,
            "resolution": resolution,
            "fps": 24,
            "duration": int(req.duration),
            "aspect_ratio": req.aspect_ratio,
        }

    elif req.model == "ltx/2-5-pro-image-to-video":
        input_data = {
            "image_url": req.image_url,
            "prompt": req.prompt,
            "resolution": resolution,
            "fps": 24,
            "duration": int(req.duration),
        }

    else:
        raise HTTPException(status_code=400, detail="Unsupported KIE model")

    response = await client.post(
        "https://api.kie.ai/api/v1/jobs/createTask",
        headers=headers,
        json={
            "model": config["model_id"],
            "input": input_data,
        },
    )

    response.raise_for_status()
    create_data = response.json()

    if create_data.get("code") not in (None, 200):
        raise HTTPException(
            status_code=502,
            detail=create_data.get("msg", "KIE task creation failed"),
        )

    task_id = create_data.get("data", {}).get("taskId")

    if not task_id:
        raise HTTPException(
            status_code=502,
            detail="KIE task ID missing",
        )

    for _ in range(120):
        await asyncio.sleep(5)

        status_response = await client.get(
            "https://api.kie.ai/api/v1/jobs/recordInfo",
            headers=headers,
            params={"taskId": task_id},
        )
        status_response.raise_for_status()

        status_data = status_response.json().get("data", {})
        state = str(status_data.get("state", "")).lower()

        if state == "success":
            video_url = extract_kie_video_url(status_data)

            if not video_url:
                raise HTTPException(
                    status_code=502,
                    detail="KIE completed but video URL is missing",
                )

            return video_url

        if state in {"fail", "failed", "error"}:
            raise HTTPException(
                status_code=502,
                detail="KIE video generation failed",
            )

    raise HTTPException(
        status_code=504,
        detail="KIE video generation timed out",
    )


async def generate_video_fal(
    client: httpx.AsyncClient,
    req: VideoStudioGenerateRequest,
    resolution: str,
):

    if not FAL_KEY:
        raise HTTPException(
            status_code=500,
            detail="FAL_KEY is missing",
        )

    config = VIDEO_MODEL_PRICES[req.model]
    model_id = config["model_id"]

    headers = {
        "Authorization": f"Key {FAL_KEY}",
        "Content-Type": "application/json",
    }

    if req.model == "muse-video-2":
        payload = {
            "prompt": req.prompt,
            "duration": int(req.duration),
            "resolution": "720p",
            "aspect_ratio": req.aspect_ratio,
        }

    elif req.model == "meta/muse-video-2/image-to-video":
        payload = {
            "prompt": req.prompt,
            "image_url": req.image_url,
            "duration": int(req.duration),
            "resolution": "720p",
            "aspect_ratio": req.aspect_ratio,
        }

    elif req.model == "bytedance/seedance-2.6/reference-to-video":
        payload = {
            "task_type": "reference",
            "image_urls": [req.image_url],
            "prompt": req.prompt,
            "resolution": "4K" if resolution == "4k" else resolution,
            "duration": int(req.duration),
            "aspect_ratio": req.aspect_ratio,
            "generate_audio": req.generate_audio,
        }

    elif req.model == "kling/v4.5-preview/image-to-video":
        payload = {
            "prompt": req.prompt,
            "start_image_url": req.image_url,
            "end_image_url": req.end_image_url,
            "duration": int(req.duration),
            "resolution": resolution,
            "enable_safety_checker": True,
        }

    elif req.model == "h3-max":
        payload = {
            "prompt": req.prompt,
            "duration": req.duration,
            "resolution": resolution,
            "aspect_ratio": req.aspect_ratio,
            "generate_audio": req.generate_audio,
        }

    else:
        raise HTTPException(status_code=400, detail="Unsupported fal model")

    submit_response = await client.post(
        f"https://queue.fal.run/{model_id}",
        headers=headers,
        json=payload,
    )
    submit_response.raise_for_status()

    queue_data = submit_response.json()

    status_url = queue_data.get("status_url")
    response_url = queue_data.get("response_url")

    if (
        not isinstance(status_url, str)
        or not status_url.startswith("https://queue.fal.run/")
        or not isinstance(response_url, str)
        or not response_url.startswith("https://queue.fal.run/")
    ):
        raise HTTPException(
            status_code=502,
            detail="fal.ai returned invalid queue URLs",
        )

    for _ in range(120):
        await asyncio.sleep(5)

        status_response = await client.get(
            status_url,
            headers=headers,
        )
        status_response.raise_for_status()
        status_data = status_response.json()

        status = status_data.get("status")

        if status == "COMPLETED":
            if status_data.get("error"):
                raise HTTPException(
                    status_code=502,
                    detail="fal.ai video generation failed",
                )

            result_response = await client.get(
                response_url,
                headers=headers,
            )
            result_response.raise_for_status()

            result_data = result_response.json()
            video_url = result_data.get("video", {}).get("url")

            if not isinstance(video_url, str) or not video_url.startswith("https://"):
                raise HTTPException(
                    status_code=502,
                    detail="fal.ai completed but video URL is missing",
                )

            return video_url

        if status in {"FAILED", "CANCELLED"}:
            raise HTTPException(
                status_code=502,
                detail="fal.ai video generation failed",
            )

    raise HTTPException(
        status_code=504,
        detail="fal.ai video generation timed out",
    )


async def generate_video_replicate(
    req: VideoStudioGenerateRequest,
) -> str:
    if not REPLICATE_API_TOKEN:
        raise HTTPException(status_code=500, detail="REPLICATE_API_TOKEN is missing")

    try:
        output = await asyncio.to_thread(
            replicate.run,
            req.model,
            input={
                "image": req.image_url,
                "prompt": req.prompt.strip(),
                "fast_mode": "Balanced",
                "lora_scale": 1,
                "aspect_ratio": req.aspect_ratio,
                "sample_shift": 3,
                "sample_steps": 30,
                "negative_prompt": "",
                "sample_guide_scale": 5,
            },
        )
        return extract_media_url(output)
    except HTTPException:
        raise
    except Exception as exc:
        print(f"Replicate WAN video error: {type(exc).__name__}: {exc}")
        raise HTTPException(
            status_code=502,
            detail="WAN video generation failed. No credits were deducted.",
        )


@app.post("/generate-video-studio")
async def generate_video_studio(
    req: VideoStudioGenerateRequest,
    auth_user=Depends(get_authenticated_user),
):
    verified_email = verify_email(str(req.email), auth_user)

    resolution = validate_video_settings(req)
    if req.video_url and not req.video_url.startswith("https://"):
        raise HTTPException(status_code=400, detail="Video reference must use HTTPS")
    if req.video_url and req.model != "seedance-2-6-flash":
        raise HTTPException(status_code=400, detail="Video reference input is supported only by Seedance 2.6 Flash")

    image_input_models = {
        "bytedance/seedance-2.6/reference-to-video",
        "meta/muse-video-2/image-to-video",
        "kling/v4.5-preview/image-to-video",
        "kling-4.5-preview/image-to-video",
        "ltx/2-5-fast-image-to-video",
        "ltx/2-5-fast-audio-to-video",
        "ltx/2-5-pro-image-to-video",
        "wavespeedai/wan-2.1-i2v-480p",
    }
    required_image_models = image_input_models
    if req.image_url and not req.image_url.startswith("https://"):
        raise HTTPException(status_code=400, detail="Image input must use HTTPS")
    if req.image_url and req.model not in image_input_models:
        raise HTTPException(status_code=400, detail="Image input is not supported by this video model")
    if req.model in required_image_models and not req.image_url:
        raise HTTPException(status_code=400, detail="A public HTTPS image URL is required for this video model")
    if req.end_image_url and not req.end_image_url.startswith("https://"):
        raise HTTPException(status_code=400, detail="End image input must use HTTPS")
    if req.end_image_url and req.model != "kling/v4.5-preview/image-to-video":
        raise HTTPException(status_code=400, detail="End image input is supported only by Kling 4.5 Image-to-Video")
    if req.end_image_url and not req.image_url:
        raise HTTPException(status_code=400, detail="A start image is required when an end image is provided")

    if req.audio_url and not req.audio_url.startswith("https://"):
        raise HTTPException(status_code=400, detail="Audio input must use HTTPS")
    if req.audio_url and req.model != "ltx/2-5-fast-audio-to-video":
        raise HTTPException(status_code=400, detail="Audio input is supported only by LTX Fast Audio-to-Video")
    if req.model == "ltx/2-5-fast-audio-to-video" and not req.audio_url:
        raise HTTPException(status_code=400, detail="A public HTTPS audio URL is required")

    config = VIDEO_MODEL_PRICES[req.model]

    if config["provider"] == "kie" and not KIE_API_KEY:
        raise HTTPException(
            status_code=500,
            detail="KIE_API_KEY is missing",
        )

    if config["provider"] == "fal" and not FAL_KEY:
        raise HTTPException(
            status_code=500,
            detail="FAL_KEY is missing",
        )

    if config["provider"] == "replicate" and not REPLICATE_API_TOKEN:
        raise HTTPException(
            status_code=500,
            detail="REPLICATE_API_TOKEN is missing",
        )

    charge = get_video_charge(
        req.model,
        req.duration,
        resolution,
        bool(req.video_url),
    )

    # Check balance before starting the provider job.
    if get_user_credits(verified_email) < charge:
        raise HTTPException(
            status_code=402,
            detail=f"Insufficient credits. Required: {charge}",
        )

    try:
        async with httpx.AsyncClient(timeout=60) as client:

            if config["provider"] == "kie":
                video_url = await generate_video_kie(
                    client, req, resolution
                )
            elif config["provider"] == "fal":
                video_url = await generate_video_fal(
                    client, req, resolution
                )
            else:
                video_url = await generate_video_replicate(req)

        # Deduct only after the provider confirms success and returns a URL.
        remaining = deduct_credits(
            verified_email,
            charge,
        )

        return {
            "success": True,
            "provider": config["provider"],
            "model": req.model,
            "video_url": video_url,
            "duration": req.duration,
            "resolution": resolution,
            "aspect_ratio": req.aspect_ratio,
            "charged_credits": charge,
            "remaining_credits": remaining,
        }

    except HTTPException:
        raise

    except httpx.HTTPStatusError as exc:
        print(
            f"Video provider HTTP error: {exc.response.status_code} "
            f"{exc.response.text[:1000]}"
        )
        raise HTTPException(
            status_code=502,
            detail="Video provider request failed. No credits were deducted.",
        )

    except Exception as exc:
        print(
            f"Video Studio error: {type(exc).__name__}: {exc}"
        )
        raise HTTPException(
            status_code=502,
            detail="Video generation failed. No credits were deducted.",
        )



# ==================================================
# VIDEO GENERATION - REPLICATE
# ==================================================


@app.post("/generate-video")
def generate_video(
    req: VideoGenerateRequest,
    auth_user=Depends(get_authenticated_user),
):
    verified_email = verify_email(str(req.email), auth_user)

    if not REPLICATE_API_TOKEN:
        raise HTTPException(
            status_code=500, detail="REPLICATE_API_TOKEN is missing"
        )

    if get_user_credits(verified_email) < 5:
        raise HTTPException(
            status_code=402, detail="Insufficient credits (5 required)"
        )

    try:
        output = replicate.run(
            "anotherjesse/zeroscope-v2-xl:9f747673945c62801b13b84701c783929c0ee784e4748ec062204894dda1a351",
            input={"prompt": req.prompt},
        )
        video_url = extract_media_url(output)
        remaining = deduct_credits(verified_email, 5)
        return {
            "success": True,
            "video_url": video_url,
            "remaining_credits": remaining,
        }
    except HTTPException:
        raise
    except Exception as exc:
        print(f"Replicate video error: {type(exc).__name__}: {exc}")
        raise HTTPException(
            status_code=502, detail="Video generation failed. Check backend logs."
        )


# ==================================================
# USER NOTIFICATIONS
# ==================================================


@app.get("/notifications")
def get_notifications(auth_user=Depends(get_authenticated_user)):
    email = (auth_user.email or "").strip().lower()
    db = get_supabase()

    try:
        result = (
            db.table("notifications")
            .select("*")
            .eq("user_email", email)
            .order("created_at", desc=True)
            .limit(50)
            .execute()
        )
        notifications = result.data or []
        unread_count = sum(
            1 for item in notifications if not item.get("is_read", False)
        )
        return {
            "success": True,
            "notifications": notifications,
            "unread_count": unread_count,
        }
    except Exception as exc:
        print(f"Get notifications error: {type(exc).__name__}: {exc}")
        raise HTTPException(
            status_code=500, detail="Could not load notifications"
        )


@app.put("/notifications/{notification_id}/read")
def mark_notification_read(
    notification_id: str,
    auth_user=Depends(get_authenticated_user),
):
    email = (auth_user.email or "").strip().lower()
    db = get_supabase()

    try:
        result = (
            db.table("notifications")
            .update({"is_read": True})
            .eq("id", notification_id)
            .eq("user_email", email)
            .execute()
        )
        if not result.data:
            raise HTTPException(status_code=404, detail="Notification not found")
        return {"success": True}
    except HTTPException:
        raise
    except Exception as exc:
        print(f"Mark notification error: {type(exc).__name__}: {exc}")
        raise HTTPException(
            status_code=500, detail="Could not update notification"
        )


# ==================================================
# ADMIN - SEND NOTIFICATIONS
# ==================================================


@app.post("/admin/notifications")
def admin_send_notification(
    req: AdminNotificationRequest,
    background_tasks: BackgroundTasks,
    auth_user=Depends(get_authenticated_user),
):
    admin_email = (auth_user.email or "").strip().lower()

    if not is_admin_email(admin_email):
        raise HTTPException(status_code=403, detail="Admin access required")

    db = get_supabase()

    try:
        if req.user_email:
            recipients = [req.user_email.strip().lower()]
        else:
            users_result = db.table("users").select("email").execute()
            recipients = list(
                {
                    item["email"].strip().lower()
                    for item in (users_result.data or [])
                    if item.get("email")
                }
            )

        if not recipients:
            raise HTTPException(status_code=404, detail="No users found")

        notification_rows = [
            {
                "user_email": recipient,
                "title": req.title,
                "message": req.message,
                "type": req.type,
                "is_read": False,
            }
            for recipient in recipients
        ]

        result = db.table("notifications").insert(notification_rows).execute()
        if not result.data:
            raise HTTPException(
                status_code=500,
                detail="Notifications were not saved in database",
            )

        if req.send_email:
            for recipient in recipients:
                background_tasks.add_task(
                    send_notification_email,
                    recipient,
                    req.title,
                    req.message,
                )

        return {
            "success": True,
            "recipient_count": len(recipients),
            "notifications_created": len(result.data),
        }
    except HTTPException:
        raise
    except Exception as exc:
        print(f"Admin notification error: {type(exc).__name__}: {exc}")
        raise HTTPException(
            status_code=500, detail="Could not send notifications"
        )
