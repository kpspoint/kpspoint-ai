import base64
import io
import os
import json
import asyncio
import httpx
from datetime import datetime, timezone

from typing import Optional

from fastapi import (
    FastAPI,
    File,
    Form,
    HTTPException,
    UploadFile,
    Depends
)
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from fastapi.middleware.cors import CORSMiddleware
from google import genai
from google.genai import types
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


class ChatMessageSaveRequest(BaseModel):
    email: EmailStr
    role: str
    content: str
    model: Optional[str] = None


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
    
# SUPABASE AUTHENTICATION

security = HTTPBearer()

def get_authenticated_user(
    credentials: HTTPAuthorizationCredentials = Depends(security)
):
    try:
        db = get_supabase()
        response = db.auth.get_user(credentials.credentials)
        auth_user = response.user

        if not auth_user or not auth_user.email:
            raise HTTPException(
                status_code=401,
                detail="Invalid authentication"
            )

        return auth_user

    except HTTPException:
        raise

    except Exception:
        raise HTTPException(
            status_code=401,
            detail="Authentication failed. Please login again."
        )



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
def check_credits(
    req: CreditRequest,
    auth_user = Depends(get_authenticated_user)
):
    verified_email = auth_user.email

    if req.email.lower() != verified_email.lower():
        raise HTTPException(
            status_code=403,
            detail="Account email mismatch"
        )

    credits = get_user_credits(verified_email)

    return {
        "email": verified_email,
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
    
# CHAT HISTORY API

@app.get("/conversations")
def list_conversations(
    email: EmailStr,
    auth_user = Depends(get_authenticated_user)
):
    verified_email = auth_user.email

    if email.lower() != verified_email.lower():
        raise HTTPException(
            status_code=403,
            detail="Account email mismatch"
        )

    db = get_supabase()

    try:
        response = (
            db.table("chat_conversations")
            .select("id,title,summary,created_at,updated_at")
            .eq("user_email", verified_email)
            .order("updated_at", desc=True)
            .limit(50)
            .execute()
        )

        return {
            "success": True,
            "conversations": response.data or []
        }

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Chat history error"
        )

        return {
            "success": True,
            "conversations": response.data or []
        }

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Chat history error: {e}"
        )


@app.post("/conversations")
def create_conversation(
    req: ConversationCreateRequest,
    auth_user = Depends(get_authenticated_user)
):
    verified_email = auth_user.email

    if req.email.lower() != verified_email.lower():
        raise HTTPException(
            status_code=403,
            detail="Account email mismatch"
        )

    db = get_supabase()

    try:
        # Ensure the authenticated user exists
        get_user_credits(verified_email)

        response = db.table("chat_conversations").insert({
            "user_email": verified_email,
            "title": (req.title or "New Chat")[:100],
        }).execute()

        if not response.data:
            raise HTTPException(
                status_code=500,
                detail="Could not create conversation"
            )

        return {
            "success": True,
            "conversation": response.data[0]
        }

    except HTTPException:
        raise

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Create conversation error"
        )

        return {
            "success": True,
            "conversation": response.data[0]
        }

    except HTTPException:
        raise

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Create conversation error: {e}"
        )


@app.get("/conversations/{conversation_id}/messages")
def get_conversation_messages(
    conversation_id: str,
    email: EmailStr
):
    db = get_supabase()

    try:
        owner = (
            db.table("chat_conversations")
            .select("id")
            .eq("id", conversation_id)
            .eq("user_email", str(email))
            .limit(1)
            .execute()
        )

        if not owner.data:
            raise HTTPException(
                status_code=404,
                detail="Conversation not found"
            )

        response = (
            db.table("chat_messages")
            .select("id,role,content,model,created_at")
            .eq("conversation_id", conversation_id)
            .eq("user_email", str(email))
            .order("created_at")
            .execute()
        )

        return {
            "success": True,
            "messages": response.data or []
        }

    except HTTPException:
        raise

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Messages error: {e}"
        )


@app.post("/conversations/{conversation_id}/messages")
def save_chat_message(
    conversation_id: str,
    req: ChatMessageSaveRequest
):
    db = get_supabase()

    if req.role not in ["user", "assistant"]:
        raise HTTPException(
            status_code=400,
            detail="Invalid message role"
        )

    if not req.content.strip():
        raise HTTPException(
            status_code=400,
            detail="Message content is empty"
        )

    try:
        owner = (
            db.table("chat_conversations")
            .select("id")
            .eq("id", conversation_id)
            .eq("user_email", str(req.email))
            .limit(1)
            .execute()
        )

        if not owner.data:
            raise HTTPException(
                status_code=404,
                detail="Conversation not found"
            )

        response = db.table("chat_messages").insert({
            "conversation_id": conversation_id,
            "user_email": str(req.email),
            "role": req.role,
            "content": req.content,
            "model": req.model,
        }).execute()

        db.table("chat_conversations").update({
            "updated_at": datetime.now(timezone.utc).isoformat()
        }).eq("id", conversation_id).execute()

        return {
            "success": True,
            "message": response.data[0] if response.data else None
        }

    except HTTPException:
        raise

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Save message error: {e}"
        )


# LONG-TERM MEMORY API

@app.get("/memory")
def get_user_memory(email: EmailStr):
    db = get_supabase()

    try:
        response = (
            db.table("user_memories")
            .select("memory_text,updated_at")
            .eq("user_email", str(email))
            .limit(1)
            .execute()
        )

        memory = (
            response.data[0]
            if response.data
            else {"memory_text": "", "updated_at": None}
        )

        return {
            "success": True,
            "memory": memory
        }

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Memory read error: {e}"
        )


@app.put("/memory")
def update_user_memory(req: MemoryUpdateRequest):
    db = get_supabase()

    if len(req.memory_text) > 5000:
        raise HTTPException(
            status_code=400,
            detail="Memory is too long. Maximum 5000 characters."
        )

    try:
        get_user_credits(str(req.email))

        response = db.table("user_memories").upsert({
            "user_email": str(req.email),
            "memory_text": req.memory_text,
            "updated_at": datetime.now(timezone.utc).isoformat()
        }).execute()

        return {
            "success": True,
            "memory": response.data[0] if response.data else None
        }

    except HTTPException:
        raise

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Memory update error: {e}"
        )



# GEMINI CHAT API


# GEMINI CHAT - CHAT HISTORY AND LONG TERM MEMORY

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


@app.post("/chat")
async def chat_endpoint(
    prompt: str = Form(...),
    email: str = Form(...),
    conversation_id: Optional[str] = Form(None),
    language: str = Form("English"),
    model: Optional[str] = Form(None),
    file: Optional[UploadFile] = File(None)
):
    client = get_gemini_client()
    db = get_supabase()

    prompt = prompt.strip()

    if not prompt:
        raise HTTPException(
            status_code=400,
            detail="Please enter a message."
        )

    if len(prompt) > 20000:
        raise HTTPException(
            status_code=400,
            detail="Message is too long."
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

    # CHECK USER CREDITS

    if get_user_credits(email) < 1:
        raise HTTPException(
            status_code=402,
            detail="Insufficient credits."
        )

    try:
        # CREATE OR VERIFY CONVERSATION

        if conversation_id:

            owner = (
                db.table("chat_conversations")
                .select("id")
                .eq("id", conversation_id)
                .eq("user_email", email)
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

            new_conversation = (
                db.table("chat_conversations")
                .insert({
                    "user_email": email,
                    "title": prompt[:80] or "New Chat"
                })
                .execute()
            )

            if not new_conversation.data:
                raise HTTPException(
                    status_code=500,
                    detail="Could not create conversation."
                )

            current_conversation_id = (
                new_conversation.data[0]["id"]
            )

        # LOAD LONG TERM MEMORY

        memory_response = (
            db.table("user_memories")
            .select("memory_text")
            .eq("user_email", email)
            .limit(1)
            .execute()
        )

        memory_text = ""

        if memory_response.data:
            memory_text = (
                memory_response.data[0].get("memory_text", "")
            )

        # LOAD RECENT CONVERSATION HISTORY

        history_response = (
            db.table("chat_messages")
            .select("role,content")
            .eq("conversation_id", current_conversation_id)
            .eq("user_email", email)
            .order("created_at", desc=True)
            .limit(20)
            .execute()
        )

        previous_messages = list(
            reversed(history_response.data or [])
        )

        history_text = ""

        for item in previous_messages:
            role_name = (
                "User"
                if item["role"] == "user"
                else "Assistant"
            )

            history_text += (
                f"{role_name}: "
                f"{item['content'][:4000]}\n"
            )

        # LANGUAGE AND MEMORY INSTRUCTIONS

        selected_language = SUPPORTED_CHAT_LANGUAGES[language]

        system_prompt = f"""
You are KPS POINT AI Assistant.

Always reply in {selected_language},
unless the user specifically requests another language.

Be helpful, accurate and clear.

Use the saved memory and recent conversation
to understand the user's context.

Saved user memory:
{memory_text[:5000]}

Recent conversation:
{history_text}

Current user message:
{prompt}
"""

        contents = [system_prompt]

        # IMAGE / PDF UPLOAD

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

        # GENERATE GEMINI RESPONSE

        response = client.models.generate_content(
            model=selected_model,
            contents=contents
        )

        reply = response.text

        if not reply:
            raise HTTPException(
                status_code=502,
                detail="Gemini returned an empty response."
            )

        # DEDUCT CREDIT AFTER SUCCESSFUL GENERATION

        remaining = deduct_credits(email, 1)

        # SAVE USER MESSAGE

        db.table("chat_messages").insert({
            "conversation_id": current_conversation_id,
            "user_email": email,
            "role": "user",
            "content": prompt,
            "model": selected_model
        }).execute()

        # SAVE ASSISTANT RESPONSE

        db.table("chat_messages").insert({
            "conversation_id": current_conversation_id,
            "user_email": email,
            "role": "assistant",
            "content": reply,
            "model": selected_model
        }).execute()
        

        # AUTOMATIC LONG TERM MEMORY UPDATE

        memory_updated = False

        try:
            memory_prompt = f"""
You are the memory manager for KPS POINT AI.

Review the existing memory and the latest conversation.

EXISTING MEMORY:
{memory_text}

LATEST USER MESSAGE:
{prompt}

LATEST AI RESPONSE:
{reply}

Create an updated, concise memory containing only:
- Stable user preferences.
- Ongoing projects and goals.
- Important non-sensitive details useful in future conversations.
- Explicit information the user asks the AI to remember.

Rules:
- Preserve useful existing memories.
- Do not invent facts.
- Do not store passwords, API keys or financial secrets.
- Do not store sensitive personal information.
- Remove outdated or contradicted information.
- Maximum 3000 characters.
- Return ONLY the updated memory text.
- If there is nothing useful to remember, return NO_UPDATE.
"""

            memory_result = client.models.generate_content(
                model=selected_model,
                contents=memory_prompt
            )

            updated_memory = (memory_result.text or "").strip()

            if updated_memory and updated_memory != "NO_UPDATE":

                if len(updated_memory) > 3000:
                    updated_memory = updated_memory[:3000]

                db.table("user_memories").upsert({
                    "user_email": email,
                    "memory_text": updated_memory,
                    "updated_at": datetime.now(timezone.utc).isoformat()
                }).execute()

                memory_updated = True

        except Exception as memory_error:
            print(f"Memory update skipped: {memory_error}")



        # UPDATE CONVERSATION TIME

        db.table("chat_conversations").update({
            "updated_at": datetime.now(timezone.utc).isoformat()
        }).eq("id", current_conversation_id).execute()

        return {
            "success": True,
            "reply": reply,
            "model": selected_model,
            "conversation_id": current_conversation_id,
            "remaining_credits": remaining
        }

    except HTTPException:
        raise

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Chat Error: {str(e)}"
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
