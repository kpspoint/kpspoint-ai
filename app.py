import base64
import io
import json
import math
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

KIE_CREATE_TASK_URL = "https://api.kie.ai/api/v1/jobs/createTask"
KIE_RECORD_INFO_URL = "https://api.kie.ai/api/v1/jobs/recordInfo"
KIE_CHAT_COMPLETIONS_URL = "https://api.kie.ai/api/v1/chat/completions"

DEFAULT_UPI_ID = "kalathingalpalliyali@federal"
DEFAULT_UPI_NAME = "KPSPOINT-AI"
AI_CHAT_COST_CREDITS = 2
VOICE_CHAT_COST_CREDITS = 4
FILE_CHAT_COST_CREDITS = 3

MODEL_BUTTON_ITEMS: list[tuple[str, str, str]] = [
    ("💬 AI Chat & Voice", "chat", "sec_ai_chat"),
    ("✨ Seedream 5.5 T2I", "images", "sec_sd55"),
    ("🎨 Seedream 5 I2I", "images", "sec_sd5_i2i"),
    ("🧩 Seedream Layers", "images", "sec_sd5_layers"),
    ("🔍 KIE Upscaler", "images", "sec_upscale"),
    ("🎬 Google Veo 3", "video", "sec_veo3"),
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


# --- Session State, Language & Auth Fallbacks ---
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
    return str(secret_val).strip()
  except Exception:
    return ""


def _get_gemini_api_key() -> str:
  if "gemini_api_key" in globals() and isinstance(
      globals()["gemini_api_key"], str
  ):
    key = globals()["gemini_api_key"].strip()
    if key:
      return key
  try:
    secret_val = st.secrets.get("GEMINI_API_KEY", "")
    return str(secret_val).strip()
  except Exception:
    return ""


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


# --- PDF Text Extraction & Multimodal Chat / Voice Helpers ---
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
    model_name: str = "gemini-3.5-flash-lite",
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


def run_ai_chat_reply(
    model_name: str,
    messages: list[dict[str, str]],
    system_prompt: str = "",
    pdf_context: str = "",
    image_bytes: bytes | None = None,
    image_mime: str = "image/png",
) -> str:
  effective_sys = (system_prompt or "").strip()
  if pdf_context and pdf_context.strip():
    pdf_block = (
        "\n\nUploaded PDF Document Content (use this to answer user"
        " questions):\n"
        f"{pdf_context.strip()}"
    )
    effective_sys = (effective_sys + pdf_block).strip()

  # If an image is attached, prefer Gemini multimodal or OpenAI-style image_url
  if image_bytes:
    b64_img = base64.b64encode(image_bytes).decode("utf-8")
    if _get_gemini_api_key():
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
      model_name="gemini-4-neon",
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


def convert_to_png_bytes(raw_bytes: bytes) -> bytes:
  with Image.open(io.BytesIO(raw_bytes)) as img:
    buf = io.BytesIO()
    img.convert("RGB").save(buf, format="PNG")
    return buf.getvalue()


ensure_png = convert_to_png_bytes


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
def run_seedream_5_flash_i2i(
    prompt_text: str,
    image_url: str,
    aspect_ratio: str = "1:1",
    use_list_key: bool = True,
) -> bytes:
  clean_url = (image_url or "").strip()
  if not clean_url.startswith("https://"):
    raise ValueError(
        "Please provide a valid public HTTPS image URL (.png or .jpg)."
    )

  lower_url = clean_url.lower().split("?")[0]
  if lower_url.endswith((".webp", ".heic", ".avif", ".svg")):
    raise ValueError("Unsupported image format. Please use a .png or .jpg image.")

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
  clean_url = (image_url or "").strip()
  if not clean_url.startswith("https://"):
    raise ValueError("Please provide a valid public HTTPS image URL.")

  input_payload: dict[str, Any] = {
      "image_url": clean_url,
      "image_urls": [clean_url],
      "num_layers": int(num_layers),
      "aspect_ratio": aspect_ratio,
  }
  if prompt_text and prompt_text.strip():
    input_payload["prompt"] = prompt_text.strip()

  return run_kie_task_list_and_download(
      model_id="seedream/5-flash-layer-decomposition",
      input_payload=input_payload,
      max_wait=max_wait,
  )


def run_seedream_55_t2i(
    prompt_text: str,
    aspect_ratio: str = "1:1",
    size_tier: str = "1K",
    transparent_bg: bool = False,
) -> bytes:
  clean_prompt = (prompt_text or "").strip()
  if not clean_prompt:
    raise ValueError("Prompt cannot be empty.")

  input_payload: dict[str, Any] = {
      "prompt": clean_prompt,
      "aspect_ratio": aspect_ratio,
      "image_size": size_tier,
  }
  if transparent_bg:
    input_payload["transparent_background"] = True

  return run_kie_task_and_download(
      model_id="seedream/5-5-text-to-image",
      input_payload=input_payload,
  )


def run_veo3_action_video(
    model_slug: str,
    source_task_id: str,
    prompt_text: str = "",
    aspect_ratio: str = "16:9",
    max_wait: int = 360,
) -> bytes:
  clean_task_id = (source_task_id or "").strip()
  if not clean_task_id:
    raise ValueError("Please enter a valid source Veo 3 Task ID.")

  payload_input: dict[str, Any] = {
      "taskId": clean_task_id,
      "aspect_ratio": aspect_ratio,
  }
  if prompt_text and prompt_text.strip():
    payload_input["prompt"] = prompt_text.strip()

  return run_kie_task_and_download(
      model_id=model_slug.strip(),
      input_payload=payload_input,
      max_wait=max_wait,
  )


def calculate_kling_40_flash_credits(
    mode_key: str,
    output_sec: int,
    has_video_input: bool = False,
    input_video_sec: int = 0,
) -> tuple[int, int]:
  out_s = max(3, min(20, int(output_sec)))

  if mode_key == "keyframe" or not has_video_input:
    billed_sec = out_s
    rate_per_sec = 11
  else:
    in_s = max(1, int(input_video_sec))
    billed_sec = (out_s * 2) if in_s <= out_s else (in_s + out_s)
    rate_per_sec = 8

  total_credits = int(math.ceil(billed_sec * rate_per_sec))
  return total_credits, billed_sec


def run_kling_40_flash_video(
    model_slug: str,
    prompt_text: str,
    duration_sec: int,
    aspect_ratio: str = "16:9",
    first_frame_url: str = "",
    reference_urls: list[str] | None = None,
    max_wait: int = 420,
) -> bytes:
  clean_prompt = (prompt_text or "").strip()
  if not clean_prompt:
    raise ValueError("Please enter a prompt for Kling 4.0 Flash.")

  input_payload: dict[str, Any] = {
      "prompt": clean_prompt,
      "duration": int(duration_sec),
      "aspect_ratio": aspect_ratio,
  }

  clean_first = (first_frame_url or "").strip()
  if clean_first:
    input_payload["image_url"] = clean_first

  clean_refs = [u.strip() for u in (reference_urls or []) if u and u.strip()]
  if clean_refs:
    input_payload["image_urls"] = clean_refs

  return run_kie_task_and_download(
      model_id=model_slug.strip(),
      input_payload=input_payload,
      max_wait=max_wait,
  )


def calculate_wan30_credits(
    resolution: str,
    generated_sec: int,
    has_video_input: bool = False,
    uploaded_video_sec: int = 0,
) -> tuple[int, int]:
  gen_s = max(1, int(generated_sec))
  up_s = max(0, int(uploaded_video_sec)) if has_video_input else 0
  billed_sec = up_s + gen_s
  rate = WAN30_RATES_PER_SEC.get(resolution, 10)
  total_credits = int(math.ceil(billed_sec * rate))
  return total_credits, billed_sec


def run_wan30_video(
    prompt_text: str,
    resolution: str = "720P",
    duration_sec: int = 5,
    aspect_ratio: str = "16:9",
    image_urls: list[str] | None = None,
    video_urls: list[str] | None = None,
    audio_url: str = "",
    max_wait: int = 420,
) -> bytes:
  clean_prompt = (prompt_text or "").strip()
  if not clean_prompt:
    raise ValueError("Please enter a prompt for Wan 3.0.")

  input_payload: dict[str, Any] = {
      "prompt": clean_prompt,
      "resolution": resolution.lower(),
      "duration": int(duration_sec),
      "aspect_ratio": aspect_ratio,
  }

  clean_imgs = [u.strip() for u in (image_urls or []) if u and u.strip()]
  if clean_imgs:
    input_payload["image_urls"] = clean_imgs

  clean_vids = [u.strip() for u in (video_urls or []) if u and u.strip()]
  if clean_vids:
    input_payload["video_urls"] = clean_vids

  clean_audio = (audio_url or "").strip()
  if clean_audio:
    input_payload["audio_url"] = clean_audio

  return run_kie_task_and_download(
      model_id="wan/3-0-video",
      input_payload=input_payload,
      max_wait=max_wait,
  )


def calculate_kie_upscale_credits(
    tier_label: str,
    same_size_1x: bool = False,
    input_w: int = 0,
    input_h: int = 0,
) -> int:
  base = KIE_UPSCALE_TIERS.get(tier_label, {"api_tier": "2K", "credits": 3})[
      "credits"
  ]
  if same_size_1x and input_w > 0 and input_h > 0:
    mp = (input_w * input_h) / 1_000_000
    if mp > 16.78:
      return 15
    if mp > 4.19:
      return 5
    return 3
  return int(base)


def run_kie_image_upscale(
    image_url: str,
    scale_factor: str = "2x",
    output_tier: str = "2K",
    same_size_1x: bool = False,
    max_wait: int = 300,
) -> bytes:
  clean_url = (image_url or "").strip()
  if not clean_url.startswith("https://"):
    raise ValueError("Please provide a valid public HTTPS image URL.")

  input_payload: dict[str, Any] = {
      "image_url": clean_url,
      "image_urls": [clean_url],
      "scale": "1x" if same_size_1x else scale_factor,
      "resolution": output_tier,
  }

  return run_kie_task_and_download(
      model_id="kie/image-upscale",
      input_payload=input_payload,
      max_wait=max_wait,
  )


def calculate_pixverse_v6_max_credits(
    resolution: str,
    duration_sec: int,
    with_audio: bool = False,
) -> int:
  dur_s = max(1, int(duration_sec))
  tier_rates = PIXVERSE_V6_MAX_RATES.get(
      resolution, {"no_audio": 6, "with_audio": 8}
  )
  per_sec = tier_rates["with_audio"] if with_audio else tier_rates["no_audio"]
  return int(math.ceil(dur_s * per_sec))


def run_pixverse_v6_max_i2v(
    image_url: str,
    prompt_text: str,
    duration_sec: int = 5,
    resolution: str = "720P",
    aspect_ratio: str = "16:9",
    with_audio: bool = False,
    max_wait: int = 420,
) -> bytes:
  clean_url = (image_url or "").strip()
  if not clean_url.startswith("https://"):
    raise ValueError("Please provide a valid public HTTPS image URL.")

  clean_prompt = (prompt_text or "").strip()
  if not clean_prompt:
    raise ValueError("Please enter a motion/scene prompt.")

  input_payload: dict[str, Any] = {
      "image_url": clean_url,
      "prompt": clean_prompt,
      "duration": int(duration_sec),
      "resolution": resolution.lower(),
      "aspect_ratio": aspect_ratio,
      "generate_audio": bool(with_audio),
  }

  return run_kie_task_and_download(
      model_id="pixverse-v6-max/image-to-video",
      input_payload=input_payload,
      max_wait=max_wait,
  )


def calculate_pixverse_v6_max_t2v_credits(
    resolution: str,
    duration_sec: int,
    with_audio: bool = False,
) -> int:
  dur_s = max(1, int(duration_sec))
  tier_rates = PIXVERSE_V6_MAX_T2V_RATES.get(
      resolution, {"no_audio": 6, "with_audio": 8}
  )
  per_sec = tier_rates["with_audio"] if with_audio else tier_rates["no_audio"]
  return int(math.ceil(dur_s * per_sec))


def run_pixverse_v6_max_t2v(
    prompt_text: str,
    duration_sec: int = 5,
    resolution: str = "720P",
    aspect_ratio: str = "16:9",
    with_audio: bool = False,
    max_wait: int = 420,
) -> bytes:
  clean_prompt = (prompt_text or "").strip()
  if not clean_prompt:
    raise ValueError("Please enter a prompt for PixVerse V6 Max Text-to-Video.")

  input_payload: dict[str, Any] = {
      "prompt": clean_prompt,
      "duration": int(duration_sec),
      "resolution": resolution.lower(),
      "aspect_ratio": aspect_ratio,
      "generate_audio": bool(with_audio),
  }

  return run_kie_task_and_download(
      model_id="pixverse-v6-max/text-to-video",
      input_payload=input_payload,
      max_wait=max_wait,
  )


def calculate_kling_30_video_credits(
    tier_label: str,
    duration_sec: int,
    with_audio: bool = False,
) -> int:
  dur_s = max(1, int(duration_sec))
  cfg = KLING_30_VIDEO_RATES.get(
      tier_label, {"no_audio": 13, "with_audio": 20}
  )
  per_sec = cfg["with_audio"] if with_audio else cfg["no_audio"]
  return int(math.ceil(dur_s * per_sec))


def run_kling_30_video(
    prompt_text: str,
    tier_label: str = "1080P (Pro)",
    duration_sec: int = 5,
    aspect_ratio: str = "16:9",
    with_audio: bool = False,
    image_url: str = "",
    tail_image_url: str = "",
    max_wait: int = 480,
) -> bytes:
  clean_prompt = (prompt_text or "").strip()
  if not clean_prompt:
    raise ValueError("Please enter a prompt for Kling 3.0 Video.")

  cfg = KLING_30_VIDEO_RATES.get(tier_label, {"mode": "pro", "res": "1080p"})

  input_payload: dict[str, Any] = {
      "prompt": clean_prompt,
      "duration": int(duration_sec),
      "aspect_ratio": aspect_ratio,
      "mode": cfg["mode"],
      "resolution": cfg["res"],
      "sound": bool(with_audio),
  }

  clean_img = (image_url or "").strip()
  if clean_img:
    if not clean_img.startswith("https://"):
      raise ValueError("Start image URL must be a valid public HTTPS URL.")
    input_payload["image_url"] = clean_img

  clean_tail = (tail_image_url or "").strip()
  if clean_tail:
    if not clean_tail.startswith("https://"):
      raise ValueError("End/tail image URL must be a valid public HTTPS URL.")
    input_payload["tail_image_url"] = clean_tail

  return run_kie_task_and_download(
      model_id="kling-3.0/video",
      input_payload=input_payload,
      max_wait=max_wait,
  )


def calculate_omnihuman_20_credits(audio_duration_sec: float | int) -> int:
  dur_s = max(4, min(300, int(math.ceil(float(audio_duration_sec)))))
  return int(dur_s * OMNIHUMAN_20_RATE_PER_SEC)


def run_omnihuman_20_avatar(
    image_url: str,
    audio_url: str,
    prompt_text: str = "",
    max_wait: int = 900,
) -> bytes:
  clean_img = (image_url or "").strip()
  if not clean_img.startswith("https://"):
    raise ValueError("Please provide a valid public HTTPS avatar image URL.")

  clean_audio = (audio_url or "").strip()
  if not clean_audio.startswith("https://"):
    raise ValueError("Please provide a valid public HTTPS audio URL.")

  input_payload: dict[str, Any] = {
      "image_url": clean_img,
      "image_urls": [clean_img],
      "audio_url": clean_audio,
  }

  clean_prompt = (prompt_text or "").strip()
  if clean_prompt:
    input_payload["prompt"] = clean_prompt

  return run_kie_task_and_download(
      model_id="omnihuman-2-0",
      input_payload=input_payload,
      max_wait=max_wait,
  )


def run_kie_music_generate(
    model_version: str = "V6",
    custom_mode: bool = False,
    instrumental: bool = False,
    prompt_text: str = "",
    title_text: str = "",
    style_text: str = "",
    lyrics_text: str = "",
    negative_tags: str = "",
    vocal_gender: str = "",
    duration_sec: int | None = None,
    max_wait: int = 480,
) -> bytes:
  clean_prompt = (prompt_text or "").strip()
  clean_title = (title_text or "").strip()
  clean_style = (style_text or "").strip()
  clean_lyrics = (lyrics_text or "").strip()
  clean_neg = (negative_tags or "").strip()

  if custom_mode:
    if not clean_title:
      raise ValueError("Title is required in Custom Mode (max 80 chars).")
    if not (clean_style or clean_lyrics or clean_neg):
      raise ValueError(
          "Provide at least one of Style, Lyrics, or Negative Tags in Custom"
          " Mode."
      )
  else:
    if not clean_prompt:
      raise ValueError("Please enter a music prompt/idea in Simple Mode.")

  input_payload: dict[str, Any] = {
      "model": model_version,
      "custom_mode": bool(custom_mode),
      "instrumental": bool(instrumental),
  }

  if clean_prompt:
    input_payload["prompt"] = clean_prompt
  if custom_mode:
    input_payload["title"] = clean_title[:80]
    if clean_style:
      input_payload["style"] = clean_style[:1000]
    if clean_lyrics and not instrumental:
      input_payload["lyrics"] = clean_lyrics[:5000]
    if clean_neg:
      input_payload["negative_tags"] = clean_neg
    if vocal_gender in ("m", "f") and not instrumental:
      input_payload["vocal_gender"] = vocal_gender
    if duration_sec and int(duration_sec) >= 10:
      input_payload["duration"] = int(duration_sec)
  else:
    if clean_lyrics and not instrumental:
      input_payload["lyrics"] = clean_lyrics[:5000]

  return run_kie_task_and_download(
      model_id="ai-music-api/generate",
      input_payload=input_payload,
      max_wait=max_wait,
  )


# --- Left Sidebar (Language + Login + Credits + Section Filter + UPI QR) ---
def _render_sidebar() -> str:
  with st.sidebar:
    lang_options = ["en", "ml", "ar"]
    current_lang = st.session_state.get("app_lang", "en")
    lang_idx = (
        lang_options.index(current_lang) if current_lang in lang_options else 0
    )
    lang_choice = st.selectbox(
        _t("language_label"),
        options=lang_options,
        format_func=lambda code: {
            "en": "English",
            "ml": "മലയാളം (Malayalam)",
            "ar": "العربية (Arabic)",
        }[code],
        index=lang_idx,
        key="sb_lang_select",
    )
    st.session_state.app_lang = lang_choice

    st.divider()
    st.subheader(_t("account_heading"))

    active_user = st.session_state.get("auth_user")
    if isinstance(active_user, dict) and active_user.get("email"):
      st.caption(f"{_t('signed_in_as')}: **{active_user['email']}**")
      if st.button(_t("logout_btn"), key="btn_email_logout"):
        _sign_out_email()
        st.rerun()
    else:
      login_email = st.text_input(
          _t("email_label"),
          placeholder="name@example.com",
          key="sb_email_input",
      )
      login_pw = st.text_input(
          _t("password_label"),
          type="password",
          key="sb_password_input",
      )
      col_auth1, col_auth2 = st.columns(2)
      with col_auth1:
        if st.button(_t("login_btn"), key="btn_email_login"):
          if not login_email.strip() or not login_pw:
            st.warning(_t("enter_email_pw"))
          else:
            try:
              user_info = _sign_in_email(login_email, login_pw)
              st.session_state.auth_user = user_info
              st.success(_t("login_success"))
              st.rerun()
            except Exception as exc:
              st.error(f"{_t('auth_failed')}: {exc}")
      with col_auth2:
        if st.button(_t("signup_btn"), key="btn_email_signup"):
          if not login_email.strip() or not login_pw:
            st.warning(_t("enter_email_pw"))
          else:
            try:
              user_info = _sign_up_email(login_email, login_pw)
              st.session_state.auth_user = user_info
              st.success(_t("signup_success"))
              st.rerun()
            except Exception as exc:
              st.error(f"{_t('auth_failed')}: {exc}")

    current_bal = _get_credits(_get_current_user())
    st.metric(_t("credits_label"), f"{current_bal} Cr (₹{current_bal})")

    st.divider()
    view_mode = st.radio(
        _t("nav_label"),
        options=["all", "chat", "images", "video", "music", "upi"],
        format_func=lambda k: _t(
            {
                "all": "nav_all",
                "chat": "nav_chat",
                "images": "nav_images",
                "video": "nav_video",
                "music": "nav_music",
                "upi": "nav_upi",
            }[k]
        ),
        key="sb_view_mode",
    )

    # Sidebar UPI QR Code Block
    st.divider()
    st.subheader(_t("upi_sidebar_heading"))
    sb_upi_vpa = st.text_input(
        _t("upi_id_label"),
        value=DEFAULT_UPI_ID,
        key="sb_upi_vpa",
    )
    sb_upi_name = st.text_input(
        _t("upi_name_label"),
        value=DEFAULT_UPI_NAME,
        key="sb_upi_name",
    )
    sb_upi_amt = st.number_input(
        _t("upi_amount_label"),
        min_value=1,
        max_value=50000,
        value=100,
        step=10,
        key="sb_upi_amt",
    )
    _sync_upi_qr(
        upi_id=sb_upi_vpa,
        payee_name=sb_upi_name,
        amount_inr=float(sb_upi_amt),
        note="KPSPOINT-AI Credits",
    )
    if st.button(_t("upi_gen_btn"), key="sb_btn_gen_upi"):
      try:
        uri_s = build_upi_payment_uri(
            upi_id=sb_upi_vpa,
            payee_name=sb_upi_name,
            amount_inr=float(sb_upi_amt),
            note="KPSPOINT-AI Credits",
        )
        st.session_state.upi_uri_string = uri_s
        st.session_state.upi_qr_bytes = generate_upi_qr_png(uri_s)
      except Exception as e:
        st.error(f"Error: {e}")

    if st.session_state.get("upi_qr_bytes"):
      st.image(
          st.session_state.upi_qr_bytes,
          caption=_t("upi_qr_caption"),
          width=220,
      )
      st.download_button(
          _t("upi_dl_btn"),
          data=st.session_state.upi_qr_bytes,
          file_name="kpspoint_ai_upi_qr.png",
          mime="image/png",
          key="sb_dl_upi_qr",
      )

    if st.button(_t("upi_confirm_btn"), key="sb_btn_confirm_upi"):
      added = int(sb_upi_amt)
      new_b = _add_credits(_get_current_user(), added)
      st.success(_t("upi_added_msg", amt=added))
      st.session_state.last_bill_banner = (
          f"UPI Top-Up (+{added} Credits) | Balance: {new_b} Credits"
      )
      st.rerun()

    return view_mode


# --- Unified Streamlit UI ---
def render_kie_suite() -> None:
  _init_session_state()
  view_mode = _render_sidebar()
  _apply_language_direction()
  user = _get_current_user()
  credits = _get_credits(user)

  st.header(_t("studio_heading"))

  if st.session_state.last_bill_banner:
    st.success(st.session_state.last_bill_banner)

  # Model Select Buttons Row
  st.caption(_t("model_buttons_heading"))
  btn_cols = st.columns(5)
  for idx, (btn_label, target_cat, target_anchor) in enumerate(
      MODEL_BUTTON_ITEMS
  ):
    with btn_cols[idx % 5]:
      if st.button(btn_label, key=f"model_sel_btn_{idx}", width="stretch"):
        st.session_state["_pending_sb_view_mode"] = target_cat
        st.rerun()

  st.divider()

  show_chat = view_mode in ("all", "chat")
  show_images = view_mode in ("all", "images")
  show_video = view_mode in ("all", "video")
  show_music = view_mode in ("all", "music")
  show_upi = view_mode in ("all", "upi")

  if show_chat:
    st.markdown('<div id="sec_ai_chat"></div>', unsafe_allow_html=True)
    st.subheader(_t("chat_heading"))
    col_c1, col_c2 = st.columns([1, 2])
    with col_c1:
      chat_model = st.selectbox(
          _t("chat_model_label"),
          [
              "google/gemini-omni-flash-1-2",
              "gemini-2.5-flash",
              "gpt-6-1-terra",
          ],
          index=0,
          key="ai_chat_model_select",
      )
    with col_c2:
      chat_sys_prompt = st.text_input(
          _t("chat_system_label"),
          value=(
              "You are KPSPOINT-AI assistant. Always remember prior messages"
              " in this conversation and answer using any uploaded image or"
              " PDF document."
          ),
          key="ai_chat_sys_prompt",
      )

    st.info(
        f"💰 **Text Chat:** {AI_CHAT_COST_CREDITS} Cr (₹{AI_CHAT_COST_CREDITS})"
        f"  |  **Image/PDF Chat:** {FILE_CHAT_COST_CREDITS} Cr"
        f" (₹{FILE_CHAT_COST_CREDITS})  |  **Voice Chat:**"
        f" {VOICE_CHAT_COST_CREDITS} Cr (₹{VOICE_CHAT_COST_CREDITS})"
    )

    # Image & PDF Upload Section for Chat
    with st.expander(_t("file_upload_heading"), expanded=True):
      col_up1, col_up2 = st.columns(2)
      with col_up1:
        uploaded_img = st.file_uploader(
            _t("img_upload_label"),
            type=["png", "jpg", "jpeg", "webp"],
            key="kps_chat_img_uploader",
        )
        if uploaded_img is not None:
          st.session_state.uploaded_img_bytes = uploaded_img.getvalue()
          st.session_state.uploaded_img_mime = uploaded_img.type or "image/png"
          st.session_state.uploaded_img_name = uploaded_img.name
          st.image(
              st.session_state.uploaded_img_bytes,
              caption=f"Attached: {uploaded_img.name}",
              width=240,
          )
        elif st.session_state.get("uploaded_img_bytes"):
          st.image(
              st.session_state.uploaded_img_bytes,
              caption=f"Attached: {st.session_state.get('uploaded_img_name', 'Image')}",
              width=240,
          )

      with col_up2:
        uploaded_pdf = st.file_uploader(
            _t("pdf_upload_label"),
            type=["pdf"],
            key="kps_chat_pdf_uploader",
        )
        if uploaded_pdf is not None:
          try:
            extracted = extract_pdf_text(uploaded_pdf.getvalue())
            st.session_state.uploaded_pdf_text = extracted
            st.session_state.uploaded_pdf_name = uploaded_pdf.name
            st.success(
                f"📄 Loaded PDF: **{uploaded_pdf.name}**"
                f" ({len(extracted)} chars extracted)"
            )
          except Exception as pdf_err:
            st.error(f"PDF Error: {pdf_err}")
        elif st.session_state.get("uploaded_pdf_text"):
          st.success(
              f"📄 Active PDF: **{st.session_state.get('uploaded_pdf_name')}**"
              f" ({len(st.session_state['uploaded_pdf_text'])} chars)"
          )

      if st.session_state.get("uploaded_img_bytes") or st.session_state.get(
          "uploaded_pdf_text"
      ):
        if st.button("Remove Attached Image / PDF", key="btn_clear_attachments"):
          st.session_state.uploaded_img_bytes = None
          st.session_state.uploaded_img_name = ""
          st.session_state.uploaded_pdf_text = ""
          st.session_state.uploaded_pdf_name = ""
          st.rerun()

    # Voice Chat Input (st.audio_input)
    st.markdown(f"**{_t('voice_chat_heading')}**")
    voice_file = None
    if hasattr(st, "audio_input"):
      voice_file = st.audio_input(
          _t("voice_chat_heading"),
          key="kpspoint_voice_input",
      )
    if voice_file is not None:
      raw_voice = voice_file.getvalue()
      if st.button(_t("voice_send_btn"), key="btn_send_voice_msg"):
        if credits < VOICE_CHAT_COST_CREDITS:
          st.error(
              f"❌ Need {VOICE_CHAT_COST_CREDITS} Credits, you have {credits}."
          )
        else:
          st.session_state.chat_messages.append(
              {"role": "user", "content": "🎙️ [Voice Message]"}
          )
          with st.spinner("⏳ Processing voice message..."):
            try:
              v_reply = run_voice_chat_reply(
                  audio_bytes=raw_voice,
                  mime_type="audio/wav",
                  history_messages=st.session_state.chat_messages[:-1],
                  system_prompt=chat_sys_prompt,
                  pdf_context=st.session_state.get("uploaded_pdf_text", ""),
              )
              st.session_state.chat_messages.append(
                  {"role": "assistant", "content": v_reply}
              )
              rem = _deduct_credits(user, VOICE_CHAT_COST_CREDITS)
              credits = rem
              st.session_state.last_bill_banner = _format_bill_summary(
                  "KPSPOINT-AI Voice Chat",
                  VOICE_CHAT_COST_CREDITS,
                  rem,
              )
              st.rerun()
            except Exception as e:
              st.error(f"Voice Chat Error: {e}")

    # Persistent Chat History
    for msg in st.session_state.get("chat_messages", []):
      with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

    user_msg = st.chat_input(
        _t("chat_input_placeholder"), key="kpspoint_chat_input"
    )
    if user_msg:
      has_attachment = bool(
          st.session_state.get("uploaded_img_bytes")
          or st.session_state.get("uploaded_pdf_text")
      )
      msg_cost = (
          FILE_CHAT_COST_CREDITS if has_attachment else AI_CHAT_COST_CREDITS
      )
      if credits < msg_cost:
        st.error(f"❌ Need {msg_cost} Credits, you have {credits}.")
      else:
        badge = ""
        if st.session_state.get("uploaded_img_name"):
          badge += f" [🖼️ {st.session_state['uploaded_img_name']}]"
        if st.session_state.get("uploaded_pdf_name"):
          badge += f" [📄 {st.session_state['uploaded_pdf_name']}]"
        st.session_state.chat_messages.append(
            {"role": "user", "content": f"{user_msg}{badge}"}
        )
        with st.spinner("⏳ Thinking..."):
          try:
            reply_text = run_ai_chat_reply(
                model_name=chat_model,
                messages=st.session_state.chat_messages,
                system_prompt=chat_sys_prompt,
                pdf_context=st.session_state.get("uploaded_pdf_text", ""),
                image_bytes=st.session_state.get("uploaded_img_bytes"),
                image_mime=st.session_state.get(
                    "uploaded_img_mime", "image/png"
                ),
            )
            st.session_state.chat_messages.append(
                {"role": "assistant", "content": reply_text}
            )
            rem = _deduct_credits(user, msg_cost)
            credits = rem
            st.session_state.last_bill_banner = _format_bill_summary(
                f"KPSPOINT-AI Chat ({chat_model})",
                msg_cost,
                rem,
            )
            st.rerun()
          except Exception as e:
            st.error(f"Error: {e}")

    if st.session_state.get("chat_messages"):
      if st.button(_t("chat_clear_btn"), key="btn_clear_chat"):
        st.session_state.chat_messages = []
        st.rerun()

  if show_images:
    if show_chat:
      st.divider()

    # 1. Seedream 5 Flash (Image-to-Image)
    st.markdown('<div id="sec_sd5_i2i"></div>', unsafe_allow_html=True)
    st.subheader("🎨 Seedream 5 Flash (Image-to-Image)")
    ref_img_url = st.text_input(
        "Public Image URL (HTTPS - PNG/JPG):",
        placeholder="https://.../sample-product.png",
        key="sd5_i2i_url",
    )
    i2i_prompt = st.text_input(
        "Transformation Prompt:",
        placeholder=(
            "e.g., Studio product shot on marble table with soft warm lighting"
        ),
        key="sd5_i2i_prompt",
    )
    i2i_ratio = st.selectbox(
        "Aspect Ratio:", ["1:1", "16:9", "9:16", "4:3"], key="sd5_i2i_ratio"
    )

    if st.button("Generate Image-to-Image ✨", key="btn_sd5_i2i"):
      if not ref_img_url.strip() or not i2i_prompt.strip():
        st.warning("Please enter both a public HTTPS image URL and a prompt!")
      else:
        with st.spinner("⏳ Generating via Seedream 5 Flash..."):
          try:
            out_img = run_seedream_5_flash_i2i(
                prompt_text=i2i_prompt,
                image_url=ref_img_url,
                aspect_ratio=i2i_ratio,
                use_list_key=True,
            )
            st.session_state.kie_img_bytes = out_img
          except Exception as e:
            st.error(f"Error: {e}")

    st.divider()

    # 2. Seedream 5.0 Flash — Layer Decomposition
    st.markdown('<div id="sec_sd5_layers"></div>', unsafe_allow_html=True)
    st.subheader("🧩 Seedream 5.0 Flash — Layer Decomposition")
    layer_img_url = st.text_input(
        "Public Image URL (HTTPS):",
        placeholder="https://.../poster-or-scene.png",
        key="sd5_layer_url",
    )
    col_l1, col_l2 = st.columns(2)
    with col_l1:
      num_layers = st.slider(
          "Number of Layers:",
          min_value=2,
          max_value=8,
          value=4,
          key="sd5_num_layers",
      )
    with col_l2:
      layer_ratio = st.selectbox(
          "Aspect Ratio:",
          ["1:1", "16:9", "9:16", "4:3"],
          key="sd5_layer_ratio",
      )

    layer_prompt = st.text_input(
        "Optional Guidance Prompt:",
        placeholder=(
            "e.g., Separate foreground subject, text/elements, and background"
        ),
        key="sd5_layer_prompt",
    )

    layer_cost = 6 if num_layers <= 4 else 8
    st.info(f"💰 **Cost:** {layer_cost} Credits (₹{layer_cost})")

    if st.button("Decompose Layers 🧩", key="btn_sd5_layers"):
      if not layer_img_url.strip():
        st.warning("Please enter a public HTTPS image URL!")
      elif credits < layer_cost:
        st.error(f"❌ Need {layer_cost} Credits, you have {credits}.")
      else:
        with st.spinner("⏳ Decomposing image into layers..."):
          try:
            layer_images = run_seedream_layer_decomposition(
                image_url=layer_img_url.strip(),
                prompt_text=layer_prompt.strip(),
                num_layers=num_layers,
                aspect_ratio=layer_ratio,
            )
            st.session_state.kie_layers_bytes = layer_images
            rem = _deduct_credits(user, layer_cost)
            credits = rem
            st.session_state.last_bill_banner = _format_bill_summary(
                f"Seedream 5.0 Flash Layers ({len(layer_images)} layers)",
                layer_cost,
                rem,
            )
          except Exception as e:
            st.error(f"Error: {e}")

    if st.session_state.kie_layers_bytes:
      for idx, l_bytes in enumerate(st.session_state.kie_layers_bytes, start=1):
        st.image(l_bytes, caption=f"Layer {idx}")
        st.download_button(
            f"📥 Download Layer {idx}",
            data=l_bytes,
            file_name=f"layer_{idx}.png",
            mime="image/png",
            key=f"dl_layer_{idx}",
        )

    st.divider()

    # 3. Seedream 5.5 — Text to Image
    st.markdown('<div id="sec_sd55"></div>', unsafe_allow_html=True)
    st.subheader("✨ Seedream 5.5 — Text to Image")
    sd55_prompt = st.text_input(
        "Prompt:",
        placeholder=(
            "e.g., Minimalist wireless earbuds on dark slate with crisp"
            " typography 'KPSPOINT-AI'"
        ),
        key="sd55_t2i_prompt",
    )

    col_s1, col_s2, col_s3 = st.columns(3)
    with col_s1:
      sd55_tier = st.selectbox(
          "Resolution Tier:",
          list(SEEDREAM_55_PRICING.keys()),
          index=0,
          key="sd55_tier",
      )
    with col_s2:
      sd55_ratio = st.selectbox(
          "Aspect Ratio:",
          ["1:1", "16:9", "9:16", "4:3", "3:4"],
          key="sd55_ratio",
      )
    with col_s3:
      sd55_trans = st.checkbox(
          "Transparent BG", value=False, key="sd55_transparent"
      )

    sd55_cost = SEEDREAM_55_PRICING[sd55_tier]["credits"]
    st.info(f"💰 **Cost:** {sd55_cost} Credits (₹{sd55_cost})")

    if st.button("Generate with Seedream 5.5 🎨", key="btn_sd55_t2i"):
      if not sd55_prompt.strip():
        st.warning("Please enter a prompt!")
      elif credits < sd55_cost:
        st.error(f"❌ Need {sd55_cost} Credits, you have {credits}.")
      else:
        with st.spinner("⏳ Generating image via Seedream 5.5..."):
          try:
            img_bytes = run_seedream_55_t2i(
                prompt_text=sd55_prompt,
                aspect_ratio=sd55_ratio,
                size_tier=sd55_tier,
                transparent_bg=sd55_trans,
            )
            st.session_state.kie_img_bytes = img_bytes
            rem = _deduct_credits(user, sd55_cost)
            credits = rem
            st.session_state.last_bill_banner = _format_bill_summary(
                f"Seedream 5.5 ({sd55_tier})", sd55_cost, rem
            )
          except Exception as e:
            st.error(f"Error: {e}")

    st.divider()

    # 4. KIE Image Upscaler
    st.markdown('<div id="sec_upscale"></div>', unsafe_allow_html=True)
    st.subheader("🔍 KIE Image Upscaler (`kie/image-upscale`)")
    upscale_img_url = st.text_input(
        "Public Image URL (HTTPS):",
        placeholder="https://.../product-photo.png",
        key="kie_upscale_url",
    )

    col_u1, col_u2, col_u3 = st.columns(3)
    with col_u1:
      upscale_tier_label = st.selectbox(
          "Output Quality Tier:",
          list(KIE_UPSCALE_TIERS.keys()),
          index=0,
          key="kie_upscale_tier",
      )
    with col_u2:
      upscale_factor = st.selectbox(
          "Upscale Factor:",
          ["2x", "4x", "8x"],
          index=0,
          key="kie_upscale_factor",
      )
    with col_u3:
      upscale_1x = st.checkbox(
          "1x Same-Size Enhance",
          value=False,
          key="kie_upscale_1x",
      )

    in_w, in_h = 0, 0
    if upscale_1x:
      c_dim1, c_dim2 = st.columns(2)
      with c_dim1:
        in_w = st.number_input(
            "Input Width (px):",
            min_value=0,
            max_value=16384,
            value=1024,
            step=64,
            key="up_in_w",
        )
      with c_dim2:
        in_h = st.number_input(
            "Input Height (px):",
            min_value=0,
            max_value=16384,
            value=1024,
            step=64,
            key="up_in_h",
        )

    upscale_cost = calculate_kie_upscale_credits(
        tier_label=upscale_tier_label,
        same_size_1x=upscale_1x,
        input_w=int(in_w),
        input_h=int(in_h),
    )
    api_tier_val = KIE_UPSCALE_TIERS[upscale_tier_label]["api_tier"]

    st.info(f"💰 **Estimated Cost:** {upscale_cost} Credits (₹{upscale_cost})")

    if st.button("Upscale Image ✨", key="btn_kie_upscale"):
      if not upscale_img_url.strip():
        st.warning("Please enter a valid public HTTPS image URL!")
      elif credits < upscale_cost:
        st.error(f"❌ Need {upscale_cost} Credits, you have {credits}.")
      else:
        with st.spinner(
            f"⏳ Upscaling image ({api_tier_val}) via KIE Image Upscaler..."
        ):
          try:
            out_img_bytes = run_kie_image_upscale(
                image_url=upscale_img_url.strip(),
                scale_factor=upscale_factor,
                output_tier=api_tier_val,
                same_size_1x=upscale_1x,
            )
            st.session_state.kie_img_bytes = out_img_bytes
            rem = _deduct_credits(user, upscale_cost)
            credits = rem
            st.session_state.last_bill_banner = _format_bill_summary(
                f"KIE Image Upscale ({'1x' if upscale_1x else upscale_factor} /"
                f" {api_tier_val})",
                upscale_cost,
                rem,
            )
          except Exception as e:
            st.error(f"Error: {e}")

    if st.session_state.kie_img_bytes:
      st.image(
          st.session_state.kie_img_bytes,
          caption="Latest Generated / Upscaled Image",
      )
      st.download_button(
          "📥 Download Image",
          data=st.session_state.kie_img_bytes,
          file_name="kpspoint_ai_image.png",
          mime="image/png",
          key="dl_kie_shared_img",
      )

  if show_video:
    if show_chat or show_images:
      st.divider()

    # 5. Google Veo 3 — 1080p / 4K / Extend
    st.markdown('<div id="sec_veo3"></div>', unsafe_allow_html=True)
    st.subheader("🎬 Google Veo 3 — 1080p / 4K / Extend")
    veo_choice_label = st.selectbox(
        "Select Veo 3 Action:",
        list(VEO3_EXTRA_MODELS.keys()),
        key="veo3_action_select",
    )
    veo_cfg = VEO3_EXTRA_MODELS[veo_choice_label]

    veo_slug_input = st.text_input(
        "KIE Model Slug:",
        value=veo_cfg["id"],
        help="Verify exact model slug in KIE AI Docs",
        key="veo3_slug_input",
    )
    veo_source_task_id = st.text_input(
        "Source Veo 3 Task ID:",
        placeholder="e.g., task_123456789abcdef",
        key="veo3_source_task_id",
    )
    veo_aspect = st.selectbox(
        "Aspect Ratio:",
        ["16:9", "9:16"],
        index=0,
        key="veo3_aspect_ratio",
    )
    veo_prompt = ""
    if veo_cfg["action"] == "extend":
      veo_prompt = st.text_input(
          "Extension Prompt (Optional):",
          placeholder=(
              "e.g., Camera slowly pulls back to reveal the city skyline"
          ),
          key="veo3_extend_prompt",
      )

    veo_cost = int(veo_cfg["cost"])
    st.info(f"💰 **Cost:** {veo_cost} Credits (₹{veo_cost})")

    if st.button("Run Veo 3 Action 🚀", key="btn_veo3_action"):
      if not veo_source_task_id.strip():
        st.warning("Please enter the Source Veo 3 Task ID!")
      elif credits < veo_cost:
        st.error(f"❌ Need {veo_cost} Credits, you have {credits}.")
      else:
        with st.spinner("⏳ Processing Veo 3 video task via KIE.ai..."):
          try:
            out_vid_bytes = run_veo3_action_video(
                model_slug=veo_slug_input,
                source_task_id=veo_source_task_id,
                prompt_text=veo_prompt,
                aspect_ratio=veo_aspect,
            )
            st.session_state.kie_vid_bytes = out_vid_bytes
            rem = _deduct_credits(user, veo_cost)
            credits = rem
            st.session_state.last_bill_banner = _format_bill_summary(
                veo_choice_label, veo_cost, rem
            )
          except Exception as e:
            st.error(f"Error: {e}")

    st.divider()

    # 6. Kling 4.0 Flash — Keyframe & Reference Video (720p)
    st.markdown('<div id="sec_kling40"></div>', unsafe_allow_html=True)
    st.subheader("⚡ Kling 4.0 Flash — Keyframe & Reference Video (720p)")
    kling_mode_label = st.selectbox(
        "Select Kling 4.0 Flash Mode:",
        [
            "Flash Keyframe To Video (kling-4.0/flash-keyframe-to-video)",
            "Flash Reference To Video (kling-4.0/flash-reference-to-video)",
        ],
        key="kling40_mode_select",
    )

    is_keyframe = kling_mode_label.startswith("Flash Keyframe")
    model_slug = (
        "kling-4.0/flash-keyframe-to-video"
        if is_keyframe
        else "kling-4.0/flash-reference-to-video"
    )

    kling_prompt = st.text_area(
        "Video Prompt:",
        placeholder=(
            "e.g., Smooth cinematic camera orbit around a sleek smartwatch with"
            " subtle water droplets and moody studio lighting"
        ),
        height=90,
        key="kling40_prompt",
    )

    col_k1, col_k2 = st.columns(2)
    with col_k1:
      kling_duration = st.slider(
          "Output Duration (seconds):",
          min_value=3,
          max_value=20,
          value=5,
          key="kling40_duration",
      )
    with col_k2:
      kling_ratio = st.selectbox(
          "Aspect Ratio:",
          ["16:9", "9:16", "1:1"],
          index=0,
          key="kling40_ratio",
      )

    first_frame_url = ""
    ref_media_urls_raw = ""
    has_video_in = False
    input_vid_sec = 0

    if is_keyframe:
      first_frame_url = st.text_input(
          "First-Frame Image URL (HTTPS):",
          placeholder="https://.../first-frame.png",
          key="kling40_first_frame",
      )
    else:
      ref_media_urls_raw = st.text_area(
          "Reference Image / Video URLs (one HTTPS URL per line, optional):",
          placeholder="https://.../ref1.png\nhttps://.../ref-clip.mp4",
          height=75,
          key="kling40_ref_urls",
      )
      has_video_in = st.checkbox(
          "Includes Reference Video Input (lower rate per billed second)",
          value=False,
          key="kling40_has_video_in",
      )
      if has_video_in:
        input_vid_sec = st.number_input(
            "Total Reference Video Input Duration (seconds):",
            min_value=1,
            max_value=120,
            value=5,
            step=1,
            key="kling40_in_vid_sec",
        )

    kling_cost, billed_sec = calculate_kling_40_flash_credits(
        mode_key="keyframe" if is_keyframe else "reference",
        output_sec=kling_duration,
        has_video_input=(not is_keyframe) and has_video_in,
        input_video_sec=int(input_vid_sec),
    )

    st.info(
        f"💰 **Estimated Cost:** {kling_cost} Credits (₹{kling_cost})  | "
        f" *Billed Duration:* {billed_sec}s"
    )

    if st.button("Generate Kling 4.0 Flash Video 🎬", key="btn_kling40_gen"):
      if not kling_prompt.strip():
        st.warning("Please enter a video prompt!")
      elif is_keyframe and not first_frame_url.strip():
        st.warning(
            "Please enter a valid First-Frame Image URL for Keyframe to Video!"
        )
      elif credits < kling_cost:
        st.error(f"❌ Need {kling_cost} Credits, you have {credits}.")
      else:
        with st.spinner("⏳ Generating 720p MP4 via Kling 4.0 Flash..."):
          try:
            ref_list = [
                line.strip()
                for line in ref_media_urls_raw.splitlines()
                if line.strip()
            ]
            vid_bytes = run_kling_40_flash_video(
                model_slug=model_slug,
                prompt_text=kling_prompt,
                duration_sec=kling_duration,
                aspect_ratio=kling_ratio,
                first_frame_url=first_frame_url,
                reference_urls=ref_list,
            )
            st.session_state.kie_vid_bytes = vid_bytes
            rem = _deduct_credits(user, kling_cost)
            credits = rem
            st.session_state.last_bill_banner = _format_bill_summary(
                f"{kling_mode_label.split(' (')[0]} ({kling_duration}s)",
                kling_cost,
                rem,
            )
          except Exception as e:
            st.error(f"Error: {e}")

    st.divider()

    # 7. Wan 3.0 — All-in-One Multimodal Video
    st.markdown('<div id="sec_wan30"></div>', unsafe_allow_html=True)
    st.subheader("🎬 Wan 3.0 — All-in-One Multimodal Video (`wan/3-0-video`)")
    wan_prompt = st.text_area(
        "Prompt:",
        placeholder=(
            "e.g., Cinematic product commercial of a smart watch on wet dark"
            " stone with dramatic rim lighting and smooth camera push-in"
        ),
        height=90,
        key="wan30_prompt",
    )

    col_w1, col_w2, col_w3 = st.columns(3)
    with col_w1:
      wan_res = st.selectbox(
          "Resolution:",
          ["480P", "720P", "1080P"],
          index=1,
          key="wan30_res",
      )
    with col_w2:
      wan_duration = st.number_input(
          "Generated Video Duration (s):",
          min_value=3,
          max_value=15,
          value=5,
          step=1,
          key="wan30_duration",
      )
    with col_w3:
      wan_ratio = st.selectbox(
          "Aspect Ratio:",
          ["16:9", "9:16", "1:1"],
          index=0,
          key="wan30_ratio",
      )

    with st.expander("Optional Multimodal Inputs (Image / Video / Audio URLs)"):
      wan_img_raw = st.text_area(
          "Reference Image URLs (HTTPS, one per line):",
          placeholder="https://.../image1.png",
          height=68,
          key="wan30_img_urls",
      )
      wan_vid_raw = st.text_area(
          "Input Video URLs (HTTPS, one per line):",
          placeholder="https://.../input-clip.mp4",
          height=68,
          key="wan30_vid_urls",
      )
      wan_has_vid = st.checkbox(
          "Include Uploaded Video Duration in Billing",
          value=False,
          key="wan30_has_vid",
      )
      wan_up_sec = 0
      if wan_has_vid:
        wan_up_sec = st.number_input(
            "Total Uploaded Video Duration (seconds):",
            min_value=1,
            max_value=120,
            value=5,
            step=1,
            key="wan30_up_sec",
        )
      wan_audio_url = st.text_input(
          "Reference Audio URL (HTTPS, optional):",
          placeholder="https://.../voice-or-music.mp3",
          key="wan30_audio_url",
      )

    wan_cost, wan_billed_sec = calculate_wan30_credits(
        resolution=wan_res,
        generated_sec=int(wan_duration),
        has_video_input=wan_has_vid,
        uploaded_video_sec=int(wan_up_sec),
    )

    st.info(
        f"💰 **Estimated Cost:** {wan_cost} Credits (₹{wan_cost})  | "
        f" *Billed Duration:* {wan_billed_sec}s"
    )

    if st.button("Generate Wan 3.0 Video 🚀", key="btn_wan30_gen"):
      if not wan_prompt.strip():
        st.warning("Please enter a prompt!")
      elif credits < wan_cost:
        st.error(f"❌ Need {wan_cost} Credits, you have {credits}.")
      else:
        with st.spinner(f"⏳ Generating {wan_res} video via Wan 3.0..."):
          try:
            img_list = [
                line.strip()
                for line in wan_img_raw.splitlines()
                if line.strip()
            ]
            vid_list = [
                line.strip()
                for line in wan_vid_raw.splitlines()
                if line.strip()
            ]
            out_vid = run_wan30_video(
                prompt_text=wan_prompt,
                resolution=wan_res,
                duration_sec=int(wan_duration),
                aspect_ratio=wan_ratio,
                image_urls=img_list,
                video_urls=vid_list,
                audio_url=wan_audio_url,
            )
            st.session_state.kie_vid_bytes = out_vid
            rem = _deduct_credits(user, wan_cost)
            credits = rem
            st.session_state.last_bill_banner = _format_bill_summary(
                f"Wan 3.0 ({wan_res}, {wan_billed_sec}s billed)",
                wan_cost,
                rem,
            )
          except Exception as e:
            st.error(f"Error: {e}")

    st.divider()

    # 8. PixVerse V6 Max — Image to Video
    st.markdown('<div id="sec_pv6_i2v"></div>', unsafe_allow_html=True)
    st.subheader(
        "🎥 PixVerse V6 Max — Image to Video"
        " (`pixverse-v6-max/image-to-video`)"
    )
    pv6_img_url = st.text_input(
        "Input Image URL (HTTPS):",
        placeholder="https://.../product-or-scene.png",
        key="pv6_max_img_url",
    )
    pv6_prompt = st.text_area(
        "Motion / Scene Prompt:",
        placeholder=(
            "e.g., Smooth slow camera push-in as warm sunlight highlights the"
            " product surface and subtle particles drift in the air"
        ),
        height=85,
        key="pv6_max_prompt",
    )

    col_p1, col_p2, col_p3, col_p4 = st.columns(4)
    with col_p1:
      pv6_res = st.selectbox(
          "Resolution:",
          ["360P", "540P", "720P", "1080P"],
          index=2,
          key="pv6_max_res",
      )
    with col_p2:
      pv6_duration = st.number_input(
          "Duration (seconds):",
          min_value=3,
          max_value=15,
          value=5,
          step=1,
          key="pv6_max_duration",
      )
    with col_p3:
      pv6_ratio = st.selectbox(
          "Aspect Ratio:",
          ["16:9", "9:16", "1:1", "4:3"],
          index=0,
          key="pv6_max_ratio",
      )
    with col_p4:
      pv6_audio = st.checkbox(
          "Generate Audio",
          value=False,
          key="pv6_max_audio",
      )

    pv6_cost = calculate_pixverse_v6_max_credits(
        resolution=pv6_res,
        duration_sec=int(pv6_duration),
        with_audio=pv6_audio,
    )
    audio_label = "With Audio" if pv6_audio else "No Audio"
    st.info(
        f"💰 **Estimated Cost:** {pv6_cost} Credits (₹{pv6_cost})  | "
        f" *{pv6_res}, {int(pv6_duration)}s, {audio_label}*"
    )

    if st.button("Generate PixVerse V6 Max Video 🚀", key="btn_pv6_max_gen"):
      if not pv6_img_url.strip():
        st.warning("Please enter a valid public HTTPS image URL!")
      elif not pv6_prompt.strip():
        st.warning("Please enter a motion/scene prompt!")
      elif credits < pv6_cost:
        st.error(f"❌ Need {pv6_cost} Credits, you have {credits}.")
      else:
        with st.spinner(
            f"⏳ Generating {pv6_res} video via PixVerse V6 Max..."
        ):
          try:
            pv6_vid_bytes = run_pixverse_v6_max_i2v(
                image_url=pv6_img_url.strip(),
                prompt_text=pv6_prompt,
                duration_sec=int(pv6_duration),
                resolution=pv6_res,
                aspect_ratio=pv6_ratio,
                with_audio=pv6_audio,
            )
            st.session_state.kie_vid_bytes = pv6_vid_bytes
            rem = _deduct_credits(user, pv6_cost)
            credits = rem
            st.session_state.last_bill_banner = _format_bill_summary(
                f"PixVerse V6 Max ({pv6_res}, {int(pv6_duration)}s,"
                f" {audio_label})",
                pv6_cost,
                rem,
            )
          except Exception as e:
            st.error(f"Error: {e}")

    st.divider()

    # 9. PixVerse V6 Max — Text to Video
    st.markdown('<div id="sec_pv6_t2v"></div>', unsafe_allow_html=True)
    st.subheader(
        "🎬 PixVerse V6 Max — Text to Video"
        " (`pixverse-v6-max/text-to-video`)"
    )
    pv6_t2v_prompt = st.text_area(
        "Video Prompt:",
        placeholder=(
            "e.g., Cinematic slow-motion tracking shot of a modern gadget on a"
            " dark desk with warm rim lighting and ambient audio"
        ),
        height=85,
        key="pv6_t2v_prompt",
    )

    col_pt1, col_pt2, col_pt3, col_pt4 = st.columns(4)
    with col_pt1:
      pv6_t2v_res = st.selectbox(
          "Resolution:",
          ["360P", "540P", "720P", "1080P"],
          index=2,
          key="pv6_t2v_res",
      )
    with col_pt2:
      pv6_t2v_duration = st.number_input(
          "Duration (seconds):",
          min_value=3,
          max_value=15,
          value=5,
          step=1,
          key="pv6_t2v_duration",
      )
    with col_pt3:
      pv6_t2v_ratio = st.selectbox(
          "Aspect Ratio:",
          ["16:9", "9:16", "1:1", "4:3"],
          index=0,
          key="pv6_t2v_ratio",
      )
    with col_pt4:
      pv6_t2v_audio = st.checkbox(
          "Generate Audio",
          value=False,
          key="pv6_t2v_audio",
      )

    pv6_t2v_cost = calculate_pixverse_v6_max_t2v_credits(
        resolution=pv6_t2v_res,
        duration_sec=int(pv6_t2v_duration),
        with_audio=pv6_t2v_audio,
    )
    t2v_audio_label = "With Audio" if pv6_t2v_audio else "No Audio"
    st.info(
        f"💰 **Estimated Cost:** {pv6_t2v_cost} Credits (₹{pv6_t2v_cost})  |"
        f"  *{pv6_t2v_res}, {int(pv6_t2v_duration)}s, {t2v_audio_label}*"
    )

    if st.button("Generate Text-to-Video 🚀", key="btn_pv6_t2v_gen"):
      if not pv6_t2v_prompt.strip():
        st.warning("Please enter a video prompt!")
      elif credits < pv6_t2v_cost:
        st.error(f"❌ Need {pv6_t2v_cost} Credits, you have {credits}.")
      else:
        with st.spinner(
            f"⏳ Generating {pv6_t2v_res} video via PixVerse V6 Max..."
        ):
          try:
            pv6_t2v_bytes = run_pixverse_v6_max_t2v(
                prompt_text=pv6_t2v_prompt,
                duration_sec=int(pv6_t2v_duration),
                resolution=pv6_t2v_res,
                aspect_ratio=pv6_t2v_ratio,
                with_audio=pv6_t2v_audio,
            )
            st.session_state.kie_vid_bytes = pv6_t2v_bytes
            rem = _deduct_credits(user, pv6_t2v_cost)
            credits = rem
            st.session_state.last_bill_banner = _format_bill_summary(
                f"PixVerse V6 Max T2V ({pv6_t2v_res}, {int(pv6_t2v_duration)}s,"
                f" {t2v_audio_label})",
                pv6_t2v_cost,
                rem,
            )
          except Exception as e:
            st.error(f"Error: {e}")

    st.divider()

    # 10. Kling 3.0 Video
    st.markdown('<div id="sec_kling30"></div>', unsafe_allow_html=True)
    st.subheader("🎬 Kling 3.0 Video (`kling-3.0/video`)")
    k30_prompt = st.text_area(
        "Video Prompt:",
        placeholder=(
            "e.g., Cinematic slow push-in on a luxury chronograph watch over"
            " dark textured stone with crisp reflections and ambient sound"
        ),
        height=90,
        key="k30_vid_prompt",
    )

    col_k30_1, col_k30_2, col_k30_3, col_k30_4 = st.columns(4)
    with col_k30_1:
      k30_tier = st.selectbox(
          "Quality / Resolution:",
          list(KLING_30_VIDEO_RATES.keys()),
          index=1,
          key="k30_vid_tier",
      )
    with col_k30_2:
      k30_duration = st.number_input(
          "Duration (seconds):",
          min_value=3,
          max_value=15,
          value=5,
          step=1,
          key="k30_vid_duration",
      )
    with col_k30_3:
      k30_ratio = st.selectbox(
          "Aspect Ratio:",
          ["16:9", "9:16", "1:1"],
          index=0,
          key="k30_vid_ratio",
      )
    with col_k30_4:
      k30_audio = st.checkbox(
          "Generate Audio",
          value=False,
          key="k30_vid_audio",
      )

    with st.expander("Optional Start / End Frame Image URLs (HTTPS)"):
      k30_start_img = st.text_input(
          "Start Frame Image URL (Optional):",
          placeholder="https://.../start-frame.png",
          key="k30_start_img",
      )
      k30_end_img = st.text_input(
          "End Frame Image URL (Optional):",
          placeholder="https://.../end-frame.png",
          key="k30_end_img",
      )

    k30_cost = calculate_kling_30_video_credits(
        tier_label=k30_tier,
        duration_sec=int(k30_duration),
        with_audio=k30_audio,
    )
    k30_audio_label = "With Audio" if k30_audio else "No Audio"
    st.info(
        f"💰 **Estimated Cost:** {k30_cost} Credits (₹{k30_cost})  | "
        f" *{k30_tier}, {int(k30_duration)}s, {k30_audio_label}*"
    )

    if st.button("Generate Kling 3.0 Video 🚀", key="btn_k30_vid_gen"):
      if not k30_prompt.strip():
        st.warning("Please enter a video prompt!")
      elif credits < k30_cost:
        st.error(f"❌ Need {k30_cost} Credits, you have {credits}.")
      else:
        with st.spinner(f"⏳ Generating {k30_tier} video via Kling 3.0..."):
          try:
            k30_vid_bytes = run_kling_30_video(
                prompt_text=k30_prompt,
                tier_label=k30_tier,
                duration_sec=int(k30_duration),
                aspect_ratio=k30_ratio,
                with_audio=k30_audio,
                image_url=k30_start_img,
                tail_image_url=k30_end_img,
            )
            st.session_state.kie_vid_bytes = k30_vid_bytes
            rem = _deduct_credits(user, k30_cost)
            credits = rem
            st.session_state.last_bill_banner = _format_bill_summary(
                f"Kling 3.0 ({k30_tier}, {int(k30_duration)}s,"
                f" {k30_audio_label})",
                k30_cost,
                rem,
            )
          except Exception as e:
            st.error(f"Error: {e}")

    st.divider()

    # 11. BytePlus OmniHuman 2.0 — Talking Avatar
    st.markdown('<div id="sec_omnihuman"></div>', unsafe_allow_html=True)
    st.subheader(
        "🎙️ BytePlus OmniHuman 2.0 — Talking Avatar (`omnihuman-2-0`)"
    )
    oh2_img_url = st.text_input(
        "Avatar / Character Image URL (HTTPS):",
        placeholder="https://.../avatar-portrait.png",
        key="oh2_img_url",
    )
    oh2_audio_url = st.text_input(
        "Input Audio URL (HTTPS, 4–300s):",
        placeholder="https://.../voice-track.mp3",
        key="oh2_audio_url",
    )
    oh2_audio_sec = st.number_input(
        "Input Audio Duration (seconds, 4–300s):",
        min_value=4,
        max_value=300,
        value=10,
        step=1,
        key="oh2_audio_sec",
    )
    oh2_prompt = st.text_input(
        "Optional Action / Camera Prompt:",
        placeholder=(
            "e.g., Confident presenter speaking naturally with subtle hand"
            " gestures and gentle camera zoom"
        ),
        key="oh2_prompt",
    )

    oh2_cost = calculate_omnihuman_20_credits(int(oh2_audio_sec))
    st.info(
        f"💰 **Estimated Cost:** {oh2_cost} Credits (₹{oh2_cost})  |  *720P"
        f" Output, {int(oh2_audio_sec)}s*"
    )

    if st.button("Generate Talking Avatar 🎭", key="btn_oh2_gen"):
      if not oh2_img_url.strip():
        st.warning("Please enter a valid public HTTPS image URL!")
      elif not oh2_audio_url.strip():
        st.warning("Please enter a valid public HTTPS audio URL!")
      elif credits < oh2_cost:
        st.error(f"❌ Need {oh2_cost} Credits, you have {credits}.")
      else:
        with st.spinner(
            f"⏳ Generating {int(oh2_audio_sec)}s 720P avatar video via"
            " OmniHuman 2.0..."
        ):
          try:
            oh2_vid_bytes = run_omnihuman_20_avatar(
                image_url=oh2_img_url.strip(),
                audio_url=oh2_audio_url.strip(),
                prompt_text=oh2_prompt,
            )
            st.session_state.kie_vid_bytes = oh2_vid_bytes
            rem = _deduct_credits(user, oh2_cost)
            credits = rem
            st.session_state.last_bill_banner = _format_bill_summary(
                f"OmniHuman 2.0 ({int(oh2_audio_sec)}s, 720P)",
                oh2_cost,
                rem,
            )
          except Exception as e:
            st.error(f"Error: {e}")

    if st.session_state.kie_vid_bytes:
      st.video(st.session_state.kie_vid_bytes)
      st.download_button(
          "📥 Download Video",
          data=st.session_state.kie_vid_bytes,
          file_name="kpspoint_ai_video.mp4",
          mime="video/mp4",
          key="dl_kie_shared_vid",
      )

  if show_music:
    if show_chat or show_images or show_video:
      st.divider()

    # 12. KIE AI Music Generator
    st.markdown('<div id="sec_music"></div>', unsafe_allow_html=True)
    st.subheader("🎵 KIE AI Music Generator (`ai-music-api/generate`)")
    col_m1, col_m2, col_m3 = st.columns(3)
    with col_m1:
      music_model_ver = st.selectbox(
          "Music Model:",
          ["V6", "V6_MINI", "V6_WILD"],
          index=0,
          key="music_gen_model_ver",
      )
    with col_m2:
      music_custom_mode = st.checkbox(
          "Custom Mode (Title + Style/Lyrics)",
          value=False,
          key="music_gen_custom_mode",
      )
    with col_m3:
      music_instrumental = st.checkbox(
          "Instrumental Only (No Vocals)",
          value=False,
          key="music_gen_instrumental",
      )

    music_title = ""
    music_style = ""
    music_lyrics = ""
    music_neg_tags = ""
    music_vocal_gender = ""
    music_duration = None

    if music_custom_mode:
      music_title = st.text_input(
          "Song Title (Required, max 80 chars):",
          placeholder="e.g., Midnight Neon Drive",
          key="music_gen_title",
      )
      music_style = st.text_input(
          "Music Style / Genre:",
          placeholder="e.g., upbeat synthwave, warm bassline, crisp drums",
          key="music_gen_style",
      )
      if not music_instrumental:
        music_lyrics = st.text_area(
            "Lyrics (Optional):",
            placeholder="Enter song lyrics here...",
            height=90,
            key="music_gen_lyrics",
        )
        gender_choice = st.selectbox(
            "Vocal Preference:",
            ["Auto", "Male (m)", "Female (f)"],
            index=0,
            key="music_gen_gender",
        )
        if gender_choice == "Male (m)":
          music_vocal_gender = "m"
        elif gender_choice == "Female (f)":
          music_vocal_gender = "f"
      music_neg_tags = st.text_input(
          "Exclude / Negative Tags (Optional):",
          placeholder="e.g., heavy metal, distorted scream",
          key="music_gen_neg",
      )
      use_custom_dur = st.checkbox(
          "Specify Target Duration (10–360s)",
          value=False,
          key="music_gen_use_dur",
      )
      if use_custom_dur:
        music_duration = st.number_input(
            "Target Duration (seconds):",
            min_value=10,
            max_value=360,
            value=30,
            step=5,
            key="music_gen_dur_val",
        )
      music_prompt = st.text_area(
          "Additional Prompt / Lyrics Note (Optional):",
          placeholder="Optional extra direction...",
          height=65,
          key="music_gen_prompt_custom",
      )
    else:
      music_prompt = st.text_area(
          "Describe Your Song / Music Idea:",
          placeholder=(
              "e.g., An upbeat acoustic pop track about a sunny road trip with"
              " warm guitar and energetic rhythm"
          ),
          height=85,
          key="music_gen_prompt_simple",
      )

    st.info(
        f"💰 **Cost:** {MUSIC_GEN_COST_CREDITS} Credits"
        f" (₹{MUSIC_GEN_COST_CREDITS})  |  *Model: {music_model_ver}*"
    )

    if st.button("Generate Music 🎶", key="btn_music_gen"):
      if credits < MUSIC_GEN_COST_CREDITS:
        st.error(
            f"❌ Need {MUSIC_GEN_COST_CREDITS} Credits, you have {credits}."
        )
      else:
        with st.spinner(
            "⏳ Generating music via ai-music-api/generate"
            f" ({music_model_ver})..."
        ):
          try:
            music_bytes = run_kie_music_generate(
                model_version=music_model_ver,
                custom_mode=music_custom_mode,
                instrumental=music_instrumental,
                prompt_text=music_prompt,
                title_text=music_title,
                style_text=music_style,
                lyrics_text=music_lyrics,
                negative_tags=music_neg_tags,
                vocal_gender=music_vocal_gender,
                duration_sec=int(music_duration) if music_duration else None,
            )
            st.session_state.kie_audio_bytes = music_bytes
            rem = _deduct_credits(user, MUSIC_GEN_COST_CREDITS)
            credits = rem
            st.session_state.last_bill_banner = _format_bill_summary(
                f"KIE Music ({music_model_ver})",
                MUSIC_GEN_COST_CREDITS,
                rem,
            )
          except Exception as e:
            st.error(f"Error: {e}")

    if st.session_state.get("kie_audio_bytes"):
      st.audio(st.session_state.kie_audio_bytes, format="audio/mpeg")
      st.download_button(
          "📥 Download Audio Track",
          data=st.session_state.kie_audio_bytes,
          file_name=f"kpspoint_ai_music_{music_model_ver.lower()}.mp3",
          mime="audio/mpeg",
          key="dl_music_mp3",
      )

  if show_upi:
    if show_chat or show_images or show_video or show_music:
      st.divider()

    # 13. UPI QR Code & Credit Top-Up
    st.markdown('<div id="sec_upi"></div>', unsafe_allow_html=True)
    st.subheader(_t("upi_heading"))
    col_u_in1, col_u_in2 = st.columns(2)
    with col_u_in1:
      upi_vpa = st.text_input(
          _t("upi_id_label"),
          value=DEFAULT_UPI_ID,
          key="upi_vpa_input",
      )
      upi_payee = st.text_input(
          _t("upi_name_label"),
          value=DEFAULT_UPI_NAME,
          key="upi_payee_input",
      )
      upi_amount = st.number_input(
          _t("upi_amount_label"),
          min_value=1,
          max_value=50000,
          value=100,
          step=10,
          key="upi_amount_input",
      )
    with col_u_in2:
      upi_note = st.text_input(
          _t("upi_note_label"),
          placeholder="KPSPOINT-AI Credits Top-Up",
          key="upi_note_input",
      )
      upi_tx_ref = st.text_input(
          _t("upi_ref_label"),
          placeholder="KPS-001",
          key="upi_tx_ref_input",
      )

    if not st.session_state.get("upi_qr_bytes"):
      _sync_upi_qr(
          upi_id=upi_vpa,
          payee_name=upi_payee,
          amount_inr=float(upi_amount),
          note=upi_note,
          tx_ref=upi_tx_ref,
      )

    col_u_btn1, col_u_btn2 = st.columns(2)
    with col_u_btn1:
      if st.button(_t("upi_gen_btn"), key="btn_gen_upi_qr"):
        try:
          uri_str = build_upi_payment_uri(
              upi_id=upi_vpa,
              payee_name=upi_payee,
              amount_inr=float(upi_amount),
              note=upi_note,
              tx_ref=upi_tx_ref,
          )
          qr_png = generate_upi_qr_png(uri_str)
          st.session_state.upi_uri_string = uri_str
          st.session_state.upi_qr_bytes = qr_png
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

    if st.session_state.get("upi_qr_bytes"):
      st.image(st.session_state.upi_qr_bytes, caption=_t("upi_qr_caption"))
      if st.session_state.get("upi_uri_string"):
        st.code(st.session_state.upi_uri_string, language="text")
      st.download_button(
          _t("upi_dl_btn"),
          data=st.session_state.upi_qr_bytes,
          file_name="kpspoint_ai_upi_qr.png",
          mime="image/png",
          key="dl_upi_qr_png",
      )


if __name__ == "__main__":
  st.set_page_config(page_title="KPSPOINT-AI", layout="wide")
  render_kie_suite()
