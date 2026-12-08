import io
import json
import math
import os
import time
from google import genai as google_genai
from google.genai import types as genai_types
from gtts import gTTS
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

SYSTEM_INSTRUCTION = """
You are the AI assistant for KPSPOINT AI Studio.
Rules:
1. Reply in the same language or script that the user uses to ask the question (Malayalam, English, or Manglish).
2. Be helpful, precise, and polite.
"""

# --- KIE Models & Billing Config (1 Credit = ₹1) ---
KIE_CHAT_MODELS = {
    "Gemini 4 Hydrogen (Fast)": {"id": "gemini-4-hydrogen", "cost": 1},
    "Gemini 4 Carbon (Pro)": {"id": "gemini-4-carbon", "cost": 1},
}

KIE_IMAGE_MODELS = {
    "Flux 3 Klein (Fast - 4 Cr)": {"id": "flux-3-klein", "cost": 4},
    "Nano Banana (Quality - 7 Cr)": {"id": "nano-banana", "cost": 7},
    "Ideogram V3 (Text/Poster - 6 Cr)": {"id": "ideogram-v3", "cost": 6},
    "Seedream 5.5 (5 Cr)": {"id": "seedream-5.5", "cost": 5},
}

HAPPYWAN_PRIME_GEN_RATE = {
    "480p": 13.6,
    "720p": 28.0,
    "1080p": 56.0,
}

HAPPYWAN_PRIME_REF_RATE = {
    "480p": 8.16,
    "720p": 16.8,
    "1080p": 33.6,
}

OTHER_VIDEO_BASE_RATE = {
    "bytedance/seedance-v1-lite": 5.0,
    "wan-3-0-video": 9.0,
    "gemini-omni-1.2-flash": 6.0,
    "google/gemini-omni-flash-1-2": 6.0,
}

VIDEO_RES_MULTIPLIER = {
    "480p": 1.0,
    "720p": 2.0,
    "1080p": 3.5,
}


def calculate_kie_video_credits(
    model_id: str,
    duration_sec: int,
    resolution: str = "480p",
    ref_video_sec: int = 0,
) -> dict:
  res = resolution.lower()
  gen_sec = max(1, int(duration_sec))
  ref_sec = max(0, int(ref_video_sec))

  if "happywan" in model_id.lower() and "prime" in model_id.lower():
    gen_rate = HAPPYWAN_PRIME_GEN_RATE.get(res, 28.0)
    ref_rate = HAPPYWAN_PRIME_REF_RATE.get(res, 16.8)
    gen_cost = gen_sec * gen_rate
    ref_cost = ref_sec * ref_rate
    total_credits = math.ceil(gen_cost + ref_cost)
    return {
        "total_credits": total_credits,
        "gen_cost": round(gen_cost, 2),
        "ref_cost": round(ref_cost, 2),
        "gen_rate": gen_rate,
        "ref_rate": ref_rate,
    }

  base_rate = OTHER_VIDEO_BASE_RATE.get(model_id, 6.0)
  mult = VIDEO_RES_MULTIPLIER.get(res, 1.0)
  gen_cost = base_rate * mult * gen_sec
  total_credits = math.ceil(gen_cost)
  return {
      "total_credits": total_credits,
      "gen_cost": round(gen_cost, 2),
      "ref_cost": 0.0,
      "gen_rate": round(base_rate * mult, 2),
      "ref_rate": 0.0,
  }


@st.cache_resource
def init_supabase(url_val: str, key_val: str) -> Client:
  return create_client(url_val, key_val)


@st.cache_resource
def init_genai_client(api_key_val: str):
  return google_genai.Client(api_key=api_key_val)


supabase = init_supabase(supabase_url, supabase_key)
genai_client = init_genai_client(gemini_api_key)


def generate_gemini_text(
    contents, model_name: str = "gemini-3.5-flash-lite"
) -> str:
  response = genai_client.models.generate_content(
      model=model_name,
      contents=contents,
      config=genai_types.GenerateContentConfig(
          system_instruction=SYSTEM_INSTRUCTION
      ),
  )
  return getattr(response, "text", "") or ""


# --- KIE.ai Helper Functions ---
def run_kie_chat(model_id: str, prompt_text: str) -> str:
  clean_kie_key = kie_api_key.strip()
  if not clean_kie_key:
    raise ValueError("KIE_API_KEY is empty in Streamlit Secrets!")

  headers = {
      "Authorization": f"Bearer {clean_kie_key}",
      "Content-Type": "application/json",
  }
  payload = {
      "model": model_id,
      "messages": [
          {"role": "system", "content": SYSTEM_INSTRUCTION},
          {"role": "user", "content": prompt_text},
      ],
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


def _extract_media_url(obj) -> str | None:
  if isinstance(obj, str) and obj.startswith("http"):
    return obj
  if isinstance(obj, dict):
    for key in ["url", "video_url", "image_url", "audio_url"]:
      val = obj.get(key)
      if isinstance(val, str) and val.startswith("http"):
        return val
    for key in ["resultUrls", "images", "videos", "output"]:
      val = obj.get(key)
      if isinstance(val, list) and val:
        found = _extract_media_url(val[0])
        if found:
          return found
  elif isinstance(obj, list) and obj:
    return _extract_media_url(obj[0])
  return None


def run_kie_task_and_download(
    model_id: str, input_payload: dict, max_wait: int = 240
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
      raise RuntimeError(
          f"KIE Generation Failed (No credits charged): {fail_msg}"
      )

  if not media_url:
    raise TimeoutError("KIE task timed out. Please check KIE dashboard.")

  file_resp = requests.get(media_url, timeout=120)
  file_resp.raise_for_status()
  return file_resp.content


# --- Other Provider Helper Functions ---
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
      config=genai_types.GenerateContentConfig(
          response_modalities=["IMAGE"]
      ),
  )
  for part in response.candidates[0].content.parts:
    if part.inline_data is not None:
      return part.inline_data.data
  raise ValueError("No image returned by Gemini.")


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
    ("kie_img_bytes", None),
    ("kie_vid_bytes", None),
    ("fal_img_bytes", None),
    ("rep_media_bytes", None),
    ("rep_text_out", None),
    ("omni_video_bytes", None),
    ("omni_last_bill", None),
    ("gemini_img_bytes", None),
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

    if st.button("Sign Out 🚪"):
      st.session_state.user_email = ""
      st.session_state.messages = []
      st.session_state.chat_loaded_for = ""
      st.session_state.chat_counter = 0
      st.session_state.kie_img_bytes = None
      st.session_state.kie_vid_bytes = None
      st.session_state.fal_img_bytes = None
      st.session_state.rep_media_bytes = None
      st.session_state.rep_text_out = None
      st.session_state.omni_video_bytes = None
      st.session_state.omni_last_bill = None
      st.session_state.gemini_img_bytes = None
      st.rerun()

# --- Main App UI ---
current_user = st.session_state.user_email
if not current_user:
  st.markdown(
      "<h1 style='text-align: center; color: #4F8BF9;'>🚀 Welcome to"
      " KPSPOINT AI Studio</h1>",
      unsafe_allow_html=True,
  )
  st.markdown(
      "<h3 style='text-align: center; color: gray;'>Please enter your email in"
      " the sidebar to start.</h3>",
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

# --- Sticky Mode Bar ---
ai_mode = st.radio(
    "Choose Service Category:",
    [
        "⚡ Unified Command Studio",
        "🔥 KIE.ai All-in-One Studio",
        "🎨 fal.ai Image Studio",
        "🚀 Replicate AI Studio",
    ],
    horizontal=True,
)

st.markdown("---")

# ==================== UNIFIED STUDIO BAR ====================
if ai_mode == "⚡ Unified Command Studio":
  st.markdown("### ⚡ KPSPOINT Unified Command Bar")
  st.caption(
      "Tip: Use `/kie`, `/gemimg`, `/fal`, `/rep`, `/veo`, or chat normally"
      " with **PDF, Image & Voice** via `📎`."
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
      u_duration = st.selectbox(
          "Veo Sec:", [5, 6, 7, 8], index=0, key="u_dur"
      )
    with col_o2:
      u_ratio = st.selectbox(
          "Ratio:", ["16:9", "9:16"], index=0, key="u_ratio"
      )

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

          reply_text = generate_gemini_text([
              genai_types.Part.from_bytes(
                  data=audio_bytes, mime_type=audio_mime
              ),
              (
                  "Listen to this audio and reply naturally and concisely in"
                  " the same language (Malayalam or English)."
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
          deduct_credits(current_user, 1)
          st.rerun()
        except Exception as e:
          st.error(f"Error: {e}")

  unified_prompt = st.chat_input(
      "Ask anything, ask about PDF/Image, or use /kie, /gemimg, /fal, /rep,"
      " /veo..."
  )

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
      cost = 5
      if not prompt_body:
        st.warning("Please enter a prompt after `/kie`!")
      elif credits < cost:
        st.error(f"❌ Need {cost} Credits, you have {credits}.")
      else:
        with st.spinner("🔥 Generating Image via KIE.ai (Seedream 5.5)..."):
          try:
            img_data = run_kie_task_and_download(
                "seedream-5.5", {"prompt": prompt_body}
            )
            st.session_state.kie_img_bytes = img_data
            deduct_credits(current_user, cost)
            st.rerun()
          except Exception as e:
            st.error(f"Error: {e}")

    elif raw_text.lower().startswith("/fal"):
      prompt_body = raw_text[4:].strip()
      cost = 5
      if not prompt_body:
        st.warning("Please enter a prompt after `/fal`!")
      elif credits < cost:
        st.error(f"❌ Need {cost} Credits, you have {credits}.")
      else:
        with st.spinner("🎨 Generating Image via fal.ai..."):
          try:
            fal_data = generate_fal_image_bytes(prompt_body, u_ratio)
            st.session_state.fal_img_bytes = fal_data
            deduct_credits(current_user, cost)
            st.rerun()
          except Exception as e:
            st.error(f"Error: {e}")

    elif raw_text.lower().startswith("/rep"):
      prompt_body = raw_text[4:].strip()
      cost = 6
      if not prompt_body:
        st.warning("Please enter a prompt after `/rep`!")
      elif credits < cost:
        st.error(f"❌ Need {cost} Credits, you have {credits}.")
      else:
        with st.spinner("🚀 Running Replicate..."):
          try:
            kind, out_val = run_replicate_media(
                "black-forest-labs/flux-schnell", {"prompt": prompt_body}
            )
            if kind == "media_bytes":
              st.session_state.rep_media_bytes = out_val
              st.session_state.rep_text_out = None
            else:
              st.session_state.rep_text_out = out_val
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
            display_msg = (
                f"📄 [{pop_pdf.name}] {raw_text}" if pdf_bytes else raw_text
            )
            st.session_state.messages.append({
                "role": "user",
                "content": display_msg,
                "image": img_bytes,
                "audio": audio_bytes,
                "autoplay": False,
            })
            save_chat_message(current_user, "user", display_msg)

            if pdf_bytes:
              reply_text = generate_gemini_text([
                  genai_types.Part.from_bytes(
                      data=pdf_bytes, mime_type="application/pdf"
                  ),
                  raw_text,
              ])
            elif img_bytes:
              reply_text = generate_gemini_text([
                  genai_types.Part.from_bytes(
                      data=img_bytes, mime_type=img_mime
                  ),
                  raw_text,
              ])
            elif audio_bytes:
              reply_text = generate_gemini_text([
                  genai_types.Part.from_bytes(
                      data=audio_bytes, mime_type=audio_mime
                  ),
                  raw_text,
              ])
            else:
              history_contents = []
              for m in st.session_state.messages[:-1]:
                role_label = (
                    "User" if m.get("role") == "user" else "Assistant"
                )
                if m.get("content"):
                  history_contents.append(f"{role_label}: {m['content']}")
              history_contents.append(f"User: {raw_text}")
              reply_text = generate_gemini_text("\n".join(history_contents))

            st.session_state.messages.append({
                "role": "assistant",
                "content": reply_text,
                "image": None,
                "audio": None,
                "autoplay": False,
            })
            save_chat_message(current_user, "assistant", reply_text)
            deduct_credits(current_user, 1)
            st.rerun()
          except Exception as e:
            st.error(f"Error: {e}")

# ==================== KIE.AI ALL-IN-ONE STUDIO ====================
elif ai_mode == "🔥 KIE.ai All-in-One Studio":
  st.markdown("### 🔥 KIE.ai All-in-One Studio (1 Credit = ₹1)")
  kie_service = st.radio(
      "Select KIE Tool:",
      ["💬 AI Chat", "🖼️ Image Generator", "🎬 Video Generator"],
      horizontal=True,
  )

  if kie_service == "💬 AI Chat":
    chat_label = st.selectbox(
        "Choose Chat Model:", list(KIE_CHAT_MODELS.keys())
    )
    chat_model_id = KIE_CHAT_MODELS[chat_label]["id"]
    chat_prompt = st.text_area("Enter your message / prompt:")

    if st.button("Send Message 🚀"):
      if not chat_prompt.strip():
        st.warning("Please enter a prompt.")
      elif credits < 1:
        st.error("❌ Not enough credits.")
      else:
        with st.spinner("🤖 Thinking via KIE.ai..."):
          try:
            reply = run_kie_chat(chat_model_id, chat_prompt.strip())
            rem = deduct_credits(current_user, 1)
            st.success(
                f"Reply Generated (1 Credit / ₹1 used | Remaining: {rem}"
                " Credits)"
            )
            st.markdown(reply)
          except Exception as e:
            st.error(f"Error: {e}")

  elif kie_service == "🖼️ Image Generator":
    img_label = st.selectbox(
        "Choose Image Model:", list(KIE_IMAGE_MODELS.keys())
    )
    img_model_id = KIE_IMAGE_MODELS[img_label]["id"]
    img_cost = KIE_IMAGE_MODELS[img_label]["cost"]
    img_prompt = st.text_area("Describe the image you want:")
    img_ratio = st.selectbox(
        "Aspect Ratio:", ["1:1", "16:9", "9:16", "4:3"]
    )

    st.info(f"💳 **Estimated Bill:** {img_cost} Credits (₹{img_cost})")

    if st.button(f"Generate Image ({img_cost} Credits) 🎨"):
      if not img_prompt.strip():
        st.warning("Please enter an image prompt.")
      elif credits < img_cost:
        st.error(f"❌ Need {img_cost} Credits, you have {credits}.")
      else:
        with st.spinner("🎨 Generating Image via KIE.ai..."):
          try:
            img_bytes = run_kie_task_and_download(
                img_model_id,
                {"prompt": img_prompt.strip(), "aspect_ratio": img_ratio},
            )
            rem = deduct_credits(current_user, img_cost)
            st.session_state.kie_img_bytes = img_bytes
            st.image(img_bytes, caption=f"Generated by {img_model_id}")
            st.caption(
                f"🧾 **Bill:** {img_cost} Credits (₹{img_cost}) | Remaining"
                f" Balance: {rem} Credits"
            )
            st.download_button(
                "📥 Download Image",
                data=img_bytes,
                file_name="kpspoint_kie_image.png",
                mime="image/png",
            )
          except Exception as e:
            st.error(f"Error: {e}")

  else:
    vid_model = st.selectbox(
        "Choose Video Model:",
        [
            "happywan-prime",
            "bytedance/seedance-v1-lite",
            "wan-3-0-video",
            "gemini-omni-1.2-flash",
            "google/gemini-omni-flash-1-2",
        ],
    )
    vid_mode = st.selectbox(
        "Video Mode:",
        ["Text to Video", "Image to Video", "Reference Video"],
    )
    col_r, col_d = st.columns(2)
    with col_r:
      vid_res = st.selectbox("Resolution (Pixel):", ["480p", "720p", "1080p"])
    with col_d:
      vid_dur = st.number_input(
          "Generated Duration (seconds):", min_value=2, max_value=30, value=5
      )

    image_url_input = ""
    ref_video_url_input = ""
    ref_video_sec = 0

    if vid_mode == "Image to Video":
      image_url_input = st.text_input(
          "Source Image URL (publicly accessible HTTPS URL):"
      )
    elif vid_mode == "Reference Video":
      ref_video_url_input = st.text_input(
          "Reference Video URL (publicly accessible HTTPS URL):"
      )
      ref_video_sec = st.number_input(
          "Reference Video Duration (seconds):",
          min_value=1,
          max_value=30,
          value=3,
      )

    vid_prompt = st.text_area("Describe the video scene & motion:")

    bill = calculate_kie_video_credits(
        model_id=vid_model,
        duration_sec=int(vid_dur),
        resolution=vid_res,
        ref_video_sec=int(ref_video_sec),
    )

    bill_lines = [
        f"💳 **Estimated Bill:** **{bill['total_credits']} Credits"
        f" (₹{bill['total_credits']})**",
        f"- Generated ({int(vid_dur)}s @ {vid_res}): {bill['gen_cost']} Credits",
    ]
    if ref_video_sec > 0 and "happywan" in vid_model.lower():
      bill_lines.append(
          f"- Reference Video ({int(ref_video_sec)}s @ {vid_res}):"
          f" {bill['ref_cost']} Credits"
      )
    st.info("\n".join(bill_lines))

    if st.button(f"Generate Video ({bill['total_credits']} Credits) 🎬"):
      total_needed = bill["total_credits"]
      if not vid_prompt.strip():
        st.warning("Please enter a video prompt.")
      elif credits < total_needed:
        st.error(f"❌ Need {total_needed} Credits, you have {credits}.")
      elif vid_mode == "Image to Video" and not image_url_input.strip():
        st.warning("Please provide a Source Image URL for Image to Video.")
      elif vid_mode == "Reference Video" and not ref_video_url_input.strip():
        st.warning("Please provide a Reference Video URL for Reference Video.")
      else:
        with st.spinner(
            "🎬 Generating Video via KIE.ai (this may take a minute)..."
        ):
          try:
            payload_input = {
                "prompt": vid_prompt.strip(),
                "duration": int(vid_dur),
                "resolution": vid_res,
            }
            if vid_mode == "Image to Video":
              payload_input["image_url"] = image_url_input.strip()
            elif vid_mode == "Reference Video":
              payload_input["video_url"] = ref_video_url_input.strip()
              payload_input["ref_duration"] = int(ref_video_sec)

            vid_bytes = run_kie_task_and_download(
                vid_model, payload_input, max_wait=240
            )
            rem = deduct_credits(current_user, total_needed)
            st.session_state.kie_vid_bytes = vid_bytes
            st.video(vid_bytes, format="video/mp4")
            st.success(
                f"🧾 **Final Bill:** {total_needed} Credits"
                f" (₹{total_needed}) | Remaining Balance: {rem} Credits"
            )
            st.download_button(
                "📥 Download Video",
                data=vid_bytes,
                file_name="kpspoint_kie_video.mp4",
                mime="video/mp4",
            )
          except Exception as e:
            st.error(f"Error: {e}")

# ==================== FAL.AI IMAGE STUDIO ====================
elif ai_mode == "🎨 fal.ai Image Studio":
  st.markdown("### 🎨 fal.ai Image Studio (1 Credit = ₹1)")
  fal_prompt = st.text_area("Describe the image you want:")
  fal_ratio = st.selectbox(
      "Aspect Ratio:", ["1:1", "16:9", "9:16", "4:3"]
  )
  fal_cost = 5

  st.info(f"💳 **Estimated Bill:** {fal_cost} Credits (₹{fal_cost})")

  if st.button(f"Generate via fal.ai ({fal_cost} Credits) 🎨"):
    if not fal_prompt.strip():
      st.warning("Please enter a prompt.")
    elif credits < fal_cost:
      st.error(f"❌ Need {fal_cost} Credits, you have {credits}.")
    else:
      with st.spinner("🎨 Generating Image via fal.ai..."):
        try:
          fal_img_bytes = generate_fal_image_bytes(
              fal_prompt.strip(), fal_ratio
          )
          rem = deduct_credits(current_user, fal_cost)
          st.session_state.fal_img_bytes = fal_img_bytes
          st.image(fal_img_bytes, caption="Generated by fal.ai")
          st.caption(
              f"🧾 **Bill:** {fal_cost} Credits (₹{fal_cost}) | Remaining"
              f" Balance: {rem} Credits"
          )
          st.download_button(
              "📥 Download Image",
              data=fal_img_bytes,
              file_name="kpspoint_fal_image.png",
              mime="image/png",
          )
        except Exception as e:
          st.error(f"Error: {e}")

# ==================== REPLICATE AI STUDIO ====================
elif ai_mode == "🚀 Replicate AI Studio":
  st.markdown("### 🚀 Replicate AI Studio (1 Credit = ₹1)")
  rep_model = st.text_input(
      "Replicate Model Slug:", value="black-forest-labs/flux-schnell"
  )
  rep_prompt = st.text_area("Enter your prompt:")
  rep_cost = 6

  st.info(f"💳 **Estimated Bill:** {rep_cost} Credits (₹{rep_cost})")

  if st.button(f"Run Replicate ({rep_cost} Credits) 🚀"):
    if not rep_model.strip() or not rep_prompt.strip():
      st.warning("Please enter both model slug and prompt.")
    elif credits < rep_cost:
      st.error(f"❌ Need {rep_cost} Credits, you have {credits}.")
    else:
      with st.spinner("🚀 Running Replicate model..."):
        try:
          kind, out_val = run_replicate_media(
              rep_model.strip(), {"prompt": rep_prompt.strip()}
          )
          rem = deduct_credits(current_user, rep_cost)
          st.caption(
              f"🧾 **Bill:** {rep_cost} Credits (₹{rep_cost}) | Remaining"
              f" Balance: {rem} Credits"
          )
          if kind == "media_bytes":
            st.session_state.rep_media_bytes = out_val
            st.image(out_val, caption=f"Generated by {rep_model.strip()}")
            st.download_button(
                "📥 Download Result",
                data=out_val,
                file_name="kpspoint_replicate_output.png",
                mime="image/png",
            )
          else:
            st.session_state.rep_text_out = out_val
            st.markdown(out_val)
        except Exception as e:
          st.error(f"Error: {e}")
