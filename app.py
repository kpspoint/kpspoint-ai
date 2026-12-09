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
GEMINI_4_NEON_CHAT_URL = (
    "https://api.kie.ai/gemini-4-neon-openai/v1/chat/completions"
)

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


def run_gemini_4_neon_chat(
    messages: list[dict[str, str]],
    system_prompt: str = "",
    reasoning_effort: str = "high",
    pdf_context: str = "",
    image_bytes: bytes | None = None,
    image_mime: str = "image/png",
    timeout_sec: int = 180,
) -> str:
  kie_key = _get_kie_api_key()
  if not kie_key:
    raise ValueError("KIE_API_KEY is not set.")

  effective_sys = (system_prompt or "").strip()
  if pdf_context and pdf_context.strip():
    effective_sys = (
        effective_sys
        + "\n\nUploaded PDF Content:\n"
        + pdf_context.strip()
    ).strip()

  api_messages: list[dict[str, Any]] = []
  if effective_sys:
    api_messages.append({"role": "system", "content": effective_sys})

  for idx, m in enumerate(messages):
    role = m.get("role", "user")
    content = m.get("content", "")
    if role not in ("user", "assistant", "system") or not content:
      continue
    if image_bytes and idx == len(messages) - 1 and role == "user":
      b64_img = base64.b64encode(image_bytes).decode("utf-8")
      api_messages.append({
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
      })
    else:
      api_messages.append({"role": role, "content": content})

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

  layers_count = max(2, min(8, int(num_layers)))
  input_payload: dict[str, Any] = {
      "image_url": clean_url,
      "image_urls": [clean_url],
      "num_layers": layers_count,
      "aspect_ratio": aspect_ratio,
  }
  clean_prompt = (prompt_text or "").strip()
  if clean_prompt:
    input_payload["prompt"] = clean_prompt

  return run_kie_task_list_and_download(
      model_id="seedream/5-flash-layer-decomposition",
      input_payload=input_payload,
      max_wait=max_wait,
  )
