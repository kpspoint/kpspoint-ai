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
GEMINI_4_NEON_CHAT_URL = (
    "https://api.kie.ai/gemini-4-neon-openai/v1/chat/completions"
)

DEFAULT_UPI_ID = "kalathingalpalliyali@federal"
DEFAULT_UPI_NAME = "KPSPOINT-AI"
AI_CHAT_COST_CREDITS = 2
VOICE_CHAT_COST_CREDITS = 4
FILE_CHAT_COST_CREDITS = 3

USD_TO_INR_RATE = 95.0
DEFAULT_MARKUP_MULT = 1.65

KLING_40_FLASH_MODEL_ID = "kling-4.0/flash-keyframe-to-video"
KLING_40_NO_VIDEO_USD_PER_SEC = 0.085  # 17 credits/s
KLING_40_WITH_VIDEO_USD_PER_SEC = 0.0565  # 11.3 credits/s

MODEL_BUTTON_ITEMS: list[tuple[str, str, str]] = [
    ("💬 AI Chat & Voice", "chat", "sec_ai_chat"),
    ("⚡ Gemini 4 Neon", "chat", "sec_gemini_4_neon"),
    ("✨ Seedream 5.5 T2I", "images", "sec_sd55"),
    ("🎨 Seedream 5 I2I", "images", "sec_sd5_i2i"),
    ("🧩 Seedream Layers", "images", "sec_sd5_layers"),
    ("🔍 KIE Upscaler", "images", "sec_upscale"),
    ("🎬 Google veo-3-1", "video", "sec_veo-3-1"),
    ("⚡ Kling 4.0 Flash", "video", "sec_kling40"),
    ("🎥 Wan 3.0 Video", "video", "sec_wan30"),
    ("🎞️ PixVerse V6 I2V", "video", "sec_pv6_i2v"),
    ("📽️ PixVerse V6 T2V", "video", "sec_pv6_t2v"),
    ("🎬 Kling 3.0 Video", "video", "sec_kling30"),
    ("🎙️ OmniHuman 2.0", "video", "sec_omnihuman"),
    ("🎵 KIE Music", "music", "sec_music"),
]

I18N: dict[str, dict[str, str]] = {
    "en": {
        "app_title": "KPSPOINT-AI",
        "studio_heading": "🚀 KPSPOINT-AI Multi-Model Suite",
        "language_label": "Language / ഭാഷ / اللغة",
        "nav_label": "View Mode",
        "nav_all": "All Sections",
        "nav_chat": "AI Chat, Voice & Files",
        "nav_images": "Images & Upscale",
        "nav_video": "Video & Avatar",
        "nav_music": "Music Generator",
        "nav_upi": "UPI QR & Credits",
        "model_buttons_heading": "⚡ Quick Model Select",
        "chat_heading": "💬 KPSPOINT-AI Chat, Voice, Image & PDF Assistant",
        "voice_chat_heading": "🎙️ Voice Chat (Mic Input)",
        "voice_send_btn": "Send Voice Message",
        "file_upload_heading": "📎 Upload Image or PDF for AI Analysis",
        "img_upload_label": "Upload Image (PNG, JPG, WEBP)",
        "pdf_upload_label": "Upload PDF Document",
        "chat_model_label": "Chat Model",
        "chat_system_label": "System Instructions (Optional)",
        "chat_input_placeholder": (
            "Ask anything about your chat, uploaded image, or PDF..."
        ),
        "chat_clear_btn": "Clear Chat History",
        "account_heading": "🔐 Account & Email Login",
        "email_label": "Email Address",
        "password_label": "Password",
        "login_btn": "Sign In with Email",
        "signup_btn": "Create Account",
        "logout_btn": "Sign Out",
        "signed_in_as": "Signed in as",
        "credits_label": "Credits Balance",
        "enter_email_pw": "Please enter both email and password.",
        "login_success": "Logged in successfully.",
        "signup_success": "Account created. Check your email or sign in.",
        "auth_failed": "Authentication failed",
        "upi_sidebar_heading": "💳 UPI QR (KPSPOINT-AI)",
        "upi_heading": "💳 UPI Payment & QR Code Generator",
        "upi_id_label": "UPI ID (VPA)",
        "upi_name_label": "Payee Name",
        "upi_amount_label": "Amount (INR ₹ — 1 Credit = ₹1)",
        "upi_note_label": "Transaction Note (Optional)",
        "upi_ref_label": "Reference / Order ID (Optional)",
        "upi_gen_btn": "Update UPI QR Code",
        "upi_confirm_btn": "Confirm & Add Credits",
        "upi_qr_caption": "Scan to pay KPSPOINT-AI (1 INR = 1 Credit)",
        "upi_dl_btn": "📥 Download UPI QR PNG",
        "upi_missing_pkg": (
            "Install 'qrcode' and 'pillow' (pip install qrcode[pil] pillow) to"
            " render QR images."
        ),
        "upi_added_msg": "Added {amt} Credits to balance.",
    },
    "ml": {
        "app_title": "KPSPOINT-AI",
        "studio_heading": "🚀 KPSPOINT-AI മൾട്ടി-മോഡൽ സ്യൂട്ട്",
        "language_label": "ഭാഷ / Language / اللغة",
        "nav_label": "കാണേണ്ട വിഭാഗം",
        "nav_all": "എല്ലാ വിഭാഗങ്ങളും",
        "nav_chat": "AI ചാറ്റ്, വോയിസ് & PDF",
        "nav_images": "ഇമേജ് & അപ്സ്കെയിൽ",
        "nav_video": "വീഡിയോ & അവതാർ",
        "nav_music": "മ്യൂസിക് ജനറേറ്റർ",
        "nav_upi": "UPI QR & ക്രെഡിറ്റ്",
        "model_buttons_heading": "⚡ മോഡലുകൾ തിരഞ്ഞെടുക്കുക",
        "chat_heading": "💬 KPSPOINT-AI ചാറ്റ്, വോയിസ്, ഇമേജ് & PDF",
        "voice_chat_heading": "🎙️ വോയിസ് ചാറ്റ് (മൈക്ക്)",
        "voice_send_btn": "വോയിസ് അയയ്ക്കുക",
        "file_upload_heading": "📎 ഇമേജ് അല്ലെങ്കിൽ PDF അപ്‌ലോഡ് ചെയ്യുക",
        "img_upload_label": "ഇമേജ് അപ്‌ലോഡ് (PNG, JPG, WEBP)",
        "pdf_upload_label": "PDF ഡോക്യുമെന്റ് അപ്‌ലോഡ്",
        "chat_model_label": "ചാറ്റ് മോഡൽ",
        "chat_system_label": "സിസ്റ്റം നിർദ്ദേശങ്ങൾ (ഓപ്ഷണൽ)",
        "chat_input_placeholder": (
            "ചാറ്റ്, ഇമേജ്, അല്ലെങ്കിൽ PDF സംബന്ധിച്ച് ചോദിക്കൂ..."
        ),
        "chat_clear_btn": "ചാറ്റ് ഹിസ്റ്ററി മായ്ക്കുക",
        "account_heading": "🔐 അക്കൗണ്ട് & ഇമെയിൽ ലോഗിൻ",
        "email_label": "ഇമെയിൽ വിലാസം",
        "password_label": "പാസ്‌വേഡ്",
        "login_btn": "ഇമെയിൽ വഴി ലോഗിൻ ചെയ്യുക",
        "signup_btn": "പുതിയ അക്കൗണ്ട് ഉണ്ടാക്കുക",
        "logout_btn": "ലോഗ് ഔട്ട്",
        "signed_in_as": "ലോഗിൻ ചെയ്ത ഇമെയിൽ",
        "credits_label": "ക്രെഡിറ്റ് ബാലൻസ്",
        "enter_email_pw": "ഇമെയിലും പാസ്‌വേഡും നൽകുക.",
        "login_success": "വിജയകരമായി ലോഗിൻ ചെയ്തു.",
        "signup_success": (
            "അക്കൗണ്ട് സൃഷ്ടിച്ചു. ഇമെയിൽ പരിശോധിക്കുക അല്ലെങ്കിൽ ലോഗിൻ ചെയ്യുക."
        ),
        "auth_failed": "ലോഗിൻ പരാജയപ്പെട്ടു",
        "upi_sidebar_heading": "💳 UPI QR (KPSPOINT-AI)",
        "upi_heading": "💳 UPI പേയ്മെന്റ് & QR കോഡ് ജനറേറ്റർ",
        "upi_id_label": "UPI ID (VPA)",
        "upi_name_label": "സ്വീകരിക്കുന്നയാളുടെ പേര്",
        "upi_amount_label": "തുക (INR ₹ — 1 ക്രെഡിറ്റ് = ₹1)",
        "upi_note_label": "കുറിപ്പ് (ഓപ്ഷണൽ)",
        "upi_ref_label": "റഫറൻസ് / ഓർഡർ ID (ഓപ്ഷണൽ)",
        "upi_gen_btn": "UPI QR അപ്ഡേറ്റ് ചെയ്യുക",
        "upi_confirm_btn": "സ്ഥിരീകരിച്ച് ക്രെഡിറ്റ് ചേർക്കുക",
        "upi_qr_caption": "KPSPOINT-AI സ്കാൻ ചെയ്ത് പേ ചെയ്യുക (₹1 = 1 Credit)",
        "upi_dl_btn": "📥 UPI QR PNG ഡൗൺലോഡ് ചെയ്യുക",
        "upi_missing_pkg": (
            "QR ഇമേജ് കാണാൻ 'qrcode' ഉം 'pillow' ഉം ഇൻസ്റ്റാൾ ചെയ്യുക (pip"
            " install qrcode[pil] pillow)."
        ),
        "upi_added_msg": "{amt} ക്രെഡിറ്റുകൾ ബാലൻസിലേക്ക് ചേർത്തു.",
    },
    "ar": {
        "app_title": "KPSPOINT-AI",
        "studio_heading": "🚀 مجموعة KPSPOINT-AI متعددة النماذج",
        "language_label": "اللغة / Language / ഭാഷ",
        "nav_label": "وضع العرض",
        "nav_all": "جميع الأقسام",
        "nav_chat": "دردشة AI والصوت والملفات",
        "nav_images": "الصور والترقية",
        "nav_video": "الفيديو والأفاتار",
        "nav_music": "مولّد الموسيقى",
        "nav_upi": "رمز UPI والرصيد",
        "model_buttons_heading": "⚡ اختيار النماذج السريع",
        "chat_heading": "💬 دردشة KPSPOINT-AI والصوت والصور و PDF",
        "voice_chat_heading": "🎙️ الدردشة الصوتية (الميكروفون)",
        "voice_send_btn": "إرسال الرسالة الصوتية",
        "file_upload_heading": "📎 رفع صورة أو ملف PDF للتحليل",
        "img_upload_label": "رفع صورة (PNG, JPG, WEBP)",
        "pdf_upload_label": "رفع مستند PDF",
        "chat_model_label": "نموذج الدردشة",
        "chat_system_label": "تعليمات النظام (اختياري)",
        "chat_input_placeholder": (
            "اسأل أي شيء عن المحادثة أو الصورة أو ملف PDF..."
        ),
        "chat_clear_btn": "مسح سجل الدردشة",
        "account_heading": "🔐 الحساب وتسجيل الدخول بالبريد",
        "email_label": "البريد الإلكتروني",
        "password_label": "كلمة المرور",
        "login_btn": "تسجيل الدخول بالبريد",
        "signup_btn": "إنشاء حساب",
        "logout_btn": "تسجيل الخروج",
        "signed_in_as": "تم تسجيل الدخول باسم",
        "credits_label": "رصيد النقاط",
        "enter_email_pw": "يرجى إدخال البريد الإلكتروني وكلمة المرور.",
        "login_success": "تم تسجيل الدخول بنجاح.",
        "signup_success": "تم إنشاء الحساب. تحقق من بريدك أو سجل الدخول.",
        "auth_failed": "فشلت المصادقة",
        "upi_sidebar_heading": "💳 رمز UPI (KPSPOINT-AI)",
        "upi_heading": "💳 الدفع عبر UPI ومولّد رمز QR",
        "upi_id_label": "معرّف UPI (VPA)",
        "upi_name_label": "اسم المستفيد",
        "upi_amount_label": "المبلغ (INR ₹ — نقطة 1 = ₹1)",
        "upi_note_label": "ملاحظة المعاملة (اختياري)",
        "upi_ref_label": "رقم المرجع / الطلب (اختياري)",
        "upi_gen_btn": "تحديث رمز UPI QR",
        "upi_confirm_btn": "تأكيد وإضافة النقاط",
        "upi_qr_caption": "امسح للدفع إلى KPSPOINT-AI (₹1 = 1 نقطة)",
        "upi_dl_btn": "📥 تحميل رمز QR بصيغة PNG",
        "upi_missing_pkg": (
            "ثبّت حزمتي qrcode و pillow (pip install qrcode[pil] pillow)"
            " لعرض رمز QR."
        ),
        "upi_added_msg": "تمت إضافة {amt} نقطة إلى الرصيد.",
    },
}

SEEDREAM_55_PRICING = {
    "1K": {"credits": 5, "quality": "1K"},
    "1.5K": {"credits": 5, "quality": "1.5K"},
    "2K": {"credits": 8, "quality": "2K"},
    "3K": {"credits": 15, "quality": "3K"},
}

VEO3_EXTRA_MODELS = {
    "Veo 3 — Get 1080p Video (10 Cr / ₹10)": {
        "id": "veo/get-1080p-video",
        "cost": 10,
        "action": "1080p",
    },
    "Veo 3 — Extend Lite (25 Cr / ₹25)": {
        "id": "veo/extend",
        "cost": 25,
        "action": "extend",
    },
    "Veo 3 — Get 4K Video (80 Cr / ₹80)": {
        "id": "veo/get-4k-video",
        "cost": 80,
        "action": "4k",
    },
}

WAN30_RATES_PER_SEC = {
    "480P": 5,
    "720P": 10,
    "1080P": 20,
}

KIE_UPSCALE_TIERS = {
    "2K (up to ~2048x2048)": {"api_tier": "2K", "credits": 3},
    "4K (up to ~4096x4096)": {"api_tier": "4K", "credits": 5},
    "8K (up to ~8192x8192)": {"api_tier": "8K", "credits": 15},
}

PIXVERSE_V6_MAX_RATES = {
    "360P": {"no_audio": 4, "with_audio": 5},
    "540P": {"no_audio": 5, "with_audio": 6},
    "720P": {"no_audio": 6, "with_audio": 8},
    "1080P": {"no_audio": 12, "with_audio": 15},
}

PIXVERSE_V6_MAX_T2V_RATES = {
    "360P": {"no_audio": 4, "with_audio": 5},
    "540P": {"no_audio": 5, "with_audio": 6},
    "720P": {"no_audio": 6, "with_audio": 8},
    "1080P": {"no_audio": 12, "with_audio": 15},
}

KLING_30_VIDEO_RATES = {
    "720P (Standard)": {
        "no_audio": 10,
        "with_audio": 15,
        "mode": "std",
        "res": "720p",
    },
    "1080P (Pro)": {
        "no_audio": 13,
        "with_audio": 20,
        "mode": "pro",
        "res": "1080p",
    },
    "4K": {"no_audio": 48, "with_audio": 48, "mode": "pro", "res": "4k"},
}

OMNIHUMAN_20_RATE_PER_SEC = 10
MUSIC_GEN_COST_CREDITS = 10


# --- Session State & Safe Navigation ---
def _init_session_state() -> None:
  st.session_state.setdefault("app_lang", "en")
  st.session_state.setdefault("auth_user", None)
  st.session_state.setdefault("kie_img_bytes", None)
  st.session_state.setdefault("kie_vid_bytes", None)
  st.session_state.setdefault("kie_audio_bytes", None)
  st.session_state.setdefault("kie_layers_bytes", [])
  st.session_state.setdefault("last_bill_banner", None)
  st.session_state.setdefault("demo_credits", 100)
  st.session_state.setdefault("upi_qr_bytes", None)
  st.session_state.setdefault("upi_uri_string", "")
  st.session_state.setdefault("chat_messages", [])
  st.session_state.setdefault("neon_chat_history", [])
  st.session_state.setdefault("uploaded_pdf_text", "")
  st.session_state.setdefault("uploaded_pdf_name", "")
  st.session_state.setdefault("uploaded_img_bytes", None)
  st.session_state.setdefault("uploaded_img_mime", "image/png")
  st.session_state.setdefault("uploaded_img_name", "")
  st.session_state.setdefault("sb_view_mode", "all")
  st.session_state.setdefault("_pending_sb_view_mode", None)

  pending_mode = st.session_state.get("_pending_sb_view_mode")
  if pending_mode in ("all", "chat", "images", "video", "music", "upi"):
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


def _get_kie_api_key() -> str:
  if "kie_api_key" in globals() and isinstance(globals()["kie_api_key"], str):
    key = globals()["kie_api_key"].strip()
    if key:
      return key
  try:
    secret_val = st.secrets.get("KIE_API_KEY", "")
    if secret_val:
      return str(secret_val).strip()
  except Exception:
    pass
  return str(os.environ.get("KIE_API_KEY", "")).strip()


def _get_gemini_api_key() -> str:
  if "gemini_api_key" in globals() and isinstance(
      globals()["gemini_api_key"], str
  ):
    key = globals()["gemini_api_key"].strip()
    if key:
      return key
  try:
    secret_val = st.secrets.get("GEMINI_API_KEY", "")
    if secret_val:
      return str(secret_val).strip()
  except Exception:
    pass
  return str(os.environ.get("GEMINI_API_KEY", "")).strip()


# --- Auth & Credit Helpers ---
def _sign_in_email(email: str, password: str) -> dict[str, Any]:
  clean_email = email.strip().lower()
  if "login_with_email" in globals() and callable(
      globals()["login_with_email"]
  ):
    res = globals()["login_with_email"](clean_email, password)
    if isinstance(res, dict):
      return res
    return {"email": clean_email, "id": getattr(res, "id", clean_email)}

  supa = globals().get("supabase")
  if supa is not None and hasattr(supa, "auth"):
    resp = supa.auth.sign_in_with_password(
        {"email": clean_email, "password": password}
    )
    user_obj = getattr(resp, "user", None)
    return {
        "id": getattr(user_obj, "id", None) or clean_email,
        "email": getattr(user_obj, "email", None) or clean_email,
    }

  return {"id": clean_email, "email": clean_email}


def _sign_up_email(email: str, password: str) -> dict[str, Any]:
  clean_email = email.strip().lower()
  if "signup_with_email" in globals() and callable(
      globals()["signup_with_email"]
  ):
    res = globals()["signup_with_email"](clean_email, password)
    if isinstance(res, dict):
      return res
    return {"email": clean_email, "id": getattr(res, "id", clean_email)}

  supa = globals().get("supabase")
  if supa is not None and hasattr(supa, "auth"):
    resp = supa.auth.sign_up({"email": clean_email, "password": password})
    user_obj = getattr(resp, "user", None)
    return {
        "id": getattr(user_obj, "id", None) or clean_email,
        "email": getattr(user_obj, "email", None) or clean_email,
    }

  return {"id": clean_email, "email": clean_email}


def _sign_out_email() -> None:
  supa = globals().get("supabase")
  if supa is not None and hasattr(supa, "auth"):
    try:
      supa.auth.sign_out()
    except Exception:
      pass
  st.session_state.auth_user = None


def _get_current_user() -> Any:
  if st.session_state.get("auth_user"):
    return st.session_state["auth_user"]
  if "current_user" in globals() and globals()["current_user"]:
    return globals()["current_user"]
  return "guest_user"


def _get_credits(user: Any) -> int:
  if "get_user_credits" in globals() and callable(
      globals()["get_user_credits"]
  ):
    return int(globals()["get_user_credits"](user))
  if "credits" in globals() and isinstance(
      globals()["credits"], (int, float)
  ):
    return int(globals()["credits"])
  return int(st.session_state.get("demo_credits", 100))


def _add_credits(user: Any, amount: int) -> int:
  clean_amt = max(0, int(amount))
  if "add_user_credits" in globals() and callable(
      globals()["add_user_credits"]
  ):
    return int(globals()["add_user_credits"](user, clean_amt))
  st.session_state.demo_credits = (
      int(st.session_state.get("demo_credits", 100)) + clean_amt
  )
  return int(st.session_state.demo_credits)


def _deduct_credits(user: Any, amount: int) -> int:
  if "deduct_credits" in globals() and callable(globals()["deduct_credits"]):
    return int(globals()["deduct_credits"](user, amount))
  st.session_state.demo_credits = max(
      0, int(st.session_state.get("demo_credits", 100)) - int(amount)
  )
  return int(st.session_state.demo_credits)


def _format_bill_summary(label: str, cost: int, remaining: int) -> str:
  if "format_bill_summary" in globals() and callable(
      globals()["format_bill_summary"]
  ):
    return str(globals()["format_bill_summary"](label, cost, remaining))
  return (
      f"✅ {label} | Charged: {cost} Credits (₹{cost}) | Remaining: {remaining}"
      " Credits"
  )


# --- UPI QR Code Helpers ---
def build_upi_payment_uri(
    upi_id: str,
    payee_name: str,
    amount_inr: float,
    note: str = "",
    tx_ref: str = "",
) -> str:
  clean_vpa = (upi_id or "").strip()
  if not clean_vpa or "@" not in clean_vpa:
    raise ValueError("Enter a valid UPI ID (e.g., name@bank).")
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
  if tx_ref and tx_ref.strip():
    params.append(f"tr={quote(tx_ref.strip())}")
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


def _sync_upi_qr(
    upi_id: str,
    payee_name: str,
    amount_inr: float,
    note: str = "",
    tx_ref: str = "",
) -> None:
  try:
    uri_str = build_upi_payment_uri(
        upi_id=upi_id,
        payee_name=payee_name,
        amount_inr=amount_inr,
        note=note,
        tx_ref=tx_ref,
    )
    qr_png = generate_upi_qr_png(uri_str)
    st.session_state.upi_uri_string = uri_str
    st.session_state.upi_qr_bytes = qr_png
  except Exception:
    pass


def render_upi_qr_preview_block() -> None:
  qr_bytes = st.session_state.get("upi_qr_bytes")
  if qr_bytes:
    st.image(qr_bytes, caption=_t("upi_qr_caption"))
    if st.session_state.get("upi_uri_string"):
      st.code(st.session_state["upi_uri_string"], language="text")
    st.download_button(
        _t("upi_dl_btn"),
        data=qr_bytes,
        file_name="kpspoint_ai_upi_qr.png",
        mime="image/png",
        key="dl_upi_qr_png",
    )


# --- PDF, Multimodal & Gemini 4 Neon Helpers ---
def extract_pdf_text(pdf_bytes: bytes, max_chars: int = 24000) -> str:
  if not HAS_PDF or PdfReader is None:
    raise RuntimeError(
        "Install 'pypdf' (pip install pypdf) to read uploaded PDF files."
    )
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
  joined = "\n\n".join(chunks)
  return joined[:max_chars]


def _call_gemini_generate_content(
    contents: list[dict[str, Any]],
    model_name: str = "gemini-2.5-flash",
    system_prompt: str = "",
) -> str:
  gem_key = _get_gemini_api_key()
  if not gem_key:
    raise ValueError("GEMINI_API_KEY is missing in Streamlit Secrets.")
  gem_model = (
      "gemini-2.5-flash"
      if not model_name or "omni" in model_name or "gpt" in model_name
      else model_name
  )
  gem_url = (
      "https://generativelanguage.googleapis.com/v1beta/models/"
      f"{gem_model}:generateContent?key={gem_key}"
  )
  body: dict[str, Any] = {"contents": contents}
  if system_prompt and system_prompt.strip():
    body["systemInstruction"] = {"parts": [{"text": system_prompt.strip()}]}
  resp = requests.post(gem_url, json=body, timeout=90)
  resp.raise_for_status()
  data = resp.json()
  cands = data.get("candidates") or []
  if cands:
    parts = (cands[0].get("content") or {}).get("parts") or []
    texts = [p.get("text", "") for p in parts if isinstance(p, dict)]
    joined = "".join(texts).strip()
    if joined:
      return joined
  raise RuntimeError(f"Empty Gemini response: {data}")


def convert_to_png_bytes(raw_bytes: bytes) -> bytes:
  with Image.open(io.BytesIO(raw_bytes)) as img:
    buf = io.BytesIO()
    img.convert("RGB").save(buf, format="PNG")
    return buf.getvalue()


ensure_png = convert_to_png_bytes


def run_gemini_4_neon_chat(
    messages: list[dict[str, Any]],
    system_prompt: str = "",
    reasoning_effort: str = "high",
    pdf_context: str = "",
    image_bytes: bytes | None = None,
    image_mime: str = "image/png",
    uploaded_pdf: Any = None,
    voice_audio: Any = None,
    timeout_sec: int = 180,
) -> str:
  kie_key = _get_kie_api_key()
  if not kie_key:
    raise ValueError("KIE_API_KEY is not set.")

  effective_sys = (system_prompt or "").strip()
  if pdf_context and pdf_context.strip():
    effective_sys = (
        effective_sys + "\n\nUploaded PDF Content:\n" + pdf_context.strip()
    ).strip()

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
        pdf_raw = uploaded_pdf.getvalue()
        pdf_b64 = base64.b64encode(pdf_raw).decode("utf-8")
        parts.append({
            "type": "file",
            "file": {
                "filename": getattr(uploaded_pdf, "name", "document.pdf"),
                "file_data": f"data:application/pdf;base64,{pdf_b64}",
            },
        })
      if voice_audio is not None:
        aud_raw = voice_audio.getvalue()
        aud_b64 = base64.b64encode(aud_raw).decode("utf-8")
        mime_t = getattr(voice_audio, "type", None) or "audio/wav"
        fmt = mime_t.split("/")[-1].lower()
        if fmt == "mpeg":
          fmt = "mp3"
        parts.append({
            "type": "input_audio",
            "input_audio": {"data": aud_b64, "format": fmt},
        })
      if len(parts) > 1:
        api_messages.append({"role": "user", "content": parts})
      else:
        api_messages.append({"role": "user", "content": str(content)})
    else:
      api_messages.append({"role": role, "content": str(content)})

  resp = requests.post(
      GEMINI_4_NEON_CHAT_URL,
      headers={
          "Authorization": f"Bearer {kie_key}",
          "Content-Type": "application/json",
      },
      json={
          "messages": api_messages,
          "reasoning_effort": reasoning_effort,
          "stream": False,
      },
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


def run_ai_chat_reply(
    model_name: str,
    messages: list[dict[str, str]],
    system_prompt: str = "",
    pdf_context: str = "",
    image_bytes: bytes | None = None,
    image_mime: str = "image/png",
) -> str:
  clean_model = (model_name or "").strip().lower()
  if "neon" in clean_model:
    return run_gemini_4_neon_chat(
        messages=messages,
        system_prompt=system_prompt,
        reasoning_effort="high",
        pdf_context=pdf_context,
        image_bytes=image_bytes,
        image_mime=image_mime,
    )

  effective_sys = (system_prompt or "").strip()
  if pdf_context and pdf_context.strip():
    pdf_block = (
        "\n\nUploaded PDF Document Content (use this to answer user"
        " questions):\n"
        f"{pdf_context.strip()}"
    )
    effective_sys = (effective_sys + pdf_block).strip()

  if image_bytes and _get_gemini_api_key():
    b64_img = base64.b64encode(image_bytes).decode("utf-8")
    gem_contents: list[dict[str, Any]] = []
    for idx, m in enumerate(messages):
      role = "model" if m.get("role") == "assistant" else "user"
      parts: list[dict[str, Any]] = [{"text": m.get("content", "")}]
      if idx == len(messages) - 1 and role == "user":
        parts.insert(
            0,
            {
                "inlineData": {
                    "mimeType": image_mime or "image/png",
                    "data": b64_img,
                }
            },
        )
      gem_contents.append({"role": role, "parts": parts})
    return _call_gemini_generate_content(
        contents=gem_contents,
        model_name=model_name,
        system_prompt=effective_sys,
    )

  payload_messages: list[dict[str, Any]] = []
  if effective_sys:
    payload_messages.append({"role": "system", "content": effective_sys})
  for idx, m in enumerate(messages):
    role = m.get("role", "user")
    content = m.get("content", "")
    if role not in ("user", "assistant", "system") or not content:
      continue
    if image_bytes and idx == len(messages) - 1 and role == "user":
      b64_img = base64.b64encode(image_bytes).decode("utf-8")
      payload_messages.append(
          {
              "role": "user",
              "content": [
                  {"type": "text", "text": content},
                  {
                      "type": "image_url",
                      "image_url": {
                          "url": f"data:{image_mime or 'image/png'};base64,{b64_img}"
                      },
                  },
              ],
          }
      )
    else:
      payload_messages.append({"role": role, "content": content})

  kie_key = _get_kie_api_key()
  if kie_key:
    headers = {
        "Authorization": f"Bearer {kie_key}",
        "Content-Type": "application/json",
    }
    resp = requests.post(
        KIE_CHAT_COMPLETIONS_URL,
        json={"model": model_name, "messages": payload_messages},
        headers=headers,
        timeout=60,
    )
    if resp.status_code == 200:
      data = resp.json()
      choices = data.get("choices") or []
      if choices and isinstance(choices[0], dict):
        msg_obj = choices[0].get("message") or {}
        content = msg_obj.get("content")
        if isinstance(content, str) and content.strip():
          return content.strip()
      if isinstance(data.get("data"), dict):
        reply = data["data"].get("content") or data["data"].get("text")
        if isinstance(reply, str) and reply.strip():
          return reply.strip()
      raise RuntimeError(f"Unexpected chat response format: {data}")
    if _get_gemini_api_key():
      gem_contents = []
      for m in messages:
        role = "model" if m.get("role") == "assistant" else "user"
        gem_contents.append(
            {"role": role, "parts": [{"text": m.get("content", "")}]}
        )
      return _call_gemini_generate_content(
          contents=gem_contents,
          model_name=model_name,
          system_prompt=effective_sys,
      )
    raise RuntimeError(f"Chat API Error ({resp.status_code}): {resp.text}")

  gem_contents = []
  for m in messages:
    role = "model" if m.get("role") == "assistant" else "user"
    gem_contents.append(
        {"role": role, "parts": [{"text": m.get("content", "")}]}
    )
  return _call_gemini_generate_content(
      contents=gem_contents,
      model_name=model_name,
      system_prompt=effective_sys,
  )


def run_voice_chat_reply(
    audio_bytes: bytes,
    mime_type: str,
    history_messages: list[dict[str, str]],
    system_prompt: str = "",
    pdf_context: str = "",
) -> str:
  encoded_audio = base64.b64encode(audio_bytes).decode("utf-8")
  history_summary = ""
  recent = history_messages[-8:]
  if recent:
    lines = [
        f"{m.get('role', 'user')}: {m.get('content', '')}" for m in recent
    ]
    history_summary = (
        "Previous conversation context:\n" + "\n".join(lines) + "\n\n"
    )

  effective_sys = (system_prompt or "").strip()
  if pdf_context and pdf_context.strip():
    effective_sys += f"\n\nUploaded PDF Content:\n{pdf_context.strip()}"

  prompt_instr = (
      f"{history_summary}"
      "Listen to this voice message, understand what the user said, and reply"
      " helpfully in the same language the user spoke."
  )
  contents: list[dict[str, Any]] = [
      {
          "role": "user",
          "parts": [
              {
                  "inlineData": {
                      "mimeType": mime_type or "audio/wav",
                      "data": encoded_audio,
                  }
              },
              {"text": prompt_instr},
          ],
      }
  ]
  return _call_gemini_generate_content(
      contents=contents,
      model_name="gemini-2.5-flash",
      system_prompt=effective_sys,
  )


# --- Shared Media & KIE Task Helpers ---
def _extract_all_media_urls(obj: Any) -> list[str]:
  urls: list[str] = []
  if isinstance(obj, str) and obj.startswith("http"):
    return [obj]
  if isinstance(obj, dict):
    for key in [
        "resultUrls",
        "images",
        "videos",
        "audios",
        "layers",
        "output",
    ]:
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

  headers = {
      "Authorization": f"Bearer {clean_kie_key}",
      "Content-Type": "application/json",
  }
  payload = {
      "model": model_id.strip(),
      "input": input_payload,
  }

  res = requests.post(
      KIE_CREATE_TASK_URL, json=payload, headers=headers, timeout=30
  )
  if res.status_code != 200:
    raise RuntimeError(f"KIE API Error ({res.status_code}): {res.text}")

  res_json = res.json()
  if isinstance(res_json, dict) and res_json.get("code") not in (
      None,
      200,
      "200",
  ):
    raise RuntimeError(
        f"KIE API Error ({res_json.get('code')}):"
        f" {res_json.get('msg') or res_json}"
    )

  data_obj = (
      res_json.get("data") if isinstance(res_json, dict) else None
  ) or res_json
  task_id = (
      data_obj.get("taskId") or data_obj.get("id")
      if isinstance(data_obj, dict)
      else None
  )
  if not task_id:
    raise RuntimeError(f"No Task ID returned from KIE: {res_json}")

  start_time = time.time()
  media_urls: list[str] = []

  while time.time() - start_time < max_wait:
    time.sleep(poll_interval)
    poll_res = requests.get(
        KIE_RECORD_INFO_URL,
        params={"taskId": task_id},
        headers=headers,
        timeout=20,
    )
    if poll_res.status_code != 200:
      continue

    poll_json = poll_res.json()
    poll_data = (
        poll_json.get("data") if isinstance(poll_json, dict) else None
    ) or {}
    state = str(poll_data.get("state", "")).lower()

    if state in ["success", "completed", "succeeded"]:
      result_raw = (
          poll_data.get("resultJson") or poll_data.get("output") or poll_data
      )
      if isinstance(result_raw, str):
        try:
          result_raw = json.loads(result_raw)
        except Exception:
          result_raw = {}
      media_urls = _extract_all_media_urls(result_raw)
      if media_urls:
        break
    elif state in ["fail", "failed", "error"]:
      fail_msg = (
          poll_data.get("failMsg")
          or poll_data.get("error")
          or "Task failed on KIE server."
      )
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
  media_urls = _poll_kie_task_urls(
      model_id=model_id,
      input_payload=input_payload,
      max_wait=max_wait,
  )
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
  items = run_kie_task_list_and_download(
      model_id=model_id,
      input_payload=input_payload,
      max_wait=max_wait,
      download_timeout=download_timeout,
  )
  return items[0]


# --- Model Runners & Cost Calculators ---
def _validate_https_image_url(image_url: str) -> str:
  clean_url = (image_url or "").strip()
  if not clean_url.startswith("https://"):
    raise ValueError(
        "Please provide a valid public HTTPS image URL (.png or .jpg)."
    )
  lower_url = clean_url.lower().split("?")[0]
  if lower_url.endswith((".webp", ".heic", ".avif", ".svg")):
    raise ValueError(
        "Unsupported image format (.webp/.heic). Use a .png or .jpg HTTPS URL."
    )
  return clean_url


def run_seedream_5_flash_i2i(
    prompt_text: str,
    image_url: str,
    aspect_ratio: str = "1:1",
    use_list_key: bool = True,
) -> bytes:
  clean_url = _validate_https_image_url(image_url)
  input_payload: dict[str, Any] = {
      "prompt": (prompt_text or "").strip(),
      "aspect_ratio": aspect_ratio,
  }
  if use_list_key:
    input_payload["image_urls"] = [clean_url]
  else:
    input_payload["image_url"] = clean_url
  return run_kie_task_and_download(
      model_id="seedream/5-flash-image-to-image",
      input_payload=input_payload,
  )


def run_seedream_layer_decomposition(
    image_url: str,
    prompt_text: str = "",
    num_layers: int = 4,
    aspect_ratio: str = "1:1",
    max_wait: int = 300,
) -> list[bytes]:
  clean_url = _validate_https_image_url(image_url)
  layers_count = max(2, min(8, int(num_layers)))
  input_payload: dict[str, Any] = {
      "image_url": clean_url,
      "image_urls": [clean_url],
      "num_layers": layers_count,
      "aspect_ratio": aspect_ratio,
  }
  if prompt_text and prompt_text.strip():
    input_payload["prompt"] = prompt_text.strip()
  return run_kie_task_list_and_download(
      model_id="seedream/5-flash-layer-decomposition",
      input_payload=input_payload,
      max_wait=max_wait,
  )


def calculate_seedream_55_credits(quality: str, num_images: int = 1) -> int:
  tier = SEEDREAM_55_PRICING.get(quality, SEEDREAM_55_PRICING["1K"])
  return int(tier["credits"]) * max(1, int(num_images))


def calculate_wan30_credits(resolution: str, duration_sec: int) -> int:
  rate = WAN30_RATES_PER_SEC.get(resolution, 10)
  return int(math.ceil(max(1, int(duration_sec)) * rate))


def calculate_pixverse_v6_max_credits(
    resolution: str, duration_sec: int, with_audio: bool = False
) -> int:
  tier = PIXVERSE_V6_MAX_RATES.get(
      resolution, {"no_audio": 6, "with_audio": 8}
  )
  per_sec = tier["with_audio"] if with_audio else tier["no_audio"]
  return int(math.ceil(max(1, int(duration_sec)) * per_sec))


def calculate_pixverse_v6_max_t2v_credits(
    resolution: str, duration_sec: int, with_audio: bool = False
) -> int:
  tier = PIXVERSE_V6_MAX_T2V_RATES.get(
      resolution, {"no_audio": 6, "with_audio": 8}
  )
  per_sec = tier["with_audio"] if with_audio else tier["no_audio"]
  return int(math.ceil(max(1, int(duration_sec)) * per_sec))


def calculate_kling_30_video_credits(
    tier_label: str, duration_sec: int, with_audio: bool = False
) -> int:
  cfg = KLING_30_VIDEO_RATES.get(
      tier_label, {"no_audio": 13, "with_audio": 20}
  )
  per_sec = cfg["with_audio"] if with_audio else cfg["no_audio"]
  return int(math.ceil(max(1, int(duration_sec)) * per_sec))


def calculate_omnihuman_20_credits(audio_duration_sec: float | int) -> int:
  dur_s = max(4, min(300, int(math.ceil(float(audio_duration_sec)))))
  return int(dur_s * OMNIHUMAN_20_RATE_PER_SEC)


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
    usd_rate: float = USD_TO_INR_RATE,
    markup_mult: float = DEFAULT_MARKUP_MULT,
) -> dict[str, Any]:
  billable_s = calculate_kling_40_billable_seconds(
      output_duration_sec=output_duration_sec,
      has_video_input=has_video_input,
      input_video_durations_sec=input_video_durations_sec,
  )
  base_usd_rate = (
      KLING_40_WITH_VIDEO_USD_PER_SEC
      if has_video_input
      else KLING_40_NO_VIDEO_USD_PER_SEC
  )
  per_billable_sec_inr = base_usd_rate * float(usd_rate) * float(markup_mult)
  per_billable_sec_credits = max(1, int(math.ceil(per_billable_sec_inr)))
  total_credits = int(math.ceil(billable_s * per_billable_sec_credits))
  base_inr_total = base_usd_rate * float(usd_rate) * billable_s
  return {
      "credits": total_credits,
      "billable_seconds": billable_s,
      "per_sec_credits": per_billable_sec_credits,
      "base_inr": round(base_inr_total, 2),
  }


def run_kling_40_flash_keyframe_to_video(
    prompt_text: str,
    first_frame_url: str,
    duration_sec: int = 5,
    reference_video_urls: list[str] | None = None,
    max_wait: int = 300,
) -> bytes:
  clean_prompt = (prompt_text or "").strip()
  if not clean_prompt:
    raise ValueError("Please enter a video prompt.")
  clean_url = _validate_https_image_url(first_frame_url)
  dur = max(3, min(20, int(duration_sec)))
  input_payload: dict[str, Any] = {
      "prompt": clean_prompt,
      "first_frame": clean_url,
      "duration": dur,
      "resolution": "720p",
  }
  clean_refs = [
      (u or "").strip()
      for u in (reference_video_urls or [])
      if (u or "").strip().startswith("https://")
  ]
  if clean_refs:
    input_payload["video_urls"] = clean_refs
  return run_kie_task_and_download(
      model_id=KLING_40_FLASH_MODEL_ID,
      input_payload=input_payload,
      max_wait=max_wait,
      download_timeout=240,
  )


# --- UI Sections ---
def render_gemini_4_neon_section(user: Any, credits: int) -> None:
  st.subheader("⚡ Gemini 4 Neon — Multimodal AI (Chat + Image + PDF + Voice)")
  cost = AI_CHAT_COST_CREDITS

  col_n1, col_n2 = st.columns([2, 1])
  with col_n1:
    neon_effort = st.selectbox(
        "Reasoning Effort:",
        ["low", "medium", "high"],
        index=2,
        key="neon_reasoning_effort",
    )
  with col_n2:
    st.caption(f"Cost: {cost} Credits (₹{cost}) / turn")

  neon_sys = st.text_input(
      "System Instructions (Optional):",
      placeholder="You are a helpful AI assistant...",
      key="neon_system_prompt",
  )

  col_na1, col_na2 = st.columns(2)
  with col_na1:
    neon_img = st.file_uploader(
        "Image (PNG / JPG / WEBP):",
        type=["png", "jpg", "jpeg", "webp"],
        key="neon_upload_img",
    )
  with col_na2:
    neon_pdf = st.file_uploader(
        "PDF File:",
        type=["pdf"],
        key="neon_upload_pdf",
    )

  neon_voice = st.audio_input(
      "Voice Note (Optional):",
      key="neon_record_voice",
  )

  for msg in st.session_state.neon_chat_history:
    with st.chat_message(msg["role"]):
      st.markdown(msg["content"])

  neon_prompt = st.chat_input("Ask Gemini 4 Neon anything...", key="neon_chat_in")
  neon_attach_btn = st.button(
      "Send Attachments / Voice 🚀", key="btn_neon_attach_send"
  )

  if neon_prompt or neon_attach_btn:
    prompt_to_send = neon_prompt or "Analyze the attached content clearly."
    if credits < cost:
      st.error(f"❌ Need {cost} Credits, you have {credits}.")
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
          img_m = getattr(neon_img, "type", None) or "image/png"

          temp_hist = list(st.session_state.neon_chat_history) + [
              {"role": "user", "content": prompt_to_send}
          ]
          reply_text = run_gemini_4_neon_chat(
              messages=temp_hist,
              system_prompt=neon_sys,
              reasoning_effort=neon_effort,
              pdf_context=pdf_txt,
              image_bytes=img_b,
              image_mime=img_m,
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

          st.session_state.neon_chat_history.append({
              "role": "user",
              "content": f"{prompt_to_send}{tag_str}".strip(),
          })
          st.session_state.neon_chat_history.append({
              "role": "assistant",
              "content": reply_text,
          })
          rem = _deduct_credits(user, cost)
          st.session_state.last_bill_banner = _format_bill_summary(
              f"Gemini 4 Neon ({neon_effort})", cost, rem
          )
          st.rerun()
        except Exception as e:
          st.error(f"Error: {e}")


def render_kling_40_flash_section(user: Any, credits: int) -> None:
  st.subheader("⚡ Kling 4.0 Flash — Keyframe to Video (720P, 3–20s)")

  k4f_prompt = st.text_area(
      "Video Prompt:",
      placeholder=(
          "Smooth slow-motion commercial camera orbit around the product,"
          " steady lighting..."
      ),
      key="k4f_prompt_input",
  )
  k4f_img_url = st.text_input(
      "First-Frame Image URL (HTTPS — .png or .jpg):",
      placeholder="https://example.com/first-frame.png",
      key="k4f_first_frame_url",
  )
  k4f_duration = st.slider(
      "Output Duration (seconds):",
      min_value=3,
      max_value=20,
      value=10,
      step=1,
      key="k4f_duration_slider",
  )

  has_ref_vid = st.checkbox(
      "Include Reference / Input Video(s) (lower per-sec rate, billed on"
      " combined/doubled duration)",
      value=False,
      key="k4f_has_ref_video",
  )

  ref_video_urls: list[str] = []
  ref_video_durations: list[float] = []
  if has_ref_vid:
    raw_urls = st.text_area(
        "Reference Video URLs (HTTPS, one per line):",
        placeholder="https://example.com/ref1.mp4\nhttps://example.com/ref2.mp4",
        key="k4f_ref_video_urls",
    )
    raw_durs = st.text_input(
        "Input Video Durations in seconds (comma-separated, e.g., 5 or 5, 3):",
        value="5",
        key="k4f_ref_video_durs",
    )
    ref_video_urls = [
        line.strip() for line in (raw_urls or "").splitlines() if line.strip()
    ]
    for part in (raw_durs or "").split(","):
      part = part.strip()
      if part:
        try:
          ref_video_durations.append(max(0.0, float(part)))
        except ValueError:
          pass

  bill = calculate_kling_40_flash_credits(
      output_duration_sec=k4f_duration,
      has_video_input=has_ref_vid,
      input_video_durations_sec=ref_video_durations,
  )
  est_cost = bill["credits"]
  billable_s = bill["billable_seconds"]

  st.info(
      f"Billed Duration: **{billable_s:g}s** | Rate:"
      f" **{bill['per_sec_credits']} Cr/s** | Charge:"
      f" **{est_cost} Credits (₹{est_cost})** | Base @ ₹95/$:"
      f" ₹{bill['base_inr']}"
  )

  if st.button(
      f"Generate Kling 4.0 Flash Video ({est_cost} Cr)",
      key="btn_run_kling40_flash",
  ):
    if credits < est_cost:
      st.error(f"❌ Insufficient Credits: Need {est_cost}, have {credits}.")
    else:
      with st.spinner(
          f"⏳ Generating {k4f_duration}s 720p video ({billable_s:g}s"
          " billed)..."
      ):
        try:
          vid_bytes = run_kling_40_flash_keyframe_to_video(
              prompt_text=k4f_prompt,
              first_frame_url=k4f_img_url,
              duration_sec=k4f_duration,
              reference_video_urls=ref_video_urls if has_ref_vid else None,
          )
          st.session_state.kie_vid_bytes = vid_bytes
          rem = _deduct_credits(user, est_cost)
          st.session_state.last_bill_banner = _format_bill_summary(
              f"Kling 4.0 Flash ({k4f_duration}s out, {billable_s:g}s billed)",
              est_cost,
              rem,
          )
          st.rerun()
        except Exception as e:
          st.error(f"Error: {e}")


def render_upi_credits_section(user: Any, credits: int) -> None:
  st.subheader(_t("upi_heading"))
  col_u1, col_u2 = st.columns(2)
  with col_u1:
    upi_id = st.text_input(
        _t("upi_id_label"), value=DEFAULT_UPI_ID, key="upi_vpa_input"
    )
    payee_name = st.text_input(
        _t("upi_name_label"), value=DEFAULT_UPI_NAME, key="upi_payee_input"
    )
    upi_amount = st.number_input(
        _t("upi_amount_label"),
        min_value=1,
        max_value=100000,
        value=50,
        step=1,
        key="upi_amt_input",
    )
  with col_u2:
    upi_note = st.text_input(
        _t("upi_note_label"),
        value="KPSPOINT-AI Credits",
        key="upi_note_input",
    )
    upi_ref = st.text_input(
        _t("upi_ref_label"), value="", key="upi_ref_input"
    )
    st.caption(f"{_t('credits_label')}: **{credits}**")

  col_u_btn1, col_u_btn2 = st.columns(2)
  with col_u_btn1:
    if st.button(_t("upi_gen_btn"), key="btn_gen_upi_qr"):
      try:
        uri_str = build_upi_payment_uri(
            upi_id=upi_id,
            payee_name=payee_name,
            amount_inr=float(upi_amount),
            note=upi_note,
            tx_ref=upi_ref,
        )
        qr_png = generate_upi_qr_png(uri_str)
        st.session_state.upi_uri_string = uri_str
        st.session_state.upi_qr_bytes = qr_png
        st.rerun()
      except Exception as e:
        st.error(f"Error: {e}")

  with col_u_btn2:
    if st.button(_t("upi_confirm_btn"), key="btn_confirm_upi_credits"):
      added_cr = int(upi_amount)
      new_bal = _add_credits(user, added_cr)
      st.success(_t("upi_added_msg", amt=added_cr))
      st.session_state.last_bill_banner = (
          f"UPI Top-Up (+{added_cr} Credits) | Balance: {new_bal} Credits"
      )
      st.rerun()

  render_upi_qr_preview_block()


def render_kie_suite() -> None:
  _init_session_state()
  _apply_language_direction()

  with st.sidebar:
    lang_choice = st.selectbox(
        _t("language_label"),
        options=["en", "ml", "ar"],
        format_func=lambda x: {
            "en": "English",
            "ml": "മലയാളം",
            "ar": "العربية",
        }.get(x, x),
        key="app_lang",
    )

    view_options = ["all", "chat", "images", "video", "music", "upi"]
    view_labels = {
        "all": _t("nav_all"),
        "chat": _t("nav_chat"),
        "images": _t("nav_images"),
        "video": _t("nav_video"),
        "music": _t("nav_music"),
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
      if st.button(btn_label, key=f"quick_nav_{target_cat}_{btn_label}"):
        set_sb_view_mode_safely(target_cat)

  user = _get_current_user()
  credits = _get_credits(user)

  st.title(_t("studio_heading"))
  if st.session_state.get("last_bill_banner"):
    st.success(st.session_state["last_bill_banner"])

  active_mode = st.session_state.get("sb_view_mode", "all")

  if active_mode in ("all", "chat"):
    render_gemini_4_neon_section(user=user, credits=credits)
    st.divider()

  if active_mode in ("all", "video"):
    render_kling_40_flash_section(user=user, credits=credits)
    st.divider()

  if active_mode in ("all", "upi"):
    render_upi_credits_section(user=user, credits=credits)
    st.divider()

  if st.session_state.get("kie_img_bytes"):
    st.image(st.session_state.kie_img_bytes, caption="Generated Image")
  if st.session_state.get("kie_vid_bytes"):
    st.video(st.session_state.kie_vid_bytes)
  if st.session_state.get("kie_audio_bytes"):
    st.audio(st.session_state.kie_audio_bytes)


if __name__ == "__main__":
  st.set_page_config(page_title="KPSPOINT-AI", layout="wide")
  render_kie_suite()
