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
        admin_emails_raw or "cantact@kpspoint.com,admin@kpspoint.com"
    ).split(",")
    if e.strip()
}

missing_keys = [
    name
    for name, val in [
        ("GEMINI_API_KEY", gemini_api_key),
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

CHAT_CREDIT_COST = 1
VOICE_TTS_CREDIT_COST = 2

RATE_CARD_ROWS = [
    {
        "Feature & Model": "Chat / Voice / File Analysis: Gemini Flash",
        "Bill (Credits / INR)": "1-2 Credits / request",
    },
    {
        "Feature & Model": "Image: Seedream 5.5 / Nano Banana",
        "Bill (Credits / INR)": "5-6 Credits / image",
    },
]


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
        model="gemini-2.5-flash",
        contents=formatted_contents,
        config=genai_types.GenerateContentConfig(
            system_instruction=SYSTEM_INSTRUCTION
        ),
    )
    return getattr(response, "text", "") or ""
  except Exception as e:
    return f"AI Generation Error: {e}"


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


def deduct_credits(email, amount):
  current_credits = get_user_credits(email)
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
    ("messages", []),
    ("chat_loaded_for", ""),
    ("last_bill_banner", ""),
    ("selected_lang", "English"),
]:
  if key not in st.session_state:
    st.session_state[key] = default

# --- Sidebar UI ---
with st.sidebar:
  selected_lang = st.selectbox(
      "🌐 Choose Language / ഭാഷ",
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
    st.metric(t["credits_metric"], credits)

    st.markdown("---")
    st.subheader("📎 Input & Media Options")

    # File Uploader (Images, PDFs, Documents)
    uploaded_file = st.file_uploader(
        "📁 Upload Image, PDF or File", type=["png", "jpg", "jpeg", "pdf", "txt"]
    )

    # Camera On/Off Toggle
    enable_camera = st.checkbox("📸 Enable Camera")
    camera_pic = None
    if enable_camera:
      camera_pic = st.camera_input("Take a picture")

    # Audio Voice Input
    audio_value = st.audio_input("🎙️ Record Voice Note")

    st.markdown("---")
    if st.button(t["sign_out"]):
      st.session_state.user_email = ""
      st.session_state.messages = []
      st.rerun()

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

  # Display Chat History
  for message in st.session_state.messages:
    with st.chat_message(message["role"]):
      st.markdown(message["content"])

  # Handle File Upload (Image, PDF, Documents)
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

  # Handle Camera Photo Submission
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

  # Handle Voice Note Submission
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

  # Handle Text Chat Input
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
          reply_text = generate_gemini_text(
              raw_text, history=recent_history
          )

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

# ==================== OTHER CATEGORIES ====================
elif ai_mode == t["categories"][1]:
  st.markdown("### 🔥 KIE.ai All-in-One Studio")
  st.info("Select tools from tabs below.")

elif ai_mode == t["categories"][2]:
  st.markdown("### 🎨 fal.ai Image Studio")

elif ai_mode == t["categories"][3]:
  st.markdown("### 🚀 Replicate AI Studio")

elif ai_mode == t["categories"][4]:
  st.markdown("### 🧾 Rate Card & Models")
  st.dataframe(pd.DataFrame(RATE_CARD_ROWS), use_container_width=True)
