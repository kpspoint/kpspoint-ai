import io
import json
import math
import os
import time
from urllib.parse import quote

from google import genai as google_genai
from google.genai import types as genai_types
from gtts import gTTS
import pandas as pd
from PIL import Image
import qrcode
import replicate
import requests
import streamlit as st
from supabase import Client, create_client

# --- Page Configuration & Styling ---
st.set_page_config(
    page_title="KPSPOINT AI Studio", page_icon="logo.png", layout="centered"
)

st.markdown(
    """
    <style>
        .stApp {
            background-color: #0e1117;
            color: #ffffff;
        }
        #MainMenu {visibility: hidden;}
        footer {visibility: hidden;}

        /* Sidebar toggle arrow bigger */
        [data-testid="collapsedControl"] svg {
            width: 30px !important;
            height: 30px !important;
        }
        [data-testid="collapsedControl"] {
            transform: scale(1.5);
            transform-origin: top left;
        }

        .kps-header {
            display: flex;
            align-items: center;
            justify-content: center;
            padding: 10px 0px;
            border-bottom: 1px solid #30363d;
            margin-bottom: 8px;
            gap: 12px;
        }
        .kps-logo {
            font-size: 26px;
            font-weight: bold;
            color: #4F8BF9;
            text-decoration: none;
        }

        .main div.row-widget.stRadio {
            position: sticky;
            top: 2.8rem;
            z-index: 999;
            background-color: #0e1117;
            padding: 8px 10px;
            border: 1px solid #30363d;
            border-radius: 10px;
            box-shadow: 0 4px 12px rgba(0, 0, 0, 0.45);
        }

        div[data-testid="stPopover"] {
            position: fixed !important;
            bottom: 10px !important;
            right: 16px !important;
            z-index: 999999 !important;
            background-color: #161b22 !important;
            border: 1px solid #30363d !important;
            border-radius: 10px !important;
        }

        .main .block-container {
            padding-bottom: 200px !important;
        }

        @media screen and (max-width: 768px) {
            .main div.row-widget.stRadio {
                top: 2.5rem;
                overflow-x: auto;
            }
            .main .block-container {
                padding-bottom: 130px !important;
            }
        }
    </style>
""",
    unsafe_allow_html=True,
)

# --- Header with Logo and Icons ---
try:
  logo_img = Image.open("logo.png")
  col_l1, col_l2 = st.columns([1, 8])
  with col_l1:
    st.image(logo_img, width=50)
  with col_l2:
    st.markdown(
        """
        <div class="kps-header" style="justify-content: flex-start;">
            <span>🤖</span>
            <span class="kps-logo">KPSPOINT AI Studio</span>
            <span>✨</span>
        </div>
    """,
        unsafe_allow_html=True,
    )
except Exception:
  st.markdown(
      """
      <div class="kps-header">
          <span>🤖</span>
          <span class="kps-logo">KPSPOINT AI Studio</span>
          <span>✨</span>
      </div>
  """,
      unsafe_allow_html=True,
  )


def get_secret_value(key_name: str) -> str:
  try:
    val = (
        st.secrets.get(key_name)
        or st.secrets.get(key_name.lower())
        or os.environ.get(key_name, "")
    )
    if val is None:
      return ""
    return str(val).strip().strip('"').strip("'")
  except Exception:
    return ""


gemini_api_key = get_secret_value("GEMINI_API_KEY")
kie_api_key = (
    get_secret_value("KIE_API_KEY")
    or get_secret_value("KIA_API_KEY")
    or get_secret_value("KIE_KEY")
)
replicate_token = get_secret_value("REPLICATE_API_TOKEN")
fal_key = get_secret_value("FAL_KEY")
supabase_url = get_secret_value("SUPABASE_URL")
supabase_key = get_secret_value("SUPABASE_ANON_KEY") or get_secret_value(
    "SUPABASE_KEY"
)

upi_id_secret = get_secret_value("UPI_ID") or "kalathingalpalliyali@federal"
upi_payee_name = "kpspoint-ai"

admin_emails_raw = get_secret_value("ADMIN_EMAILS")
ADMIN_EMAILS = {
    e.strip().lower()
    for e in (
        admin_emails_raw or "cantact@kpspoint.com,admin@kpspoint.com"
    ).split(",")
    if e.strip()
}

missing_keys = [
    name
    for name, val in [
        ("GEMINI_API_KEY", gemini_api_key),
        ("KIE_API_KEY", kie_api_key),
        ("SUPABASE_URL", supabase_url),
        ("SUPABASE_ANON_KEY / SUPABASE_KEY", supabase_key),
    ]
    if not val
]

if missing_keys:
  st.error(
      "❌ Missing required keys in Streamlit Secrets: "
      + ", ".join(missing_keys)
      + ". Please add them in Settings -> Secrets and reboot the app."
  )
  st.stop()

os.environ["GEMINI_API_KEY"] = gemini_api_key
if replicate_token:
  os.environ["REPLICATE_API_TOKEN"] = replicate_token
if fal_key:
  os.environ["FAL_KEY"] = fal_key

SYSTEM_INSTRUCTION = """
You are the AI assistant for KPSPOINT AI Studio.
Rules:
1. Reply in the same language or script that the user uses to ask the question (Malayalam, English, Arabic, Hindi, or Manglish).
2. Be helpful, precise, and polite.
3. Remember the previous messages in this conversation to give context-aware answers.
"""

CHAT_MEMORY_MESSAGES = 20
CHAT_HISTORY_LOAD_LIMIT = 50

TRANSLATIONS = {
    "English": {
        "login_title": "🔐 Login / Sign Up",
        "email_placeholder": "Enter your email to start:",
        "login_btn": "Login 🚀",
        "logged_in": "Logged in:",
        "credits_metric": "💰 Your Credits (1 Credit = ₹1)",
        "recharge_title": "💳 Recharge Credits",
        "payment_method": "Select Payment Method:",
        "upi_option": "UPI (India - QR / ID)",
        "paypal_option": "PayPal (Global / USD)",
        "upi_instructions": (
            "**Rate:** ₹1 = 1 Credit (Minimum ₹100)\n*Scan QR or Pay via"
            " GPay/PhonePe/Paytm*"
        ),
        "upi_amount_label": "Enter amount in INR (Min ₹100):",
        "you_will_get": "🎁 You will get:",
        "upi_details_header": "📌 UPI Payment Details & QR",
        "download_qr": "📥 Download UPI QR PNG",
        "pay_upi_app": "Click here to pay via UPI App 🚀",
        "enter_utr": "Enter UPI UTR / Ref ID after payment:",
        "claim_utr": "⚡ Claim Credits with UTR",
        "sign_out": "Sign Out 🚪",
        "categories": [
            "⚡ Unified Command Studio",
            "🔥 KIE.ai All-in-One Studio",
            "🎨 fal.ai Image Studio",
            "🚀 Replicate AI Studio",
            "🧾 Bill & Models",
        ],
    },
    "Malayalam": {
        "login_title": "🔐 ലോഗിൻ / സൈൻ അപ്പ്",
        "email_placeholder": "തുടരാൻ നിങ്ങളുടെ ഇമെയിൽ നൽകുക:",
        "login_btn": "ലോഗിൻ ചെയ്യുക 🚀",
        "logged_in": "ലോഗിൻ ചെയ്തു:",
        "credits_metric": "💰 നിങ്ങളുടെ ക്രെഡിറ്റുകൾ (1 Credit = ₹1)",
        "recharge_title": "💳 ക്രെഡിറ്റ് റീചാർജ് ചെയ്യുക",
        "payment_method": "പേയ്മെന്റ് രീതി തിരഞ്ഞെടുക്കുക:",
        "upi_option": "UPI (ഇന്ത്യ - QR / ID)",
        "paypal_option": "PayPal (ഗ്ലോബൽ / USD)",
        "upi_instructions": (
            "**നിരക്ക്:** ₹1 = 1 ക്രെഡിറ്റ് (കുറഞ്ഞത് ₹100)\n*QR സ്കാൻ ചെയ്യുക"
            " അല്ലെങ്കിൽ GPay/PhonePe വഴി പണമടയ്ക്കുക*"
        ),
        "upi_amount_label": "INR തുക നൽകുക (കുറഞ്ഞത് ₹100):",
        "you_will_get": "🎁 നിങ്ങൾക്ക് ലഭിക്കുന്നത്:",
        "upi_details_header": "📌 UPI പേയ്മെന്റ് വിവരങ്ങളും QR ഉം",
        "download_qr": "📥 UPI QR ഡൗൺലോഡ് ചെയ്യുക",
        "pay_upi_app": "UPI ആപ്പ് വഴി പണമടയ്ക്കാൻ ഇവിടെ ക്ലിക്ക് ചെയ്യുക 🚀",
        "enter_utr": "പേയ്മെന്റിന് ശേഷം UPI UTR / Ref ID നൽകുക:",
        "claim_utr": "⚡ UTR ഉപയോഗിച്ച് ക്രെഡിറ്റ് ക്ലെയിം ചെയ്യുക",
        "sign_out": "പുറത്തുപോവുക 🚪",
        "categories": [
            "⚡ യൂണിഫൈഡ് കമാൻഡ് സ്റ്റുഡിയോ",
            "🔥 KIE.ai ഓൾ-ഇൻ-വൺ സ്റ്റുഡിയോ",
            "🎨 fal.ai ഇമേജ് സ്റ്റുഡിയോ",
            "🚀 റെപ്ലിക്കേറ്റ് AI സ്റ്റുഡിയോ",
            "🧾 ബില്ലും മോഡലുകളും",
        ],
    },
    "Arabic": {
        "login_title": "🔐 تسجيل الدخول / التسجيل",
        "email_placeholder": "أدخل بريدك الإلكتروني للبدء:",
        "login_btn": "تسجيل الدخول 🚀",
        "logged_in": "تم تسجيل الدخول:",
        "credits_metric": "💰 رصيدك (1 رصيد = 1 روبية)",
        "recharge_title": "💳 شحن الرصيد",
        "payment_method": "اختر طريقة الدفع:",
        "upi_option": "UPI (الهند - رمز الاستجابة السريعة / المعرف)",
        "paypal_option": "باي بال (عالمي / دولار أمريكي)",
        "upi_instructions": (
            "**المعدل:** 1 روبية = 1 رصيد (الحد الأدنى 100 روبية)\n*امسح رمز"
            " الاستجابة السريعة أو الدفع عبر GPay/PhonePe*"
        ),
        "upi_amount_label": "أدخل المبلغ بالروبية الهندية (الحد الأدنى 100):",
        "you_will_get": "🎁 سوف تحصل على:",
        "upi_details_header": "📌 تفاصيل دفع UPI ورمز الاستجابة السريعة",
        "download_qr": "📥 تنزيل رمز الاستجابة السريعة",
        "pay_upi_app": "انقر هنا للدفع عبر تطبيق UPI 🚀",
        "enter_utr": "أدخل رقم UTR أو مرجع الدفع بعد التحويل:",
        "claim_utr": "⚡ المطالبة بالرصيد باستخدام UTR",
        "sign_out": "تسجيل الخروج 🚪",
        "categories": [
            "⚡ استوديو الأوامر الموحد",
            "🔥 استوديو KIE.ai المتكامل",
            "🎨 استوديو صور fal.ai",
            "🚀 استوديو Replicate AI",
            "🧾 الفاتورة والنماذج",
        ],
    },
    "Hindi": {
        "login_title": "🔐 लॉगिन / साइन अप",
        "email_placeholder": "शुरू करने के लिए अपना ईमेल दर्ज करें:",
        "login_btn": "लॉगिन करें 🚀",
        "logged_in": "लॉगिन किया गया:",
        "credits_metric": "💰 आपके क्रेडिट्स (1 क्रेडिट = ₹1)",
        "recharge_title": "💳 क्रेडिट रिचार्ज करें",
        "payment_method": "भुगतान विधि चुनें:",
        "upi_option": "UPI (भारत - QR / ID)",
        "paypal_option": "PayPal (वैश्विक / USD)",
        "upi_instructions": (
            "**दर:** ₹1 = 1 क्रेडिट (न्यूनतम ₹100)\n*QR स्कैन करें या"
            " GPay/PhonePe/Paytm के माध्यम से भुगतान करें*"
        ),
        "upi_amount_label": "INR में राशि दर्ज करें (न्यूनतम ₹100):",
        "you_will_get": "🎁 आपको मिलेगा:",
        "upi_details_header": "📌 UPI भुगतान विवरण और QR",
        "download_qr": "📥 UPI QR PNG डाउनलोड करें",
        "pay_upi_app": "UPI ऐप के माध्यम से भुगतान करने के लिए यहाँ क्लिक करें 🚀",
        "enter_utr": "भुगतान के बाद UPI UTR / Ref ID दर्ज करें:",
        "claim_utr": "⚡ UTR के साथ क्रेडिट प्राप्त करें",
        "sign_out": "साइन आउट 🚪",
        "categories": [
            "⚡ यूनिफाइड कमांड स्टूडियो",
            "🔥 KIE.ai ऑल-इन-वन स्टूडियो",
            "🎨 fal.ai इमेज स्टूडियो",
            "🚀 रेप्लिकेट AI स्टूडियो",
            "🧾 बिल और मॉडल",
        ],
    },
}

USD_TO_INR_RATE = 95.0
DEFAULT_MARKUP_MULT = 1.65
BONUS_TIER_MULTIPLIER = 1.10

CHAT_CREDIT_COST = 1
VOICE_TTS_CREDIT_COST = 2

KIE_CHAT_MODELS = {
    "Gemini 4 Neon (2 Cr / ₹2)": {
        "id": "gemini-4-neon-openai",
        "cost": 2,
        "endpoint": "neon",
    },
    "Gemini 4 Hydrogen (1 Cr / ₹1)": {
        "id": "gemini-4-hydrogen-openai",
        "cost": 1,
        "endpoint": "openai",
    },
    "Gemini 4 Carbon (1 Cr / ₹1)": {
        "id": "gemini-4-carbon-openai",
        "cost": 1,
        "endpoint": "openai",
    },
}

KIE_IMAGE_MODELS = {
    "Seedream 5.5 (5 Cr / ₹5)": {"id": "seedream/5-5-text-to-image", "cost": 5},
    "Nano Banana 2 (1K) (8 Cr / ₹8)": {
        "id": "nano-banana-2",
        "cost": 8,
        "resolution": "1K",
    },
    "Nano Banana 2 (2K) (12 Cr / ₹12)": {
        "id": "nano-banana-2",
        "cost": 12,
        "resolution": "2K",
    },
    "Nano Banana 4K (14 Cr / ₹14)": {
        "id": "nano-banana-4k",
        "cost": 14,
        "resolution": "4K",
    },
    "GPT Image 2 Economy T2I (1K) (6 Cr / ₹6)": {
        "id": "gpt-image-2-text-to-image",
        "cost": 6,
        "resolution": "1K",
    },
    "GPT Image 2 Economy T2I (2K) (9 Cr / ₹9)": {
        "id": "gpt-image-2-text-to-image",
        "cost": 9,
        "resolution": "2K",
    },
    "GPT Image 2 Economy T2I (4K) (15 Cr / ₹15)": {
        "id": "gpt-image-2-text-to-image",
        "cost": 15,
        "resolution": "4K",
    },
    "GPT Image 2.6 Economy T2I (5 Cr / ₹6)": {
        "id": "gpt-image-2-6/economy-text-to-image",
        "cost": 6,
        "resolution": "1K",
    },
    "GPT Image 2.6 Economy I2I (5 Cr / ₹6)": {
        "id": "gpt-image-2-6/economy-image-to-image",
        "cost": 6,
        "resolution": "1K",
    },
    "GPT Image 2.6 Sunburst T2I (9 Cr / ₹9)": {
        "id": "gpt-image-2-6/sunburst-text-to-image",
        "cost": 9,
        "resolution": "1K",
    },
}

KIE_VIDEO_MODELS = {
    "Kling 4.0 Flash (720p, 3–20s)": {
        "id": "kling-4.0/flash-keyframe-to-video",
        "base_credits": 14,
        "base_sec": 1,
        "default_res": "720p",
    },
    "Kling 4.0 Flash Reference (720p, 3–20s)": {
        "id": "kling-4.0/flash-reference-to-video",
        "base_credits": 14,
        "base_sec": 1,
        "default_res": "720p",
    },
    "HappyWan Video Prime (720P /s)": {
        "id": "happywan/video-prime",
        "base_credits": 28,
        "base_sec": 1,
        "default_res": "720p",
    },
    "Seedance 2.0 (720p /s)": {
        "id": "bytedance/seedance-2-0",
        "base_credits": 5,
        "base_sec": 1,
        "default_res": "720p",
    },
    "Google Veo 3.1 Lite (720P)": {
        "id": "veo-3-1",
        "base_credits": 24,
        "base_sec": 1,
        "default_res": "720p",
    },
    "Google Veo 3.1 Lite (1080P)": {
        "id": "veo-3-1",
        "base_credits": 28,
        "base_sec": 1,
        "default_res": "1080p",
    },
    "Google Veo 3.1 Lite (4K)": {
        "id": "veo-3-1",
        "base_credits": 118,
        "base_sec": 1,
        "default_res": "1080p",
    },
    "Grok Imagine 1.5 (480p - 5s) (18 Cr / ₹18)": {
        "id": "grok-imagine-video-1-5-preview",
        "base_credits": 18,
        "base_sec": 5,
        "default_res": "480p",
    },
    "Grok Imagine 1.5 (720p - 5s) (30 Cr / ₹30)": {
        "id": "grok-imagine-video-1-5-preview",
        "base_credits": 30,
        "base_sec": 5,
        "default_res": "720p",
    },
    "Grok Imagine 1.5 (1080p - 5s) (45 Cr / ₹45)": {
        "id": "grok-imagine-video-1-5-preview",
        "base_credits": 45,
        "base_sec": 5,
        "default_res": "1080p",
    },
    "Kling 4.0 / Seedance 2.5 (5s) (115 Cr / ₹115)": {
        "id": "kling-4.0",
        "base_credits": 115,
        "base_sec": 5,
        "default_res": "1080p",
    },
}

RES_FACTORS = {"480p": 0.75, "720p": 1.0, "1080p": 1.35, "4k": 2.5}

RATE_CARD_ROWS = [
    {
        "Feature & Model": "Chat / PDF: Gemini 4 Neon",
        "Bill (Credits / INR)": "2 Credits (₹2) / message",
    },
    {
        "Feature & Model": "Chat / PDF: Gemini 4 Hydrogen / Carbon",
        "Bill (Credits / INR)": "1 Credit (₹1) / message",
    },
    {
        "Feature & Model": "Voice: Gemini 3.8 Flash TTS",
        "Bill (Credits / INR)": "2 Credits (₹2) / request",
    },
    {
        "Feature & Model": "Image: Seedream 5.5",
        "Bill (Credits / INR)": "5 Credits (₹5) / image",
    },
    {
        "Feature & Model": "Image: Nano Banana 2 (1K / 2K) & 4K",
        "Bill (Credits / INR)": "8 Cr / 12 Cr / 14 Cr",
    },
    {
        "Feature & Model": "Image: GPT Image 2 (1K / 2K / 4K)",
        "Bill (Credits / INR)": "6 Cr / 9 Cr / 15 Cr",
    },
    {
        "Feature & Model": "Image: GPT Image 2.6 Economy / Sunburst",
        "Bill (Credits / INR)": "6 Cr / 9 Cr per image",
    },
    {
        "Feature & Model": "Video: HappyWan Video Prime (720P)",
        "Bill (Credits / INR)": "28 Cr/s (₹28/s) base (@ ₹95/$)",
    },
    {
        "Feature & Model": "Video: Kling 4.0 Flash (720p, 3–20s)",
        "Bill (Credits / INR)": "17 Cr/s (no vid) / 11.3 Cr/s (with vid)",
    },
    {
        "Feature & Model": "Music: Suno V6 (Full Song)",
        "Bill (Credits / INR)": "18 Credits (₹18) / song",
    },
]


def _validate_https_image_url(image_url: str) -> str:
  clean_url = (image_url or "").strip()
  if not clean_url.startswith("https://"):
    raise ValueError(
        "Please provide a valid public HTTPS image URL (.png or .jpg)."
    )
  return clean_url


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


def calculate_video_credits(
    preset_key: str,
    duration_sec: int,
    resolution: str,
    ref_video_sec: int = 0,
) -> dict:
  if preset_key.startswith("Kling 4.0 Flash"):
    has_vid = bool(ref_video_sec and ref_video_sec > 0)
    billable_s = calculate_kling_40_billable_seconds(
        output_duration_sec=duration_sec,
        has_video_input=has_vid,
        input_video_durations_sec=[float(ref_video_sec)] if has_vid else None,
    )
    rate_per_s = 11.3 if has_vid else 17.0
    total_credits = max(1, int(math.ceil(billable_s * rate_per_s)))
    return {
        "total_credits": total_credits,
        "gen_cost": round(billable_s * rate_per_s, 2),
        "ref_cost": 0.0,
        "billable_seconds": billable_s,
    }

  cfg = KIE_VIDEO_MODELS.get(
      preset_key, {"base_credits": 20, "base_sec": 5, "default_res": "720p"}
  )
  base_credits = float(cfg["base_credits"])
  base_sec = max(1, int(cfg["base_sec"]))
  default_res = cfg["default_res"]

  dur_factor = max(1, int(duration_sec)) / base_sec
  res_factor = RES_FACTORS.get(resolution, 1.0) / RES_FACTORS.get(
      default_res, 1.0
  )

  gen_cost = base_credits * dur_factor * res_factor
  ref_cost = max(0, int(ref_video_sec)) * 6.0 if ref_video_sec > 0 else 0.0
  total_credits = max(1, math.ceil(gen_cost + ref_cost))

  return {
      "total_credits": total_credits,
      "gen_cost": round(gen_cost, 2),
      "ref_cost": round(ref_cost, 2),
      "billable_seconds": float(max(1, int(duration_sec))),
  }


def format_bill_summary(
    item_label: str, credits_used: int, remaining_credits: int | None = None
) -> str:
  base = (
      f"🧾 **Bill:** **{credits_used} Credits (₹{credits_used})** —"
      f" *{item_label}*"
  )
  if remaining_credits is not None:
    base += (
        f" | **Remaining:** {remaining_credits} Credits"
        f" (₹{remaining_credits})"
    )
  return base


@st.cache_resource
def init_supabase(url_val: str, key_val: str) -> Client:
  return create_client(url_val, key_val)


@st.cache_resource
def init_genai_client(api_key_val: str):
  return google_genai.Client(api_key=api_key_val)


supabase = init_supabase(supabase_url, supabase_key)
genai_client = init_genai_client(gemini_api_key)


def _format_openai_history(
    history: list | None, limit: int = CHAT_MEMORY_MESSAGES
) -> list:
  formatted = []
  if not history:
    return formatted
  for msg in history[-limit:]:
    role = msg.get("role")
    content = (msg.get("content") or "").strip()
    if role in ("user", "assistant") and content:
      formatted.append({"role": role, "content": content})
  return formatted


def _format_gemini_contents(
    contents, history: list | None = None, limit: int = CHAT_MEMORY_MESSAGES
):
  if not isinstance(contents, str):
    return contents
  formatted = []
  if history:
    for msg in history[-limit:]:
      role = msg.get("role")
      text = (msg.get("content") or "").strip()
      if role in ("user", "assistant") and text:
        gemini_role = "model" if role == "assistant" else "user"
        formatted.append(
            genai_types.Content(
                role=gemini_role,
                parts=[genai_types.Part.from_text(text=text)],
            )
        )
  formatted.append(
      genai_types.Content(
          role="user",
          parts=[genai_types.Part.from_text(text=contents)],
      )
  )
  return formatted


def run_kie_chat(
    model_id: str,
    prompt_text: str,
    history: list | None = None,
    reasoning_effort: str = "high",
) -> str:
  clean_kie_key = kie_api_key.strip()
  if not clean_kie_key:
    raise ValueError("KIE_API_KEY is empty in Streamlit Secrets!")

  headers = {
      "Authorization": f"Bearer {clean_kie_key}",
      "Content-Type": "application/json",
  }
  messages_payload = [{"role": "system", "content": SYSTEM_INSTRUCTION}]
  messages_payload.extend(_format_openai_history(history))
  if (
      not messages_payload
      or messages_payload[-1].get("role") != "user"
      or messages_payload[-1].get("content") != prompt_text
  ):
    messages_payload.append({"role": "user", "content": prompt_text})

  payload = {"model": model_id, "messages": messages_payload}
  resp = requests.post(
      "https://api.kie.ai/v1/chat/completions",
      json=payload,
      headers=headers,
      timeout=120,
  )
  if resp.status_code == 401:
    raise RuntimeError(
        "KIE API Key Error (401 Unauthorized): Check KIE_API_KEY in Streamlit"
        " Secrets."
    )
  resp.raise_for_status()
  data = resp.json()
  return data["choices"][0]["message"]["content"]


def generate_gemini_text(
    contents,
    model_name: str = "gemini-4-hydrogen",
    history: list | None = None,
    reasoning_effort: str = "high",
) -> str:
  try:
    if isinstance(contents, str):
      return run_kie_chat(
          model_name,
          contents,
          history=history,
          reasoning_effort=reasoning_effort,
      )
    response = genai_client.models.generate_content(
        model="gemini-2.5-flash",
        contents=contents,
        config=genai_types.GenerateContentConfig(
            system_instruction=SYSTEM_INSTRUCTION
        ),
    )
    return getattr(response, "text", "") or ""
  except Exception as e:
    return f"AI Generation Error: {e}"


def _extract_media_url(obj) -> str | None:
  if isinstance(obj, str) and obj.startswith("http"):
    return obj
  if isinstance(obj, dict):
    for key in ["url", "video_url", "image_url", "audio_url"]:
      val = obj.get(key)
      if isinstance(val, str) and val.startswith("http"):
        return val
    for key in ["resultUrls", "images", "videos", "audios", "output"]:
      val = obj.get(key)
      if isinstance(val, list) and val:
        found = _extract_media_url(val[0])
        if found:
          return found
  elif isinstance(obj, list) and obj:
    return _extract_media_url(obj[0])
  return None


def run_kie_task_and_download(
    model_id: str, input_payload: dict, max_wait: int = 300
) -> bytes:
  clean_kie_key = kie_api_key.strip()
  if not clean_kie_key:
    raise ValueError("KIE_API_KEY is empty in Streamlit Secrets!")

  headers = {
      "Authorization": f"Bearer {clean_kie_key}",
      "Content-Type": "application/json",
  }

  create_url = "https://api.kie.ai/api/v1/jobs/createTask"
  payload = {"model": model_id, "input": input_payload}
  res = requests.post(create_url, json=payload, headers=headers, timeout=30)

  if res.status_code == 401:
    raise RuntimeError(
        "KIE API Key Error (401 Unauthorized): Please verify your KIE_API_KEY in"
        " Streamlit Secrets."
    )
  if res.status_code != 200:
    raise RuntimeError(f"KIE API Error ({res.status_code}): {res.text}")

  res_json = res.json()
  data_obj = res_json.get("data") or res_json
  task_id = data_obj.get("taskId") or data_obj.get("id")
  if not task_id:
    raise RuntimeError(f"No Task ID returned from KIE: {res_json}")

  status_url = f"https://api.kie.ai/api/v1/jobs/recordInfo?taskId={task_id}"
  start_time = time.time()
  media_url = None

  while time.time() - start_time < max_wait:
    time.sleep(4)
    poll_res = requests.get(status_url, headers=headers, timeout=20)
    if poll_res.status_code != 200:
      continue

    poll_data = poll_res.json().get("data") or {}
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
      media_url = _extract_media_url(result_raw)
      if media_url:
        break

    elif state in ["fail", "failed", "error"]:
      fail_msg = (
          poll_data.get("failMsg")
          or poll_data.get("error")
          or "Task failed on KIE server."
      )
      raise RuntimeError(f"KIE Generation Failed: {fail_msg}")

  if not media_url:
    raise TimeoutError("KIE task timed out.")

  file_resp = requests.get(media_url, timeout=120)
  file_resp.raise_for_status()
  return file_resp.content


def build_upi_uri(
    upi_id: str,
    payee_name: str,
    amount_inr: float,
    note: str = "",
    tx_ref: str = "",
) -> str:
  clean_vpa = (upi_id or "").strip()
  clean_name = (payee_name or "kpspoint-ai").strip()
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


def make_upi_qr_png(upi_uri: str) -> bytes:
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


def text_to_speech_bytes(text: str, lang: str = "ml"):
  try:
    clean_text = text.replace("*", "").replace("#", "").strip()
    if not clean_text:
      return None
    tts = gTTS(text=clean_text, lang=lang, slow=False)
    fp = io.BytesIO()
    tts.write_to_fp(fp)
    fp.seek(0)
    return fp.getvalue()
  except Exception:
    return None


def generate_fal_image_bytes(prompt_text: str, aspect_ratio: str) -> bytes:
  if not fal_key:
    raise ValueError("FAL_KEY is missing.")
  endpoint = "https://fal.run/fal-ai/nano-banana-2"
  headers = {"Authorization": f"Key {fal_key}", "Content-Type": "application/json"}
  payload = {
      "prompt": prompt_text,
      "aspect_ratio": aspect_ratio,
      "num_images": 1,
      "output_format": "png",
      "resolution": "1K",
  }
  response = requests.post(endpoint, json=payload, headers=headers, timeout=300)
  response.raise_for_status()
  result = response.json()
  images = result.get("images") or []
  image_response = requests.get(images[0]["url"], timeout=120)
  image_response.raise_for_status()
  return image_response.content


def run_replicate_media(model_slug: str, input_dict: dict):
  if not replicate_token:
    raise ValueError("REPLICATE_API_TOKEN is missing.")
  output = replicate.run(model_slug, input=input_dict)
  url = _extract_media_url(output)
  if url:
    r = requests.get(url, timeout=120)
    r.raise_for_status()
    return ("media_bytes", r.content)
  if hasattr(output, "read"):
    return ("media_bytes", output.read())
  return ("text", str(output))


def get_user_credits(email):
  try:
    response = (
        supabase.table("subscriptions")
        .select("credits")
        .eq("email", email)
        .execute()
    )
    if response.data:
      return int(response.data[0]["credits"])
    else:
      supabase.table("subscriptions").insert(
          {"email": email, "credits": 100}
      ).execute()
      return 100
  except Exception:
    return 100


def add_user_credits(email, amount):
  current_credits = get_user_credits(email)
  new_credits = int(current_credits + max(0, int(amount)))
  supabase.table("subscriptions").update({"credits": new_credits}).eq(
      "email", email
  ).execute()
  return new_credits


def deduct_credits(email, amount):
  current_credits = get_user_credits(email)
  new_credits = max(0, int(current_credits - int(amount)))
  supabase.table("subscriptions").update({"credits": new_credits}).eq(
      "email", email
  ).execute()
  return new_credits


def submit_utr_for_verification(
    email: str, amount_inr: int, utr: str, tx_ref: str = "", proof_file=None
) -> tuple[bool, str]:
  clean_email = (email or "").strip().lower()
  clean_utr = (utr or "").strip().upper()

  if len(clean_utr) < 8:
    return False, "ശരിയായ UPI UTR / Transaction ID നൽകുക."
  if not proof_file:
    return False, "പേയ്‌മെന്റ് സ്ക്രീൻഷോട്ട് അപ്‌ലോഡ് ചെയ്യുക."

  try:
    existing = (
        supabase.table("upi_transactions")
        .select("id, status")
        .eq("utr", clean_utr)
        .limit(1)
        .execute()
    )
    if existing.data:
      return False, f"ഈ UTR ({clean_utr}) ഇതിനകം ഉപയോഗിച്ചിട്ടുണ്ട്."
  except Exception as e:
    return False, f"UTR പരിശോധിക്കാൻ കഴിഞ്ഞില്ല: {e}"

  proof_url = ""
  try:
    file_bytes = proof_file.getvalue()
    file_name = f"{clean_utr}_{proof_file.name}"

    supabase.storage.from_("payment-proofs").upload(
        path=file_name,
        file=file_bytes,
        file_options={"content-type": proof_file.type},
    )

    public_url_res = supabase.storage.from_("payment-proofs").get_public_url(
        file_name
    )

    if isinstance(public_url_res, dict):
      proof_url = public_url_res.get("publicUrl") or public_url_res.get(
          "publicURL", ""
      )
    else:
      proof_url = str(public_url_res)

  except Exception as e:
    return False, f"സ്ക്രീൻഷോട്ട് അപ്‌ലോഡ് പരാജയപ്പെട്ടു: {e}"

  log_row = {
      "email": clean_email,
      "utr": clean_utr,
      "tx_ref": tx_ref,
      "amount_inr": int(amount_inr),
      "status": "pending",
      "proof_url": proof_url,
  }

  try:
    res = supabase.table("upi_transactions").insert(log_row).execute()
    if not res.data:
      return False, "ഡാറ്റാബേസിൽ സേവ് ചെയ്യാൻ കഴിഞ്ഞില്ല."
    return (
        True,
        "UTR-ഉം സ്ക്രീൻഷോട്ടും വിജയകരമായി സമർപ്പിച്ചു. Verification-നു ശേഷം credits ലഭിക്കും.",
    )
  except Exception as e:
    if "duplicate" in str(e).lower() or "unique" in str(e).lower():
      return False, f"ഈ UTR ({clean_utr}) ഇതിനകം ഉപയോഗിച്ചിട്ടുണ്ട്."
    return False, f"Database error: {e}"


def save_chat_message(email, role, content):
  if not email or not content:
    return
  try:
    supabase.table("chat_history").insert(
        {"email": email, "role": role, "content": content}
    ).execute()
  except Exception:
    pass


def load_chat_history(email, limit: int = CHAT_HISTORY_LOAD_LIMIT):
  if not email:
    return []
  try:
    res = (
        supabase.table("chat_history")
        .select("id, role, content")
        .eq("email", email)
        .order("id", desc=True)
        .limit(limit)
        .execute()
    )
    rows = list(reversed(res.data or []))
    return [
        {
            "role": row["role"],
            "content": row["content"],
            "image": None,
            "audio": None,
            "autoplay": False,
        }
        for row in rows
    ]
  except Exception:
    return []


def clear_user_chat_history(email):
  if not email:
    return
  try:
    supabase.table("chat_history").delete().eq("email", email).execute()
  except Exception:
    pass


# --- Session State Initialization ---
for key, default in [
    ("user_email", ""),
    ("chat_counter", 0),
    ("messages", []),
    ("kie_chat_messages", []),
    ("chat_loaded_for", ""),
    ("kie_img_bytes", None),
    ("kie_vid_bytes", None),
    ("kie_music_bytes", None),
    ("fal_img_bytes", None),
    ("rep_media_bytes", None),
    ("rep_text_out", None),
    ("last_bill_banner", ""),
    ("used_upi_utrs", []),
    ("local_upi_logs", []),
    ("selected_lang", "English"),
    ("usd_inr_custom", USD_TO_INR_RATE),
    ("kps_bonus_tier", True),
]:
  if key not in st.session_state:
    st.session_state[key] = default

# --- Sidebar UI ---
with st.sidebar:
  selected_lang = st.selectbox(
      "🌐 Choose Language / ഭാഷ / لغة / भाषा",
      ["English", "Malayalam", "Arabic", "Hindi"],
      index=["English", "Malayalam", "Arabic", "Hindi"].index(
          st.session_state.get("selected_lang", "English")
      ),
  )
  st.session_state.selected_lang = selected_lang
  t = TRANSLATIONS[selected_lang]

  st.subheader(t["login_title"])
  with st.form("login_form"):
    email_input = st.text_input(
        t["email_placeholder"], value=st.session_state.user_email
    )
    login_submitted = st.form_submit_button(t["login_btn"])

    if login_submitted:
      cleaned_email = email_input.strip().lower()
      if cleaned_email and "@" in cleaned_email:
        st.session_state.user_email = cleaned_email
        st.session_state.chat_loaded_for = ""
        st.rerun()
      else:
        st.warning("Please enter a valid email!")

  if st.session_state.user_email:
    user_email = st.session_state.user_email
    if st.session_state.chat_loaded_for != user_email:
      loaded_msgs = load_chat_history(user_email)
      if loaded_msgs:
        st.session_state.messages = loaded_msgs
      st.session_state.chat_loaded_for = user_email

    credits = get_user_credits(user_email)
    st.success(f"{t['logged_in']} {user_email}")
    if credits is not None:
      st.metric(t["credits_metric"], credits)

    st.markdown("---")
    st.subheader("📎 Media & Upload Options")

    uploaded_file = st.file_uploader(
        "Choose a file (Image/PDF/TXT)",
        type=["png", "jpg", "jpeg", "pdf", "txt"],
    )

    enable_camera = st.checkbox("📸 Enable Camera")
    camera_pic = None
    if enable_camera:
      camera_pic = st.camera_input("Take a picture")

    audio_value = st.audio_input("Record your voice")

    st.markdown("---")
    st.subheader(t["recharge_title"])

    payment_gateway = st.radio(
        t["payment_method"],
        [t["upi_option"], t["paypal_option"]],
    )

    if payment_gateway == t["upi_option"]:
      st.markdown(t["upi_instructions"])
      upi_amount = st.number_input(
          t["upi_amount_label"],
          min_value=100.0,
          step=10.0,
          value=100.0,
      )
      upi_credits = int(upi_amount)
      st.info(f"{t['you_will_get']} **{upi_credits} Credits**")

      tx_ref_code = f"KPS{int(time.time())}"
      qr_uri = build_upi_uri(
          upi_id=upi_id_secret,
          payee_name=upi_payee_name,
          amount_inr=float(upi_amount),
          note="KPSPOINT AI Credits",
          tx_ref=tx_ref_code,
      )
      qr_img_bytes = make_upi_qr_png(qr_uri)

      st.markdown(f"### {t['upi_details_header']}")
      st.markdown(
          f"**UPI ID:** `{upi_id_secret}`\n**Payee Name:** `{upi_payee_name}`"
      )
      st.image(
          qr_img_bytes,
          caption=f"Scan to pay ₹{int(upi_amount)} to {upi_payee_name}",
          width=220,
      )
      st.download_button(
          t["download_qr"],
          data=qr_img_bytes,
          file_name="kpspoint_upi_qr.png",
          mime="image/png",
          key="sb_dl_upi_qr",
      )

      upi_link = (
          f"upi://pay?pa={quote(upi_id_secret)}&pn={quote(upi_payee_name)}"
          f"&am={upi_amount:.2f}&cu=INR&tr={tx_ref_code}"
      )
      st.markdown(
          f'👉 <a href="{upi_link}" target="_blank">{t["pay_upi_app"]}</a>',
          unsafe_allow_html=True,
      )

      with st.form("utr_claim_form"):
        utr_input = st.text_input(t["enter_utr"])
        proof_upload = st.file_uploader(
            "Payment Screenshot (PNG/JPG)",
            type=["png", "jpg", "jpeg"],
            key="utr_proof_uploader",
        )
        utr_submitted = st.form_submit_button(t["claim_utr"])
        if utr_submitted:
          ok, msg = submit_utr_for_verification(
              email=user_email,
              amount_inr=int(upi_amount),
              utr=utr_input,
              tx_ref=tx_ref_code,
              proof_file=proof_upload,
          )
          if ok:
            st.success(msg)
          else:
            st.error(msg)
    else:
      st.info(
          "PayPal top-ups are converted at ₹95 / USD (1 Credit = ₹1). Contact"
          " support with your transaction ID for manual credit top-up."
      )

    st.markdown("---")
    if st.button(t["sign_out"], key="btn_sign_out"):
      st.session_state.user_email = ""
      st.session_state.chat_loaded_for = ""
      st.rerun()

# --- Main Studio UI ---
if not st.session_state.user_email:
  st.info("👈 Please login with your email in the sidebar to start using KPSPOINT AI Studio.")
  st.stop()

active_user = st.session_state.user_email
active_credits = get_user_credits(active_user)

if st.session_state.last_bill_banner:
  st.caption(st.session_state.last_bill_banner)

selected_tab = st.radio(
    "Studio Mode",
    t["categories"],
    horizontal=True,
    label_visibility="collapsed",
)

# 1. Unified Command Studio (Chat with Conversation Memory)
if selected_tab == t["categories"][0]:
  st.subheader("⚡ Unified Command Studio (Full Conversation Memory)")

  c_m1, c_m2 = st.columns([3, 1])
  with c_m1:
    chat_label = st.selectbox(
        "Select Chat Model:",
        list(KIE_CHAT_MODELS.keys()),
        index=1,
        key="uni_chat_model",
    )
  with c_m2:
    if st.button("🗑️ Clear Chat", key="btn_clear_uni_chat"):
      st.session_state.messages = []
      clear_user_chat_history(active_user)
      st.rerun()

  for msg in st.session_state.messages:
    with st.chat_message(msg.get("role", "user")):
      st.markdown(msg.get("content", ""))
      if msg.get("image"):
        st.image(msg["image"])
      if msg.get("audio"):
        st.audio(msg["audio"], format="audio/mp3")

  user_prompt = st.chat_input("Ask anything (remembers previous messages)...")
  if user_prompt:
    model_cfg = KIE_CHAT_MODELS[chat_label]
    cost_cr = int(model_cfg["cost"])

    if active_credits is not None and active_credits < cost_cr:
      st.error(f"❌ Insufficient credits ({active_credits} Cr). Need {cost_cr} Cr.")
    else:
      st.session_state.messages.append({
          "role": "user",
          "content": user_prompt,
          "image": None,
          "audio": None,
          "autoplay": False,
      })
      save_chat_message(active_user, "user", user_prompt)

      with st.chat_message("user"):
        st.markdown(user_prompt)

      with st.chat_message("assistant"):
        with st.spinner("Thinking with conversation context..."):
          try:
            history_before_current = st.session_state.messages[:-1]
            if uploaded_file is not None and uploaded_file.type.startswith("image/"):
              img_bytes = uploaded_file.getvalue()
              reply_text = generate_gemini_text(
                  [
                      genai_types.Part.from_bytes(
                          data=img_bytes, mime_type=uploaded_file.type
                      ),
                      user_prompt,
                  ],
                  model_name=model_cfg["id"],
                  history=history_before_current,
              )
            elif camera_pic is not None:
              cam_bytes = camera_pic.getvalue()
              reply_text = generate_gemini_text(
                  [
                      genai_types.Part.from_bytes(
                          data=cam_bytes, mime_type="image/jpeg"
                      ),
                      user_prompt,
                  ],
                  model_name=model_cfg["id"],
                  history=history_before_current,
              )
            else:
              reply_text = run_kie_chat(
                  model_id=model_cfg["id"],
                  prompt_text=user_prompt,
                  history=history_before_current,
              )

            st.markdown(reply_text)
            rem_cr = deduct_credits(active_user, cost_cr)
            st.session_state.last_bill_banner = format_bill_summary(
                chat_label, cost_cr, rem_cr
            )
            st.session_state.messages.append({
                "role": "assistant",
                "content": reply_text,
                "image": None,
                "audio": None,
                "autoplay": False,
            })
            save_chat_message(active_user, "assistant", reply_text)
          except Exception as e:
            st.error(f"Chat Error: {e}")

# 2. KIE.ai All-in-One Studio (Image & Video)
elif selected_tab == t["categories"][1]:
  st.subheader("🔥 KIE.ai Image & Video Studio")
  sub_mode = st.radio("Type", ["🖼️ Image Generation", "🎬 Video Generation"], horizontal=True)

  if sub_mode == "🖼️ Image Generation":
    img_label = st.selectbox("Image Model", list(KIE_IMAGE_MODELS.keys()))
    img_prompt = st.text_area("Prompt", height=80)
    img_ratio = st.selectbox("Aspect Ratio", ["1:1", "16:9", "9:16", "4:3", "3:4"])

    if st.button("Generate Image 🚀", key="btn_kie_img"):
      cfg = KIE_IMAGE_MODELS[img_label]
      need = int(cfg["cost"])
      if active_credits is not None and active_credits < need:
        st.error(f"❌ Need {need} Credits.")
      else:
        with st.spinner("Generating image..."):
          try:
            payload = {"prompt": img_prompt, "aspect_ratio": img_ratio}
            if "resolution" in cfg:
              payload["resolution"] = cfg["resolution"]
            img_data = run_kie_task_and_download(cfg["id"], payload)
            st.session_state.kie_img_bytes = img_data
            rem = deduct_credits(active_user, need)
            st.session_state.last_bill_banner = format_bill_summary(img_label, need, rem)
            st.image(img_data)
            st.download_button("📥 Download Image", data=img_data, file_name="kie_image.png", mime="image/png")
          except Exception as e:
            st.error(f"Error: {e}")
  else:
    vid_label = st.selectbox("Video Model", list(KIE_VIDEO_MODELS.keys()))
    vid_prompt = st.text_area("Video Prompt", height=80)
    vc1, vc2, vc3 = st.columns(3)
    with vc1:
      vid_dur = st.number_input("Duration (sec)", min_value=3, max_value=20, value=5, step=1)
    with vc2:
      vid_res = st.selectbox("Resolution", ["480p", "720p", "1080p"], index=1)
    with vc3:
      vid_ref_sec = st.number_input("Input Ref Video (sec)", min_value=0, max_value=30, value=0, step=1)

    bill_info = calculate_video_credits(vid_label, int(vid_dur), vid_res, int(vid_ref_sec))
    st.info(f"🧾 **Estimated Bill:** {bill_info['total_credits']} Credits (₹{bill_info['total_credits']}) | Billable Sec: {bill_info['billable_seconds']}s")

    if st.button("Generate Video 🚀", key="btn_kie_vid"):
      need = int(bill_info["total_credits"])
      if active_credits is not None and active_credits < need:
        st.error(f"❌ Need {need} Credits.")
      else:
        with st.spinner("Generating video..."):
          try:
            v_cfg = KIE_VIDEO_MODELS[vid_label]
            payload = {
                "prompt": vid_prompt,
                "duration": int(vid_dur),
                "resolution": vid_res,
            }
            vid_bytes = run_kie_task_and_download(v_cfg["id"], payload, max_wait=420)
            st.session_state.kie_vid_bytes = vid_bytes
            rem = deduct_credits(active_user, need)
            st.session_state.last_bill_banner = format_bill_summary(vid_label, need, rem)
            st.video(vid_bytes)
            st.download_button("📥 Download Video", data=vid_bytes, file_name="kie_video.mp4", mime="video/mp4")
          except Exception as e:
            st.error(f"Error: {e}")

# 3. fal.ai Image Studio
elif selected_tab == t["categories"][2]:
  st.subheader("🎨 fal.ai Image Studio")
  fal_prompt = st.text_area("Prompt", height=80, key="fal_prompt_box")
  fal_ratio = st.selectbox("Aspect Ratio", ["1:1", "16:9", "9:16", "4:3", "3:4"], key="fal_ratio_sel")
  if st.button("Generate fal Image 🚀", key="btn_fal_gen"):
    need = 8
    if active_credits is not None and active_credits < need:
      st.error(f"❌ Need {need} Credits.")
    else:
      with st.spinner("Generating via fal.ai..."):
        try:
          f_bytes = generate_fal_image_bytes(fal_prompt, fal_ratio)
          st.session_state.fal_img_bytes = f_bytes
          rem = deduct_credits(active_user, need)
          st.session_state.last_bill_banner = format_bill_summary("fal.ai Image", need, rem)
          st.image(f_bytes)
          st.download_button("📥 Download Image", data=f_bytes, file_name="fal_image.png", mime="image/png")
        except Exception as e:
          st.error(f"Error: {e}")

# 4. Replicate AI Studio
elif selected_tab == t["categories"][3]:
  st.subheader("🚀 Replicate AI Studio")
  rep_model = st.text_input("Replicate Model Slug", value="black-forest-labs/flux-schnell")
  rep_prompt = st.text_area("Prompt", height=80, key="rep_prompt_box")
  if st.button("Run Replicate 🚀", key="btn_rep_run"):
    need = 5
    if active_credits is not None and active_credits < need:
      st.error(f"❌ Need {need} Credits.")
    else:
      with st.spinner("Running Replicate model..."):
        try:
          kind, out_val = run_replicate_media(rep_model.strip(), {"prompt": rep_prompt})
          rem = deduct_credits(active_user, need)
          st.session_state.last_bill_banner = format_bill_summary("Replicate", need, rem)
          if kind == "media_bytes":
            st.session_state.rep_media_bytes = out_val
            st.image(out_val)
          else:
            st.session_state.rep_text_out = out_val
            st.write(out_val)
        except Exception as e:
          st.error(f"Error: {e}")

# 5. Bill & Models + ₹95/USD Margin Calculator
else:
  st.subheader("🧾 Rate Card & ₹95/USD Profit Calculator")
  st.dataframe(pd.DataFrame(RATE_CARD_ROWS), use_container_width=True)

  st.markdown("---")
  st.subheader("💹 Quick Profit Margin Calculator (1 Credit = ₹1)")
  p1, p2, p3 = st.columns(3)
  with p1:
    fx_val = st.number_input("USD to INR (₹)", min_value=50.0, max_value=200.0, value=float(st.session_state.usd_inr_custom), step=0.5)
    st.session_state.usd_inr_custom = float(fx_val)
  with p2:
    base_usd_cost = st.number_input("API Base Cost (USD)", min_value=0.0, max_value=100.0, value=0.04, step=0.01)
  with p3:
    sell_inr_val = st.number_input("Your Sell Price (₹ / Cr)", min_value=0.0, max_value=5000.0, value=8.0, step=0.5)

  bonus_on = st.checkbox("+10% Bonus Top-Up (~9.09% lower effective USD cost)", value=bool(st.session_state.kps_bonus_tier))
  st.session_state.kps_bonus_tier = bool(bonus_on)

  eff_usd = (base_usd_cost / BONUS_TIER_MULTIPLIER) if bonus_on else base_usd_cost
  cost_inr = eff_usd * fx_val
  profit_inr = sell_inr_val - cost_inr
  margin_pct = (profit_inr / sell_inr_val * 100.0) if sell_inr_val > 0 else 0.0

  m1, m2, m3 = st.columns(3)
  m1.metric("Effective Cost (₹)", f"₹{cost_inr:.2f}")
  m2.metric("Profit (₹)", f"₹{profit_inr:.2f}")
  m3.metric("Margin (%)", f"{margin_pct:.1f}%")
