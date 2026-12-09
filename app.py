import base64
import io
import json
import math
import os
import time
import urllib.parse
from google import genai as google_genai
from google.genai import types as genai_types
from gtts import gTTS
import qrcode
import replicate
import requests
import streamlit as st
from supabase import Client, create_client

# --- Page Configuration & Styling ---
st.set_page_config(
    page_title="KPSPOINT AI Studio", page_icon="🚀", layout="centered"
)

# --- Multi-Language Translations (Auto-Detect Mobile Language) ---
TRANSLATIONS = {
    "en": {
        "welcome_title": "🚀 Welcome to KPSPOINT AI Studio",
        "welcome_sub": "Please enter your email in the sidebar to start.",
        "login_header": "🔐 Login / Sign Up",
        "email_label": "Enter your email to start:",
        "login_btn": "Login 🚀",
        "invalid_email": "Please enter a valid email!",
        "logged_in": "Logged in:",
        "your_credits": "💰 Your Credits (1 Credit = ₹1)",
        "recharge_header": "💳 Recharge Credits",
        "select_payment": "Select Payment Method:",
        "sign_out": "Sign Out 🚪",
        "zero_credits": (
            "❌ You have 0 credits left! Please recharge from the sidebar to"
            " continue."
        ),
        "choose_service": "Choose Service Category:",
        "select_chat_model": "Select Chat AI Model:",
        "chat_placeholder": (
            "Ask anything, ask about PDF/Image, or use /kie, /fal, /rep..."
        ),
        "attach_popover": "📎 Attach PDF / Image / Voice",
        "generate_img_btn": "Generate Image / Layers 🖼️",
        "generate_vid_btn": "Generate Video 🎬",
        "generate_mus_btn": "Generate Music 🎶",
        "thinking": "⏳ AI is thinking...",
    },
    "ml": {
        "welcome_title": "🚀 KPSPOINT AI സ്റ്റുഡിയോയിലേക്ക് സ്വാഗതം",
        "welcome_sub": "തുടങ്ങുന്നതിനായി ഇടതുവശത്തെ സൈഡ്‌ബാറിൽ നിങ്ങളുടെ ഇമെയിൽ നൽകുക.",
        "login_header": "🔐 ലോഗിൻ / സൈൻ അപ്പ്",
        "email_label": "നിങ്ങളുടെ ഇമെയിൽ നൽകുക:",
        "login_btn": "ലോഗിൻ 🚀",
        "invalid_email": "ശരിയായ ഇമെയിൽ വിലാസം നൽകുക!",
        "logged_in": "ലോഗിൻ ചെയ്തു:",
        "your_credits": "💰 നിങ്ങളുടെ ക്രെഡിറ്റുകൾ (1 Credit = ₹1)",
        "recharge_header": "💳 ക്രെഡിറ്റ് റീചാർജ് ചെയ്യുക",
        "select_payment": "പേയ്‌മെന്റ് രീതി തിരഞ്ഞെടുക്കുക:",
        "sign_out": "സൈൻ ഔട്ട് 🚪",
        "zero_credits": (
            "❌ നിങ്ങളുടെ ക്രെഡിറ്റ് തീർന്നു! തുടരാൻ സൈഡ്‌ബാറിൽ നിന്ന് റീചാർജ്"
            " ചെയ്യുക."
        ),
        "choose_service": "സേവന വിഭാഗം തിരഞ്ഞെടുക്കുക:",
        "select_chat_model": "AI മോഡൽ തിരഞ്ഞെടുക്കുക:",
        "chat_placeholder": (
            "എന്തും ചോദിക്കുക, PDF/Image അയക്കുക, അല്ലെങ്കിൽ /kie, /fal"
            " ഉപയോഗിക്കുക..."
        ),
        "attach_popover": "📎 PDF / ഫോട്ടോ / വോയ്‌സ് അയക്കാൻ",
        "generate_img_btn": "ഇമേജ് / ലെയറുകൾ നിർമ്മിക്കുക 🖼️",
        "generate_vid_btn": "വീഡിയോ നിർമ്മിക്കുക 🎬",
        "generate_mus_btn": "സംഗീതം നിർമ്മിക്കുക 🎶",
        "thinking": "⏳ AI ചിന്തിക്കുന്നു...",
    },
    "ar": {
        "welcome_title": "🚀 مرحباً بكم في استوديو KPSPOINT AI",
        "welcome_sub": "يرجى إدخال بريدك الإلكتروني في القائمة الجانبية للبدء.",
        "login_header": "🔐 تسجيل الدخول / إنشاء حساب",
        "email_label": "أدخل بريدك الإلكتروني للبدء:",
        "login_btn": "تسجيل الدخول 🚀",
        "invalid_email": "يرجى إدخال بريد إلكتروني صحيح!",
        "logged_in": "تم تسجيل الدخول:",
        "your_credits": "💰 رصيدك (1 رصيد = ₹1)",
        "recharge_header": "💳 شحن الرصيد",
        "select_payment": "اختر طريقة الدفع:",
        "sign_out": "تسجيل الخروج 🚪",
        "zero_credits": (
            "❌ لقد نفد رصيدك! يرجى إعادة الشحن من القائمة الجانبية للمتابعة."
        ),
        "choose_service": "اختر فئة الخدمة:",
        "select_chat_model": "اختر نموذج الذكاء الاصطناعي:",
        "chat_placeholder": (
            "اسأل أي شيء، أرسل ملف PDF أو صورة، أو استخدم /kie, /fal..."
        ),
        "attach_popover": "📎 إرفاق PDF / صورة / صوت",
        "generate_img_btn": "إنشاء صورة / طبقات 🖼️",
        "generate_vid_btn": "إنشاء فيديو 🎬",
        "generate_mus_btn": "إنشاء موسيقى 🎶",
        "thinking": "⏳ الذكاء الاصطناعي يفكر...",
    },
}


def detect_browser_language() -> str:
  try:
    accept_lang = st.context.headers.get("Accept-Language", "").lower()
    if accept_lang.startswith("ar") or ",ar" in accept_lang:
      return "ar"
    if accept_lang.startswith("ml") or ",ml" in accept_lang:
      return "ml"
  except Exception:
    pass
  return "en"


if "ui_lang" not in st.session_state:
  st.session_state.ui_lang = detect_browser_language()


def t(key: str) -> str:
  lang_code = st.session_state.get("ui_lang", "en")
  return TRANSLATIONS.get(lang_code, TRANSLATIONS["en"]).get(
      key, TRANSLATIONS["en"].get(key, key)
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


def generate_upi_qr(
    upi_id: str, payee_name: str, amount: float = 0, note: str = "Credits"
):
  params = {
      "pa": upi_id,
      "pn": payee_name,
      "tn": note,
      "cu": "INR",
  }
  if amount > 0:
    params["am"] = f"{amount:.2f}"

  upi_url = f"upi://pay?{urllib.parse.urlencode(params)}"
  qr = qrcode.QRCode(version=1, box_size=10, border=3)
  qr.add_data(upi_url)
  qr.make(fit=True)
  img = qr.make_image(fill_color="black", back_color="white")

  buf = io.BytesIO()
  img.save(buf, format="PNG")
  return buf.getvalue(), upi_url


gemini_api_key = get_secret_value("GEMINI_API_KEY")
kie_api_key = (
    get_secret_value("KIE_API_KEY")
    or get_secret_value("KIA_API_KEY")
    or get_secret_value("KIE_KEY")
)
replicate_token = get_secret_value("REPLICATE_API_TOKEN")
fal_key = get_secret_value("FAL_KEY")
supabase_url = get_secret_value("SUPABASE_URL")
supabase_key = get_secret_value("SUPABASE_KEY")

missing_keys = [
    name
    for name, val in [
        ("GEMINI_API_KEY", gemini_api_key),
        ("KIE_API_KEY", kie_api_key),
        ("SUPABASE_URL", supabase_url),
        ("SUPABASE_KEY", supabase_key),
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

# --- Environment & Cached Clients Configuration ---
os.environ["GEMINI_API_KEY"] = gemini_api_key
if replicate_token:
  os.environ["REPLICATE_API_TOKEN"] = replicate_token
if fal_key:
  os.environ["FAL_KEY"] = fal_key


def detect_and_update_chat_language(user_text: str):
  txt = user_text.lower()
  if any(
      phrase in txt
      for phrase in [
          "malayalam parayu",
          "malayalathil parayu",
          "malayalamil parayu",
          "speak malayalam",
          "reply in malayalam",
          "in malayalam",
          "മലയാളം",
          "മലയാളത്തിൽ",
      ]
  ):
    st.session_state.chat_reply_lang = "Malayalam (മലയാളം ലിപിയിൽ മാത്രം)"
  elif any(
      phrase in txt
      for phrase in [
          "arabic parayu",
          "speak arabic",
          "reply in arabic",
          "in arabic",
          "عربي",
          "بالعربية",
      ]
  ):
    st.session_state.chat_reply_lang = "Arabic (باللغة العربية فقط)"
  elif any(
      phrase in txt
      for phrase in [
          "english parayu",
          "speak english",
          "reply in english",
          "in english",
          "ഇംഗ്ലീഷിൽ",
      ]
  ):
    st.session_state.chat_reply_lang = "English"
  elif any(
      phrase in txt
      for phrase in [
          "hindi parayu",
          "speak hindi",
          "reply in hindi",
          "in hindi",
          "हिंदी",
      ]
  ):
    st.session_state.chat_reply_lang = "Hindi (हिंदी)"
  elif any(
      phrase in txt
      for phrase in [
          "tamil parayu",
          "speak tamil",
          "reply in tamil",
          "in tamil",
          "தமிழ்",
      ]
  ):
    st.session_state.chat_reply_lang = "Tamil (தமிழ்)"


def get_dynamic_system_instruction() -> str:
  locked_lang = st.session_state.get("chat_reply_lang", "Auto")
  if locked_lang != "Auto":
    return f"""
You are the AI assistant for KPSPOINT AI Studio.
CRITICAL LANGUAGE RULE:
The user has explicitly locked the conversation language to: {locked_lang}.
- You MUST reply STRICTLY in {locked_lang} for EVERY message, even if the user writes in Manglish or English letters!
- If the locked language is Malayalam, ALWAYS write your response in proper Malayalam script (മലയാളം ലിപിയിൽ), NOT in Manglish/English letters.
- Continue replying ONLY in {locked_lang} until the user explicitly asks to switch to another language.
- Be helpful, precise, and polite.
"""
  return """
You are the AI assistant for KPSPOINT AI Studio.
Rules:
1. If the user writes in Malayalam script, reply in Malayalam script. If the user writes in Arabic, reply in Arabic. If the user asks to speak in a specific language (e.g., "malayalam parayu"), immediately switch to that language in its native script and continue in that language until asked to change.
2. Otherwise, reply in the same language as the user.
3. Be helpful, precise, and polite.
"""


# --- Pricing & Model Catalog (1 Credit = ₹1) ---
VOICE_TTS_CREDIT_COST = 2

KIE_CHAT_MODELS = {
    "Gemini 4 Neon (Chat: 1 Cr | PDF/Img: 3 Cr)": {
        "id": "gemini-4-neon",
        "base_cost": 1,
        "media_cost": 3,
    },
    "GPT-6-2 Astra Pro (3 Cr / ₹3)": {
        "id": "gpt-6-2-astra",
        "base_cost": 3,
        "media_cost": 4,
    },
    "Gemini 4 Hydrogen (1 Cr / ₹1)": {
        "id": "gemini-4-hydrogen",
        "base_cost": 1,
        "media_cost": 2,
    },
}

KIE_IMAGE_MODELS = {
    "Seedream 5 Flash Text-to-Image (3 Cr / ₹3)": {
        "id": "seedream/5-flash-text-to-image",
        "mode": "text_to_image",
        "res_prices": {"1K": 3, "1.5K": 3, "2K": 3},
        "input_cost": 0,
        "supports_layers": False,
        "requires_input": False,
    },
    "Seedream 5 Flash Image-to-Image (3 Cr / ₹3)": {
        "id": "seedream/5-flash-image-to-image",
        "mode": "image_to_image",
        "res_prices": {"1K": 3, "1.5K": 3, "2K": 3},
        "input_cost": 0,
        "supports_layers": False,
        "requires_input": True,
    },
    "Seedream 5 Flash Layer Decomposition (3 Cr / layer)": {
        "id": "seedream/5-flash-layer-decomposition",
        "mode": "layer_decomposition",
        "res_prices": {"1K": 3, "1.5K": 3, "2K": 3},
        "input_cost": 0,
        "supports_layers": True,
        "requires_input": True,
    },
    "Seedream 5.5 Image-to-Image (1K: 3 Cr | 2K: 5 Cr | 3K: 10 Cr + 1 Cr/input)": {
        "id": "seedream/5-5-image-to-image",
        "mode": "image_to_image",
        "res_prices": {"1K": 3, "1.5K": 3, "2K": 5, "3K": 10},
        "input_cost": 1,
        "supports_layers": False,
        "requires_input": True,
    },
    "Seedream 5.5 Layer Decomposition (1K: 3 Cr/lyr | 2K: 5 Cr/lyr + 1 Cr input)": {
        "id": "seedream/5-5-layer-decomposition",
        "mode": "layer_decomposition",
        "res_prices": {"1K": 3, "1.5K": 3, "2K": 5},
        "input_cost": 1,
        "supports_layers": True,
        "requires_input": True,
    },
    "Seedream 5.5 Text-to-Image (5 Cr / ₹5)": {
        "id": "seedream-5.5",
        "mode": "text_to_image",
        "res_prices": {"1K": 5, "2K": 5},
        "input_cost": 0,
        "supports_layers": False,
        "requires_input": False,
    },
    "Nano Banana 2.1 (6 Cr / ₹6)": {
        "id": "nano-banana-2.1",
        "mode": "text_to_image",
        "res_prices": {"1K": 6, "2K": 6},
        "input_cost": 0,
        "supports_layers": False,
        "requires_input": False,
    },
}

# ✅ FIXED KIE VIDEO MODELS (Correct IDs, Endpoints, and Supported Durations)
KIE_VIDEO_MODELS = {
    "LTX 2.5 Fast (720p - 6s) (40 Cr / ₹40)": {
        "api_type": "standard",
        "t2v_id": "ltx/2-5-fast-text-to-video",
        "i2v_id": "ltx/2-5-fast-image-to-video",
        "base_credits": 40,
        "base_sec": 6,
        "min_sec": 6,
        "max_sec": 20,
        "step_sec": 2,
        "default_res": "720p",
    },
    "LTX 2.5 Pro (720p - 6s) (50 Cr / ₹50)": {
        "api_type": "standard",
        "t2v_id": "ltx/2-5-pro-text-to-video",
        "i2v_id": "ltx/2-5-pro-image-to-video",
        "base_credits": 50,
        "base_sec": 6,
        "min_sec": 6,
        "max_sec": 20,
        "step_sec": 2,
        "default_res": "720p",
    },
    "LTX 2.5 Fast (1080p - 6s) (55 Cr / ₹55)": {
        "api_type": "standard",
        "t2v_id": "ltx/2-5-fast-text-to-video",
        "i2v_id": "ltx/2-5-fast-image-to-video",
        "base_credits": 55,
        "base_sec": 6,
        "min_sec": 6,
        "max_sec": 20,
        "step_sec": 2,
        "default_res": "1080p",
    },
    "LTX 2.5 Pro (1080p - 6s) (75 Cr / ₹75)": {
        "api_type": "standard",
        "t2v_id": "ltx/2-5-pro-text-to-video",
        "i2v_id": "ltx/2-5-pro-image-to-video",
        "base_credits": 75,
        "base_sec": 6,
        "min_sec": 6,
        "max_sec": 20,
        "step_sec": 2,
        "default_res": "1080p",
    },
    "Google Veo 3.1 (Standard - 5s) (65 Cr / ₹65)": {
        "api_type": "veo",
        "t2v_id": "veo3_fast",
        "i2v_id": "veo3_fast",
        "base_credits": 65,
        "base_sec": 5,
        "min_sec": 5,
        "max_sec": 8,
        "step_sec": 1,
        "default_res": "720p",
    },
    "Seedance 2.5 / Kling (5s) (115 Cr / ₹115)": {
        "api_type": "standard",
        "t2v_id": "bytedance/seedance-2-5-text-to-video",
        "i2v_id": "bytedance/seedance-2-5-image-to-video",
        "base_credits": 115,
        "base_sec": 5,
        "min_sec": 5,
        "max_sec": 10,
        "step_sec": 5,
        "default_res": "1080p",
    },
    "LongCat Avatar 1.6 (480p - 5s) (25 Cr / ₹25)": {
        "api_type": "avatar",
        "t2v_id": "longcat/avatar-1-6",
        "i2v_id": "longcat/avatar-1-6",
        "base_credits": 25,
        "base_sec": 5,
        "min_sec": 5,
        "max_sec": 15,
        "step_sec": 5,
        "default_res": "480p",
    },
    "LongCat Avatar 1.6 (720p - 5s) (45 Cr / ₹45)": {
        "api_type": "avatar",
        "t2v_id": "longcat/avatar-1-6",
        "i2v_id": "longcat/avatar-1-6",
        "base_credits": 45,
        "base_sec": 5,
        "min_sec": 5,
        "max_sec": 15,
        "step_sec": 5,
        "default_res": "720p",
    },
}

KIE_MUSIC_MODELS = {
    "Suno V6 (Full Song) (18 Cr / ₹18)": {"id": "suno-v6", "cost": 18},
}

RES_FACTORS = {
    "480p": 0.70,
    "720p": 1.0,
    "1080p": 1.40,
}

RATE_CARD_ROWS = [
    {
        "Feature & Model": "Chat: Gemini 4 Neon (Standard)",
        "Bill (Credits / INR)": "1 Credit (₹1) / message",
    },
    {
        "Feature & Model": "Chat: Gemini 4 Neon (PDF / Image / Long Pro)",
        "Bill (Credits / INR)": "3 Credits (₹3) / message",
    },
    {
        "Feature & Model": "Chat: GPT-6-2 Astra (Pro / Advanced)",
        "Bill (Credits / INR)": "3 Credits (₹3) / message",
    },
    {
        "Feature & Model": "Voice: Gemini TTS Reply",
        "Bill (Credits / INR)": "2 Credits (₹2) / request",
    },
    {
        "Feature & Model": "Image: Seedream 5 Flash (Text / Image-to-Image)",
        "Bill (Credits / INR)": "3 Credits (₹3) / image",
    },
    {
        "Feature & Model": "Image: Seedream 5 Flash Layer Decomposition (1K/2K)",
        "Bill (Credits / INR)": "3 Credits (₹3) / layer (incl. base)",
    },
    {
        "Feature & Model": "Image: Seedream 5.5 Image-to-Image (1K / 2K / 3K)",
        "Bill (Credits / INR)": "3 Cr / 5 Cr / 10 Cr (+1 Cr / input image)",
    },
    {
        "Feature & Model": "Image: Seedream 5.5 Layer Decomposition (1K / 2K)",
        "Bill (Credits / INR)": "3 Cr/layer (1K) | 5 Cr/layer (2K) + 1 Cr input",
    },
    {
        "Feature & Model": "Image: Nano Banana 2.1",
        "Bill (Credits / INR)": "6 Credits (₹6) / image",
    },
    {
        "Feature & Model": "Video: LongCat Avatar 1.6 (480p - 5s)",
        "Bill (Credits / INR)": "25 Credits (₹25) / video",
    },
    {
        "Feature & Model": "Video: LTX 2.5 Fast (720p - 6s)",
        "Bill (Credits / INR)": "40 Credits (₹40) / video",
    },
    {
        "Feature & Model": "Video: LongCat Avatar 1.6 (720p - 5s)",
        "Bill (Credits / INR)": "45 Credits (₹45) / video",
    },
    {
        "Feature & Model": "Video: LTX 2.5 Pro (720p - 6s)",
        "Bill (Credits / INR)": "50 Credits (₹50) / video",
    },
    {
        "Feature & Model": "Video: LTX 2.5 Fast (1080p - 6s)",
        "Bill (Credits / INR)": "55 Credits (₹55) / video",
    },
    {
        "Feature & Model": "Video: Google Veo 3.1 (Standard - 5s)",
        "Bill (Credits / INR)": "65 Credits (₹65) / video",
    },
    {
        "Feature & Model": "Video: LTX 2.5 Pro (1080p - 6s)",
        "Bill (Credits / INR)": "75 Credits (₹75) / video",
    },
    {
        "Feature & Model": "Video: Seedance 2.5 / Kling (5s)",
        "Bill (Credits / INR)": "115 Credits (₹115) / video",
    },
    {
        "Feature & Model": "Music: Suno V6 (Full Song)",
        "Bill (Credits / INR)": "18 Credits (₹18) / song",
    },
]


def calculate_image_credits(
    model_key: str,
    resolution: str,
    num_inputs: int = 0,
    num_layers: int = 1,
) -> int:
  cfg = KIE_IMAGE_MODELS[model_key]
  unit_price = cfg["res_prices"].get(
      resolution, list(cfg["res_prices"].values())[0]
  )
  input_total = max(0, int(num_inputs)) * cfg["input_cost"]
  if cfg["supports_layers"]:
    return (max(2, int(num_layers)) * unit_price) + input_total
  return unit_price + input_total


def calculate_video_credits(
    preset_key: str,
    duration_sec: int,
    resolution: str,
    ref_video_sec: int = 0,
) -> dict:
  cfg = KIE_VIDEO_MODELS[preset_key]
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
        f" | **Remaining:** {remaining_credits} Credits (₹{remaining_credits})"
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


def build_chat_history_messages(
    current_prompt: str, sys_prompt: str
) -> list[dict]:
  msgs = [{"role": "system", "content": sys_prompt}]
  recent = st.session_state.get("messages", [])[-10:]
  for m in recent:
    role = m.get("role")
    content = str(m.get("content", "")).strip()
    if (
        role in ["user", "assistant"]
        and content
        and not content.startswith("[UPI PAYMENT")
    ):
      msgs.append({"role": role, "content": content})
  if not msgs or msgs[-1]["content"] != current_prompt:
    msgs.append({"role": "user", "content": current_prompt})
  return msgs


def run_kie_chat(model_id: str, prompt_text: str) -> str:
  clean_kie_key = kie_api_key.strip()
  if not clean_kie_key:
    raise ValueError("KIE_API_KEY is empty in Streamlit Secrets!")

  sys_prompt = get_dynamic_system_instruction()
  history_msgs = build_chat_history_messages(prompt_text, sys_prompt)

  headers = {
      "Authorization": f"Bearer {clean_kie_key}",
      "Content-Type": "application/json",
  }
  payload = {
      "model": model_id,
      "messages": history_msgs,
  }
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


def generate_gemini_text(contents, model_name: str = "gemini-4-neon") -> str:
  sys_prompt = get_dynamic_system_instruction()
  try:
    if isinstance(contents, str):
      return run_kie_chat(model_name, contents)
    response = genai_client.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents=contents,
        config=genai_types.GenerateContentConfig(
            system_instruction=sys_prompt
        ),
    )
    return getattr(response, "text", "") or ""
  except Exception:
    response = genai_client.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents=contents,
        config=genai_types.GenerateContentConfig(
            system_instruction=sys_prompt
        ),
    )
    return getattr(response, "text", "") or ""


def _extract_all_media_urls(obj) -> list[str]:
  urls = []
  if isinstance(obj, str) and obj.startswith("http"):
    urls.append(obj)
  elif isinstance(obj, dict):
    for key in ["url", "video_url", "image_url", "audio_url"]:
      val = obj.get(key)
      if isinstance(val, str) and val.startswith("http"):
        urls.append(val)
    for key in ["resultUrls", "images", "videos", "audios", "layers", "output"]:
      val = obj.get(key)
      if isinstance(val, list):
        for item in val:
          urls.extend(_extract_all_media_urls(item))
  elif isinstance(obj, list):
    for item in obj:
      urls.extend(_extract_all_media_urls(item))
  seen = set()
  unique_urls = []
  for u in urls:
    if u not in seen:
      seen.add(u)
      unique_urls.append(u)
  return unique_urls


def _extract_media_url(obj) -> str | None:
  urls = _extract_all_media_urls(obj)
  return urls[0] if urls else None


def run_kie_task_and_download_all(
    model_id: str, input_payload: dict, max_wait: int = 300
) -> list[bytes]:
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
        " Streamlit Secrets and make sure 'Allow any IP' is enabled on KIE.ai."
    )
  if res.status_code != 200:
    raise RuntimeError(f"KIE API Error ({res.status_code}): {res.text}")

  res_json = res.json()
  if res_json.get("code") not in [200, 0, None] and "data" not in res_json:
    raise RuntimeError(
        f"KIE Task Rejected (Code {res_json.get('code')}):"
        f" {res_json.get('msg') or res_json}"
    )

  data_obj = res_json.get("data") or res_json
  task_id = data_obj.get("taskId") or data_obj.get("id")
  if not task_id:
    raise RuntimeError(f"No Task ID returned from KIE: {res_json}")

  status_url = f"https://api.kie.ai/api/v1/jobs/recordInfo?taskId={task_id}"
  start_time = time.time()
  media_urls = []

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
      media_urls = _extract_all_media_urls(result_raw)
      if media_urls:
        break

    elif state in ["fail", "failed", "error"]:
      fail_msg = (
          poll_data.get("failMsg")
          or poll_data.get("error")
          or "Task failed on KIE server."
      )
      raise RuntimeError(
          f"KIE Generation Failed (No credits charged): {fail_msg}"
      )

  if not media_urls:
    raise TimeoutError("KIE task timed out. Please check KIE dashboard.")

  downloaded = []
  for url in media_urls:
    file_resp = requests.get(url, timeout=120)
    file_resp.raise_for_status()
    downloaded.append(file_resp.content)
  return downloaded


def run_kie_task_and_download(
    model_id: str, input_payload: dict, max_wait: int = 300
) -> bytes:
  files = run_kie_task_and_download_all(
      model_id, input_payload, max_wait=max_wait
  )
  return files[0]


# ✅ Dedicated Function for Google Veo 3.1 on KIE.ai
def run_kie_veo_and_download(
    model_id: str,
    prompt_text: str,
    aspect_ratio: str = "16:9",
    image_data_uri: str | None = None,
    max_wait: int = 360,
) -> bytes:
  clean_kie_key = kie_api_key.strip()
  if not clean_kie_key:
    raise ValueError("KIE_API_KEY is empty in Streamlit Secrets!")

  headers = {
      "Authorization": f"Bearer {clean_kie_key}",
      "Content-Type": "application/json",
  }

  veo_url = "https://api.kie.ai/api/v1/veo/generate"
  payload = {
      "prompt": prompt_text,
      "model": model_id,
      "aspectRatio": aspect_ratio,
  }
  if image_data_uri:
    payload["imageUrls"] = [image_data_uri]

  res = requests.post(veo_url, json=payload, headers=headers, timeout=30)
  if res.status_code != 200:
    raise RuntimeError(f"KIE Veo Error ({res.status_code}): {res.text}")

  res_json = res.json()
  if res_json.get("code") not in [200, 0, None] and "data" not in res_json:
    raise RuntimeError(
        f"KIE Veo Rejected (Code {res_json.get('code')}):"
        f" {res_json.get('msg') or res_json}"
    )

  data_obj = res_json.get("data") or res_json
  task_id = data_obj.get("taskId") or data_obj.get("id")
  if not task_id:
    raise RuntimeError(f"No Task ID returned from KIE Veo: {res_json}")

  status_url = f"https://api.kie.ai/api/v1/veo/record-info?taskId={task_id}"
  start_time = time.time()
  video_url = None

  while time.time() - start_time < max_wait:
    time.sleep(5)
    poll_res = requests.get(status_url, headers=headers, timeout=20)
    if poll_res.status_code != 200:
      continue

    poll_data = poll_res.json().get("data") or {}
    flag = poll_data.get("successFlag")

    if flag == 1:
      resp_obj = poll_data.get("response") or {}
      urls = resp_obj.get("resultUrls") or _extract_all_media_urls(poll_data)
      if urls:
        video_url = urls[0]
        break
    elif flag in [2, 3]:
      err_msg = poll_data.get("errorMessage") or "Veo generation failed."
      raise RuntimeError(f"KIE Veo Failed: {err_msg}")

  if not video_url:
    raise TimeoutError("KIE Veo task timed out. Please check KIE dashboard.")

  vid_resp = requests.get(video_url, timeout=120)
  vid_resp.raise_for_status()
  return vid_resp.content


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
    raise ValueError(
        "FAL_KEY is missing. Add FAL_KEY in Streamlit Settings -> Secrets."
    )

  endpoint = "https://fal.run/fal-ai/nano-banana-2"
  headers = {
      "Authorization": f"Key {fal_key}",
      "Content-Type": "application/json",
  }
  payload = {
      "prompt": prompt_text,
      "aspect_ratio": aspect_ratio,
      "num_images": 1,
      "output_format": "png",
      "resolution": "1K",
  }

  response = requests.post(
      endpoint, json=payload, headers=headers, timeout=300
  )
  if response.status_code == 401:
    raise RuntimeError(
        "Fal API authentication failed. Check FAL_KEY in Streamlit Secrets."
    )
  if response.status_code == 403:
    raise RuntimeError(
        "Fal rejected the request (403). Check your fal account credits, budget,"
        " or account status."
    )
  response.raise_for_status()

  result = response.json()
  images = result.get("images") or []
  if not images or not isinstance(images[0], dict) or not images[0].get("url"):
    raise RuntimeError(f"Fal returned no image URL. Response: {result}")

  image_response = requests.get(images[0]["url"], timeout=120)
  image_response.raise_for_status()
  return image_response.content


def run_replicate_media(model_slug: str, input_dict: dict):
  if not replicate_token:
    raise ValueError(
        "REPLICATE_API_TOKEN is missing. Add it in Streamlit Settings ->"
        " Secrets."
    )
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
  except Exception as e:
    st.error(f"Database Error: {e}")
    return None


def deduct_credits(email, amount):
  current_credits = get_user_credits(email)
  if current_credits is None:
    return 0
  new_credits = max(0, int(current_credits - int(amount)))
  supabase.table("subscriptions").update({"credits": new_credits}).eq(
      "email", email
  ).execute()
  return new_credits


def save_chat_message(email, role, content):
  if not email or not content:
    return
  try:
    supabase.table("chat_history").insert(
        {"email": email, "role": role, "content": content}
    ).execute()
  except Exception:
    pass


def load_chat_history(email):
  if not email:
    return []
  try:
    res = (
        supabase.table("chat_history")
        .select("role, content")
        .eq("email", email)
        .order("id", desc=False)
        .limit(40)
        .execute()
    )
    return [
        {
            "role": row["role"],
            "content": row["content"],
            "image": None,
            "audio": None,
            "autoplay": False,
        }
        for row in (res.data or [])
    ]
  except Exception:
    return []


# --- Session State Initialization ---
for key, default in [
    ("user_email", ""),
    ("chat_counter", 0),
    ("messages", []),
    ("chat_loaded_for", ""),
    ("chat_reply_lang", "Auto"),
    ("kie_img_bytes", None),
    ("kie_img_list", []),
    ("kie_vid_bytes", None),
    ("kie_music_bytes", None),
    ("fal_img_bytes", None),
    ("rep_media_bytes", None),
    ("rep_text_out", None),
    ("last_bill_banner", ""),
]:
  if key not in st.session_state:
    st.session_state[key] = default

# --- Check Payment Return from Cashfree ---
query_params = st.query_params
if "order_id" in query_params and "email" in query_params:
  return_order_id = query_params["order_id"]
  return_email = query_params["email"]

  try:
    app_id = get_secret_value("CASHFREE_APP_ID")
    secret_key = get_secret_value("CASHFREE_SECRET_KEY")
    if app_id and secret_key:
      url_cf_verify = f"https://api.cashfree.com/pg/orders/{return_order_id}"
      headers = {
          "accept": "application/json",
          "x-client-id": app_id,
          "x-client-secret": secret_key,
          "x-api-version": "2023-08-01",
      }

      response = requests.get(url_cf_verify, headers=headers, timeout=30)
      if response.status_code == 200:
        order_data = response.json()
        if order_data.get("order_status") == "PAID":
          st.session_state.user_email = return_email
          raw_amount = order_data.get("order_amount", 100)
          paid_amount = float(raw_amount) if raw_amount else 100.0
          added_credits = int(paid_amount)

          current_credits = get_user_credits(return_email)
          if current_credits is not None:
            new_credits = int(current_credits) + added_credits
            supabase.table("subscriptions").update({"credits": new_credits}).eq(
                "email", return_email
            ).execute()
            st.success(
                f"🎉 Payment Successful! {added_credits} Credits added to your"
                " account."
            )
            st.query_params.clear()
            st.rerun()
  except Exception as e:
    st.error(f"Payment verification error: {e}")


# --- Sidebar UI ---
with st.sidebar:
  lang_options = {"en": "🌐 English", "ml": "🌐 മലയാളം", "ar": "🌐 العربية"}
  chosen_lang = st.selectbox(
      "Language / ഭാഷ / اللغة:",
      options=list(lang_options.keys()),
      format_func=lambda x: lang_options[x],
      index=list(lang_options.keys()).index(st.session_state.ui_lang),
      key="sidebar_lang_selector",
  )
  if chosen_lang != st.session_state.ui_lang:
    st.session_state.ui_lang = chosen_lang
    st.rerun()

  st.subheader(t("login_header"))
  with st.form("login_form"):
    email_input = st.text_input(
        t("email_label"), value=st.session_state.user_email
    )
    login_submitted = st.form_submit_button(t("login_btn"))

    if login_submitted:
      cleaned_email = email_input.strip().lower()
      if cleaned_email and "@" in cleaned_email:
        st.session_state.user_email = cleaned_email
        st.session_state.chat_loaded_for = ""
        st.rerun()
      else:
        st.warning(t("invalid_email"))

  if st.session_state.user_email:
    user_email = st.session_state.user_email
    credits = get_user_credits(user_email)
    st.success(f"{t('logged_in')} {user_email}")
    if credits is not None:
      st.metric(t("your_credits"), credits)

    st.markdown("---")
    st.subheader(t("recharge_header"))

    payment_gateway = st.radio(
        t("select_payment"),
        [
            "Direct UPI (QR & ID)",
            "Cashfree (INR)",
            "PayPal (USD/Global)",
        ],
    )

    if payment_gateway == "Direct UPI (QR & ID)":
      MY_UPI_ID = "Kalathingalpalliyali@federal"
      PAYEE_NAME = "KPSPOINT AI Studio"

      st.write("**Rate:** ₹1 = 1 Credit (Minimum ₹50)")
      upi_amount = st.number_input(
          "Enter amount in INR (Min ₹50):",
          min_value=50.0,
          step=10.0,
          value=100.0,
          key="direct_upi_amount",
      )
      st.info(f"🎁 You will get: **{int(upi_amount)} Credits**")

      qr_img, upi_link = generate_upi_qr(
          MY_UPI_ID,
          PAYEE_NAME,
          amount=upi_amount,
          note=f"Credits-{user_email}",
      )
      st.image(qr_img, caption=f"Scan & Pay ₹{int(upi_amount)}", width=210)

      st.write("**UPI ID (Tap icon to copy):**")
      st.code(MY_UPI_ID, language=None)

      st.link_button(
          f"📱 Pay ₹{int(upi_amount)} via UPI App",
          upi_link,
          use_container_width=True,
      )

      with st.form("upi_utr_form"):
        utr_num = st.text_input(
            "After payment, enter 12-digit UTR / Ref No:",
            placeholder="e.g., 434512345678",
        )
        utr_sub = st.form_submit_button("Submit Payment Proof ✅")
        if utr_sub:
          if len(utr_num.strip()) >= 6:
            save_chat_message(
                user_email,
                "user",
                (
                    f"[UPI PAYMENT REQUEST] Amount: ₹{int(upi_amount)} |"
                    f" Credits: {int(upi_amount)} | UTR: {utr_num.strip()}"
                ),
            )
            st.success(
                "✅ Request submitted! Credits will be added shortly after"
                " verification."
            )
          else:
            st.warning("Please enter a valid UTR / Transaction ID!")

    elif payment_gateway == "Cashfree (INR)":
      st.write(
          "**Rate:** ₹1 = 1 Credit (Minimum ₹100)\n*Supports UPI, Cards, Net"
          " Banking*"
      )
      custom_amount = st.number_input(
          "Enter amount in INR (Min ₹100):",
          min_value=100.0,
          step=10.0,
          value=100.0,
      )
      calculated_credits = int(custom_amount)
      st.info(f"🎁 You will get: **{calculated_credits} Credits**")

      if st.button(f"Pay ₹{custom_amount} via Cashfree 🚀"):
        try:
          app_id = get_secret_value("CASHFREE_APP_ID")
          secret_key = get_secret_value("CASHFREE_SECRET_KEY")
          if not app_id or not secret_key:
            st.error("Cashfree API keys missing in Secrets.")
          else:
            url_cf = "https://api.cashfree.com/pg/orders"
            headers = {
                "accept": "application/json",
                "content-type": "application/json",
                "x-client-id": app_id,
                "x-client-secret": secret_key,
                "x-api-version": "2023-08-01",
            }

            order_id = f"order_{int(time.time())}"
            app_url = "https://kpspoint-ai.streamlit.app"

            payload = {
                "order_id": order_id,
                "order_amount": float(custom_amount),
                "order_currency": "INR",
                "customer_details": {
                    "customer_id": f"cust_{int(time.time())}",
                    "customer_phone": "9999999999",
                    "customer_name": user_email.split("@")[0],
                    "customer_email": user_email,
                },
                "order_meta": {
                    "return_url": (
                        f"{app_url}/?order_id={order_id}&email={user_email}"
                    )
                },
            }

            response = requests.post(
                url_cf, json=payload, headers=headers, timeout=30
            )
            if response.status_code in [200, 201]:
              res_data = response.json()
              payment_link = res_data.get("payment_link") or res_data.get(
                  "link_url"
              )
              if not payment_link and "payment_session_id" in res_data:
                payment_link = f"https://payments.cashfree.com/order/#{res_data['payment_session_id']}"

              if payment_link:
                st.success("Payment Link Generated!")
                st.markdown(
                    f"👉 <a href='{payment_link}' target='_blank' style='color:"
                    " #4F8BF9; font-size: 18px; font-weight: bold;'>Click"
                    f" here to Pay ₹{custom_amount} 🚀</a>",
                    unsafe_allow_html=True,
                )
              else:
                st.error("Payment link could not be generated!")
            else:
              st.error(f"Cashfree Error: {response.text}")
        except Exception as e:
          st.error(f"Connection Error: {e}")

    else:
      st.write(
          "**Rate:** $1 = 95 Credits (Minimum $2)\n*Supports International Cards"
          " & PayPal Wallet*"
      )
      paypal_usd = st.number_input(
          "Enter amount in USD (Min $2):",
          min_value=2.0,
          step=1.0,
          value=5.0,
      )
      paypal_credits = int(paypal_usd * 95)
      st.info(f"🎁 You will get: **{paypal_credits} Credits**")

      formatted_usd = (
          str(int(paypal_usd))
          if float(paypal_usd).is_integer()
          else f"{paypal_usd:.2f}"
      )
      paypal_me_url = f"https://paypal.me/kpyard/{formatted_usd}"

      st.link_button(
          f"Pay ${formatted_usd} via PayPal 🌍",
          paypal_me_url,
          use_container_width=True,
      )

    if st.button(t("sign_out")):
      st.session_state.user_email = ""
      st.session_state.messages = []
      st.session_state.chat_loaded_for = ""
      st.session_state.chat_reply_lang = "Auto"
      st.session_state.chat_counter = 0
      st.session_state.kie_img_bytes = None
      st.session_state.kie_img_list = []
      st.session_state.kie_vid_bytes = None
      st.session_state.kie_music_bytes = None
      st.session_state.fal_img_bytes = None
      st.session_state.rep_media_bytes = None
      st.session_state.rep_text_out = None
      st.session_state.last_bill_banner = ""
      st.rerun()

# --- Main App UI ---
current_user = st.session_state.user_email
if not current_user:
  st.markdown(
      f"<h1 style='text-align: center; color: #4F8BF9;'>{t('welcome_title')}</h1>",
      unsafe_allow_html=True,
  )
  st.markdown(
      f"<h3 style='text-align: center; color: gray;'>{t('welcome_sub')}</h3>",
      unsafe_allow_html=True,
  )
  st.stop()

if st.session_state.chat_loaded_for != current_user:
  st.session_state.messages = load_chat_history(current_user)
  st.session_state.chat_loaded_for = current_user

credits = get_user_credits(current_user)
if credits is None:
  st.stop()
if credits <= 0:
  st.error(t("zero_credits"))
  st.stop()

# --- Sticky Mode Bar ---
ai_mode = st.radio(
    t("choose_service"),
    [
        "⚡ Unified Command Studio",
        "🔥 KIE.ai All-in-One Studio",
        "🎨 fal.ai Image Studio",
        "🚀 Replicate AI Studio",
        "🧾 Bill & Models",
    ],
    horizontal=True,
)

st.markdown("---")

if st.session_state.last_bill_banner:
  st.success(st.session_state.last_bill_banner)

# ==================== UNIFIED STUDIO BAR ====================
if ai_mode == "⚡ Unified Command Studio":
  st.markdown("### ⚡ KPSPOINT Unified Command Bar")
  col_m1, col_m2 = st.columns([2, 1])
  with col_m1:
    selected_chat_label = st.selectbox(
        t("select_chat_model"),
        list(KIE_CHAT_MODELS.keys()),
        key="unified_chat_model_sel",
    )
  with col_m2:
    reply_lang_choices = [
        "Auto",
        "Malayalam (മലയാളം ലിപിയിൽ മാത്രം)",
        "Arabic (باللغة العربية فقط)",
        "English",
        "Hindi (हिंदी)",
        "Tamil (தமிழ்)",
    ]
    curr_idx = (
        reply_lang_choices.index(st.session_state.chat_reply_lang)
        if st.session_state.chat_reply_lang in reply_lang_choices
        else 0
    )
    chosen_reply_lang = st.selectbox(
        "AI Reply Language:",
        reply_lang_choices,
        index=curr_idx,
        key="chat_reply_lang_box",
    )
    if chosen_reply_lang != st.session_state.chat_reply_lang:
      st.session_state.chat_reply_lang = chosen_reply_lang

  selected_chat_cfg = KIE_CHAT_MODELS[selected_chat_label]
  st.caption(
      "Gemini 4 Neon: **1 Cr (₹1)** | PDF/Img Chat: **3 Cr (₹3)** | GPT-6-2"
      " Astra Pro: **3 Cr (₹3)** | `/kie` Seedream 5 Flash: **3 Cr (₹3)** |"
      " `/fal`: **6 Cr (₹6)**"
  )

  if len(st.session_state.messages) > 40:
    st.session_state.messages = st.session_state.messages[-40:]

  for idx, message in enumerate(st.session_state.messages):
    with st.chat_message(message["role"]):
      if message.get("image"):
        st.image(message["image"], width=250)
      if message.get("audio"):
        is_last = idx == len(st.session_state.messages) - 1
        st.audio(
            message["audio"],
            autoplay=bool(message.get("autoplay") and is_last),
        )
      if message.get("content"):
        st.markdown(message["content"])

  if st.session_state.kie_img_bytes is not None:
    st.subheader("🔥 Latest KIE.ai Image")
    st.image(st.session_state.kie_img_bytes)
    st.download_button(
        label="📥 Download KIE Image",
        data=st.session_state.kie_img_bytes,
        file_name="kpspoint_kie_image.png",
        mime="image/png",
    )

  if st.session_state.fal_img_bytes is not None:
    st.subheader("🎨 Latest fal.ai Image")
    st.image(st.session_state.fal_img_bytes)
    st.download_button(
        label="📥 Download fal.ai Image",
        data=st.session_state.fal_img_bytes,
        file_name="kpspoint_fal_image.png",
        mime="image/png",
    )

  with st.popover(t("attach_popover")):
    pop_pdf = st.file_uploader(
        "Upload PDF Document (AI Q&A - 3 Cr):",
        type=["pdf"],
        key="unified_pdf_uploader",
    )
    if pop_pdf is not None:
      st.success(f"📄 Attached PDF: {pop_pdf.name}")

    pop_img = st.file_uploader(
        "Upload Image (AI Vision - 3 Cr):",
        type=["jpg", "png", "jpeg", "webp"],
        key="unified_img_uploader",
    )
    if pop_img is not None:
      st.image(pop_img, caption="Attached Image", width=180)

    pop_audio = st.audio_input("Record Voice:", key="unified_audio_input")
    col_v1, col_v2 = st.columns([2, 1])
    with col_v1:
      voice_reply_enabled = st.checkbox(
          "🔊 Reply with Voice (+2 Cr)", value=False, key="chk_voice_reply"
      )
    with col_v2:
      voice_lang_code = st.selectbox(
          "Lang:",
          options=[("ML", "ml"), ("AR", "ar"), ("EN", "en")],
          format_func=lambda x: x[0],
          key="sel_voice_lang",
      )[1]

    u_ratio = st.selectbox(
        "Image Ratio:", ["1:1", "16:9", "9:16", "4:3"], index=0, key="u_ratio"
    )

    send_pop_voice = False
    if pop_audio is not None:
      st.audio(pop_audio)
      send_pop_voice = st.button("🎙️ Send Voice", key="btn_pop_send_voice")

  if send_pop_voice and pop_audio is not None:
    audio_bytes = pop_audio.getvalue()
    audio_mime = pop_audio.type or "audio/wav"
    voice_total_cost = selected_chat_cfg["base_cost"] + (
        VOICE_TTS_CREDIT_COST if voice_reply_enabled else 0
    )
    if credits < voice_total_cost:
      st.error(f"❌ Need {voice_total_cost} Credits, you have {credits}.")
    else:
      with st.spinner("🎙️ Listening and replying..."):
        try:
          user_voice_label = "🎙️ Voice Message"
          st.session_state.messages.append({
              "role": "user",
              "content": user_voice_label,
              "image": None,
              "audio": audio_bytes,
              "autoplay": False,
          })
          save_chat_message(current_user, "user", user_voice_label)

          reply_text = generate_gemini_text([
              genai_types.Part.from_bytes(
                  data=audio_bytes, mime_type=audio_mime
              ),
              (
                  "Listen to this audio and reply naturally and concisely"
                  " following the locked language rule."
              ),
          ])
          reply_audio = (
              text_to_speech_bytes(reply_text, lang=voice_lang_code)
              if voice_reply_enabled
              else None
          )
          st.session_state.messages.append({
              "role": "assistant",
              "content": reply_text,
              "image": None,
              "audio": reply_audio,
              "autoplay": bool(reply_audio),
          })
          save_chat_message(current_user, "assistant", reply_text)
          rem = deduct_credits(current_user, voice_total_cost)
          st.session_state.last_bill_banner = format_bill_summary(
              "Voice Chat + TTS", voice_total_cost, rem
          )
          st.rerun()
        except Exception as e:
          st.error(f"Error: {e}")

  unified_prompt = st.chat_input(t("chat_placeholder"))

  if unified_prompt and unified_prompt.strip():
    raw_text = unified_prompt.strip()
    pdf_bytes = pop_pdf.getvalue() if pop_pdf is not None else None
    img_bytes = pop_img.getvalue() if pop_img is not None else None
    img_mime = (pop_img.type or "image/jpeg") if pop_img is not None else None
    audio_bytes = pop_audio.getvalue() if pop_audio is not None else None
    audio_mime = (
        (pop_audio.type or "audio/wav") if pop_audio is not None else None
    )

    if raw_text.lower().startswith("/kie"):
      prompt_body = raw_text[4:].strip()
      cost = 3
      if not prompt_body:
        st.warning("Please enter a prompt after `/kie`!")
      elif credits < cost:
        st.error(f"❌ Need {cost} Credits, you have {credits}.")
      else:
        with st.spinner(
            "🔥 Generating Image via KIE.ai (Seedream 5 Flash)..."
        ):
          try:
            img_data = run_kie_task_and_download(
                "seedream/5-flash-text-to-image",
                {"prompt": prompt_body, "aspect_ratio": u_ratio},
            )
            st.session_state.kie_img_bytes = img_data
            rem = deduct_credits(current_user, cost)
            st.session_state.last_bill_banner = format_bill_summary(
                "Seedream 5 Flash Image", cost, rem
            )
            st.rerun()
          except Exception as e:
            st.error(f"Error: {e}")

    elif raw_text.lower().startswith("/fal"):
      prompt_body = raw_text[4:].strip()
      cost = 6
      if not prompt_body:
        st.warning("Please enter a prompt after `/fal`!")
      elif credits < cost:
        st.error(f"❌ Need {cost} Credits, you have {credits}.")
      else:
        with st.spinner("🎨 Generating Image via fal.ai..."):
          try:
            img_data = generate_fal_image_bytes(prompt_body, u_ratio)
            st.session_state.fal_img_bytes = img_data
            rem = deduct_credits(current_user, cost)
            st.session_state.last_bill_banner = format_bill_summary(
                "Image: fal.ai", cost, rem
            )
            st.rerun()
          except Exception as e:
            st.error(f"Error: {e}")

    elif raw_text.lower().startswith("/rep"):
      prompt_body = raw_text[4:].strip()
      cost = 8
      if not prompt_body:
        st.warning("Please enter a prompt after `/rep`!")
      elif credits < cost:
        st.error(f"❌ Need {cost} Credits, you have {credits}.")
      else:
        with st.spinner("🚀 Generating via Replicate..."):
          try:
            kind, val = run_replicate_media(
                "black-forest-labs/flux-schnell",
                {"prompt": prompt_body, "aspect_ratio": u_ratio},
            )
            if kind == "media_bytes":
              st.session_state.rep_media_bytes = val
              st.session_state.rep_text_out = None
            else:
              st.session_state.rep_text_out = val
            rem = deduct_credits(current_user, cost)
            st.session_state.last_bill_banner = format_bill_summary(
                "Replicate Media", cost, rem
            )
            st.rerun()
          except Exception as e:
            st.error(f"Error: {e}")

    else:
      detect_and_update_chat_language(raw_text)
      has_media = any(
          x is not None for x in [pdf_bytes, img_bytes, audio_bytes]
      )
      is_long_prompt = len(raw_text) > 800
      base_msg_cost = (
          selected_chat_cfg["media_cost"]
          if (has_media or is_long_prompt)
          else selected_chat_cfg["base_cost"]
      )
      chat_cost = base_msg_cost + (
          VOICE_TTS_CREDIT_COST if voice_reply_enabled else 0
      )

      if credits < chat_cost:
        st.error(f"❌ Need {chat_cost} Credits, you have {credits}.")
      else:
        with st.spinner(t("thinking")):
          try:
            st.session_state.messages.append({
                "role": "user",
                "content": raw_text,
                "image": img_bytes,
                "audio": audio_bytes,
                "autoplay": False,
            })
            save_chat_message(current_user, "user", raw_text)

            contents_payload = []
            if pdf_bytes is not None:
              contents_payload.append(
                  genai_types.Part.from_bytes(
                      data=pdf_bytes, mime_type="application/pdf"
                  )
              )
            if img_bytes is not None:
              contents_payload.append(
                  genai_types.Part.from_bytes(
                      data=img_bytes, mime_type=img_mime
                  )
              )
            if audio_bytes is not None:
              contents_payload.append(
                  genai_types.Part.from_bytes(
                      data=audio_bytes, mime_type=audio_mime
                  )
              )

            if contents_payload:
              contents_payload.append(raw_text)
              reply_text = generate_gemini_text(contents_payload)
            else:
              reply_text = generate_gemini_text(
                  raw_text, selected_chat_cfg["id"]
              )

            reply_audio = (
                text_to_speech_bytes(reply_text, lang=voice_lang_code)
                if voice_reply_enabled
                else None
            )

            st.session_state.messages.append({
                "role": "assistant",
                "content": reply_text,
                "image": None,
                "audio": reply_audio,
                "autoplay": bool(reply_audio),
            })
            save_chat_message(current_user, "assistant", reply_text)

            rem = deduct_credits(current_user, chat_cost)
            bill_tag = (
                f"{selected_chat_cfg['id']} (PDF/Img/Pro)"
                if (has_media or is_long_prompt)
                else selected_chat_cfg["id"]
            )
            st.session_state.last_bill_banner = format_bill_summary(
                bill_tag, chat_cost, rem
            )
            st.rerun()
          except Exception as e:
            st.error(f"Error: {e}")


# ==================== KIE.AI ALL-IN-ONE STUDIO ====================
elif ai_mode == "🔥 KIE.ai All-in-One Studio":
  st.title("🔥 KIE.ai Studio")
  kie_tab = st.radio(
      "Select KIE Tool:",
      ["🎨 Image & Layers", "🎥 Video", "🎵 Music"],
      horizontal=True,
      key="kie_sub_tab",
  )

  if kie_tab == "🎨 Image & Layers":
    img_label = st.selectbox(
        "Image / Layer Model:", list(KIE_IMAGE_MODELS.keys())
    )
    img_cfg = KIE_IMAGE_MODELS[img_label]

    res_choices = list(img_cfg["res_prices"].keys())
    selected_res = st.selectbox(
        "Output Resolution:", res_choices, key="kie_img_res"
    )

    num_layers = 1
    if img_cfg["supports_layers"]:
      num_layers = st.slider(
          "Total Output Layers (including Base Image):",
          min_value=2,
          max_value=8,
          value=4,
          key="kie_num_layers",
      )

    uploaded_ref_files = []
    if img_cfg["requires_input"] or img_cfg["input_cost"] > 0:
      uploaded_ref_files = st.file_uploader(
          "Upload Input / Reference Image(s):",
          type=["png", "jpg", "jpeg", "webp"],
          accept_multiple_files=(img_cfg["mode"] == "image_to_image"),
          key="kie_ref_images",
      )

    num_inputs = len(uploaded_ref_files) if uploaded_ref_files else 0
    total_img_cost = calculate_image_credits(
        img_label, selected_res, num_inputs=num_inputs, num_layers=num_layers
    )

    st.info(
        f"💰 **Estimated Cost:** {total_img_cost} Credits (₹{total_img_cost})"
    )

    img_prompt = st.text_input(
        "Prompt (Optional for Layer Decomposition):",
        placeholder="e.g., Modern Kerala house exterior at sunset",
    )
    img_ratio = st.selectbox("Aspect Ratio:", ["16:9", "9:16", "1:1", "4:3"])

    if st.button(t("generate_img_btn"), key="kie_img_btn"):
      if img_cfg["requires_input"] and not uploaded_ref_files:
        st.warning("Please upload at least 1 input image for this model!")
      elif not img_cfg["requires_input"] and not img_prompt.strip():
        st.warning("Please enter a prompt!")
      elif credits < total_img_cost:
        st.error(f"❌ Need {total_img_cost} Credits, you have {credits}!")
      else:
        with st.spinner("⏳ Processing via KIE.ai..."):
          try:
            task_input = {
                "aspect_ratio": img_ratio,
                "resolution": selected_res,
            }
            if img_prompt.strip():
              task_input["prompt"] = img_prompt.strip()
            if img_cfg["supports_layers"]:
              task_input["num_layers"] = int(num_layers)
            if uploaded_ref_files:
              encoded_imgs = []
              for f in uploaded_ref_files:
                mime = f.type or "image/png"
                b64 = base64.b64encode(f.getvalue()).decode("utf-8")
                encoded_imgs.append(f"data:{mime};base64,{b64}")
              task_input["image_urls"] = encoded_imgs
              task_input["image_url"] = encoded_imgs[0]

            all_outputs = run_kie_task_and_download_all(
                img_cfg["id"], task_input
            )
            st.session_state.kie_img_list = all_outputs
            st.session_state.kie_img_bytes = all_outputs[0]
            rem = deduct_credits(current_user, total_img_cost)
            st.session_state.last_bill_banner = format_bill_summary(
                f"{img_cfg['id']} ({selected_res})", total_img_cost, rem
            )
            st.rerun()
          except Exception as e:
            st.error(f"Error: {e}")

    if st.session_state.kie_img_list:
      for i, out_bytes in enumerate(st.session_state.kie_img_list):
        cap = (
            "Base Image (Layer 1)"
            if len(st.session_state.kie_img_list) > 1 and i == 0
            else f"Output {i + 1}"
        )
        st.image(out_bytes, caption=cap)
        st.download_button(
            f"📥 Download {cap}",
            data=out_bytes,
            file_name=f"kie_output_{i + 1}.png",
            mime="image/png",
            key=f"dl_kie_out_{i}",
        )

  # ✅ FIXED VIDEO TAB (Supports LTX 2.5, Veo 3.1, Seedance 2.5, LongCat Avatar)
  elif kie_tab == "🎥 Video":
    vid_label = st.selectbox("Video Model:", list(KIE_VIDEO_MODELS.keys()))
    vid_cfg = KIE_VIDEO_MODELS[vid_label]

    default_model_res = vid_cfg["default_res"]
    res_options = ["480p", "720p", "1080p"]
    default_res_idx = (
        res_options.index(default_model_res)
        if default_model_res in res_options
        else 1
    )

    v_duration = st.slider(
        "Duration (seconds):",
        min_value=vid_cfg["min_sec"],
        max_value=vid_cfg["max_sec"],
        value=vid_cfg["base_sec"],
        step=vid_cfg["step_sec"],
        key=f"v_dur_{vid_label}",
    )
    v_res = st.selectbox(
        "Resolution:",
        res_options,
        index=default_res_idx,
        key=f"v_res_{vid_label}",
    )
    v_ratio = st.selectbox("Aspect Ratio:", ["16:9", "9:16", "1:1"])
    ref_sec = st.number_input(
        "Reference Video Duration (sec, if any):",
        min_value=0,
        max_value=30,
        value=0,
    )

    # Optional Reference Image (For Image-to-Video) & Audio (For LongCat Avatar)
    vid_ref_img = None
    vid_ref_aud = None

    if vid_cfg["api_type"] == "avatar":
      st.warning(
          "⚠️ LongCat Avatar മോഡലിന് ഒരു മുഖത്തിന്റെ ഫോട്ടോയും (Image) Audio"
          " ഫയലും നിർബന്ധമാണ്."
      )
      vid_ref_img = st.file_uploader(
          "Upload Face / Avatar Image (Required):",
          type=["png", "jpg", "jpeg", "webp"],
          key="kie_vid_avatar_img",
      )
      vid_ref_aud = st.file_uploader(
          "Upload Speech Audio (Required):",
          type=["mp3", "wav", "m4a"],
          key="kie_vid_avatar_aud",
      )
    else:
      with st.expander("🖼️ Optional: Upload Reference Image (Image-to-Video)"):
        vid_ref_img = st.file_uploader(
            "Reference Image:",
            type=["png", "jpg", "jpeg", "webp"],
            key="kie_vid_ref_img",
        )

    bill_info = calculate_video_credits(vid_label, v_duration, v_res, ref_sec)
    st.info(
        f"💰 **Estimated Cost:** {bill_info['total_credits']} Credits"
        f" (₹{bill_info['total_credits']})"
    )

    vid_prompt = st.text_input(
        "Video Prompt:",
        placeholder="e.g., A modern car drive in long highway",
    )

    if st.button(t("generate_vid_btn"), key="kie_vid_btn"):
      if not vid_prompt.strip():
        st.warning("Please enter a video prompt!")
      elif vid_cfg["api_type"] == "avatar" and (
          not vid_ref_img or not vid_ref_aud
      ):
        st.warning(
            "LongCat Avatar മോഡലിന് Image-ഉം Audio-യും അപ്‌ലോഡ് ചെയ്യണം!"
        )
      elif credits < bill_info["total_credits"]:
        st.error(f"❌ Need {bill_info['total_credits']} Credits!")
      else:
        with st.spinner("⏳ Generating video via KIE.ai (may take 1–3 mins)..."):
          try:
            img_data_uri = None
            if vid_ref_img is not None:
              mime_i = vid_ref_img.type or "image/png"
              b64_i = base64.b64encode(vid_ref_img.getvalue()).decode("utf-8")
              img_data_uri = f"data:{mime_i};base64,{b64_i}"

            # 1. Google Veo 3.1
            if vid_cfg["api_type"] == "veo":
              vid_bytes = run_kie_veo_and_download(
                  model_id=vid_cfg["t2v_id"],
                  prompt_text=vid_prompt.strip(),
                  aspect_ratio=v_ratio,
                  image_data_uri=img_data_uri,
                  max_wait=360,
              )

            # 2. LongCat Avatar 1.6
            elif vid_cfg["api_type"] == "avatar":
              mime_a = vid_ref_aud.type or "audio/mpeg"
              b64_a = base64.b64encode(vid_ref_aud.getvalue()).decode("utf-8")
              aud_data_uri = f"data:{mime_a};base64,{b64_a}"

              vid_bytes = run_kie_task_and_download(
                  vid_cfg["t2v_id"],
                  {
                      "prompt": vid_prompt.strip(),
                      "image_url": img_data_uri,
                      "audio_url": aud_data_uri,
                      "resolution": v_res,
                  },
                  max_wait=360,
              )

            # 3. Standard Models (LTX 2.5 Fast/Pro & Seedance 2.5)
            else:
              is_i2v = img_data_uri is not None
              chosen_vid_model = (
                  vid_cfg["i2v_id"] if is_i2v else vid_cfg["t2v_id"]
              )
              vid_payload = {
                  "prompt": vid_prompt.strip(),
                  "duration": int(v_duration),
                  "resolution": v_res,
                  "aspect_ratio": v_ratio,
              }
              if is_i2v:
                vid_payload["image_url"] = img_data_uri

              vid_bytes = run_kie_task_and_download(
                  chosen_vid_model,
                  vid_payload,
                  max_wait=360,
              )

            st.session_state.kie_vid_bytes = vid_bytes
            rem = deduct_credits(current_user, bill_info["total_credits"])
            st.session_state.last_bill_banner = format_bill_summary(
                vid_label, bill_info["total_credits"], rem
            )
            st.rerun()
          except Exception as e:
            st.error(f"Error: {e}")

    if st.session_state.kie_vid_bytes:
      st.video(st.session_state.kie_vid_bytes)
      st.download_button(
          "📥 Download Video",
          data=st.session_state.kie_vid_bytes,
          file_name="kie_video.mp4",
          mime="video/mp4",
      )

  elif kie_tab == "🎵 Music":
    mus_label = st.selectbox("Music Model:", list(KIE_MUSIC_MODELS.keys()))
    mus_cfg = KIE_MUSIC_MODELS[mus_label]
    mus_prompt = st.text_area(
        "Song / Music Style & Lyrics Prompt:",
        placeholder="e.g., Melodic Malayalam acoustic song about rain",
    )

    if st.button(t("generate_mus_btn"), key="kie_mus_btn"):
      if not mus_prompt.strip():
        st.warning("Please enter a prompt!")
      elif credits < mus_cfg["cost"]:
        st.error(f"❌ Need {mus_cfg['cost']} Credits!")
      else:
        with st.spinner("⏳ Generating audio/music via KIE.ai..."):
          try:
            mus_bytes = run_kie_task_and_download(
                mus_cfg["id"],
                {"prompt": mus_prompt.strip()},
            )
            st.session_state.kie_music_bytes = mus_bytes
            rem = deduct_credits(current_user, mus_cfg["cost"])
            st.session_state.last_bill_banner = format_bill_summary(
                mus_label, mus_cfg["cost"], rem
            )
            st.rerun()
          except Exception as e:
            st.error(f"Error: {e}")

    if st.session_state.kie_music_bytes:
      st.audio(st.session_state.kie_music_bytes)
      st.download_button(
          "📥 Download Audio",
          data=st.session_state.kie_music_bytes,
          file_name="kie_music.mp3",
          mime="audio/mpeg",
      )


# ==================== FAL.AI IMAGE STUDIO ====================
elif ai_mode == "🎨 fal.ai Image Studio":
  st.title("🎨 fal.ai Image Studio")
  fal_cost = 6
  st.info(f"💰 **Cost:** {fal_cost} Credits (₹{fal_cost}) per image")
  fal_prompt = st.text_input(
      "Image Prompt:", placeholder="e.g., Minimalist architectural interior"
  )
  fal_ratio = st.selectbox(
      "Aspect Ratio:", ["1:1", "16:9", "9:16", "4:3"], key="fal_ratio_sel"
  )

  if st.button("Generate with fal.ai 🖼️", key="fal_gen_btn"):
    if not fal_prompt.strip():
      st.warning("Please enter a prompt!")
    elif credits < fal_cost:
      st.error(f"❌ Need {fal_cost} Credits!")
    else:
      with st.spinner("⏳ Generating image via fal.ai..."):
        try:
          img_data = generate_fal_image_bytes(fal_prompt.strip(), fal_ratio)
          st.session_state.fal_img_bytes = img_data
          rem = deduct_credits(current_user, fal_cost)
          st.session_state.last_bill_banner = format_bill_summary(
              "fal.ai Image", fal_cost, rem
          )
          st.rerun()
        except Exception as e:
          st.error(f"Error: {e}")

  if st.session_state.fal_img_bytes:
    st.image(st.session_state.fal_img_bytes, caption="fal.ai Output")
    st.download_button(
        "📥 Download fal.ai Image",
        data=st.session_state.fal_img_bytes,
        file_name="fal_image.png",
        mime="image/png",
    )


# ==================== REPLICATE AI STUDIO ====================
elif ai_mode == "🚀 Replicate AI Studio":
  st.title("🚀 Replicate AI Studio")
  rep_cost = 8
  st.info(f"💰 **Cost:** {rep_cost} Credits (₹{rep_cost}) per run")
  rep_model = st.text_input(
      "Replicate Model Slug:", value="black-forest-labs/flux-schnell"
  )
  rep_prompt = st.text_input(
      "Prompt:", placeholder="e.g., Futuristic electric car in rain"
  )

  if st.button("Run on Replicate ⚡", key="rep_run_btn"):
    if not rep_prompt.strip():
      st.warning("Please enter a prompt!")
    elif credits < rep_cost:
      st.error(f"❌ Need {rep_cost} Credits!")
    else:
      with st.spinner("⏳ Running model on Replicate..."):
        try:
          kind, val = run_replicate_media(
              rep_model.strip(), {"prompt": rep_prompt.strip()}
          )
          if kind == "media_bytes":
            st.session_state.rep_media_bytes = val
            st.session_state.rep_text_out = None
          else:
            st.session_state.rep_text_out = val
            st.session_state.rep_media_bytes = None
          rem = deduct_credits(current_user, rep_cost)
          st.session_state.last_bill_banner = format_bill_summary(
              f"Replicate ({rep_model.strip()})", rep_cost, rem
          )
          st.rerun()
        except Exception as e:
          st.error(f"Error: {e}")

  if st.session_state.rep_media_bytes:
    st.image(st.session_state.rep_media_bytes, caption="Replicate Output")
    st.download_button(
        "📥 Download Output",
        data=st.session_state.rep_media_bytes,
        file_name="replicate_output.png",
        mime="image/png",
    )
  if st.session_state.rep_text_out:
    st.write(st.session_state.rep_text_out)


# ==================== BILL & MODELS ====================
elif ai_mode == "🧾 Bill & Models":
  st.title("🧾 Credit Rate Card & Models")
  st.write("**1 Credit = ₹1** (Minimum Direct UPI: ₹50 | Cashfree: ₹100)")
  st.table(RATE_CARD_ROWS)
