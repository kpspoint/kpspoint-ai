
import base64
import io
import os
import json
import asyncio
import httpx
import smtplib
import ssl

from email.message import EmailMessage
from datetime import datetime, timezone
from typing import Optional

from fastapi import (
    FastAPI, File, Form, HTTPException,
    UploadFile, Depends, BackgroundTasks
)
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from fastapi.middleware.cors import CORSMiddleware

from google import genai
from google.genai import types
from pydantic import BaseModel, EmailStr, Field

import qrcode
import replicate
from supabase import Client, create_client


# ==================================================
# APP / CONFIG
# ==================================================

app = FastAPI(title="kpspoint AI API", version="1.2.0")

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
SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_KEY")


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
    "gemini-3.5-flash-lite"
)

ALLOWED_GEMINI_MODELS = {
    "gemini-3.5-flash-lite",
    "gemini-3.8-flash",
}

SUPPORTED_CHAT_LANGUAGES = {
    "Malayalam": "Malayalam",
    "English": "English",
    "Hindi": "Hindi",
    "Arabic": "Arabic",
    "Urdu": "Urdu",
}

if REPLICATE_API_TOKEN:
    os.environ["REPLICATE_API_TOKEN"] = REPLICATE_API_TOKEN


# ==================================================
# REQUEST MODELS
# ==================================================

class EmailRequest(BaseModel):
    email: EmailStr


class ImageGenerateRequest(EmailRequest):
    prompt: str = Field(min_length=1, max_length=20000)


class VideoGenerateRequest(EmailRequest):
    prompt: str = Field(min_length=1, max_length=20000)


class NanoBananaRequest(EmailRequest):
    prompt: str = Field(min_length=1, max_length=20000)
    resolution: str = "1K"
    aspect_ratio: str = "1:1"
    background: str = "auto"


class ConversationCreateRequest(EmailRequest):
    title: Optional[str] = "New Chat"


class MemoryUpdateRequest(EmailRequest):
    memory_text: str = Field(max_length=12000)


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
        raise HTTPException(
            status_code=500,
            detail="GEMINI_API_KEY is missing"
        )

    return genai.Client(api_key=GEMINI_API_KEY)


def get_supabase() -> Client:
    if not SUPABASE_URL or not SUPABASE_KEY:
        raise HTTPException(
            status_code=500,
            detail="Supabase environment variables are missing"
        )

    return create_client(SUPABASE_URL, SUPABASE_KEY)


security = HTTPBearer(auto_error=True)


def get_authenticated_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
):
    try:
        user = get_supabase().auth.get_user(
            credentials.credentials
        ).user

        if not user or not user.email:
            raise HTTPException(
                status_code=401,
                detail="Invalid authentication"
            )

        return user

    except HTTPException:
        raise

    except Exception:
        raise HTTPException(
            status_code=401,
            detail="Authentication failed. Please login again."
        )


def verify_email(request_email: str, auth_user) -> str:
    verified_email = (auth_user.email or "").strip().lower()

    if (
        not verified_email
        or request_email.strip().lower() != verified_email
    ):
        raise HTTPException(
            status_code=403,
            detail="Account email mismatch"
        )

    return verified_email


# ==================================================
# CREDITS
# ==================================================

def get_user_credits(email: str) -> int:
    db = get_supabase()

    try:
        result = (
            db.table("users")
            .select("credits")
            .eq("email", email)
            .limit(1)
            .execute()
        )

        if result.data:
            return max(0, int(result.data[0].get("credits", 0)))

        try:
            db.table("users").insert({
                "email": email,
                "credits": 10
            }).execute()

            return 10

        except Exception:
            result = (
                db.table("users")
                .select("credits")
                .eq("email", email)
                .limit(1)
                .execute()
            )

            if result.data:
                return max(0, int(result.data[0].get("credits", 0)))

            raise

    except HTTPException:
        raise

    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Credits database error: {exc}"
        )


def deduct_credits(email: str, amount: int) -> int:

    if amount <= 0:
        raise HTTPException(
            status_code=400,
            detail="Invalid credit amount"
        )

    if is_admin_email(email):
        return get_user_credits(email)

    db = get_supabase()

    try:
        result = db.rpc(
            "deduct_user_credits",
            {
                "p_email": email,
                "p_amount": amount
            },
        ).execute()

        data = result.data

        if data is None:
            raise HTTPException(
                status_code=402,
                detail="Insufficient credits"
            )

        if isinstance(data, list):
            if not data:
                raise HTTPException(
                    status_code=402,
                    detail="Insufficient credits"
                )
            data = data[0]

        if isinstance(data, dict):
            value = data.get(
                "remaining_credits",
                data.get("credits")
            )
        else:
            value = data

        if value is None:
            raise HTTPException(
                status_code=402,
                detail="Insufficient credits"
            )

        return int(value)

    except HTTPException:
        raise

    except Exception as exc:
        message = str(exc).lower()

        if "insufficient" in message or "no rows" in message:
            raise HTTPException(
                status_code=402,
                detail="Insufficient credits"
            )

        raise HTTPException(
            status_code=500,
            detail=f"Credit deduction error: {exc}"
        )


# ==================================================
# HELPERS
# ==================================================

def extract_media_url(output) -> str:
    item = (
        output[0]
        if isinstance(output, (list, tuple)) and output
        else output
    )

    url = getattr(item, "url", None)

    if callable(url):
        url = url()

    if not url:
        url = str(item)

    if not str(url).startswith(("https://", "http://")):
        raise HTTPException(
            status_code=502,
            detail="Provider did not return a valid media URL"
        )

    return str(url)


def generate_upi_qr_base64() -> str:
    upi_id = "kalathingalpalliyali@federal"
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

    image = qr.make_image(
        fill_color="black",
        back_color="white"
    )

    buffer = io.BytesIO()
    image.save(buffer, format="PNG")

    return base64.b64encode(
        buffer.getvalue()
    ).decode("utf-8")


def db_error(label: str, exc: Exception):
    print(f"{label}: {type(exc).__name__}: {exc}")

    raise HTTPException(
        status_code=500,
        detail=label
    )


# ==================================================
# EMAIL NOTIFICATION
# ==================================================

def send_notification_email(
    email: str,
    title: str,
    message: str
):
    if not SMTP_USERNAME or not SMTP_PASSWORD:
        print("Email notification skipped: SMTP credentials missing")
        return

    try:
        msg = EmailMessage()
        msg["Subject"] = title
        msg["From"] = f"{SMTP_FROM_NAME} <{SMTP_FROM_EMAIL}>"
        msg["To"] = email

        msg.set_content(
            f"{title}\n\n{message}\n\nKPS POINT AI Studio"
        )

        context = ssl.create_default_context()

        with smtplib.SMTP_SSL(
            SMTP_HOST,
            SMTP_PORT,
            context=context,
            timeout=20
        ) as server:

            server.login(SMTP_USERNAME, SMTP_PASSWORD)
            server.send_message(msg)

    except Exception as exc:
        print(
            f"Email notification error: "
            f"{type(exc).__name__}: {exc}"
        )


def create_notification(
    email: str,
    title: str,
    message: str,
    notification_type: str = "general",
    send_email: bool = False,
    background_tasks: Optional[BackgroundTasks] = None
):
    db = get_supabase()

    result = db.table("notifications").insert({
        "user_email": email.lower(),
        "title": title,
        "message": message,
        "type": notification_type,
        "is_read": False,
    }).execute()

    if send_email and background_tasks:
        background_tasks.add_task(
            send_notification_email,
            email,
            title,
            message
        )

    return result.data[0] if result.data else None


# ==================================================
# BACKGROUND MEMORY UPDATE
# ==================================================

def update_user_memory_background(
    email: str,
    existing_memory: str,
    prompt: str,
    reply: str,
    model: str
):
    try:
        client = get_gemini_client()
        db = get_supabase()

        memory_prompt = (
            "You are the long-term memory manager for KPS POINT AI. "
            "Review existing memory and the latest exchange. "
            "Preserve stable preferences, ongoing projects, goals, "
            "useful non-sensitive details and explicit remember requests. "
            "Do not invent facts. Do not save passwords, API keys, "
            "financial secrets or sensitive personal information. "
            "Remove outdated information. "
            "Keep the most useful information. "
            "Maximum 10000 characters. "
            "Return only updated memory text, or NO_UPDATE.\n\n"
            f"EXISTING MEMORY:\n{existing_memory[:12000]}\n\n"
            f"LATEST USER MESSAGE:\n{prompt[:5000]}\n\n"
            f"LATEST AI RESPONSE:\n{reply[:5000]}"
        )

        response = client.models.generate_content(
            model=model,
            contents=memory_prompt,
        )

        updated_memory = (response.text or "").strip()

        if updated_memory and updated_memory != "NO_UPDATE":
            db.table("user_memories").upsert({
                "user_email": email,
                "memory_text": updated_memory[:12000],
                "updated_at": datetime.now(timezone.utc).isoformat(),
            }).execute()

    except Exception as exc:
        print(
            f"Background memory update error: "
            f"{type(exc).__name__}: {exc}"
        )


# ==================================================
# HEALTH
# ==================================================

@app.get("/")
def health_check():
    return {
        "status": "ok",
        "service": "kpspoint-ai-api",
        "version": app.version
    }


# ==================================================
# CREDITS API
# ==================================================

@app.post("/credits")
def check_credits(
    req: EmailRequest,
    auth_user=Depends(get_authenticated_user)
):
    email = verify_email(str(req.email), auth_user)

    return {
        "email": email,
        "credits": get_user_credits(email),
        "is_admin": is_admin_email(email),
        "recharge": {
            "price_inr": 100,
            "credits_added": 100,
            "upi_id": "kalathingalpalliyali@federal",
            "paypal_url": "https://paypal.me/kpyard",
            "whatsapp": "+91 88487 03120",
            "qr_base64_png": generate_upi_qr_base64(),
        },
    }


# ==================================================
# CONVERSATIONS
# ==================================================

@app.get("/conversations")
def list_conversations(
    email: EmailStr,
    auth_user=Depends(get_authenticated_user)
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

        return {
            "success": True,
            "conversations": result.data or []
        }

    except Exception as exc:
        db_error("Chat history error", exc)


@app.post("/conversations")
def create_conversation(
    req: ConversationCreateRequest,
    auth_user=Depends(get_authenticated_user)
):
    verified_email = verify_email(str(req.email), auth_user)
    db = get_supabase()

    try:
        get_user_credits(verified_email)

        result = db.table("chat_conversations").insert({
            "user_email": verified_email,
            "title": (req.title or "New Chat")[:100],
        }).execute()

        if not result.data:
            raise HTTPException(
                status_code=500,
                detail="Could not create conversation"
            )

        return {
            "success": True,
            "conversation": result.data[0]
        }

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
            raise HTTPException(
                status_code=404,
                detail="Conversation not found"
            )

        result = (
            db.table("chat_messages")
            .select("id,role,content,model,created_at")
            .eq("conversation_id", conversation_id)
            .eq("user_email", verified_email)
            .order("created_at")
            .execute()
        )

        return {
            "success": True,
            "messages": result.data or []
        }

    except HTTPException:
        raise

    except Exception as exc:
        db_error("Messages error", exc)


# ==================================================
# USER MEMORY API
# ==================================================

@app.get("/memory")
def get_user_memory(
    email: EmailStr,
    auth_user=Depends(get_authenticated_user)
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
            else {
                "memory_text": "",
                "updated_at": None
            }
        )

        return {
            "success": True,
            "memory": memory
        }

    except Exception as exc:
        db_error("Memory read error", exc)


@app.put("/memory")
def update_user_memory(
    req: MemoryUpdateRequest,
    auth_user=Depends(get_authenticated_user)
):
    verified_email = verify_email(str(req.email), auth_user)
    db = get_supabase()

    try:
        get_user_credits(verified_email)

        result = db.table("user_memories").upsert({
            "user_email": verified_email,
            "memory_text": req.memory_text,
            "updated_at": datetime.now(timezone.utc).isoformat(),
        }).execute()

        return {
            "success": True,
            "memory": result.data[0] if result.data else None
        }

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
    model: Optional[str] = Form(None),
    file: Optional[UploadFile] = File(None),
    auth_user=Depends(get_authenticated_user),
):
    verified_email = verify_email(str(email), auth_user)

    prompt = prompt.strip()

    if not prompt:
        raise HTTPException(
            status_code=400,
            detail="Please enter a message."
        )

    if len(prompt) > 1000000:
        raise HTTPException(
            status_code=400,
            detail="Message is too long. Maximum 1000000 characters."
        )

    if language not in SUPPORTED_CHAT_LANGUAGES:
        raise HTTPException(
            status_code=400,
            detail="Unsupported language."
        )

    default_model = (
        GEMINI_MODEL_NAME
        if GEMINI_MODEL_NAME in ALLOWED_GEMINI_MODELS
        else "gemini-3.5-flash-lite"
    )

    selected_model = model or default_model

    if selected_model not in ALLOWED_GEMINI_MODELS:
        raise HTTPException(
            status_code=400,
            detail="This Gemini model is not available."
        )

    if (
        not is_admin_email(verified_email)
        and get_user_credits(verified_email) < 1
    ):
        raise HTTPException(
            status_code=402,
            detail="Insufficient credits."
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
                    status_code=404,
                    detail="Conversation not found."
                )

            current_conversation_id = conversation_id

        else:
            created = db.table("chat_conversations").insert({
                "user_email": verified_email,
                "title": prompt[:80] or "New Chat",
            }).execute()

            if not created.data:
                raise HTTPException(
                    status_code=500,
                    detail="Could not create conversation."
                )

            current_conversation_id = created.data[0]["id"]

        memory_result = (
            db.table("user_memories")
            .select("memory_text")
            .eq("user_email", verified_email)
            .limit(1)
            .execute()
        )

        memory_text = (
            memory_result.data[0].get("memory_text", "")
            if memory_result.data
            else ""
        )

        history_result = (
            db.table("chat_messages")
            .select("role,content")
            .eq("conversation_id", current_conversation_id)
            .eq("user_email", verified_email)
            .order("created_at", desc=True)
            .limit(12)
            .execute()
        )

        history = list(reversed(history_result.data or []))

        history_text = "\n".join(
            f"{'User' if item.get('role') == 'user' else 'Assistant'}: "
            f"{str(item.get('content', ''))[:2500]}"
            for item in history
        )

        selected_language = SUPPORTED_CHAT_LANGUAGES[language]

        system_prompt = (
            f"You are KPS POINT AI Assistant. Always reply in {selected_language}, "
            "unless the user specifically requests another language. "
            "Be helpful, accurate and clear.\n\n"
            f"Saved user memory:\n{memory_text[:12000]}\n\n"
            f"Recent conversation:\n{history_text}\n\n"
            f"Current user message:\n{prompt}"
        )

        contents = [system_prompt]

        if file and file.filename:
            allowed_types = {
                "application/pdf",
                "image/jpeg",
                "image/png",
                "image/webp"
            }

            mime_type = file.content_type or ""

            if mime_type not in allowed_types:
                raise HTTPException(
                    status_code=415,
                    detail="Only PDF, JPEG, PNG and WebP files are supported."
                )

            raw_bytes = await file.read()

            if len(raw_bytes) > 20 * 1024 * 1024:
                raise HTTPException(
                    status_code=413,
                    detail="Maximum upload size is 20 MB."
                )

            contents.append(
                types.Part.from_bytes(
                    data=raw_bytes,
                    mime_type=mime_type
                )
            )

        response = await asyncio.to_thread(
            client.models.generate_content,
            model=selected_model,
            contents=contents,
        )

        reply = (response.text or "").strip()

        if not reply:
            raise HTTPException(
                status_code=502,
                detail="Gemini returned an empty response."
            )

        remaining = deduct_credits(verified_email, 1)

        db.table("chat_messages").insert({
            "conversation_id": current_conversation_id,
            "user_email": verified_email,
            "role": "user",
            "content": prompt,
            "model": selected_model,
        }).execute()

        db.table("chat_messages").insert({
            "conversation_id": current_conversation_id,
            "user_email": verified_email,
            "role": "assistant",
            "content": reply,
            "model": selected_model,
        }).execute()

        db.table("chat_conversations").update({
            "updated_at": datetime.now(timezone.utc).isoformat(),
        }).eq(
            "id", current_conversation_id
        ).eq(
            "user_email", verified_email
        ).execute()

        # Memory update runs after response, in background
        background_tasks.add_task(
            update_user_memory_background,
            verified_email,
            memory_text,
            prompt,
            reply,
            selected_model,
        )

        return {
            "success": True,
            "reply": reply,
            "model": selected_model,
            "conversation_id": current_conversation_id,
            "remaining_credits": remaining,
        }

    except HTTPException:
        raise

    except Exception as exc:
        print(f"Chat error: {type(exc).__name__}: {exc}")

        raise HTTPException(
            status_code=500,
            detail="Chat request failed. Check backend logs."
        )


# ==================================================
# IMAGE GENERATION - REPLICATE
# ==================================================

@app.post("/generate-image")
def generate_image(
    req: ImageGenerateRequest,
    auth_user=Depends(get_authenticated_user)
):
    verified_email = verify_email(str(req.email), auth_user)

    if not REPLICATE_API_TOKEN:
        raise HTTPException(
            status_code=500,
            detail="REPLICATE_API_TOKEN is missing"
        )

    if (
        not is_admin_email(verified_email)
        and get_user_credits(verified_email) < 1
    ):
        raise HTTPException(
            status_code=402,
            detail="Insufficient credits (1 required)"
        )

    try:
        output = replicate.run(
            "stability-ai/sdxl:39ed52f2a78e934b3ba6e2a89f5b1c712de7dfea535525255b1aa35c5565e08b",
            input={"prompt": req.prompt},
        )

        image_url = extract_media_url(output)
        remaining = deduct_credits(verified_email, 1)

        return {
            "success": True,
            "image_url": image_url,
            "remaining_credits": remaining
        }

    except HTTPException:
        raise

    except Exception as exc:
        print(f"Replicate image error: {type(exc).__name__}: {exc}")

        raise HTTPException(
            status_code=502,
            detail="Image generation failed. Check backend logs."
        )


# ==================================================
# NANO BANANA - KIE AI
# ==================================================

@app.post("/generate-image-kie")
async def generate_image_kie(
    req: NanoBananaRequest,
    auth_user=Depends(get_authenticated_user)
):
    verified_email = verify_email(str(req.email), auth_user)

    if not KIE_API_KEY:
        raise HTTPException(
            status_code=500,
            detail="KIE_API_KEY is missing"
        )

    if (
        not is_admin_email(verified_email)
        and get_user_credits(verified_email) < 1
    ):
        raise HTTPException(
            status_code=402,
            detail="Insufficient credits (1 required)"
        )

    allowed_resolutions = {"1K", "2K", "4K", "8K"}
    allowed_backgrounds = {"auto", "transparent", "opaque"}

    if req.resolution not in allowed_resolutions:
        raise HTTPException(
            status_code=400,
            detail="Invalid resolution"
        )

    if req.background not in allowed_backgrounds:
        raise HTTPException(
            status_code=400,
            detail="Invalid background"
        )

    allowed_ratios = {
        "1:1", "16:9", "9:16", "4:3",
        "3:4", "3:2", "2:3", "5:4",
        "4:5", "21:9", "auto"
    }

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
        async with httpx.AsyncClient(timeout=30) as client:
            create_response = await client.post(
                "https://api.kie.ai/api/v1/jobs/createTask",
                headers=headers,
                json=payload
            )

            create_response.raise_for_status()
            create_data = create_response.json()

            task_id = (
                create_data.get("data", {}).get("taskId")
                or create_data.get("taskId")
            )

            if not task_id:
                raise HTTPException(
                    status_code=502,
                    detail="KIE task ID missing"
                )

            for _ in range(60):
                await asyncio.sleep(3)

                status_response = await client.get(
                    "https://api.kie.ai/api/v1/jobs/recordInfo",
                    headers=headers,
                    params={"taskId": task_id}
                )

                status_response.raise_for_status()
                status_data = status_response.json()

                task_data = status_data.get("data", {})
                state = task_data.get("state")

                if state == "success":
                    result_json = task_data.get("resultJson", {})

                    if isinstance(result_json, str):
                        result_json = json.loads(result_json)

                    result_urls = result_json.get("resultUrls", [])

                    if not result_urls:
                        raise HTTPException(
                            status_code=502,
                            detail="Generated image URL missing"
                        )

                    first_result = result_urls[0]

                    if isinstance(first_result, dict):
                        image_url = (
                            first_result.get("url")
                            or first_result.get("imageUrl")
                        )
                    else:
                        image_url = first_result

                    if not image_url:
                        raise HTTPException(
                            status_code=502,
                            detail="Generated image URL missing"
                        )

                    remaining = deduct_credits(verified_email, 1)

                    return {
                        "success": True,
                        "model": "nano-banana-3",
                        "image_url": image_url,
                        "remaining_credits": remaining
                    }

                if state in {"fail", "failed", "error"}:
                    raise HTTPException(
                        status_code=502,
                        detail="KIE image generation failed"
                    )

            raise HTTPException(
                status_code=504,
                detail="Image generation timed out"
            )

    except HTTPException:
        raise

    except httpx.HTTPError as exc:
        print(f"KIE HTTP error: {type(exc).__name__}: {exc}")

        raise HTTPException(
            status_code=502,
            detail="KIE API request failed"
        )

    except Exception as exc:
        print(f"KIE image error: {type(exc).__name__}: {exc}")

        raise HTTPException(
            status_code=502,
            detail="KIE image generation failed"
        )


# ==================================================
# VIDEO GENERATION - REPLICATE
# ==================================================

@app.post("/generate-video")
def generate_video(
    req: VideoGenerateRequest,
    auth_user=Depends(get_authenticated_user)
):
    verified_email = verify_email(str(req.email), auth_user)

    if not REPLICATE_API_TOKEN:
        raise HTTPException(
            status_code=500,
            detail="REPLICATE_API_TOKEN is missing"
        )

    if (
        not is_admin_email(verified_email)
        and get_user_credits(verified_email) < 5
    ):
        raise HTTPException(
            status_code=402,
            detail="Insufficient credits (5 required)"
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
            "remaining_credits": remaining
        }

    except HTTPException:
        raise

    except Exception as exc:
        print(f"Replicate video error: {type(exc).__name__}: {exc}")

        raise HTTPException(
            status_code=502,
            detail="Video generation failed. Check backend logs."
        )


# ==================================================
# USER NOTIFICATIONS
# ==================================================

@app.get("/notifications")
def get_notifications(
    auth_user=Depends(get_authenticated_user)
):
    email = auth_user.email.lower()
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
            1 for item in notifications
            if not item.get("is_read", False)
        )

        return {
            "success": True,
            "notifications": notifications,
            "unread_count": unread_count
        }

    except Exception as exc:
        print(f"Get notifications error: {type(exc).__name__}: {exc}")

        raise HTTPException(
            status_code=500,
            detail="Could not load notifications"
        )


@app.put("/notifications/{notification_id}/read")
def mark_notification_read(
    notification_id: str,
    auth_user=Depends(get_authenticated_user)
):
    email = auth_user.email.lower()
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
            raise HTTPException(
                status_code=404,
                detail="Notification not found"
            )

        return {"success": True}

    except HTTPException:
        raise

    except Exception as exc:
        print(f"Mark notification error: {type(exc).__name__}: {exc}")

        raise HTTPException(
            status_code=500,
            detail="Could not update notification"
        )


# ==================================================
# ADMIN - SEND NOTIFICATIONS
# ==================================================

@app.post("/admin/notifications")
def admin_send_notification(
    req: AdminNotificationRequest,
    background_tasks: BackgroundTasks,
    auth_user=Depends(get_authenticated_user)
):
    admin_email = auth_user.email.lower()

    if not is_admin_email(admin_email):
        raise HTTPException(
            status_code=403,
            detail="Admin access required"
        )

    db = get_supabase()

    try:
        if req.user_email:
            recipients = [req.user_email.strip().lower()]

        else:
            users_result = (
                db.table("users")
                .select("email")
                .execute()
            )

            recipients = list({
                item["email"].strip().lower()
                for item in (users_result.data or [])
                if item.get("email")
            })

        if not recipients:
            raise HTTPException(
                status_code=404,
                detail="No users found"
            )

        notification_rows = [
            {
                "user_email": recipient,
                "title": req.title,
                "message": req.message,
                "type": req.type,
                "is_read": False
            }
            for recipient in recipients
        ]

        result = (
            db.table("notifications")
            .insert(notification_rows)
            .execute()
        )

        if req.send_email:
            for recipient in recipients:
                background_tasks.add_task(
                    send_notification_email,
                    recipient,
                    req.title,
                    req.message
                )

        return {
            "success": True,
            "recipient_count": len(recipients),
            "notifications_created": len(result.data or [])
        }

    except HTTPException:
        raise

    except Exception as exc:
        print(f"Admin notification error: {type(exc).__name__}: {exc}")

        raise HTTPException(
            status_code=500,
            detail="Could not send notifications"
        )
