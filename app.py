import base64
import io
import json
import os
import tempfile
import time
import fal_client
from google import genai as google_genai
from google.genai import types as genai_types
import google.generativeai as genai
from gtts import gTTS
from PIL import Image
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
        # Check exact key, lowercase key, or environment variable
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

# --- API & Cached Clients Configuration ---
genai.configure(api_key=gemini_api_key)
if replicate_token:
    os.environ["REPLICATE_API_TOKEN"] = replicate_token
if fal_key:
    os.environ["FAL_KEY"] = fal_key

SYSTEM_INSTRUCTION = """
You are the AI assistant for KPSPOINT AI Studio. 
Rules:
1. Reply in the same language or script that the user uses to ask the question (Malayalam, English, or Manglish).
2. Be helpful, precise, and polite.
"""


@st.cache_resource
def init_supabase(url_val: str, key_val: str) -> Client:
    return create_client(url_val, key_val)


@st.cache_resource
def init_gemini_model():
    return genai.GenerativeModel(
        model_name="gemini-3.5-flash-lite", system_instruction=SYSTEM_INSTRUCTION
    )


@st.cache_resource
def init_genai_client(api_key_val: str):
    return google_genai.Client(api_key=api_key_val)


supabase = init_supabase(supabase_url, supabase_key)
model = init_gemini_model()
genai_client = init_genai_client(gemini_api_key)


# --- KIE.ai Helper Function (Unified Polling & Execution) ---
def run_kie_task(model_id: str, input_payload: dict, max_wait: int = 180):
    clean_kie_key = kie_api_key.strip()
    if not clean_kie_key:
        raise ValueError("KIE_API_KEY is empty in Streamlit Secrets!")

    headers = {
        "Authorization": f"Bearer {clean_kie_key}",
        "Content-Type": "application/json",
    }

    # 1. Create Task
    create_url = "https://api.kie.ai/api/v1/jobs/createTask"
    payload = {"model": model_id, "input": input_payload}
    res = requests.post(create_url, json=payload, headers=headers, timeout=30)

    if res.status_code == 401:
        raise RuntimeError(
            "KIE API Key Error (401 Unauthorized): Please verify your KIE_API_KEY in Streamlit Secrets and make sure 'Allow any IP' is enabled on KIE.ai."
        )
    if res.status_code != 200:
        raise RuntimeError(f"KIE API Error ({res.status_code}): {res.text}")

    res_json = res.json()
    if res_json.get("code") not in [200, 0, None] and "data" not in res_json:
        raise RuntimeError(
            f"KIE Task Rejected (Code {res_json.get('code')}): {res_json.get('msg') or res_json}"
        )

    data_obj = res_json.get("data") or res_json
    task_id = data_obj.get("taskId") or data_obj.get("id")
    if not task_id:
        raise RuntimeError(f"No Task ID returned from KIE: {res_json}")

    # 2. Poll Task Status until completion
    status_url = f"https://api.kie.ai/api/v1/jobs/recordInfo?taskId={task_id}"
    start_time = time.time()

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
                    return result_raw

            if isinstance(result_raw, dict):
                urls = (
                    result_raw.get("resultUrls")
                    or result_raw.get("images")
                    or result_raw.get("videos")
                    or []
                )
                if urls and isinstance(urls, list):
                    return urls[0] if isinstance(urls[0], str) else urls[0].get("url")
                return (
                    result_raw.get("url")
                    or result_raw.get("video_url")
                    or result_raw.get("image_url")
                    or result_raw.get("audio_url")
                )
            elif isinstance(result_raw, list) and result_raw:
                return result_raw[0]

        elif state in ["fail", "failed", "error"]:
            fail_msg = (
                poll_data.get("failMsg")
                or poll_data.get("error")
                or "Task failed on KIE server."
            )
            raise RuntimeError(
                f"KIE Generation Failed (No credits charged): {fail_msg}"
            )

    raise TimeoutError("KIE task timed out. Please check KIE dashboard.")


# --- Other Helper Functions ---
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


def generate_gemini_image_bytes(prompt_text: str):
    response = genai_client.models.generate_content(
        model="gemini-2.5-flash-image",
        contents=prompt_text,
        config=genai_types.GenerateContentConfig(response_modalities=["IMAGE"]),
    )
    for part in response.candidates[0].content.parts:
        if part.inline_data is not None:
            return part.inline_data.data
    raise ValueError("No image returned by Gemini.")


def generate_veo_video_bytes(
    prompt_text: str, dur: int, ratio: str, img_b=None, img_m=None
):
    video_config = genai_types.GenerateVideosConfig(
        aspect_ratio=ratio,
        duration_seconds=int(dur),
    )
    if img_b:
        image_part = genai_types.Image(
            image_bytes=img_b, mime_type=img_m or "image/jpeg"
        )
        operation = genai_client.models.generate_videos(
            model="veo-2.0-generate-001",
            prompt=prompt_text,
            image=image_part,
            config=video_config,
        )
    else:
        operation = genai_client.models.generate_videos(
            model="veo-2.0-generate-001",
            prompt=prompt_text,
            config=video_config,
        )
    while not operation.done:
        time.sleep(5)
        operation = genai_client.operations.get(operation)
    generated_video = operation.response.generated_videos[0]
    return genai_client.files.download(file=generated_video.video)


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
    ("replicate_result", None),
    ("kie_result_url", None),
    ("kie_result_type", None),
    ("omni_video_bytes", None),
    ("omni_last_bill", None),
    ("gemini_img_bytes", None),
]:
    if key not in st.session_state:
        st.session_state[key] = default

if "chat_session" not in st.session_state:
    st.session_state.chat_session = model.start_chat(history=[])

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

            response = requests.get(url_cf_verify, headers=headers)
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
                            f"🎉 Payment Successful! {added_credits} Credits added to your account."
                        )
                        st.query_params.clear()
                        st.rerun()
    except Exception as e:
        st.error(f"Payment verification error: {e}")


# --- Sidebar UI ---
with st.sidebar:
    st.subheader("🔐 Login / Sign Up")
    with st.form("login_form"):
        email_input = st.text_input(
            "Enter your email to start:", value=st.session_state.user_email
        )
        login_submitted = st.form_submit_button("Login 🚀")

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
        st.success(f"Logged in: {user_email}")
        if credits is not None:
            st.metric("💰 Your Credits (1 Credit = ₹1)", credits)

        st.markdown("---")
        st.subheader("💳 Recharge Credits")

        payment_gateway = st.radio(
            "Select Payment Method:", ["Cashfree (INR)", "PayPal (USD/Global)"]
        )

        if payment_gateway == "Cashfree (INR)":
            st.write(
                "**Rate:** ₹1 = 1 Credit (Minimum ₹100)\n*Supports UPI, Cards, Net Banking*"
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
                                "return_url": f"{app_url}/?order_id={order_id}&email={user_email}"
                            },
                        }

                        response = requests.post(url_cf, json=payload, headers=headers)
                        if response.status_code in [200, 201]:
                            res_data = response.json()
                            payment_link = res_data.get("payment_link") or res_data.get("link_url")
                            if not payment_link and "payment_session_id" in res_data:
                                payment_link = f"https://payments.cashfree.com/order/#{res_data['payment_session_id']}"

                            if payment_link:
                                st.success("Payment Link Generated!")
                                st.markdown(
                                    f"👉 <a href='{payment_link}' target='_blank' style='color: #4F8BF9; font-size: 18px; font-weight: bold;'>Click here to Pay ₹{custom_amount} 🚀</a>",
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
                "**Rate:** $1 = 95 Credits (Minimum $2)\n*Supports International Cards & PayPal Wallet*"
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

        if st.button("Sign Out 🚪"):
            st.session_state.user_email = ""
            st.session_state.messages = []
            st.session_state.chat_loaded_for = ""
            st.session_state.chat_counter = 0
            st.session_state.replicate_result = None
            st.session_state.kie_result_url = None
            st.session_state.omni_video_bytes = None
            st.session_state.omni_last_bill = None
            st.session_state.gemini_img_bytes = None
            st.rerun()

# --- Main App UI ---
current_user = st.session_state.user_email
if not current_user:
    st.markdown(
        "<h1 style='text-align: center; color: #4F8BF9;'>🚀 Welcome to KPSPOINT AI Studio</h1>",
        unsafe_allow_html=True,
    )
    st.markdown(
        "<h3 style='text-align: center; color: gray;'>Please enter your email in the sidebar to start.</h3>",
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
    st.error(
        "❌ You have 0 credits left! Please recharge from the sidebar to continue."
    )
    st.stop()

# --- Sticky Mode / Info Bar ---
ai_mode = st.radio(
    "Choose Service Category:",
    [
        "⚡ Unified Command Studio",
        "🔥 KIE.ai All-in-One Studio",
        "🖼️ Gemini Image Studio",
        "🎬 Gemini Veo (Video)",
        "🎥 fal.ai Video Studio",
        "🎨 fal.ai Image Studio",
        "🔊 fal.ai Audio Studio",
        "🚀 Replicate AI Studio",
    ],
    horizontal=True,
)

st.markdown("---")

# ==================== UNIFIED STUDIO BAR ====================
if ai_mode == "⚡ Unified Command Studio":
    st.markdown("### ⚡ KPSPOINT Unified Command Bar")
    st.caption(
        "Tip: Use `/kie` (KIE Image - 5 Cr), `/gemimg` (Gemini Image - 4 Cr), `/veo` (Video), `/fal` (fal Image), or chat normally with **PDF, Image & Voice** via `📎`."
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

    if st.session_state.kie_result_url and st.session_state.kie_result_type == "image":
        st.subheader("🔥 Latest KIE.ai Image")
        st.image(st.session_state.kie_result_url)

    if st.session_state.gemini_img_bytes is not None:
        st.subheader("🖼️ Latest Gemini Image")
        st.image(st.session_state.gemini_img_bytes)
        st.download_button(
            label="📥 Download Gemini Image",
            data=st.session_state.gemini_img_bytes,
            file_name="kpspoint_gemini_image.png",
            mime="image/png",
        )

    if st.session_state.omni_video_bytes is not None:
        st.subheader("🎬 Latest Gemini Veo Video")
        st.video(st.session_state.omni_video_bytes, format="video/mp4")

    with st.popover("📎 Attach PDF / Image / Voice"):
        pop_pdf = st.file_uploader(
            "Upload PDF Document (for AI Q&A & Summary):",
            type=["pdf"],
            key="unified_pdf_uploader",
        )
        if pop_pdf is not None:
            st.success(f"📄 Attached PDF: {pop_pdf.name}")

        pop_img = st.file_uploader(
            "Upload Image (for Chat / Veo):",
            type=["jpg", "png", "jpeg", "webp"],
            key="unified_img_uploader",
        )
        if pop_img is not None:
            st.image(pop_img, caption="Attached Image", width=180)

        pop_audio = st.audio_input("Record Voice:", key="unified_audio_input")
        col_v1, col_v2 = st.columns([2, 1])
        with col_v1:
            voice_reply_enabled = st.checkbox(
                "🔊 Reply with Voice", value=True, key="chk_voice_reply"
            )
        with col_v2:
            voice_lang_code = st.selectbox(
                "Lang:",
                options=[("ML", "ml"), ("EN", "en")],
                format_func=lambda x: x[0],
                key="sel_voice_lang",
            )[1]

        send_pop_voice = False
        if pop_audio is not None:
            st.audio(pop_audio)
            send_pop_voice = st.button("🎙️ Send Voice", key="btn_pop_send_voice")

        st.markdown("**Gemini Veo Video Settings:**")
        col_o1, col_o2 = st.columns(2)
        with col_o1:
            u_duration = st.selectbox("Veo Sec:", [5, 6, 7, 8], index=0, key="u_dur")
        with col_o2:
            u_ratio = st.selectbox("Ratio:", ["16:9", "9:16"], index=0, key="u_ratio")

    if send_pop_voice and pop_audio is not None:
        audio_bytes = pop_audio.getvalue()
        audio_mime = pop_audio.type or "audio/wav"
        if credits < 1:
            st.error("❌ Not enough credits!")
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

                    resp = model.generate_content([
                        {"mime_type": audio_mime, "data": audio_bytes},
                        "Listen to this audio and reply naturally and concisely in the same language (Malayalam or English).",
                    ])
                    reply_audio = (
                        text_to_speech_bytes(resp.text, lang=voice_lang_code)
                        if voice_reply_enabled
                        else None
                    )
                    st.session_state.messages.append({
                        "role": "assistant",
                        "content": resp.text,
                        "image": None,
                        "audio": reply_audio,
                        "autoplay": bool(reply_audio),
                    })
                    save_chat_message(current_user, "assistant", resp.text)
                    deduct_credits(current_user, 1)
                    st.rerun()
                except Exception as e:
                    st.error(f"Error: {e}")

    unified_prompt = st.chat_input(
        "Ask anything, ask about uploaded PDF/Image, or use /kie, /gemimg, /veo..."
    )

    if unified_prompt and unified_prompt.strip():
        raw_text = unified_prompt.strip()
        pdf_bytes = pop_pdf.getvalue() if pop_pdf is not None else None
        img_bytes = pop_img.getvalue() if pop_img is not None else None
        img_mime = (pop_img.type or "image/jpeg") if pop_img is not None else None
        audio_bytes = pop_audio.getvalue() if pop_audio is not None else None
        audio_mime = (pop_audio.type or "audio/wav") if pop_audio is not None else None

        if raw_text.lower().startswith("/kie"):
            prompt_body = raw_text[4:].strip()
            cost = 5
            if not prompt_body:
                st.warning("Please enter a prompt after `/kie`!")
            elif credits < cost:
                st.error(f"❌ Need {cost} Credits, you have {credits}.")
            else:
                with st.spinner("🔥 Generating Image via KIE.ai (Seedream 5.5)..."):
                    try:
                        media_url = run_kie_task(
                            "seedream-5.5", {"prompt": prompt_body}
                        )
                        if media_url:
                            st.session_state.kie_result_url = media_url
                            st.session_state.kie_result_type = "image"
                            deduct_credits(current_user, cost)
                            st.rerun()
                    except Exception as e:
                        st.error(f"Error: {e}")

        elif raw_text.lower().startswith("/gemimg"):
            prompt_body = raw_text[7:].strip()
            cost = 4
            if not prompt_body:
                st.warning("Please enter a prompt after `/gemimg`!")
            elif credits < cost:
                st.error(f"❌ Need {cost} Credits, you have {credits}.")
            else:
                with st.spinner("🖼️ Generating Gemini Image..."):
                    try:
                        st.session_state.gemini_img_bytes = generate_gemini_image_bytes(
                            prompt_body
                        )
                        deduct_credits(current_user, cost)
                        st.rerun()
                    except Exception as e:
                        st.error(f"Error: {e}")

        elif raw_text.lower().startswith(("/veo", "/omni")):
            prompt_body = (
                raw_text.split(" ", 1)[1].strip()
                if " " in raw_text
                else "Cinematic video scene with realistic motion."
            )
            cost = int(u_duration * 15)
            if credits < cost:
                st.error(f"❌ Need {cost} Credits, you have {credits}.")
            else:
                with st.spinner("🎬 Generating Gemini Veo Video..."):
                    try:
                        v_bytes = generate_veo_video_bytes(
                            prompt_body, u_duration, u_ratio, img_bytes, img_mime
                        )
                        rem = deduct_credits(current_user, cost)
                        st.session_state.omni_video_bytes = v_bytes
                        st.session_state.omni_last_bill = {
                            "resolution": "HD",
                            "duration": u_duration,
                            "rate": 15,
                            "total": cost,
                            "remaining": rem,
                        }
                        st.rerun()
                    except Exception as e:
                        st.error(f"Error: {e}")

        else:
            if credits < 1:
                st.error("❌ Not enough credits!")
            else:
                with st.spinner("🤖 Thinking..."):
                    try:
                        display_msg = f"📄 [{pop_pdf.name}] {raw_text}" if pdf_bytes else raw_text
                        st.session_state.messages.append({
                            "role": "user",
                            "content": display_msg,
                            "image": img_bytes,
                            "audio": audio_bytes,
                            "autoplay": False,
                        })
                        save_chat_message(current_user, "user", display_msg)

                        if pdf_bytes:
                            resp = model.generate_content([
                                {"mime_type": "application/pdf", "data": pdf_bytes},
                                raw_text,
                            ])
                        elif img_bytes:
                            pil_img = Image.open(io.BytesIO(img_bytes))
                            resp = model.generate_content([pil_img, raw_text])
                        elif audio_bytes:
                            resp = model.generate_content([
                                {"mime_type": audio_mime, "data": audio_bytes},
                                raw_text,
                            ])
                        else:
                            resp = st.session_state.chat_session.send_message(raw_text)

                        st.session_state.messages.append({
                            "role": "assistant",
                            "content": resp.text,
                            "image": None,
                            "audio": None,
                            "autoplay": False,
                        })
                        save_chat_message(current_user, "assistant", resp.text)
                        deduct_credits(current_user, 1)
                        st.rerun()
                    except Exception as e:
                        st.error(f"Error: {e}")

# ==================== KIE.AI ALL-IN-ONE STUDIO ====================
elif ai_mode == "🔥 KIE.ai All-in-One Studio":
    st.title("🔥 KIE.ai All-in-One Studio (1 INR = 1 Credit)")
    st.caption("Zero-risk billing: Credits are deducted ONLY when generation succeeds.")

    KIE_MODELS = {
        "🖼️ Seedream 5.5 (Fast Image - 5 Credits)": {
            "id": "seedream-5.5",
            "credits": 5,
            "type": "image",
        },
        "🖼️ Nano Banana 2.1 1K (6 Credits)": {
            "id": "nano-banana-2.1",
            "credits": 6,
            "type": "image",
        },
        "🖼️ GPT Image 2.6 Economy (8 Credits)": {
            "id": "gpt-image-2.6",
            "credits": 8,
            "type": "image",
        },
        "🖼️ GPT Image 2 1K (10 Credits)": {
            "id": "gpt-image-2",
            "credits": 10,
            "type": "image",
        },
        "🎬 Grok Video 1.5 480p - 5s (18 Credits)": {
            "id": "grok-imagine-video-1.5",
            "credits": 18,
            "type": "video",
            "extra": {"resolution": "480p", "duration": 5},
        },
        "🎬 Grok Video 1.5 720p - 5s (30 Credits)": {
            "id": "grok-imagine-video-1.5",
            "credits": 30,
            "type": "video",
            "extra": {"resolution": "720p", "duration": 5},
        },
        "🎬 Google Veo 3.1 Standard (45 Credits)": {
            "id": "veo-3.1",
            "credits": 45,
            "type": "video",
            "extra": {},
        },
        "🎬 Google Veo 3.1 Lite 1080p (50 Credits)": {
            "id": "veo-3.1-lite",
            "credits": 50,
            "type": "video",
            "extra": {},
        },
        "🎬 Wan 3.0 5s with Audio (55 Credits)": {
            "id": "wan-3.0",
            "credits": 55,
            "type": "video",
            "extra": {"duration": 5},
        },
        "🎬 Kling 4.0 4K Cinema 5s (115 Credits)": {
            "id": "kling-4.0",
            "credits": 115,
            "type": "video",
            "extra": {"duration": 5},
        },
        "🎵 Suno V6 Full AI Song (18 Credits)": {
            "id": "suno-v6",
            "credits": 18,
            "type": "audio",
        },
        "🗣️ Gemini 3.8 Flash TTS Voice (2 Credits)": {
            "id": "gemini-3.8-flash-tts",
            "credits": 2,
            "type": "tts",
        },
    }

    selected_kie_label = st.selectbox("Select KIE.ai Model:", list(KIE_MODELS.keys()))
    k_info = KIE_MODELS[selected_kie_label]
    k_cost = k_info["credits"]

    kie_prompt = st.text_area(
        "Enter Prompt / Lyrics / Text:",
        placeholder="Describe your image, video, song, or enter text for voice...",
    )

    kie_ref_url = ""
    if k_info["type"] in ["video", "image"]:
        kie_ref_url = st.text_input(
            "Reference Image URL (Optional - for Image-to-Video or Image Editing):",
            placeholder="https://example.com/photo.jpg",
        )

    st.info(f"💰 Total Cost: **{k_cost} Credits (₹{k_cost})**")

    if st.button("Generate with KIE.ai 🚀"):
        if not kie_prompt.strip():
            st.warning("Please enter a prompt first!")
        elif credits < k_cost:
            st.error(f"❌ Need {k_cost} Credits, you have {credits}.")
        else:
            with st.spinner(f"⏳ Processing on KIE.ai ({k_info['id']})... Please wait 15-60s..."):
                try:
                    payload_input = {"prompt": kie_prompt.strip()}
                    if "extra" in k_info:
                        payload_input.update(k_info["extra"])
                    if kie_ref_url.strip():
                        payload_input["image_url"] = kie_ref_url.strip()

                    result_url = run_kie_task(k_info["id"], payload_input)
                    if result_url:
                        rem_credits = deduct_credits(current_user, k_cost)
                        st.session_state.kie_result_url = result_url
                        st.session_state.kie_result_type = k_info["type"]
                        st.success(
                            f"✅ Completed! {k_cost} Credits deducted. Remaining: {rem_credits}"
                        )
                    else:
                        st.warning("Task completed, check KIE dashboard for output URL.")
                except Exception as e:
                    st.error(f"Error: {e}")

    if st.session_state.kie_result_url:
        st.subheader("✨ Generated Output:")
        r_type = st.session_state.kie_result_type
        r_url = st.session_state.kie_result_url
        if r_type == "image":
            st.image(r_url, use_container_width=True)
        elif r_type == "video":
            st.video(r_url)
        elif r_type in ["audio", "tts"]:
            st.audio(r_url)
        st.markdown(f"🔗 [Direct Download / Open Link]({r_url})")

# ==================== GEMINI IMAGE STUDIO ====================
elif ai_mode == "🖼️ Gemini Image Studio":
    st.title("🖼️ Gemini AI Image Studio")
    st.info("🎨 Image Generation via Gemini Flash Image")

    gem_img_prompt = st.text_area(
        "Enter image description:",
        placeholder="A futuristic city in Kerala at sunset, realistic 4k",
    )
    gem_img_cost = 4
    st.info(f"💰 Cost: **{gem_img_cost} Credits (₹{gem_img_cost} per image)**")

    if st.button("Generate Gemini Image 🖼️"):
        if not gem_img_prompt.strip():
            st.warning("Please enter an image prompt!")
        elif credits < gem_img_cost:
            st.error(f"❌ Need {gem_img_cost} Credits, you have {credits}.")
        else:
            with st.spinner("⏳ Generating image via Gemini..."):
                try:
                    st.session_state.gemini_img_bytes = generate_gemini_image_bytes(
                        gem_img_prompt.strip()
                    )
                    deduct_credits(current_user, gem_img_cost)
                    st.success(f"✅ Image generated & {gem_img_cost} credits deducted!")
                except Exception as e:
                    st.error(f"Error: {e}")

    if st.session_state.gemini_img_bytes is not None:
        st.image(st.session_state.gemini_img_bytes, use_container_width=True)
        st.download_button(
            label="📥 Download Image",
            data=st.session_state.gemini_img_bytes,
            file_name="kpspoint_gemini_image.png",
            mime="image/png",
        )

# ==================== GEMINI VEO (VIDEO) DEDICATED VIEW ====================
elif ai_mode == "🎬 Gemini Veo (Video)":
    st.title("🎬 Gemini Veo (Video) Studio")
    st.info("🎥 Text & Image to Video via `veo-2.0-generate-001`")

    omni_prompt = st.text_area("Enter video prompt:")
    c1, c2 = st.columns(2)
    with c1:
        dur_s = st.selectbox(
            "Duration:", [5, 6, 7, 8], index=0, format_func=lambda s: f"{s}s"
        )
    with c2:
        ratio_s = st.selectbox("Aspect Ratio:", ["16:9", "9:16"], index=0)

    img_s = st.file_uploader(
        "Upload Reference Image (Optional for Image-to-Video):",
        type=["jpg", "png", "jpeg", "webp"],
    )

    rate_val = 15
    total_bill = int(dur_s * rate_val)

    b1, b2, b3 = st.columns(3)
    with b1:
        st.metric("Rate / Sec", f"₹{rate_val}")
    with b2:
        st.metric("Duration", f"{dur_s}s")
    with b3:
        st.metric("Total Bill", f"₹{total_bill} ({total_bill} Credits)")

    if st.button("Generate Veo Video 🎬"):
        if not omni_prompt.strip():
            st.warning("Please enter a prompt!")
        elif credits < total_bill:
            st.error(f"❌ Need {total_bill} Credits, you have {credits}.")
        else:
            with st.spinner("⏳ Generating video with Gemini Veo..."):
                try:
                    v_bytes = generate_veo_video_bytes(
                        omni_prompt.strip(),
                        dur_s,
                        ratio_s,
                        img_s.getvalue() if img_s else None,
                        img_s.type if img_s else None,
                    )
                    rem = deduct_credits(current_user, total_bill)
                    st.session_state.omni_video_bytes = v_bytes
                    st.session_state.omni_last_bill = {
                        "resolution": "HD",
                        "duration": dur_s,
                        "rate": rate_val,
                        "total": total_bill,
                        "remaining": rem,
                    }
                    st.success(f"✅ Generated! Billed ₹{total_bill} ({total_bill} Credits).")
                except Exception as e:
                    st.error(f"Error: {e}")

    if st.session_state.omni_video_bytes is not None:
        st.video(st.session_state.omni_video_bytes, format="video/mp4")

# ==================== fal.ai VIDEO STUDIO ====================
elif ai_mode == "🎥 fal.ai Video Studio":
    st.title("🎥 fal.ai Advanced Video Studio")
    video_models = {
        "Seedance 2.0 Image to Video (480p)": {
            "ref": "bytedance/seedance-2.0/image-to-video",
            "rate": 31,
            "res": "480p",
        },
        "Seedance 2.0 Image to Video (720p)": {
            "ref": "bytedance/seedance-2.0/image-to-video",
            "rate": 40,
            "res": "720p",
        },
        "Seedance 2.0 Image to Video (1080p)": {
            "ref": "bytedance/seedance-2.0/image-to-video",
            "rate": 95,
            "res": "1080p",
        },
    }
    selected_v_model = st.selectbox(
        "Select Video Model & Resolution:", list(video_models.keys())
    )
    v_info = video_models[selected_v_model]
    v_prompt = st.text_area("Enter video prompt:")
    uploaded_v_img = st.file_uploader(
        "Upload Source Image:", type=["jpg", "png", "jpeg"]
    )
    duration = st.number_input("Duration (Seconds):", min_value=1, max_value=60, value=5)
    cost = int(duration * v_info["rate"])
    st.info(f"💰 Total Cost: **{cost} Credits (₹{cost})**")

    if st.button("Generate Video 🎬"):
        if not v_prompt.strip():
            st.warning("Please enter a prompt!")
        elif credits < cost:
            st.error("❌ Not enough credits!")
        else:
            with st.spinner("⏳ Generating video via fal.ai..."):
                try:
                    inputs = {
                        "prompt": v_prompt.strip(),
                        "duration": duration,
                        "resolution": v_info["res"],
                    }
                    if uploaded_v_img:
                        inputs["image_url"] = fal_client.upload(
                            uploaded_v_img.getvalue(), "image/jpeg"
                        )
                    handler = fal_client.submit(v_info["ref"], arguments=inputs)
                    result = handler.get()
                    video_url = (
                        result.get("video", {}).get("url")
                        or result.get("video_url")
                        or result[0]
                    )
                    st.video(video_url)
                    deduct_credits(current_user, cost)
                    st.success(f"✅ Video generated & {cost} credits deducted!")
                except Exception as e:
                    st.error(f"Error: {e}")

# ==================== fal.ai IMAGE STUDIO ====================
elif ai_mode == "🎨 fal.ai Image Studio":
    st.title("🎨 fal.ai Advanced Image Studio")
    image_models = {
        "FLUX.1 Schnell (₹1 per Megapixel)": {"ref": "fal-ai/flux/schnell", "cost": 1},
        "Nano Banana (₹16 per image)": {"ref": "fal-ai/nano-banana", "cost": 16},
    }
    selected_i_model = st.selectbox("Select Image Model:", list(image_models.keys()))
    i_info = image_models[selected_i_model]
    i_prompt = st.text_input("Enter image prompt:")
    st.info(f"💰 Cost: **{i_info['cost']} Credits (₹{i_info['cost']})**")

    if st.button("Generate Image 🖼️"):
        if not i_prompt.strip():
            st.warning("Please enter a prompt!")
        elif credits < i_info["cost"]:
            st.error("❌ Not enough credits!")
        else:
            with st.spinner("⏳ Generating image via fal.ai..."):
                try:
                    handler = fal_client.submit(
                        i_info["ref"], arguments={"prompt": i_prompt.strip()}
                    )
                    result = handler.get()
                    img_url = (
                        result.get("images", [{}])[0].get("url")
                        or result.get("image", {}).get("url")
                        or result[0]
                    )
                    st.image(img_url)
                    deduct_credits(current_user, i_info["cost"])
                    st.success(f"✅ Image generated & {i_info['cost']} credits deducted!")
                except Exception as e:
                    st.error(f"Error: {e}")

# ==================== fal.ai AUDIO STUDIO ====================
elif ai_mode == "🔊 fal.ai Audio Studio":
    st.title("🔊 fal.ai Audio & TTS Studio")
    audio_text = st.text_area("Enter text for TTS:")
    cost = 10
    st.info(f"💰 Cost: **{cost} Credits (₹{cost})**")

    if st.button("Generate Audio 🔊"):
        if not audio_text.strip():
            st.warning("Please enter text!")
        elif credits < cost:
            st.error("❌ Not enough credits!")
        else:
            with st.spinner("⏳ Generating audio via fal.ai..."):
                try:
                    handler = fal_client.submit(
                        "fal-ai/gemini-3.1-flash-tts",
                        arguments={"text": audio_text.strip()},
                    )
                    result = handler.get()
                    audio_url = (
                        result.get("audio", {}).get("url")
                        or result.get("audio_url")
                        or result[0]
                    )
                    st.audio(audio_url)
                    deduct_credits(current_user, cost)
                    st.success(f"✅ Audio generated & {cost} credits deducted!")
                except Exception as e:
                    st.error(f"Error: {e}")

# ==================== REPLICATE AI STUDIO ====================
elif ai_mode == "🚀 Replicate AI Studio":
    st.title("🚀 Replicate AI Studio (Images & Videos)")
    replicate_models = {
        "FLUX Schnell (Fastest Image - 2 Credits)": {
            "ref": "black-forest-labs/flux-schnell",
            "type": "image",
            "rate": 2,
        },
        "FLUX 1.1 Pro (7 Credits)": {
            "ref": "black-forest-labs/flux-1.1-pro",
            "type": "image",
            "rate": 7,
        },
        "Wan 2.1 I2V 480p (21 Credits/sec)": {
            "ref": "wavespeedai/wan-2.1-i2v-480p",
            "type": "video",
            "rate": 21,
        },
    }
    selected_rep_model = st.selectbox(
        "Select Replicate Model:", list(replicate_models.keys())
    )
    rep_info = replicate_models[selected_rep_model]
    rep_prompt = st.text_area("Enter prompt:")

    if rep_info["type"] == "image":
        cost = rep_info["rate"]
        st.info(f"💰 Cost: **{cost} Credits (₹{cost} per image)**")
        if st.button("Generate Image via Replicate 🎨"):
            if not rep_prompt.strip():
                st.warning("Please enter a prompt!")
            elif credits < cost:
                st.error("❌ Not enough credits!")
            else:
                with st.spinner("⏳ Generating image via Replicate..."):
                    try:
                        out = replicate.run(
                            rep_info["ref"], input={"prompt": rep_prompt.strip()}
                        )
                        url = out[0] if isinstance(out, list) else out
                        st.session_state.replicate_result = url
                        deduct_credits(current_user, cost)
                        st.success(f"✅ Image generated & {cost} credits deducted!")
                    except Exception as e:
                        st.error(f"Error: {e}")

    elif rep_info["type"] == "video":
        duration = st.number_input("Duration (Seconds):", min_value=1, max_value=30, value=5)
        uploaded_rep_img = st.file_uploader(
            "Upload Source Image for I2V:", type=["jpg", "png", "jpeg"]
        )
        cost = int(duration * rep_info["rate"])
        st.info(f"💰 Total Cost: **{cost} Credits (₹{cost})**")
        if st.button("Generate Video via Replicate 🎬"):
            if not rep_prompt.strip() or not uploaded_rep_img:
                st.warning("Please enter a prompt and upload an image!")
            elif credits < cost:
                st.error("❌ Not enough credits!")
            else:
                with st.spinner("⏳ Generating video via Replicate..."):
                    try:
                        out = replicate.run(
                            rep_info["ref"],
                            input={"prompt": rep_prompt.strip(), "image": uploaded_rep_img},
                        )
                        url = out[0] if isinstance(out, list) else out
                        st.session_state.replicate_result = url
                        deduct_credits(current_user, cost)
                        st.success(f"✅ Video generated & {cost} credits deducted!")
                    except Exception as e:
                        st.error(f"Error: {e}")

    if st.session_state.replicate_result is not None:
        st.subheader("Result:")
        if rep_info["type"] == "image":
            st.image(st.session_state.replicate_result)
        elif rep_info["type"] == "video":
            st.video(st.session_state.replicate_result)

കോഡ് GitHub-ൽ പേസ്റ്റ് ചെയ്ത ശേഷം ചെയ്യേണ്ട 2 കാര്യങ്ങൾ:
 * Streamlit Cloud-ൽ Settings -> Secrets തുറന്ന് KIE_API_KEY = "നിങ്ങളുടെ_KEY" ചേർത്ത് Save അമർത്തുക.
 * മുകളിൽ വലതുവശത്തുള്ള മെനുവിൽ നിന്ന് Reboot app ക്ലിക്ക് ചെയ്യുക.
