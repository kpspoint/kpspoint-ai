import base64
import io
import json
import math
import os
import time
from typing import Any
from urllib.parse import quote

from PIL import Image
import requests
import streamlit as st

try:
    from supabase import Client, create_client
    HAS_SUPABASE = True
except Exception:
    Client = Any
    create_client = None
    HAS_SUPABASE = False

try:
    import qrcode
    HAS_QRCODE = True
except Exception:
    qrcode = None
    HAS_QRCODE = False

try:
    from pypdf import PdfReader
    HAS_PDF = True
except Exception:
    try:
        from PyPDF2 import PdfReader
        HAS_PDF = True
    except Exception:
        PdfReader = None
        HAS_PDF = False

# --- Endpoints & Constants ---
KIE_CREATE_TASK_URL = "https://api.kie.ai/api/v1/jobs/createTask"
KIE_RECORD_INFO_URL = "https://api.kie.ai/api/v1/jobs/recordInfo"
KIE_CHAT_COMPLETIONS_URL = "https://api.kie.ai/api/v1/chat/completions"
GEMINI_4_NEON_CHAT_URL = "https://api.kie.ai/gemini-4-neon-openai/v1/chat/completions"

DEFAULT_UPI_ID = "kalathingalpalliyali@federal"
DEFAULT_UPI_NAME = "KPSPOINT-AI"
NEW_USER_FREE_CREDITS = 5

AI_CHAT_COST_CREDITS = 2
VOICE_CHAT_COST_CREDITS = 4
FILE_CHAT_COST_CREDITS = 3
SEEDREAM_I2I_COST_CREDITS = 6
SEEDREAM_LAYERS_COST_CREDITS = 8

USD_TO_INR_RATE = 95.0
DEFAULT_MARKUP_MULT = 1.65

KLING_40_FLASH_MODEL_ID = "kling-4.0/flash-keyframe-to-video"
KLING_40_NO_VIDEO_USD_PER_SEC = 0.085  # 17 credits/s
KLING_40_WITH_VIDEO_USD_PER_SEC = 0.0565  # 11.3 credits/s

MODEL_BUTTON_ITEMS: list[tuple[str, str, str]] = [
    ("💬 AI Chat & Voice", "chat", "sec_ai_chat"),
    ("⚡ Gemini 4 Neon", "chat", "sec_gemini_4_neon"),
    ("🎨 Seedream 5 I2I", "images", "sec_sd5_i2i"),
    ("🧩 Seedream Layers", "images", "sec_sd5_layers"),
    ("⚡ Kling 4.0 Flash", "video", "sec_kling40"),
    ("💳 Buy Credits (UPI)", "upi", "sec_upi"),
]

I18N: dict[str, dict[str, str]] = {
    "en": {
        "app_title": "KPSPOINT-AI",
        "studio_heading": "🚀 KPSPOINT-AI Multi-Model Suite",
        "language_label": "Language / ഭാഷ / اللغة",
        "nav_label": "View Mode",
        "nav_all": "All Sections",
        "nav_chat": "AI Chat, Voice & Files",
        "nav_images": "Images & Layers",
        "nav_video": "Video Generator",
        "nav_upi": "UPI QR & Credits",
        "model_buttons_heading": "⚡ Quick Select",
        "chat_heading": "💬 KPSPOINT-AI Chat, Voice, Image & PDF Assistant",
        "account_heading": "🔐 Account & Email Login",
        "email_label": "Email Address",
        "password_label": "Password",
        "login_btn": "Sign In",
        "signup_btn": "Sign Up",
        "logout_btn": "Sign Out",
        "signed_in_as": "Signed in as",
        "credits_label": "Credits Balance",
        "enter_email_pw": "Please enter both email and password.",
        "login_success": "Logged in successfully.",
        "signup_success": "Account created! Check your email to verify (if required) and sign in.",
        "auth_failed": "Authentication failed",
        "upi_heading": "💳 Buy Credits via UPI (₹1 = 1 Credit)",
        "upi_amount_label": "Select Amount (INR ₹ — 1 Credit = ₹1)",
        "upi_qr_caption": "Scan with GPay / PhonePe / Paytm to pay KPSPOINT-AI",
        "upi_dl_btn": "📥 Download UPI QR PNG",
        "upi_missing_pkg": "Install 'qrcode[pil]' and 'pillow' to render QR images.",
        "login_required_msg": "🔐 Please sign in or create an account to use KPSPOINT-AI.",
    },
    "ml": {
        "app_title": "KPSPOINT-AI",
        "studio_heading": "🚀 KPSPOINT-AI മൾട്ടി-മോഡൽ സ്യൂട്ട്",
        "language_label": "ഭാഷ / Language / اللغة",
        "nav_label": "കാണേണ്ട വിഭാഗം",
        "nav_all": "എല്ലാ വിഭാഗങ്ങളും",
        "nav_chat": "AI ചാറ്റ്, വോയിസ് & PDF",
        "nav_images": "ഇമേജ് & ലെയറുകൾ",
        "nav_video": "വീഡിയോ ജനറേറ്റർ",
        "nav_upi": "UPI QR & ക്രെഡിറ്റ്",
        "model_buttons_heading": "⚡ വേഗത്തിൽ തിരഞ്ഞെടുക്കാം",
        "chat_heading": "💬 KPSPOINT-AI ചാറ്റ്, വോയിസ്, ഇമേജ് & PDF",
        "account_heading": "🔐 അക്കൗണ്ട് & ഇമെയിൽ ലോഗിൻ",
        "email_label": "ഇമെയിൽ വിലാസം",
        "password_label": "പാസ്‌വേഡ്",
        "login_btn": "ലോഗിൻ",
        "signup_btn": "പുതിയ അക്കൗണ്ട്",
        "logout_btn": "ലോഗ് ഔട്ട്",
        "signed_in_as": "ലോഗിൻ ചെയ്തത്",
        "credits_label": "ക്രെഡിറ്റ് ബാലൻസ്",
        "enter_email_pw": "ഇമെയിലും പാസ്‌വേഡും നൽകുക.",
        "login_success": "വിജയകരമായി ലോഗിൻ ചെയ്തു.",
        "signup_success": "അക്കൗണ്ട് സൃഷ്ടിച്ചു! ഇമെയിൽ വെരിഫൈ ചെയ്ത ശേഷം ലോഗിൻ ചെയ്യുക.",
        "auth_failed": "ലോഗിൻ പരാജയപ്പെട്ടു",
        "upi_heading": "💳 UPI വഴി ക്രെഡിറ്റ് വാങ്ങുക (₹1 = 1 Credit)",
        "upi_amount_label": "തുക തിരഞ്ഞെടുക്കുക (INR ₹ — 1 ക്രെഡിറ്റ് = ₹1)",
        "upi_qr_caption": "GPay / PhonePe / Paytm ഉപയോഗിച്ച് സ്കാൻ ചെയ്യുക",
        "upi_dl_btn": "📥 UPI QR PNG ഡൗൺലോഡ് ചെയ്യുക",
        "upi_missing_pkg": "QR ഇമേജ് കാണാൻ 'qrcode[pil]' ഇൻസ്റ്റാൾ ചെയ്യുക.",
        "login_required_msg": "🔐 KPSPOINT-AI ഉപയോഗിക്കാൻ ദയവായി ഇമെയിൽ വഴി ലോഗിൻ ചെയ്യുക അല്ലെങ്കിൽ പുതിയ അക്കൗണ്ട് ഉണ്ടാക്കുക.",
    },
    "ar": {
        "app_title": "KPSPOINT-AI",
        "studio_heading": "🚀 مجموعة KPSPOINT-AI متعددة النماذج",
        "language_label": "اللغة / Language / ഭാഷ",
        "nav_label": "وضع العرض",
        "nav_all": "جميع الأقسام",
        "nav_chat": "دردشة AI والصوت والملفات",
        "nav_images": "الصور والطبقات",
        "nav_video": "مولّد الفيديو",
        "nav_upi": "رمز UPI والرصيد",
        "model_buttons_heading": "⚡ اختيار سريع",
        "chat_heading": "💬 دردشة KPSPOINT-AI والصوت والصور و PDF",
        "account_heading": "🔐 الحساب وتسجيل الدخول",
        "email_label": "البريد الإلكتروني",
        "password_label": "كلمة المرور",
        "login_btn": "تسجيل الدخول",
        "signup_btn": "إنشاء حساب",
        "logout_btn": "تسجيل الخروج",
        "signed_in_as": "تم تسجيل الدخول باسم",
        "credits_label": "رصيد النقاط",
        "enter_email_pw": "يرجى إدخال البريد الإلكتروني وكلمة المرور.",
        "login_success": "تم تسجيل الدخول بنجاح.",
        "signup_success": "تم إنشاء الحساب. تحقق من بريدك ثم سجل الدخول.",
        "auth_failed": "فشلت المصادقة",
        "upi_heading": "💳 شراء النقاط عبر UPI (₹1 = 1 نقطة)",
        "upi_amount_label": "اختر المبلغ (INR ₹ — نقطة 1 = ₹1)",
        "upi_qr_caption": "امسح للدفع إلى KPSPOINT-AI",
        "upi_dl_btn": "📥 تحميل رمز QR بصيغة PNG",
        "upi_missing_pkg": "ثبّت حزمة qrcode[pil] لعرض رمز QR.",
        "login_required_msg": "🔐 يرجى تسجيل الدخول أو إنشاء حساب لاستخدام KPSPOINT-AI.",
    },
}


# --- Session State & Navigation ---
def _init_session_state() -> None:
    st.session_state.setdefault("app_lang", "en")
    st.session_state.setdefault("auth_user", None)
    st.session_state.setdefault("kie_img_bytes", None)
    st.session_state.setdefault("kie_vid_bytes", None)
    st.session_state.setdefault("kie_audio_bytes", None)
    st.session_state.setdefault("kie_layers_bytes", [])
    st.session_state.setdefault("last_bill_banner", None)
    st.session_state.setdefault("upi_qr_bytes", None)
    st.session_state.setdefault("upi_uri_string", "")
    st.session_state.setdefault("chat_messages", [])
    st.session_state.setdefault("neon_chat_history", [])
    st.session_state.setdefault("sb_view_mode", "all")
    st.session_state.setdefault("_pending_sb_view_mode", None)

    pending_mode = st.session_state.get("_pending_sb_view_mode")
    if pending_mode in ("all", "chat", "images", "video", "upi"):
        st.session_state["sb_view_mode"] = pending_mode
        st.session_state["_pending_sb_view_mode"] = None


def set_sb_view_mode_safely(target_cat: str) -> None:
    st.session_state["_pending_sb_view_mode"] = target_cat
    st.rerun()


def _t(key: str, **kwargs: Any) -> str:
    lang = st.session_state.get("app_lang", "en")
    template = I18N.get(lang, I18N["en"]).get(key, I18N["en"].get(key, key))
    if kwargs:
        return template.format(**kwargs)
    return template


def _apply_language_direction() -> None:
    if st.session_state.get("app_lang") == "ar":
        st.markdown(
            """
            <style>
            .stApp [data-testid="stMainBlockContainer"] {
                direction: rtl;
                text-align: right;
            }
            </style>
            """,
            unsafe_allow_html=True,
        )


def _get_secret(key: str) -> str:
    try:
        val = st.secrets.get(key, "")
        if val:
            return str(val).strip()
    except Exception:
        pass
    return str(os.environ.get(key, "")).strip()


def _get_kie_api_key() -> str:
    return _get_secret("KIE_API_KEY")


def _get_gemini_api_key() -> str:
    return _get_secret("GEMINI_API_KEY")


# --- Supabase Clients & Secure Auth/Credits ---
def _get_auth_client() -> Client:
    if not HAS_SUPABASE or create_client is None:
        raise RuntimeError("Install 'supabase' package (pip install supabase).")
    url = _get_secret("SUPABASE_URL")
    anon_key = _get_secret("SUPABASE_ANON_KEY")
    if not url or not anon_key:
        raise RuntimeError("SUPABASE_URL or SUPABASE_ANON_KEY missing in Secrets.")
    return create_client(url, anon_key)


@st.cache_resource
def _get_admin_client() -> Client:
    if not HAS_SUPABASE or create_client is None:
        raise RuntimeError("Install 'supabase' package (pip install supabase).")
    url = _get_secret("SUPABASE_URL")
    service_key = _get_secret("SUPABASE_SERVICE_KEY")
    if not url or not service_key:
        raise RuntimeError("SUPABASE_SERVICE_KEY missing in Secrets.")
    return create_client(url, service_key)


def _is_admin(user: dict[str, Any] | None) -> bool:
    if not isinstance(user, dict):
        return False
    admin_email = _get_secret("ADMIN_EMAIL").lower()
    return bool(admin_email) and user.get("email", "").lower() == admin_email


def _ensure_user_credit_row(user_id: str, email: str) -> int:
    admin = _get_admin_client()
    res = admin.table("user_credits").select("credits").eq("user_id", user_id).execute()
    if res.data:
        return int(res.data[0]["credits"])
    admin.table("user_credits").insert({
        "user_id": user_id,
        "email": email,
        "credits": NEW_USER_FREE_CREDITS,
    }).execute()
    return NEW_USER_FREE_CREDITS


def _sign_in_email(email: str, password: str) -> dict[str, Any]:
    clean_email = email.strip().lower()
    auth_client = _get_auth_client()
    resp = auth_client.auth.sign_in_with_password({"email": clean_email, "password": password})
    if not resp.user:
        raise RuntimeError("Invalid email or password.")
    _ensure_user_credit_row(resp.user.id, clean_email)
    return {"id": resp.user.id, "email": resp.user.email or clean_email}


def _sign_up_email(email: str, password: str) -> tuple[dict[str, Any] | None, bool]:
    clean_email = email.strip().lower()
    if len(password) < 6:
        raise ValueError("Password must be at least 6 characters.")
    auth_client = _get_auth_client()
    resp = auth_client.auth.sign_up({"email": clean_email, "password": password})
    if not resp.user:
        raise RuntimeError("Could not create account.")
    _ensure_user_credit_row(resp.user.id, clean_email)
    # If email confirmation is ON in Supabase, resp.session will be None
    if resp.session is None:
        return None, True
    return {"id": resp.user.id, "email": resp.user.email or clean_email}, False


def _sign_out_email() -> None:
    st.session_state.auth_user = None
    st.session_state.last_bill_banner = None


def _get_current_user() -> dict[str, Any] | None:
    user = st.session_state.get("auth_user")
    return user if isinstance(user, dict) and user.get("id") else None


def _get_credits(user: dict[str, Any] | None) -> int:
    if not user:
        return 0
    return _ensure_user_credit_row(user["id"], user.get("email", ""))


def _admin_add_credits(user_id: str, amount: int) -> int:
    clean_amt = max(0, int(amount))
    admin = _get_admin_client()
    res = admin.table("user_credits").select("credits").eq("user_id", user_id).execute()
    current = int(res.data[0]["credits"]) if res.data else 0
    new_bal = current + clean_amt
    admin.table("user_credits").update({"credits": new_bal}).eq("user_id", user_id).execute()
    return new_bal


def _deduct_credits(user: dict[str, Any], amount: int) -> int:
    admin = _get_admin_client()
    res = admin.table("user_credits").select("credits").eq("user_id", user["id"]).execute()
    current = int(res.data[0]["credits"]) if res.data else 0
    new_bal = max(0, current - int(amount))
    admin.table("user_credits").update({"credits": new_bal}).eq("user_id", user["id"]).execute()
    return new_bal


def _format_bill_summary(label: str, cost: int, remaining: int) -> str:
    return f"✅ {label} | Charged: {cost} Credits (₹{cost}) | Remaining: {remaining} Credits"


# --- UPI QR Code Helpers ---
def build_upi_payment_uri(
    upi_id: str,
    payee_name: str,
    amount_inr: float,
    note: str = "",
) -> str:
    clean_vpa = (upi_id or "").strip()
    if not clean_vpa or "@" not in clean_vpa:
        raise ValueError("Invalid UPI ID.")
    clean_name = (payee_name or DEFAULT_UPI_NAME).strip()
    amt_val = max(1.0, float(amount_inr))
    params = [
        f"pa={quote(clean_vpa)}",
        f"pn={quote(clean_name)}",
        f"am={amt_val:.2f}",
        "cu=INR",
    ]
    if note and note.strip():
        params.append(f"tn={quote(note.strip())}")
    return "upi://pay?" + "&".join(params)


def generate_upi_qr_png(upi_uri: str) -> bytes:
    if not HAS_QRCODE or qrcode is None:
        raise RuntimeError(_t("upi_missing_pkg"))
    qr = qrcode.QRCode(
        version=None,
        error_correction=qrcode.constants.ERROR_CORRECT_H,
        box_size=7,
        border=3,
    )
    qr.add_data(upi_uri)
    qr.make(fit=True)
    img = qr.make_image(fill_color="black", back_color="white").convert("RGB")
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def _sync_upi_qr(amount_inr: float, note: str = "") -> None:
    try:
        uri_str = build_upi_payment_uri(
            upi_id=DEFAULT_UPI_ID,
            payee_name=DEFAULT_UPI_NAME,
            amount_inr=amount_inr,
            note=note,
        )
        qr_png = generate_upi_qr_png(uri_str)
        st.session_state.upi_uri_string = uri_str
        st.session_state.upi_qr_bytes = qr_png
    except Exception:
        pass


# --- PDF, Multimodal & Gemini 4 Neon Helpers ---
def extract_pdf_text(pdf_bytes: bytes, max_chars: int = 24000) -> str:
    if not HAS_PDF or PdfReader is None:
        raise RuntimeError("Install 'pypdf' (pip install pypdf) to read PDF files.")
    reader = PdfReader(io.BytesIO(pdf_bytes))
    chunks: list[str] = []
    total_len = 0
    for page_idx, page in enumerate(reader.pages, start=1):
        txt = page.extract_text() or ""
        if txt.strip():
            piece = f"[Page {page_idx}]\n{txt.strip()}"
            chunks.append(piece)
            total_len += len(piece)
            if total_len >= max_chars:
                break
    return "\n\n".join(chunks)[:max_chars]


def convert_to_png_bytes(raw_bytes: bytes) -> bytes:
    with Image.open(io.BytesIO(raw_bytes)) as img:
        buf = io.BytesIO()
        img.convert("RGB").save(buf, format="PNG")
        return buf.getvalue()


def run_gemini_4_neon_chat(
    messages: list[dict[str, Any]],
    system_prompt: str = "",
    reasoning_effort: str = "high",
    pdf_context: str = "",
    image_bytes: bytes | None = None,
    uploaded_pdf: Any = None,
    voice_audio: Any = None,
    timeout_sec: int = 180,
) -> str:
    kie_key = _get_kie_api_key()
    if not kie_key:
        raise ValueError("KIE_API_KEY is not set in Secrets.")

    effective_sys = (system_prompt or "").strip()
    if pdf_context and pdf_context.strip():
        effective_sys = (effective_sys + "\n\nUploaded PDF Content:\n" + pdf_context.strip()).strip()

    api_messages: list[dict[str, Any]] = []
    if effective_sys:
        api_messages.append({"role": "system", "content": effective_sys})

    for idx, m in enumerate(messages):
        role = m.get("role", "user")
        content = m.get("content", "")
        if role not in ("user", "assistant", "system") or not content:
            continue
        if idx == len(messages) - 1 and role == "user":
            parts: list[dict[str, Any]] = [{"type": "text", "text": str(content)}]
            if image_bytes:
                png_b = convert_to_png_bytes(image_bytes)
                b64_img = base64.b64encode(png_b).decode("utf-8")
                parts.append({
                    "type": "image_url",
                    "image_url": {"url": f"data:image/png;base64,{b64_img}"},
                })
            if uploaded_pdf is not None:
                pdf_b64 = base64.b64encode(uploaded_pdf.getvalue()).decode("utf-8")
                parts.append({
                    "type": "file",
                    "file": {
                        "filename": getattr(uploaded_pdf, "name", "document.pdf"),
                        "file_data": f"data:application/pdf;base64,{pdf_b64}",
                    },
                })
            if voice_audio is not None:
                aud_b64 = base64.b64encode(voice_audio.getvalue()).decode("utf-8")
                mime_t = getattr(voice_audio, "type", None) or "audio/wav"
                fmt = mime_t.split("/")[-1].lower()
                if fmt == "mpeg":
                    fmt = "mp3"
                parts.append({
                    "type": "input_audio",
                    "input_audio": {"data": aud_b64, "format": fmt},
                })
            api_messages.append({"role": "user", "content": parts if len(parts) > 1 else str(content)})
        else:
            api_messages.append({"role": role, "content": str(content)})

    resp = requests.post(
        GEMINI_4_NEON_CHAT_URL,
        headers={"Authorization": f"Bearer {kie_key}", "Content-Type": "application/json"},
        json={"messages": api_messages, "reasoning_effort": reasoning_effort, "stream": False},
        timeout=timeout_sec,
    )
    data = resp.json()
    if not isinstance(data, dict) or data.get("code") not in (None, 200, "200"):
        raise RuntimeError(f"Gemini 4 Neon API error: {data}")

    choices = data.get("choices") or []
    if not choices:
        raise RuntimeError(f"Unexpected chat response format: {data}")

    msg_obj = choices[0].get("message") or {}
    reply_content = msg_obj.get("content")
    if isinstance(reply_content, list):
        reply = "\n".join(
            item.get("text", "")
            for item in reply_content
            if isinstance(item, dict) and item.get("type") == "text"
        ).strip()
    else:
        reply = (reply_content or "").strip()

    if not reply:
        raise RuntimeError(f"Empty response from Gemini 4 Neon: {data}")
    return reply


# --- Shared Media & KIE Task Helpers ---
def _extract_all_media_urls(obj: Any) -> list[str]:
    urls: list[str] = []
    if isinstance(obj, str) and obj.startswith("http"):
        return [obj]
    if isinstance(obj, dict):
        for key in ["resultUrls", "images", "videos", "audios", "layers", "output"]:
            val = obj.get(key)
            if isinstance(val, list):
                for item in val:
                    urls.extend(_extract_all_media_urls(item))
        for key in ["url", "image_url"]:
            val = obj.get(key)
            if isinstance(val, str) and val.startswith("http"):
                urls.append(val)
    elif isinstance(obj, list):
        for item in obj:
            urls.extend(_extract_all_media_urls(item))

    seen: list[str] = []
    for u in urls:
        if u not in seen:
            seen.append(u)
    return seen


def _poll_kie_task_urls(
    model_id: str,
    input_payload: dict[str, Any],
    max_wait: int = 300,
    poll_interval: int = 4,
) -> list[str]:
    clean_kie_key = _get_kie_api_key()
    if not clean_kie_key:
        raise ValueError("KIE_API_KEY is empty in Streamlit Secrets!")

    headers = {"Authorization": f"Bearer {clean_kie_key}", "Content-Type": "application/json"}
    payload = {"model": model_id.strip(), "input": input_payload}

    res = requests.post(KIE_CREATE_TASK_URL, json=payload, headers=headers, timeout=30)
    if res.status_code != 200:
        raise RuntimeError(f"KIE API Error ({res.status_code}): {res.text}")

    res_json = res.json()
    if isinstance(res_json, dict) and res_json.get("code") not in (None, 200, "200"):
        raise RuntimeError(f"KIE API Error ({res_json.get('code')}): {res_json.get('msg') or res_json}")

    data_obj = (res_json.get("data") if isinstance(res_json, dict) else None) or res_json
    task_id = data_obj.get("taskId") or data_obj.get("id") if isinstance(data_obj, dict) else None
    if not task_id:
        raise RuntimeError(f"No Task ID returned from KIE: {res_json}")

    start_time = time.time()
    media_urls: list[str] = []

    while time.time() - start_time < max_wait:
        time.sleep(poll_interval)
        poll_res = requests.get(KIE_RECORD_INFO_URL, params={"taskId": task_id}, headers=headers, timeout=20)
        if poll_res.status_code != 200:
            continue

        poll_json = poll_res.json()
        poll_data = (poll_json.get("data") if isinstance(poll_json, dict) else None) or {}
        state = str(poll_data.get("state", "")).lower()

        if state in ["success", "completed", "succeeded"]:
            result_raw = poll_data.get("resultJson") or poll_data.get("output") or poll_data
            if isinstance(result_raw, str):
                try:
                    result_raw = json.loads(result_raw)
                except Exception:
                    result_raw = {}
            media_urls = _extract_all_media_urls(result_raw)
            if media_urls:
                break
        elif state in ["fail", "failed", "error"]:
            fail_msg = poll_data.get("failMsg") or poll_data.get("error") or "Task failed on KIE server."
            raise RuntimeError(f"KIE Task Failed ({model_id}): {fail_msg}")

    if not media_urls:
        raise TimeoutError(f"Task timed out for model '{model_id}'.")
    return media_urls


def run_kie_task_list_and_download(
    model_id: str,
    input_payload: dict[str, Any],
    max_wait: int = 300,
    download_timeout: int = 120,
) -> list[bytes]:
    media_urls = _poll_kie_task_urls(model_id=model_id, input_payload=input_payload, max_wait=max_wait)
    downloaded: list[bytes] = []
    for u in media_urls:
        r = requests.get(u, timeout=download_timeout)
        r.raise_for_status()
        if r.content:
            downloaded.append(r.content)
    if not downloaded:
        raise RuntimeError(f"Empty media payload returned for '{model_id}'.")
    return downloaded


def run_kie_task_and_download(
    model_id: str,
    input_payload: dict[str, Any],
    max_wait: int = 300,
    download_timeout: int = 180,
) -> bytes:
    return run_kie_task_list_and_download(
        model_id=model_id,
        input_payload=input_payload,
        max_wait=max_wait,
        download_timeout=download_timeout,
    )[0]


def _validate_https_image_url(image_url: str) -> str:
    clean_url = (image_url or "").strip()
    if not clean_url.startswith("https://"):
        raise ValueError("Please provide a valid public HTTPS image URL (.png or .jpg).")
    lower_url = clean_url.lower().split("?")[0]
    if lower_url.endswith((".webp", ".heic", ".avif", ".svg")):
        raise ValueError("Unsupported image format (.webp/.heic). Use a .png or .jpg HTTPS URL.")
    return clean_url


# --- Model Runners ---
def run_seedream_5_flash_i2i(prompt_text: str, image_url: str, aspect_ratio: str = "1:1") -> bytes:
    clean_url = _validate_https_image_url(image_url)
    input_payload: dict[str, Any] = {
        "prompt": (prompt_text or "").strip(),
        "aspect_ratio": aspect_ratio,
        "image_urls": [clean_url],
    }
    return run_kie_task_and_download(model_id="seedream/5-flash-image-to-image", input_payload=input_payload)


def run_seedream_layer_decomposition(
    image_url: str, prompt_text: str = "", num_layers: int = 4, aspect_ratio: str = "1:1"
) -> list[bytes]:
    clean_url = _validate_https_image_url(image_url)
    input_payload: dict[str, Any] = {
        "image_url": clean_url,
        "image_urls": [clean_url],
        "num_layers": max(2, min(8, int(num_layers))),
        "aspect_ratio": aspect_ratio,
    }
    if prompt_text and prompt_text.strip():
        input_payload["prompt"] = prompt_text.strip()
    return run_kie_task_list_and_download(
        model_id="seedream/5-flash-layer-decomposition", input_payload=input_payload
    )


def calculate_kling_40_billable_seconds(
    output_duration_sec: int,
    has_video_input: bool = False,
    input_video_durations_sec: list[float] | None = None,
) -> float:
    out_s = max(3, min(20, int(output_duration_sec)))
    if not has_video_input:
        return float(out_s)
    total_in_s = sum(max(0.0, float(d)) for d in (input_video_durations_sec or []))
    if total_in_s <= out_s:
        return float(out_s * 2)
    return float(total_in_s + out_s)


def calculate_kling_40_flash_credits(
    output_duration_sec: int,
    has_video_input: bool = False,
    input_video_durations_sec: list[float] | None = None,
) -> dict[str, Any]:
    billable_s = calculate_kling_40_billable_seconds(
        output_duration_sec=output_duration_sec,
        has_video_input=has_video_input,
        input_video_durations_sec=input_video_durations_sec,
    )
    base_usd_rate = KLING_40_WITH_VIDEO_USD_PER_SEC if has_video_input else KLING_40_NO_VIDEO_USD_PER_SEC
    per_sec_cr = max(1, int(math.ceil(base_usd_rate * USD_TO_INR_RATE * DEFAULT_MARKUP_MULT)))
    total_credits = int(math.ceil(billable_s * per_sec_cr))
    return {
        "credits": total_credits,
        "billable_seconds": billable_s,
        "per_sec_credits": per_sec_cr,
    }


def run_kling_40_flash_keyframe_to_video(
    prompt_text: str,
    first_frame_url: str,
    duration_sec: int = 5,
    reference_video_urls: list[str] | None = None,
) -> bytes:
    clean_prompt = (prompt_text or "").strip()
    if not clean_prompt:
        raise ValueError("Please enter a video prompt.")
    clean_url = _validate_https_image_url(first_frame_url)
    input_payload: dict[str, Any] = {
        "prompt": clean_prompt,
        "first_frame": clean_url,
        "duration": max(3, min(20, int(duration_sec))),
        "resolution": "720p",
    }
    clean_refs = [(u or "").strip() for u in (reference_video_urls or []) if (u or "").strip().startswith("https://")]
    if clean_refs:
        input_payload["video_urls"] = clean_refs
    return run_kie_task_and_download(
        model_id=KLING_40_FLASH_MODEL_ID,
        input_payload=input_payload,
        download_timeout=240,
    )


# --- UI Sections ---
def render_gemini_4_neon_section(user: dict[str, Any], credits: int) -> None:
    st.subheader("⚡ Gemini 4 Neon — Multimodal AI (Chat + Image + PDF + Voice)")
    cost = AI_CHAT_COST_CREDITS

    col_n1, col_n2 = st.columns([2, 1])
    with col_n1:
        neon_effort = st.selectbox("Reasoning Effort:", ["low", "medium", "high"], index=2, key="neon_reasoning_effort")
    with col_n2:
        st.caption(f"Cost: {cost} Credits (₹{cost}) / turn")

    neon_sys = st.text_input("System Instructions (Optional):", placeholder="You are a helpful AI assistant...", key="neon_system_prompt")

    col_na1, col_na2 = st.columns(2)
    with col_na1:
        neon_img = st.file_uploader("Image (PNG / JPG / WEBP):", type=["png", "jpg", "jpeg", "webp"], key="neon_upload_img")
    with col_na2:
        neon_pdf = st.file_uploader("PDF File:", type=["pdf"], key="neon_upload_pdf")

    neon_voice = st.audio_input("Voice Note (Optional):", key="neon_record_voice")

    for msg in st.session_state.neon_chat_history:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

    neon_prompt = st.chat_input("Ask Gemini 4 Neon anything...", key="neon_chat_in")
    c_b1, c_b2 = st.columns([2, 1])
    with c_b1:
        neon_attach_btn = st.button("Send Attachments / Voice 🚀", key="btn_neon_attach_send")
    with c_b2:
        if st.button("🗑️ Clear Chat", key="btn_clear_neon"):
            st.session_state.neon_chat_history = []
            st.rerun()

    if neon_prompt or neon_attach_btn:
        prompt_to_send = neon_prompt or "Analyze the attached content clearly."
        if credits < cost:
            st.error(f"❌ Need {cost} Credits, you have {credits}. Please top up via UPI.")
        else:
            with st.spinner("⏳ Thinking with Gemini 4 Neon..."):
                try:
                    pdf_txt = ""
                    if neon_pdf is not None:
                        try:
                            pdf_txt = extract_pdf_text(neon_pdf.getvalue())
                        except Exception:
                            pdf_txt = ""
                    img_b = neon_img.getvalue() if neon_img is not None else None

                    temp_hist = list(st.session_state.neon_chat_history) + [{"role": "user", "content": prompt_to_send}]
                    reply_text = run_gemini_4_neon_chat(
                        messages=temp_hist,
                        system_prompt=neon_sys,
                        reasoning_effort=neon_effort,
                        pdf_context=pdf_txt,
                        image_bytes=img_b,
                        uploaded_pdf=neon_pdf,
                        voice_audio=neon_voice,
                    )

                    tags = []
                    if neon_img is not None:
                        tags.append("Image")
                    if neon_pdf is not None:
                        tags.append("PDF")
                    if neon_voice is not None:
                        tags.append("Voice")
                    tag_str = f" [{' + '.join(tags)}]" if tags else ""

                    st.session_state.neon_chat_history.append({"role": "user", "content": f"{prompt_to_send}{tag_str}".strip()})
                    st.session_state.neon_chat_history.append({"role": "assistant", "content": reply_text})
                    rem = _deduct_credits(user, cost)
                    st.session_state.last_bill_banner = _format_bill_summary(f"Gemini 4 Neon ({neon_effort})", cost, rem)
                    st.rerun()
                except Exception as e:
                    st.error(f"Error: {e}")


def render_seedream_images_section(user: dict[str, Any], credits: int) -> None:
    st.subheader("🎨 Seedream 5 Flash — Image-to-Image & Layers")
    tab1, tab2 = st.tabs(["🎨 Image-to-Image (6 Cr)", "🧩 Layer Decomposition (8 Cr)"])

    with tab1:
        sd_prompt = st.text_area("Prompt:", placeholder="Transform into studio commercial product photo...", key="sd_i2i_prompt")
        sd_url = st.text_input("Source Image HTTPS URL (.png / .jpg):", key="sd_i2i_url")
        sd_ar = st.selectbox("Aspect Ratio:", ["1:1", "16:9", "9:16", "4:3", "3:4"], key="sd_i2i_ar")
        if st.button(f"Generate Image ({SEEDREAM_I2I_COST_CREDITS} Cr)", key="btn_sd_i2i"):
            if credits < SEEDREAM_I2I_COST_CREDITS:
                st.error(f"❌ Need {SEEDREAM_I2I_COST_CREDITS} Credits, you have {credits}.")
            else:
                with st.spinner("⏳ Generating image..."):
                    try:
                        img_b = run_seedream_5_flash_i2i(sd_prompt, sd_url, sd_ar)
                        st.session_state.kie_img_bytes = img_b
                        rem = _deduct_credits(user, SEEDREAM_I2I_COST_CREDITS)
                        st.session_state.last_bill_banner = _format_bill_summary("Seedream 5 I2I", SEEDREAM_I2I_COST_CREDITS, rem)
                        st.rerun()
                    except Exception as e:
                        st.error(f"Error: {e}")

    with tab2:
        ly_url = st.text_input("Image HTTPS URL (.png / .jpg):", key="sd_ly_url")
        ly_prompt = st.text_input("Optional Prompt:", key="sd_ly_prompt")
        ly_num = st.slider("Number of Layers:", 2, 8, 4, key="sd_ly_num")
        if st.button(f"Extract Layers ({SEEDREAM_LAYERS_COST_CREDITS} Cr)", key="btn_sd_layers"):
            if credits < SEEDREAM_LAYERS_COST_CREDITS:
                st.error(f"❌ Need {SEEDREAM_LAYERS_COST_CREDITS} Credits, you have {credits}.")
            else:
                with st.spinner("⏳ Extracting layers..."):
                    try:
                        layers = run_seedream_layer_decomposition(ly_url, ly_prompt, ly_num)
                        st.session_state.kie_layers_bytes = layers
                        rem = _deduct_credits(user, SEEDREAM_LAYERS_COST_CREDITS)
                        st.session_state.last_bill_banner = _format_bill_summary("Seedream Layers", SEEDREAM_LAYERS_COST_CREDITS, rem)
                        st.rerun()
                    except Exception as e:
                        st.error(f"Error: {e}")


def render_kling_40_flash_section(user: dict[str, Any], credits: int) -> None:
    st.subheader("⚡ Kling 4.0 Flash — Keyframe to Video (720P, 3–20s)")

    k4f_prompt = st.text_area("Video Prompt:", placeholder="Smooth slow-motion commercial camera orbit...", key="k4f_prompt_input")
    k4f_img_url = st.text_input("First-Frame Image URL (HTTPS — .png or .jpg):", placeholder="https://example.com/first-frame.png", key="k4f_first_frame_url")
    k4f_duration = st.slider("Output Duration (seconds):", min_value=3, max_value=20, value=5, step=1, key="k4f_duration_slider")

    has_ref_vid = st.checkbox("Include Reference / Input Video(s)", value=False, key="k4f_has_ref_video")
    ref_video_urls: list[str] = []
    ref_video_durations: list[float] = []
    if has_ref_vid:
        raw_urls = st.text_area("Reference Video URLs (HTTPS, one per line):", key="k4f_ref_video_urls")
        raw_durs = st.text_input("Input Video Durations in seconds (comma-separated):", value="5", key="k4f_ref_video_durs")
        ref_video_urls = [line.strip() for line in (raw_urls or "").splitlines() if line.strip()]
        for part in (raw_durs or "").split(","):
            if part.strip():
                try:
                    ref_video_durations.append(max(0.0, float(part.strip())))
                except ValueError:
                    pass

    bill = calculate_kling_40_flash_credits(
        output_duration_sec=k4f_duration,
        has_video_input=has_ref_vid,
        input_video_durations_sec=ref_video_durations,
    )
    est_cost = bill["credits"]
    billable_s = bill["billable_seconds"]

    st.info(f"Billed Duration: **{billable_s:g}s** | Rate: **{bill['per_sec_credits']} Cr/s** | Charge: **{est_cost} Credits (₹{est_cost})**")

    if st.button(f"Generate Kling 4.0 Flash Video ({est_cost} Cr)", key="btn_run_kling40_flash"):
        if credits < est_cost:
            st.error(f"❌ Insufficient Credits: Need {est_cost}, have {credits}.")
        else:
            with st.spinner(f"⏳ Generating {k4f_duration}s 720p video..."):
                try:
                    vid_bytes = run_kling_40_flash_keyframe_to_video(
                        prompt_text=k4f_prompt,
                        first_frame_url=k4f_img_url,
                        duration_sec=k4f_duration,
                        reference_video_urls=ref_video_urls if has_ref_vid else None,
                    )
                    st.session_state.kie_vid_bytes = vid_bytes
                    rem = _deduct_credits(user, est_cost)
                    st.session_state.last_bill_banner = _format_bill_summary(f"Kling 4.0 Flash ({k4f_duration}s)", est_cost, rem)
                    st.rerun()
                except Exception as e:
                    st.error(f"Error: {e}")


def render_upi_credits_section(user: dict[str, Any], credits: int) -> None:
    st.subheader(_t("upi_heading"))
    st.info(f"**Payee:** {DEFAULT_UPI_NAME} | **UPI ID:** `{DEFAULT_UPI_ID}` | **Balance:** {credits} Credits")

    col_u1, col_u2 = st.columns(2)
    with col_u1:
        st.markdown("#### Step 1: Scan & Pay via UPI")
        upi_amount = st.selectbox(
            _t("upi_amount_label"),
            options=[50, 100, 250, 500, 1000],
            index=1,
            key="upi_amt_select",
        )
        _sync_upi_qr(amount_inr=float(upi_amount), note=f"KPSPOINT AI {user['email']}")
        qr_bytes = st.session_state.get("upi_qr_bytes")
        if qr_bytes:
            st.image(qr_bytes, caption=_t("upi_qr_caption"), width=280)
            st.download_button(
                _t("upi_dl_btn"),
                data=qr_bytes,
                file_name=f"kpspoint_upi_{upi_amount}.png",
                mime="image/png",
                key="dl_upi_qr_png",
            )
        else:
            st.warning(_t("upi_missing_pkg"))

    with col_u2:
        st.markdown("#### Step 2: Submit 12-Digit UTR / Transaction ID")
        st.caption("GPay / PhonePe / Paytm വഴി പണം അടച്ച ശേഷം കിട്ടുന്ന 12 അക്ക UTR (UPI Ref No) താഴെ നൽകുക.")
        utr_input = st.text_input("UTR / UPI Ref Number:", placeholder="e.g. 412345678901", key="upi_utr_input")
        if st.button("✅ Submit Payment for Verification", type="primary", key="btn_submit_utr"):
            clean_utr = utr_input.strip()
            if len(clean_utr) < 8:
                st.error("❌ ശരിയായ UTR / Transaction ID നൽകുക.")
            else:
                try:
                    admin = _get_admin_client()
                    admin.table("upi_payments").insert({
                        "user_id": user["id"],
                        "email": user["email"],
                        "amount_inr": int(upi_amount),
                        "utr_number": clean_utr,
                        "status": "pending",
                    }).execute()
                    st.success("✅ പെയ്മെന്റ് റിക്വസ്റ്റ് ലഭിച്ചു! അഡ്മിൻ പരിശോധിച്ച ഉടൻ ക്രെഡിറ്റുകൾ അക്കൗണ്ടിൽ എത്തും.")
                    st.rerun()
                except Exception as e:
                    if "duplicate" in str(e).lower() or "unique" in str(e).lower():
                        st.error("❌ ഈ UTR നമ്പർ മുൻപ് ഉപയോഗിച്ചതാണ്.")
                    else:
                        st.error(f"Error: {e}")

        st.markdown("##### നിങ്ങളുടെ പെയ്മെന്റ് ഹിസ്റ്ററി")
        try:
            hist = (
                _get_admin_client()
                .table("upi_payments")
                .select("amount_inr, utr_number, status, created_at")
                .eq("user_id", user["id"])
                .order("created_at", desc=True)
                .limit(5)
                .execute()
            )
            if hist.data:
                st.dataframe(hist.data, use_container_width=True)
            else:
                st.caption("No payment records yet.")
        except Exception as e:
            st.error(f"Could not load history: {e}")


def render_admin_approval_panel() -> None:
    st.subheader("🛡️ Admin Panel — Pending UPI Payments")
    admin = _get_admin_client()
    pending = admin.table("upi_payments").select("*").eq("status", "pending").order("created_at", desc=False).execute()
    if not pending.data:
        st.info("നിലവിൽ പെൻഡിംഗ് പെയ്മെന്റുകൾ ഒന്നുമില്ല.")
        return

    for row in pending.data:
        with st.container(border=True):
            c1, c2, c3 = st.columns([3, 1, 1])
            with c1:
                st.markdown(f"**Email:** {row['email']} | **Amount:** ₹{row['amount_inr']} | **UTR:** `{row['utr_number']}`")
            with c2:
                if st.button("✅ Approve", key=f"app_{row['id']}"):
                    # Double-check status is still pending to prevent double credit
                    chk = admin.table("upi_payments").select("status").eq("id", row["id"]).execute()
                    if chk.data and chk.data[0]["status"] == "pending":
                        _admin_add_credits(row["user_id"], int(row["amount_inr"]))
                        admin.table("upi_payments").update({"status": "approved"}).eq("id", row["id"]).execute()
                        st.success(f"Approved ₹{row['amount_inr']} for {row['email']}")
                        st.rerun()
            with c3:
                if st.button("❌ Reject", key=f"rej_{row['id']}"):
                    admin.table("upi_payments").update({"status": "rejected"}).eq("id", row["id"]).execute()
                    st.warning("Rejected")
                    st.rerun()


def render_auth_box(prefix: str = "sb") -> None:
    st.markdown(f"### {_t('account_heading')}")
    email_in = st.text_input(_t("email_label"), key=f"{prefix}_auth_email")
    pw_in = st.text_input(_t("password_label"), type="password", key=f"{prefix}_auth_pw")
    c1, c2 = st.columns(2)
    with c1:
        if st.button(_t("login_btn"), key=f"{prefix}_btn_login", use_container_width=True):
            if not email_in or not pw_in:
                st.error(_t("enter_email_pw"))
            else:
                try:
                    st.session_state.auth_user = _sign_in_email(email_in, pw_in)
                    st.success(_t("login_success"))
                    st.rerun()
                except Exception as e:
                    st.error(f"{_t('auth_failed')}: {e}")
    with c2:
        if st.button(_t("signup_btn"), key=f"{prefix}_btn_signup", use_container_width=True):
            if not email_in or not pw_in:
                st.error(_t("enter_email_pw"))
            else:
                try:
                    new_user, needs_verify = _sign_up_email(email_in, pw_in)
                    if needs_verify:
                        st.info(_t("signup_success"))
                    else:
                        st.session_state.auth_user = new_user
                        st.success(_t("login_success"))
                        st.rerun()
                except Exception as e:
                    st.error(f"{_t('auth_failed')}: {e}")


def render_kie_suite() -> None:
    _init_session_state()
    _apply_language_direction()

    user = _get_current_user()

    with st.sidebar:
        st.selectbox(
            _t("language_label"),
            options=["en", "ml", "ar"],
            format_func=lambda x: {"en": "English", "ml": "മലയാളം", "ar": "العربية"}.get(x, x),
            key="app_lang",
        )

        st.divider()
        if user:
            credits = _get_credits(user)
            st.success(f"{_t('signed_in_as')}:\n**{user['email']}**")
            st.metric(_t("credits_label"), f"{credits} Cr")
            if st.button(_t("logout_btn"), key="btn_logout", use_container_width=True):
                _sign_out_email()
                st.rerun()
        else:
            render_auth_box(prefix="sb")

        st.divider()
        view_options = ["all", "chat", "images", "video", "upi"]
        view_labels = {
            "all": _t("nav_all"),
            "chat": _t("nav_chat"),
            "images": _t("nav_images"),
            "video": _t("nav_video"),
            "upi": _t("nav_upi"),
        }
        st.selectbox(
            _t("nav_label"),
            options=view_options,
            format_func=lambda k: view_labels.get(k, k),
            key="sb_view_mode",
        )

        st.markdown(f"### {_t('model_buttons_heading')}")
        for btn_label, target_cat, _sec_id in MODEL_BUTTON_ITEMS:
            if st.button(btn_label, key=f"quick_nav_{target_cat}_{btn_label}", use_container_width=True):
                set_sb_view_mode_safely(target_cat)

    st.title(_t("studio_heading"))

    # ലോഗിൻ ചെയ്യാത്തവരെ മെയിൻ സ്ക്രീനിൽ തന്നെ തടയുന്നു
    if not user:
        st.warning(_t("login_required_msg"))
        with st.container(border=True):
            render_auth_box(prefix="main")
        st.stop()

    credits = _get_credits(user)

    # Admin ലോഗിൻ ചെയ്താൽ മാത്രം Admin Panel കാണിക്കും
    if _is_admin(user):
        with st.expander("🛡️ Admin Panel (Approve Pending UPI Payments)", expanded=True):
            render_admin_approval_panel()

    if st.session_state.get("last_bill_banner"):
        st.success(st.session_state["last_bill_banner"])

    active_mode = st.session_state.get("sb_view_mode", "all")

    if active_mode in ("all", "chat"):
        render_gemini_4_neon_section(user=user, credits=credits)
        st.divider()

    if active_mode in ("all", "images"):
        render_seedream_images_section(user=user, credits=credits)
        st.divider()

    if active_mode in ("all", "video"):
        render_kling_40_flash_section(user=user, credits=credits)
        st.divider()

    if active_mode in ("all", "upi"):
        render_upi_credits_section(user=user, credits=credits)
        st.divider()

    # Generated Media Outputs
    if st.session_state.get("kie_img_bytes"):
        st.subheader("🖼️ Generated Image")
        st.image(st.session_state.kie_img_bytes)
        st.download_button("📥 Download Image", data=st.session_state.kie_img_bytes, file_name="kpspoint_ai_image.png", mime="image/png")

    if st.session_state.get("kie_layers_bytes"):
        st.subheader("🧩 Extracted Layers")
        cols = st.columns(min(4, len(st.session_state.kie_layers_bytes)))
        for idx, lb in enumerate(st.session_state.kie_layers_bytes):
            with cols[idx % len(cols)]:
                st.image(lb, caption=f"Layer {idx + 1}")
                st.download_button(f"📥 Layer {idx + 1}", data=lb, file_name=f"layer_{idx + 1}.png", mime="image/png", key=f"dl_ly_{idx}")

    if st.session_state.get("kie_vid_bytes"):
        st.subheader("🎬 Generated Video")
        st.video(st.session_state.kie_vid_bytes)
        st.download_button("📥 Download Video", data=st.session_state.kie_vid_bytes, file_name="kpspoint_ai_video.mp4", mime="video/mp4")

    if st.session_state.get("kie_audio_bytes"):
        st.subheader("🎵 Generated Audio")
        st.audio(st.session_state.kie_audio_bytes)


if __name__ == "__main__":
    st.set_page_config(page_title="KPSPOINT-AI", layout="wide")
    render_kie_suite()
