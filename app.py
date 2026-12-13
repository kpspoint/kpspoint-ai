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
    page_title="KPSPOINT AI Studio", page_icon="🚀", layout="centered"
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

        .kps-header {
            display: flex;
            align-items: center;
            padding: 10px 0px;
            border-bottom: 1px solid #30363d;
            margin-bottom: 8px;
        }
        .kps-logo {
            font-size: 24px;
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
            div[data-testid="stPopover"] {
                bottom: 10px !important;
                right: 10px !important;
            }
            div[data-testid="stPopover"] > div > button {
                padding: 4px 10px !important;
                font-size: 16px !important;
            }
            .main .block-container {
                padding-bottom: 130px !important;
            }
        }
    </style>
""",
    unsafe_allow_html=True,
)

st.markdown(
    """
    <div class="kps-header">
        <span class="kps-logo">🚀 KPSPOINT AI Studio</span>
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
        admin_emails_raw or "contact@kpspoint.com,admin@kpspoint.com"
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
    "Nano Banana 2.1 (6 Cr / ₹6)": {"id": "nano-banana-2", "cost": 6},
    "GPT Image 2 Economy T2I (8 Cr / ₹8)": {
        "id": "gpt-image-2-text-to-image",
        "cost": 8,
    },
    "GPT Image 2 Economy I2I (8 Cr / ₹8)": {
        "id": "gpt-image-2-6/economy-image-to-image",
        "cost": 8,
    },
    "GPT Image 2.6 Sunburst T2I (7 Cr / ₹7)": {
        "id": "gpt-image-2-6/sunburst-text-to-image",
        "cost": 7,
    },
    "GPT Image 2 (1K) (10 Cr / ₹10)": {
        "id": "gpt-image-2-text-to-image",
        "cost": 10,
    },
}

KIE_VIDEO_MODELS = {
    "Kling 4.0 Flash (720p, 3–20s)": {
        "id": "kling-4.0/flash-keyframe-to-video",
        "base_credits": 14,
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
    "Wan 3.0 (5s with Audio) (110 Cr / ₹110)": {
        "id": "happywan/video-prime",
        "base_credits": 110,
        "base_sec": 5,
        "default_res": "720p",
    },
    "Kling 4.0 / Seedance 2.5 (5s) (115 Cr / ₹115)": {
        "id": "kling-4.0",
        "base_credits": 115,
        "base_sec": 5,
        "default_res": "1080p",
    },
}

LTX_PRO_RATES_INR = {
    "720p": 14,
    "1080p": 18,
}

LTX_PRO_MODELS = {
    "Text to Video": "ltx/2-5-pro-text-to-video",
    "Image to Video": "ltx/2-5-pro-image-to-video",
}

WAN3_RATES_INR = {
    "480p": 8,
    "720p": 13,
    "1080p": 21,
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
        "Feature & Model": "Image: Nano Banana 2.1",
        "Bill (Credits / INR)": "6 Credits (₹6) / image",
    },
    {
        "Feature & Model": "Image: GPT Image 2.6 Economy (T2I / I2I)",
        "Bill (Credits / INR)": "8 Credits (₹8) / image",
    },
    {
        "Feature & Model": "Image: GPT Image 2.6 Sunburst (T2I)",
        "Bill (Credits / INR)": "~7 Credits (₹7) / image (@ ₹95/$)",
    },
    {
        "Feature & Model": "Image: GPT Image 2 (1K)",
        "Bill (Credits / INR)": "10 Credits (₹10) / image",
    },
    {
        "Feature & Model": "Video: LTX 2.5 Pro (T2V / I2V)",
        "Bill (Credits / INR)": "720p: ₹14/sec | 1080p: ₹18/sec",
    },
    {
        "Feature & Model": "Video: Wan 3.0 Multimodal",
        "Bill (Credits / INR)": "480p: ₹8/sec | 720p: ₹13/sec | 1080p: ₹21/sec",
    },
    {
        "Feature & Model": "Music: Suno V6 (Full Song)",
        "Bill (Credits / INR)": "18 Credits (₹18) / song",
    },
]


def calculate_video_credits(
    preset_key: str,
    duration_sec: int,
    resolution: str,
    ref_video_sec: int = 0,
) -> dict:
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
  ref_cost = max(0, int(ref_video_sec)) * 6.0
  total_credits = max(1, math.ceil(gen_cost + ref_cost))

  return {
      "total_credits": total_credits,
      "gen_cost": round(gen_cost, 2),
      "ref_cost": round(ref_cost, 2),
      "billable_seconds": float(max(1, int(duration_sec))),
  }


def calculate_ltx_pro_credits(duration_sec: int, resolution: str) -> dict:
  dur = int(duration_sec)
  res = str(resolution).lower()
  rate_per_sec = LTX_PRO_RATES_INR.get(res, 14)
  total_inr = dur * rate_per_sec
  total_credits = int(round(total_inr))
  return {
      "duration": dur,
      "resolution": res,
      "rate_per_sec_inr": rate_per_sec,
      "total_inr": total_inr,
      "total_credits": total_credits,
  }


def build_ltx_pro_payload(
    mode: str,
    prompt: str,
    duration_sec: int,
    resolution: str,
    aspect_ratio: str = "16:9",
    fps: int = 24,
    image_url: str = "",
) -> dict:
  payload = {
      "prompt": prompt.strip(),
      "resolution": str(resolution).lower(),
      "duration": int(duration_sec),
      "fps": int(fps),
      "aspect_ratio": aspect_ratio,
  }
  if mode == "Image to Video" and image_url.strip():
    payload["image_url"] = image_url.strip()
  return payload


def calculate_wan3_credits(duration_sec: int, resolution: str) -> dict:
  dur = int(duration_sec)
  res = str(resolution).lower()
  rate_per_sec = WAN3_RATES_INR.get(res, 13)
  total_inr = dur * rate_per_sec
  total_credits = int(round(total_inr))
  return {
      "duration": dur,
      "resolution": res,
      "rate_per_sec_inr": rate_per_sec,
      "total_inr": total_inr,
      "total_credits": total_credits,
  }


def build_wan3_payload(
    prompt: str,
    duration_sec: int,
    resolution: str,
    mode: str = "Text to Video",
    ref_image_url: str = "",
    start_frame_url: str = "",
    end_frame_url: str = "",
    ref_video_url: str = "",
    audio_url: str = "",
) -> dict:
  payload = {
      "prompt": prompt.strip(),
      "duration": int(duration_sec),
      "resolution": str(resolution).lower(),
  }

  if mode == "Reference to Video" and ref_image_url.strip():
    payload["reference_image_url"] = ref_image_url.strip()
  elif mode == "Keyframe to Video":
    if start_frame_url.strip():
      payload["image_url"] = start_frame_url.strip()
    if end_frame_url.strip():
      payload["end_image_url"] = end_frame_url.strip()
  elif mode == "Image to Video" and start_frame_url.strip():
    payload["image_url"] = start_frame_url.strip()

  if ref_video_url.strip():
    payload["video_url"] = ref_video_url.strip()
  if audio_url.strip():
    payload["audio_url"] = audio_url.strip()

  return payload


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


def generate_gemini_text(contents, history: list | None = None) -> str:
  try:
    formatted_contents = []
    if history:
      for msg in history[-CHAT_MEMORY_MESSAGES:]:
        role = "model" if msg.get("role") == "assistant" else "user"
        text = msg.get("content", "")
        if text:
          formatted_contents.append(
              genai_types.Content(
                  role=role, parts=[genai_types.Part.from_text(text=text)]
              )
          )

    if isinstance(contents, list):
      formatted_contents.extend(contents)
    else:
      formatted_contents.append(
          genai_types.Content(
              role="user", parts=[genai_types.Part.from_text(text=contents)]
          )
      )

    response = genai_client.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents=formatted_contents,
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
  res.raise_for_status()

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
      raise RuntimeError("KIE Task Failed on server.")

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
  if not images:
    raise RuntimeError(f"No images returned in response: {result}")

  first_item = images[0]
  if isinstance(first_item, str):
    img_url = first_item
  elif isinstance(first_item, dict):
    img_url = first_item.get("url") or first_item.get("image_url")
  else:
    img_url = None

  if not img_url or not isinstance(img_url, str) or not img_url.startswith("http"):
    raise RuntimeError(f"Invalid image URL in response: {result}")

  image_response = requests.get(img_url, timeout=120)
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
    return [{"role": row["role"], "content": row["content"]} for row in rows]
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
    ("ltx_pro_vid_bytes", None),
    ("wan3_vid_bytes", None),
    ("kie_music_bytes", None),
    ("fal_img_bytes", None),
    ("rep_media_bytes", None),
    ("rep_text_out", None),
    ("last_bill_banner", ""),
    ("used_upi_utrs", []),
    ("local_upi_logs", []),
    ("selected_lang", "English"),
]:
  if key not in st.session_state:
    st.session_state[key] = default

# --- Sidebar UI with Language Selector ---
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
    credits = get_user_credits(user_email)
    st.success(f"{t['logged_in']} {user_email}")
    if credits is not None:
      st.metric(t["credits_metric"], credits)

    st.markdown("---")
    st.subheader("📎 Input & Media Options")

    uploaded_file = st.file_uploader(
        "📁 Upload Image, PDF or File", type=["png", "jpg", "jpeg", "pdf", "txt"]
    )

    enable_camera = st.checkbox("📸 Enable Camera")
    camera_pic = None
    if enable_camera:
      camera_pic = st.camera_input("Take a picture")

    audio_value = st.audio_input("🎙️ Record Voice Note")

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

      upi_link = f"upi://pay?pa={quote(upi_id_secret)}&pn={quote(upi_payee_name)}&am={upi_amount}&cu=INR&tr={tx_ref_code}"
      st.markdown(
          f"👉 <a href='{upi_link}' target='_blank' style='color: #4F8BF9; font-size: 16px; font-weight: bold;'>{t['pay_upi_app']}</a>",
          unsafe_allow_html=True,
      )

      st.markdown("---")
      utr_val = st.text_input(
          t["enter_utr"],
          placeholder="e.g. 612345678901",
          key="sb_upi_utr_input",
      )
      proof_file = st.file_uploader(
          "Upload Payment Screenshot (PNG / JPG)",
          type=["png", "jpg", "jpeg"],
          key="sb_upi_proof_file",
      )

      if st.button(t["claim_utr"], key="sb_btn_claim_utr"):
        if utr_val and proof_file:
          ok, msg = submit_utr_for_verification(
              email=user_email,
              amount_inr=upi_credits,
              utr=utr_val,
              tx_ref=tx_ref_code,
              proof_file=proof_file,
          )
          if ok:
            st.success(msg)
            st.rerun()
          else:
            st.error(msg)
        else:
          st.warning("ദയവായി UTR നമ്പറും പേയ്‌മെന്റ് സ്ക്രീൻഷോട്ടും നൽകുക.")
    else:
      paypal_usd = st.number_input(
          "Enter amount in USD (Min $2):",
          min_value=2.0,
          step=1.0,
          value=5.0,
      )
      paypal_credits = int(paypal_usd * 95)
      st.info(f"{t['you_will_get']} **{paypal_credits} Credits**")
      paypal_me_url = f"https://paypal.me/kpyard/{paypal_usd}"
      st.link_button(f"Pay ${paypal_usd} via PayPal 🌍", paypal_me_url)

    if st.button(t["sign_out"]):
      st.session_state.user_email = ""
      st.session_state.messages = []
      st.session_state.kie_chat_messages = []
      st.session_state.chat_loaded_for = ""
      st.rerun()

  st.markdown("---")
  with st.expander("🔒 Privacy Policy"):
    st.markdown(
        """
        **KPSPOINT AI Studio Privacy Policy**  
        1. **Data Collection:** We collect basic info like email and inputs strictly to provide AI services.  
        2. **Security:** Your API keys and data are handled with standard security measures.  
        3. **Third-Party Services:** We utilize external AI models (Fal.ai, Replicate, etc.) and payment gateways.  

        For queries and support, contact us:  
        📧 **Email:** contact@kpspoint.com  
        💬 **WhatsApp:** +91 8848703120
        """
    )

# --- Main App UI ---
current_user = st.session_state.user_email
t = TRANSLATIONS[st.session_state.selected_lang]

if not current_user:
  st.markdown(
      "<h1 style='text-align: center; color: #4F8BF9;'>🚀 Welcome to"
      " KPSPOINT AI Studio</h1>",
      unsafe_allow_html=True,
  )
  st.markdown(
      "<h3 style='text-align: center; color: gray;'>Please login from the"
      " sidebar to start.</h3>",
      unsafe_allow_html=True,
  )
  st.stop()

if st.session_state.chat_loaded_for != current_user:
  st.session_state.messages = load_chat_history(current_user)
  st.session_state.chat_loaded_for = current_user

credits = get_user_credits(current_user)
if credits <= 0:
  st.error("❌ You have 0 credits left! Please recharge from the sidebar.")
  st.stop()

ai_mode = st.radio("Choose Service Category:", t["categories"], horizontal=True)

st.markdown("---")
if st.session_state.last_bill_banner:
  st.success(st.session_state.last_bill_banner)

# ==================== CATEGORY 1: UNIFIED STUDIO ====================
if ai_mode == t["categories"][0]:
  col_title, col_clear = st.columns([4, 1])
  with col_title:
    st.markdown(
        f"### ⚡ KPSPOINT Unified Command Bar *(Memory: Last"
        f" {CHAT_MEMORY_MESSAGES} msgs)*"
    )
  with col_clear:
    if st.button("🧹 Clear Chat", key="clear_unified_chat"):
      clear_user_chat_history(current_user)
      st.session_state.messages = []
      st.rerun()

  for message in st.session_state.messages:
    with st.chat_message(message["role"]):
      st.markdown(message["content"])

  if "uploaded_file" in locals() and uploaded_file is not None:
    if st.button("Analyze Uploaded File 🚀"):
      with st.spinner("Analyzing file with AI..."):
        try:
          file_bytes = uploaded_file.getvalue()
          mime_type = uploaded_file.type

          if "image" in mime_type:
            img = Image.open(io.BytesIO(file_bytes))
            file_part = img
          else:
            file_part = genai_types.Part.from_bytes(
                data=file_bytes, mime_type=mime_type
            )

          reply_text = generate_gemini_text([
              file_part,
              (
                  "Analyze this uploaded file/document/image in detail and"
                  " explain its contents clearly in user's language."
              ),
          ])

          user_msg = f"📁 [Uploaded File: {uploaded_file.name}]"
          st.session_state.messages.append({"role": "user", "content": user_msg})
          st.session_state.messages.append(
              {"role": "assistant", "content": reply_text}
          )
          save_chat_message(current_user, "user", user_msg)
          save_chat_message(current_user, "assistant", reply_text)

          rem = deduct_credits(current_user, CHAT_CREDIT_COST)
          st.session_state.last_bill_banner = format_bill_summary(
              "File Analysis", CHAT_CREDIT_COST, rem
          )
          st.rerun()
        except Exception as e:
          st.error(f"Error processing file: {e}")

  if "camera_pic" in locals() and camera_pic is not None:
    if st.button("Analyze Camera Photo 📸"):
      with st.spinner("Analyzing photo..."):
        try:
          img = Image.open(camera_pic)
          reply_text = generate_gemini_text([
              img,
              (
                  "Analyze this camera photo and provide details in user's"
                  " language."
              ),
          ])

          user_msg = "📸 [Camera Photo Uploaded]"
          st.session_state.messages.append({"role": "user", "content": user_msg})
          st.session_state.messages.append(
              {"role": "assistant", "content": reply_text}
          )
          save_chat_message(current_user, "user", user_msg)
          save_chat_message(current_user, "assistant", reply_text)

          rem = deduct_credits(current_user, CHAT_CREDIT_COST)
          st.session_state.last_bill_banner = format_bill_summary(
              "Camera Analysis", CHAT_CREDIT_COST, rem
          )
          st.rerun()
        except Exception as e:
          st.error(f"Error processing photo: {e}")

  if "audio_value" in locals() and audio_value is not None:
    if st.button("Process Voice Note 🎙️"):
      with st.spinner("Processing voice..."):
        try:
          audio_bytes = audio_value.getvalue()
          audio_part = genai_types.Part.from_bytes(
              data=audio_bytes, mime_type="audio/wav"
          )
          reply_text = generate_gemini_text([
              audio_part,
              (
                  "Listen to this voice message, transcribe it, and reply"
                  " appropriately."
              ),
          ])

          user_msg = "🎙️ [Voice Note]"
          st.session_state.messages.append({"role": "user", "content": user_msg})
          st.session_state.messages.append(
              {"role": "assistant", "content": reply_text}
          )
          save_chat_message(current_user, "user", user_msg)
          save_chat_message(current_user, "assistant", reply_text)

          rem = deduct_credits(current_user, VOICE_TTS_CREDIT_COST)
          st.session_state.last_bill_banner = format_bill_summary(
              "Voice Chat", VOICE_TTS_CREDIT_COST, rem
          )
          st.rerun()
        except Exception as e:
          st.error(f"Error processing voice: {e}")

  unified_prompt = st.chat_input("Ask anything in any language...")
  if unified_prompt and unified_prompt.strip():
    raw_text = unified_prompt.strip()
    chat_cost = CHAT_CREDIT_COST
    if credits < chat_cost:
      st.error(f"❌ Need {chat_cost} Credits.")
    else:
      with st.spinner("⏳ AI is thinking..."):
        try:
          recent_history = list(
              st.session_state.messages[-CHAT_MEMORY_MESSAGES:]
          )
          reply_text = generate_gemini_text(raw_text, history=recent_history)

          st.session_state.messages.append(
              {"role": "user", "content": raw_text}
          )
          save_chat_message(current_user, "user", raw_text)

          st.session_state.messages.append(
              {"role": "assistant", "content": reply_text}
          )
          save_chat_message(current_user, "assistant", reply_text)

          rem = deduct_credits(current_user, chat_cost)
          st.session_state.last_bill_banner = format_bill_summary(
              "Unified Chat", chat_cost, rem
          )
          st.rerun()
        except Exception as e:
          st.error(f"Error: {e}")

# ==================== CATEGORY 2: KIE.AI STUDIO ====================
elif ai_mode == t["categories"][1]:
  st.markdown("### 🔥 KIE.ai All-in-One Studio")
  kie_tab = st.tabs(["💬 AI Chat", "🎨 Images", "🎬 Video", "🎵 Music"])

  # --- KIE Chat ---
  with kie_tab[0]:
    c_col1, c_col2 = st.columns([4, 1])
    with c_col1:
      c_model_label = st.selectbox(
          "Select Chat Model:", list(KIE_CHAT_MODELS.keys())
      )
    with c_col2:
      st.write("")
      st.write("")
      if st.button("🧹 Clear", key="clear_kie_chat"):
        st.session_state.kie_chat_messages = []
        st.rerun()

    c_cfg = KIE_CHAT_MODELS[c_model_label]

    for msg in st.session_state.kie_chat_messages:
      with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

    chat_q = st.text_area("Enter your prompt:", key="kie_chat_prompt")
    if st.button(f"Send ({c_cfg['cost']} Cr)"):
      if chat_q and chat_q.strip():
        if credits < c_cfg["cost"]:
          st.error(f"❌ Need {c_cfg['cost']} Credits.")
        else:
          with st.spinner("⏳ Thinking..."):
            try:
              kie_history = list(
                  st.session_state.kie_chat_messages[-CHAT_MEMORY_MESSAGES:]
              )
              ans = run_kie_chat(
                  c_cfg["id"], chat_q.strip(), history=kie_history
              )
              st.session_state.kie_chat_messages.append(
                  {"role": "user", "content": chat_q.strip()}
              )
              st.session_state.kie_chat_messages.append(
                  {"role": "assistant", "content": ans}
              )
              rem = deduct_credits(current_user, c_cfg["cost"])
              st.session_state.last_bill_banner = format_bill_summary(
                  c_model_label, c_cfg["cost"], rem
              )
              st.rerun()
            except Exception as e:
              st.error(f"Error: {e}")

  # --- KIE Images ---
  with kie_tab[1]:
    img_model_label = st.selectbox(
        "Select Image Model:", list(KIE_IMAGE_MODELS.keys())
    )
    img_cfg = KIE_IMAGE_MODELS[img_model_label]
    img_prompt = st.text_area("Image Prompt:")
    if st.button(f"Generate Image ({img_cfg['cost']} Cr)"):
      if img_prompt and img_prompt.strip():
        if credits < img_cfg["cost"]:
          st.error(f"❌ Need {img_cfg['cost']} Credits.")
        else:
          with st.spinner("⏳ Generating Image..."):
            try:
              img_bytes = run_kie_task_and_download(
                  img_cfg["id"], {"prompt": img_prompt.strip(), "aspect_ratio": "1:1"}
              )
              st.session_state.kie_img_bytes = img_bytes
              rem = deduct_credits(current_user, img_cfg["cost"])
              st.session_state.last_bill_banner = format_bill_summary(
                  img_model_label, img_cfg["cost"], rem
              )
              st.rerun()
            except Exception as e:
              st.error(f"Error generating image: {e}")
    if st.session_state.kie_img_bytes:
      st.image(st.session_state.kie_img_bytes)

  # --- KIE Video (Standard + LTX 2.5 Pro + Wan 3.0) ---
  with kie_tab[2]:
    vid_engine = st.selectbox(
        "Choose Video Studio:",
        [
            "🎬 Standard Models (Kling / Veo / Grok)",
            "🎥 LTX 2.5 Pro Video Generator",
            "✨ Wan 3.0 Multimodal Video Generator",
        ],
        key="kie_vid_engine_select",
    )

    st.markdown("---")

    # 1) Standard KIE Video Models
    if vid_engine == "🎬 Standard Models (Kling / Veo / Grok)":
      vid_preset = st.selectbox(
          "Select Video Model:", list(KIE_VIDEO_MODELS.keys())
      )
      vid_cfg = KIE_VIDEO_MODELS[vid_preset]
      vid_prompt = st.text_area("Video Prompt:", key="std_vid_prompt")
      vid_dur = st.selectbox(
          "Select Duration (Seconds):", [4, 5, 6, 8], index=0, key="std_vid_dur"
      )

      v_bill = calculate_video_credits(vid_preset, int(vid_dur), "720p")
      if st.button(f"Generate Video ({v_bill['total_credits']} Cr)", key="btn_std_vid"):
        if not vid_prompt or not vid_prompt.strip():
          st.warning("Please enter a video prompt.")
        elif credits < v_bill["total_credits"]:
          st.error(f"❌ Need {v_bill['total_credits']} Credits.")
        else:
          with st.spinner("⏳ Generating Video... (This may take a minute)"):
            try:
              vid_bytes = run_kie_task_and_download(
                  vid_cfg["id"],
                  {
                      "prompt": vid_prompt.strip(),
                      "duration": int(vid_dur),
                      "resolution": "720p",
                  },
                  max_wait=480,
              )
              st.session_state.kie_vid_bytes = vid_bytes
              rem = deduct_credits(current_user, v_bill["total_credits"])
              st.session_state.last_bill_banner = format_bill_summary(
                  f"{vid_preset} ({vid_dur}s)", v_bill["total_credits"], rem
              )
              st.rerun()
            except Exception as e:
              st.error(f"Error generating video: {e}")

      if st.session_state.kie_vid_bytes:
        st.video(st.session_state.kie_vid_bytes)

    # 2) LTX 2.5 Pro Video Generator
    elif vid_engine == "🎥 LTX 2.5 Pro Video Generator":
      st.subheader("LTX 2.5 Pro Video Generator")

      ltx_mode = st.selectbox(
          "Mode",
          ["Text to Video", "Image to Video"],
          key="ltx_pro_mode",
      )
      col_l1, col_l2 = st.columns(2)
      with col_l1:
        ltx_res = st.selectbox(
            "Resolution",
            ["720p", "1080p"],
            index=0,
            key="ltx_pro_res",
        )
        ltx_aspect = st.selectbox(
            "Aspect Ratio",
            ["16:9", "9:16", "1:1"],
            index=0,
            key="ltx_pro_aspect",
        )
      with col_l2:
        ltx_dur = st.selectbox(
            "Duration (sec)",
            [4, 5, 6, 8, 10],
            index=1,
            key="ltx_pro_dur",
        )
        ltx_fps = st.selectbox(
            "FPS",
            [24, 30],
            index=0,
            key="ltx_pro_fps",
        )

      ltx_prompt = st.text_area(
          "Video Prompt:",
          placeholder="Describe the scene, subject motion, and camera movement...",
          key="ltx_pro_prompt",
      )

      ltx_img_url = ""
      if ltx_mode == "Image to Video":
        ltx_img_url = st.text_input(
            "Source Image URL:",
            placeholder="https://example.com/image.jpg",
            key="ltx_pro_img_url",
        )

      ltx_bill = calculate_ltx_pro_credits(ltx_dur, ltx_res)
      st.info(
          f"Rate: ₹{ltx_bill['rate_per_sec_inr']}/sec × {ltx_bill['duration']}s ({ltx_bill['resolution']}) "
          f"= **₹{ltx_bill['total_inr']}** (**{ltx_bill['total_credits']} Credits**)"
      )

      if st.button(
          f"Generate LTX Video ({ltx_bill['total_credits']} Cr)",
          key="btn_ltx_pro_gen",
      ):
        if not ltx_prompt.strip():
          st.warning("ദയവായി ഒരു Video Prompt നൽകുക.")
        elif ltx_mode == "Image to Video" and not ltx_img_url.strip():
          st.warning("Image to Video മോഡലിന് ഒരു Source Image URL നൽകുക.")
        elif credits < ltx_bill["total_credits"]:
          st.error(f"❌ Need {ltx_bill['total_credits']} Credits.")
        else:
          model_id = LTX_PRO_MODELS[ltx_mode]
          ltx_payload = build_ltx_pro_payload(
              mode=ltx_mode,
              prompt=ltx_prompt,
              duration_sec=ltx_dur,
              resolution=ltx_res,
              aspect_ratio=ltx_aspect,
              fps=ltx_fps,
              image_url=ltx_img_url,
          )
          with st.spinner(f"Generating via {model_id}..."):
            try:
              vid_bytes = run_kie_task_and_download(
                  model_id,
                  ltx_payload,
                  max_wait=480,
              )
              if vid_bytes:
                st.session_state["ltx_pro_vid_bytes"] = vid_bytes
                rem = deduct_credits(current_user, ltx_bill["total_credits"])
                st.session_state.last_bill_banner = format_bill_summary(
                    f"LTX 2.5 Pro {ltx_mode} ({ltx_dur}s, {ltx_res})",
                    ltx_bill["total_credits"],
                    rem,
                )
                st.rerun()
              else:
                st.error("വീഡിയോ ഡൗൺലോഡ് ചെയ്യാനായില്ല; ക്രെഡിറ്റുകൾ കുറച്ചിട്ടില്ല.")
            except Exception as e:
              st.error(f"Error generating LTX video: {e}")

      if st.session_state.get("ltx_pro_vid_bytes"):
        st.video(st.session_state["ltx_pro_vid_bytes"])

    # 3) Wan 3.0 Multimodal Video Generator
    elif vid_engine == "✨ Wan 3.0 Multimodal Video Generator":
      st.subheader("Wan 3.0 Video Generator")

      wan_mode = st.selectbox(
          "Generation Mode",
          [
              "Text to Video",
              "Image to Video",
              "Reference to Video",
              "Keyframe to Video",
          ],
          key="wan3_mode",
      )
      col_w1, col_w2 = st.columns(2)
      with col_w1:
        wan_res = st.selectbox(
            "Resolution",
            ["480p", "720p", "1080p"],
            index=1,
            key="wan3_res",
        )
      with col_w2:
        wan_dur = st.selectbox(
            "Duration (seconds)",
            [4, 5, 6, 8],
            index=1,
            key="wan3_dur",
        )

      wan_prompt = st.text_area(
          "Video Prompt",
          placeholder="Describe motion, camera angle, lighting, and scene details...",
          key="wan3_prompt",
      )

      ref_img_url = ""
      start_img_url = ""
      end_img_url = ""
      ref_vid_url = ""
      aud_url = ""

      if wan_mode == "Reference to Video":
        ref_img_url = st.text_input("Reference Image URL", key="wan3_ref_img")
      elif wan_mode == "Image to Video":
        start_img_url = st.text_input("Input Image URL", key="wan3_i2v_img")
      elif wan_mode == "Keyframe to Video":
        col_k1, col_k2 = st.columns(2)
        with col_k1:
          start_img_url = st.text_input(
              "Start Keyframe Image URL", key="wan3_start_img"
          )
        with col_k2:
          end_img_url = st.text_input(
              "End Keyframe Image URL (Optional)", key="wan3_end_img"
          )

      with st.expander("Optional Multimodal Inputs (Video / Audio Reference)"):
        ref_vid_url = st.text_input(
            "Reference Video URL (Optional)", key="wan3_ref_vid"
        )
        aud_url = st.text_input(
            "Audio Guide URL (Optional)", key="wan3_aud_url"
        )

      wan_bill = calculate_wan3_credits(wan_dur, wan_res)
      st.info(
          f"Rate: ₹{wan_bill['rate_per_sec_inr']}/sec × {wan_bill['duration']}s ({wan_bill['resolution']}) "
          f"= **₹{wan_bill['total_inr']}** (**{wan_bill['total_credits']} Credits**)"
      )

      if st.button(
          f"Generate Wan 3.0 Video ({wan_bill['total_credits']} Cr)",
          key="btn_wan3_gen",
      ):
        if not wan_prompt.strip():
          st.warning("ദയവായി ഒരു Video Prompt നൽകുക.")
        elif credits < wan_bill["total_credits"]:
          st.error(f"❌ Need {wan_bill['total_credits']} Credits.")
        else:
          wan_payload = build_wan3_payload(
              prompt=wan_prompt,
              duration_sec=wan_dur,
              resolution=wan_res,
              mode=wan_mode,
              ref_image_url=ref_img_url,
              start_frame_url=start_img_url,
              end_frame_url=end_img_url,
              ref_video_url=ref_vid_url,
              audio_url=aud_url,
          )
          with st.spinner("Generating Wan 3.0 video via KIE.ai..."):
            try:
              vid_bytes = run_kie_task_and_download(
                  "wan/3-0-video",
                  wan_payload,
                  max_wait=480,
              )
              if vid_bytes:
                st.session_state["wan3_vid_bytes"] = vid_bytes
                rem = deduct_credits(current_user, wan_bill["total_credits"])
                st.session_state.last_bill_banner = format_bill_summary(
                    f"Wan 3.0 {wan_mode} ({wan_dur}s, {wan_res})",
                    wan_bill["total_credits"],
                    rem,
                )
                st.rerun()
              else:
                st.error("വീഡിയോ ഡൗൺലോഡ് ചെയ്യാനായില്ല; ക്രെഡിറ്റുകൾ കുറച്ചിട്ടില്ല.")
            except Exception as e:
              st.error(f"Error generating Wan 3.0 video: {e}")

      if st.session_state.get("wan3_vid_bytes"):
        st.video(st.session_state["wan3_vid_bytes"])

  # --- KIE Music ---
  with kie_tab[3]:
    m_prompt = st.text_area("Music Prompt:")
    if st.button("Generate Music (18 Cr)"):
      if m_prompt and m_prompt.strip():
        if credits < 18:
          st.error("❌ Need 18 Credits.")
        else:
          with st.spinner("⏳ Generating Music..."):
            try:
              aud_bytes = run_kie_task_and_download(
                  "suno-v6", {"prompt": m_prompt.strip()}, max_wait=300
              )
              st.session_state.kie_music_bytes = aud_bytes
              rem = deduct_credits(current_user, 18)
              st.session_state.last_bill_banner = format_bill_summary(
                  "Suno V6 Music", 18, rem
              )
              st.rerun()
            except Exception as e:
              st.error(f"Error generating music: {e}")
    if st.session_state.kie_music_bytes:
      st.audio(st.session_state.kie_music_bytes)

# ==================== CATEGORY 3: FAL.AI STUDIO ====================
elif ai_mode == t["categories"][2]:
  st.markdown("### 🎨 fal.ai Image Studio")
  fal_prompt = st.text_area("Prompt:", key="fal_in")
  if st.button("Generate Image (6 Cr)"):
    if fal_prompt and fal_prompt.strip():
      if credits < 6:
        st.error("❌ Need 6 Credits.")
      else:
        with st.spinner("⏳ Generating Image..."):
          try:
            img_b = generate_fal_image_bytes(fal_prompt.strip(), "1:1")
            st.session_state.fal_img_bytes = img_b
            rem = deduct_credits(current_user, 6)
            st.session_state.last_bill_banner = format_bill_summary(
                "fal.ai Image", 6, rem
            )
            st.rerun()
          except Exception as e:
            st.error(f"Error generating image: {e}")
  if st.session_state.fal_img_bytes:
    st.image(st.session_state.fal_img_bytes)

# ==================== CATEGORY 4: REPLICATE STUDIO ====================
elif ai_mode == t["categories"][3]:
  st.markdown("### 🚀 Replicate AI Studio")
  rep_prompt = st.text_area("Prompt:", key="rep_in")
  if st.button("Run Model (8 Cr)"):
    if rep_prompt and rep_prompt.strip():
      if credits < 8:
        st.error("❌ Need 8 Credits.")
      else:
        with st.spinner("⏳ Running Replicate model..."):
          try:
            kind, val = run_replicate_media(
                "black-forest-labs/flux-schnell",
                {"prompt": rep_prompt.strip(), "aspect_ratio": "1:1"},
            )
            rem = deduct_credits(current_user, 8)
            st.session_state.last_bill_banner = format_bill_summary(
                "Replicate FLUX Schnell", 8, rem
            )
            if kind == "media_bytes":
              st.session_state.rep_media_bytes = val
              st.session_state.rep_text_out = None
            else:
              st.session_state.rep_text_out = val
              st.session_state.rep_media_bytes = None
            st.rerun()
          except Exception as e:
            st.error(f"Error running Replicate: {e}")
  if st.session_state.rep_media_bytes:
    st.image(st.session_state.rep_media_bytes)
  elif st.session_state.rep_text_out:
    st.write(st.session_state.rep_text_out)

# ==================== CATEGORY 5: BILL & MODELS ====================
elif ai_mode == t["categories"][4]:
  st.markdown(
      "### 🧾 Rate Card & Models (1 Credit = ₹1 | Rate: ₹95 / USD)"
  )
  st.dataframe(pd.DataFrame(RATE_CARD_ROWS), use_container_width=True)
