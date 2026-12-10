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
admin_emails_raw = get_secret_value("ADMIN_EMAILS")
ADMIN_EMAILS = {
    e.strip().lower()
    for e in (
        admin_emails_raw
        or "kalathingalpalliyali@gmail.com,admin@kpspoint.com"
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

# --- Endpoints & Rate Constants (₹95 / USD, 1 Credit = ₹1) ---
GEMINI_4_NEON_CHAT_URL = (
    "https://api.kie.ai/gemini-4-neon-openai/v1/chat/completions"
)
KIE_CREATE_TASK_URL = "https://api.kie.ai/api/v1/jobs/createTask"
KIE_RECORD_INFO_URL = "https://api.kie.ai/api/v1/jobs/recordInfo"

USD_TO_INR_RATE = 95.0
DEFAULT_MARKUP_MULT = 1.65

CHAT_CREDIT_COST = 1
VOICE_TTS_CREDIT_COST = 2

KLING_40_FLASH_MODEL_ID = "kling-4.0/flash-keyframe-to-video"
KLING_40_NO_VIDEO_USD_PER_SEC = 0.085  # 17 credits/s
KLING_40_WITH_VIDEO_USD_PER_SEC = 0.0565  # 11.3 credits/s

VEO31_LITE_USD_PER_VIDEO = {
    "720P": 0.15,  # 30 credits
    "1080P": 0.175,  # 35 credits
    "4K": 0.75,  # 150 credits
}

SUNBURST_TEXT_IN_USD_PER_1M = 4.50
SUNBURST_IMG_IN_USD_PER_1M = 7.20
SUNBURST_IMG_OUT_USD_PER_1M = 27.00
SVG_AUTHOR_RATES_USD_PER_1M = {
    "gpt-5.6-luna": (0.18, 1.08),
    "gpt-6-sol": (1.80, 9.00),
    "gpt-5.6-terra": (1.80, 10.80),
}

KIE_CHAT_MODELS = {
    "Gemini 4 Neon (2 Cr / ₹2)": {
        "id": "gemini-4-neon",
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
    "Nano Banana 2.1 (6 Cr / ₹6)": {"id": "nano-banana-2", "cost": 8},
    "GPT Image 2 Economy T2I (8 Cr / ₹8)": {
        "id": "gpt-image-2-text-to-image",
        "cost": 6,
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

    "Wan 3.0 (5s with Audio) (210 Cr / ₹210)": {
        "id": "happywan/video-prime",
        "base_credits": 210,
        "base_sec": 5,
        "default_res": "1080",
    },
    "Kling 4.0 / Seedance 2.5 (5s) (115 Cr / ₹115)": {
        "id": "kling-4.0",
        "base_credits": 115,
        "base_sec": 5,
        "default_res": "1080p",
    },
}

KIE_MUSIC_MODELS = {
    "Suno V6 (Full Song) (18 Cr / ₹18)": {"id": "suno-v6", "cost": 18},
}

RES_FACTORS = {
    "480p": 0.75,
    "720p": 1.0,
    "1080p": 1.35,
    "4k": 2.5,
}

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
        "Feature & Model": "Video: Kling 4.0 Flash (720P, No Video)",
        "Bill (Credits / INR)": "14 Cr/s (₹14/s) × output s (@ ₹95/$)",
    },
    {
        "Feature & Model": "Video: Kling 4.0 Flash (720P, With Video)",
        "Bill (Credits / INR)": (
            "9 Cr/s (₹9/s) × billable s (2×out or in+out)"
        ),
    },
    {
        "Feature & Model": "Video: Veo 3.1 Lite (720P / 1080P / 4K)",
        "Bill (Credits / INR)": "24 Cr / 28 Cr / 118 Cr per video (@ ₹95/$)",
    },
    {
        "Feature & Model": "Video: Grok Imagine 1.5 (480p / 720p / 1080p - 5s)",
        "Bill (Credits / INR)": "18 Cr / 30 Cr / 45 Cr per video",
    },
    {
        "Feature & Model": "Video: Wan 3.0 (5s with Audio)",
        "Bill (Credits / INR)": "55 Credits (₹55) / video",
    },
    {
        "Feature & Model": "Video: Kling 4.0 / Seedance 2.5 (5s)",
        "Bill (Credits / INR)": "115 Credits (₹115) / video",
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
  lower_url = clean_url.lower().split("?")[0]
  if lower_url.endswith((".webp", ".heic", ".avif", ".svg")):
    raise ValueError(
        "Unsupported image format (.webp/.heic). Use a .png or .jpg HTTPS URL."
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


def calculate_kling_40_flash_credits(
    output_duration_sec: int,
    has_video_input: bool = False,
    input_video_durations_sec: list[float] | None = None,
    usd_rate: float = USD_TO_INR_RATE,
    markup_mult: float = DEFAULT_MARKUP_MULT,
) -> dict:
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


def calculate_veo31_lite_credits(
    resolution: str = "720P",
    usd_rate: float = USD_TO_INR_RATE,
    markup_mult: float = DEFAULT_MARKUP_MULT,
) -> dict:
  res_key = (resolution or "720P").strip().upper()
  if res_key not in VEO31_LITE_USD_PER_VIDEO:
    res_key = "720P"
  base_usd = VEO31_LITE_USD_PER_VIDEO[res_key]
  base_inr = base_usd * float(usd_rate)
  charged_credits = max(1, int(math.ceil(base_inr * float(markup_mult))))
  return {
      "resolution": res_key,
      "credits": charged_credits,
      "base_usd": base_usd,
      "base_inr": round(base_inr, 2),
  }


def calculate_sunburst_credits(
    est_output_tokens: int = 1500,
    est_text_input_tokens: int = 120,
    est_image_input_tokens: int = 0,
    is_svg: bool = False,
    svg_author: str = "gpt-5.6-luna",
    svg_author_in_tokens: int = 200,
    svg_author_out_tokens: int = 1500,
    usd_rate: float = USD_TO_INR_RATE,
    markup_mult: float = DEFAULT_MARKUP_MULT,
) -> dict:
  base_usd = (
      (max(0, est_text_input_tokens) * SUNBURST_TEXT_IN_USD_PER_1M)
      + (max(0, est_image_input_tokens) * SUNBURST_IMG_IN_USD_PER_1M)
      + (max(0, est_output_tokens) * SUNBURST_IMG_OUT_USD_PER_1M)
  ) / 1_000_000.0
  if is_svg:
    a_in_rate, a_out_rate = SVG_AUTHOR_RATES_USD_PER_1M.get(
        svg_author, SVG_AUTHOR_RATES_USD_PER_1M["gpt-5.6-luna"]
    )
    base_usd += (
        (max(0, svg_author_in_tokens) * a_in_rate)
        + (max(0, svg_author_out_tokens) * a_out_rate)
    ) / 1_000_000.0
  base_inr = base_usd * float(usd_rate)
  charged_credits = max(2, int(math.ceil(base_inr * float(markup_mult))))
  return {
      "credits": charged_credits,
      "base_inr": round(base_inr, 2),
      "base_usd": round(base_usd, 6),
  }


def calculate_video_credits(
    preset_key: str,
    duration_sec: int,
    resolution: str,
    ref_video_sec: int = 0,
) -> dict:
  if preset_key == "Kling 4.0 Flash (720p, 3–20s)":
    k4_bill = calculate_kling_40_flash_credits(
        output_duration_sec=duration_sec,
        has_video_input=bool(ref_video_sec and ref_video_sec > 0),
        input_video_durations_sec=[float(ref_video_sec)]
        if ref_video_sec and ref_video_sec > 0
        else None,
    )
    return {
        "total_credits": k4_bill["credits"],
        "gen_cost": k4_bill["base_inr"],
        "ref_cost": 0.0,
        "billable_seconds": k4_bill["billable_seconds"],
    }

  if preset_key.startswith("Google Veo 3.1 Lite"):
    res_tag = "4K" if "(4K)" in preset_key else ("1080P" if "(1080P)" in preset_key else "720P")
    v_bill = calculate_veo31_lite_credits(resolution=res_tag)
    return {
        "total_credits": v_bill["credits"],
        "gen_cost": v_bill["base_inr"],
        "ref_cost": 0.0,
        "billable_seconds": float(max(1, int(duration_sec))),
    }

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


def run_gemini_4_neon_chat(
    prompt_text: str, reasoning_effort: str = "high"
) -> str:
  clean_kie_key = kie_api_key.strip()
  if not clean_kie_key:
    raise ValueError("KIE_API_KEY is empty in Streamlit Secrets!")

  resp = requests.post(
      GEMINI_4_NEON_CHAT_URL,
      headers={
          "Authorization": f"Bearer {clean_kie_key}",
          "Content-Type": "application/json",
      },
      json={
          "messages": [
              {"role": "system", "content": SYSTEM_INSTRUCTION},
              {"role": "user", "content": prompt_text},
          ],
          "reasoning_effort": reasoning_effort,
          "stream": False,
      },
      timeout=180,
  )
  if resp.status_code == 401:
    raise RuntimeError(
        "KIE API Key Error (401 Unauthorized): Check KIE_API_KEY in Streamlit"
        " Secrets."
    )
  resp.raise_for_status()
  data = resp.json()
  choices = data.get("choices") or []
  if not choices:
    raise RuntimeError(f"Unexpected Gemini 4 Neon response: {data}")
  msg_obj = choices[0].get("message") or {}
  reply = (msg_obj.get("content") or "").strip()
  if not reply:
    raise RuntimeError(f"Empty reply from Gemini 4 Neon: {data}")
  return reply


def run_kie_chat(
    model_id: str, prompt_text: str, reasoning_effort: str = "high"
) -> str:
  if "neon" in (model_id or "").lower():
    return run_gemini_4_neon_chat(
        prompt_text=prompt_text, reasoning_effort=reasoning_effort
    )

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


def generate_gemini_text(
    contents,
    model_name: str = "gemini-4-hydrogen",
    reasoning_effort: str = "high",
) -> str:
  try:
    if isinstance(contents, str):
      return run_kie_chat(
          model_name, contents, reasoning_effort=reasoning_effort
      )
    response = genai_client.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents=contents,
        config=genai_types.GenerateContentConfig(
            system_instruction=SYSTEM_INSTRUCTION
        ),
    )
    return getattr(response, "text", "") or ""
  except Exception:
    response = genai_client.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents=contents,
        config=genai_types.GenerateContentConfig(
            system_instruction=SYSTEM_INSTRUCTION
        ),
    )
    return getattr(response, "text", "") or ""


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

  create_url = KIE_CREATE_TASK_URL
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

  status_url = f"{KIE_RECORD_INFO_URL}?taskId={task_id}"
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


def build_upi_uri(
    upi_id: str,
    payee_name: str,
    amount_inr: float,
    note: str = "",
    tx_ref: str = "",
) -> str:
  clean_vpa = (upi_id or "").strip()
  if not clean_vpa or "@" not in clean_vpa:
    raise ValueError("Enter a valid UPI ID (e.g., name@bank).")
  clean_name = (payee_name or "KPSPOINT AI").strip()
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


def add_user_credits(email, amount):
  current_credits = get_user_credits(email)
  if current_credits is None:
    return 0
  new_credits = int(current_credits + max(0, int(amount)))
  supabase.table("subscriptions").update({"credits": new_credits}).eq(
      "email", email
  ).execute()
  return new_credits


def deduct_credits(email, amount):
  current_credits = get_user_credits(email)
  if current_credits is None:
    return 0
  new_credits = max(0, int(current_credits - int(amount)))
  supabase.table("subscriptions").update({"credits": new_credits}).eq(
      "email", email
  ).execute()
  return new_credits


def record_utr_and_credit(
    email: str, amount_inr: int, utr: str, tx_ref: str = ""
) -> tuple[bool, str]:
  clean_utr = (utr or "").strip().upper()
  if len(clean_utr) < 8:
    return False, "ശരിയായ UPI UTR / Transaction ID നൽകുക (കുറഞ്ഞത് 8 അക്ഷരം)."

  used_session = set(st.session_state.get("used_upi_utrs", []))
  if clean_utr in used_session:
    return False, "ഈ UTR ഇതിനകം ഉപയോഗിച്ചതാണ്."

  try:
    existing = (
        supabase.table("upi_transactions")
        .select("utr")
        .eq("utr", clean_utr)
        .execute()
    )
    if getattr(existing, "data", None):
      return False, "ഈ UTR ഡാറ്റാബേസിൽ ഇതിനകം രജിസ്റ്റർ ചെയ്തിട്ടുണ്ട്."
  except Exception:
    pass

  log_row = {
      "email": email,
      "utr": clean_utr,
      "tx_ref": tx_ref,
      "amount_inr": int(amount_inr),
      "status": "credited",
  }

  try:
    supabase.table("upi_transactions").insert(log_row).execute()
  except Exception:
    pass

  st.session_state.used_upi_utrs = list(used_session) + [clean_utr]
  st.session_state.local_upi_logs = [log_row] + st.session_state.get(
      "local_upi_logs", []
  )

  added_cr = max(1, int(amount_inr))
  new_bal = add_user_credits(email, added_cr)
  st.session_state.last_bill_banner = (
      f"UPI UTR Verified ({clean_utr}) | +{added_cr} Credits | Balance:"
      f" {new_bal}"
  )
  return True, f"✅ {added_cr} Credits ചേർത്തു! പുതിയ ബാലൻസ്: {new_bal}"


def render_admin_utr_logs(email: str) -> None:
  if (email or "").strip().lower() not in ADMIN_EMAILS:
    return
  st.markdown("---")
  st.subheader("🛡️ Admin — Customer UPI & UTR Logs")
  rows = []
  try:
    resp = (
        supabase.table("upi_transactions")
        .select("*")
        .order("id", desc=True)
        .limit(100)
        .execute()
    )
    rows = getattr(resp, "data", None) or []
  except Exception:
    pass
  if not rows:
    rows = st.session_state.get("local_upi_logs", [])
  if rows:
    st.dataframe(pd.DataFrame(rows), use_container_width=True)
  else:
    st.info("ഇതുവരെ UTR എൻട്രികൾ വന്നിട്ടില്ല.")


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
    ("kie_music_bytes", None),
    ("fal_img_bytes", None),
    ("rep_media_bytes", None),
    ("rep_text_out", None),
    ("last_bill_banner", ""),
    ("upi_qr_png_bytes", None),
    ("upi_qr_uri", ""),
    ("used_upi_utrs", []),
    ("local_upi_logs", []),
]:
  if key not in st.session_state:
    st.session_state[key] = default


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
        "Select Payment Method:",
        ["UPI (India - QR / ID)", "PayPal (Global / USD)"],
    )

    if payment_gateway == "UPI (India - QR / ID)":
      st.write(
          "**Rate:** ₹1 = 1 Credit (Minimum ₹100)\n*Scan QR or Pay via"
          " GPay/PhonePe/Paytm*"
      )
      upi_amount = st.number_input(
          "Enter amount in INR (Min ₹100):",
          min_value=100.0,
          step=10.0,
          value=100.0,
      )
      upi_credits = int(upi_amount)
      st.info(f"🎁 You will get: **{upi_credits} Credits**")

      tx_ref_code = f"KPS{int(time.time())}"
      qr_uri = build_upi_uri(
          upi_id=upi_id_secret,
          payee_name="KPSPOINT AI",
          amount_inr=float(upi_amount),
          note="KPSPOINT AI Credits",
          tx_ref=tx_ref_code,
      )
      qr_img_bytes = make_upi_qr_png(qr_uri)

      st.markdown("### 📌 UPI Payment Details & QR")
      st.markdown(f"**UPI ID:** `{upi_id_secret}`")
      st.image(
          qr_img_bytes,
          caption=f"Scan to pay ₹{int(upi_amount)} to {upi_id_secret}",
          width=220,
      )
      st.download_button(
          "📥 Download UPI QR PNG",
          data=qr_img_bytes,
          file_name="kpspoint_upi_qr.png",
          mime="image/png",
          key="sb_dl_upi_qr",
      )

      upi_link = (
          f"upi://pay?pa={upi_id_secret}&pn=KPSPOINT%20AI&am={upi_amount}&cu=INR&tr={tx_ref_code}"
      )
      st.markdown(
          f"👉 <a href='{upi_link}' target='_blank' style='color: #4F8BF9; font-size: 16px; font-weight: bold;'>Click here to pay via UPI App 🚀</a>",
          unsafe_allow_html=True,
      )

      st.markdown("---")
      utr_val = st.text_input(
          "Enter UPI UTR / Ref ID after payment:",
          placeholder="e.g. 612345678901",
          key="sb_upi_utr_input",
      )
      if st.button("⚡ Claim Credits with UTR", key="sb_btn_claim_utr"):
        ok, msg = record_utr_and_credit(
            email=user_email,
            amount_inr=upi_credits,
            utr=utr_val,
            tx_ref=tx_ref_code,
        )
        if ok:
          st.success(msg)
          st.rerun()
        else:
          st.error(msg)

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
  st.caption(
      "Chat / PDF: **1–2 Cr** | Voice TTS: **+2 Cr (₹2)** | `/kie` Seedream"
      " 5.5: **5 Cr (₹5)** | `/fal`: **6 Cr (₹6)** | `/rep`: **8 Cr (₹8)**"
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

  with st.popover("📎 Attach PDF / Image / Voice"):
    pop_pdf = st.file_uploader(
        "Upload PDF Document (for AI Q&A & Summary):",
        type=["pdf"],
        key="unified_pdf_uploader",
    )
    if pop_pdf is not None:
      st.success(f"📄 Attached PDF: {pop_pdf.name}")

    pop_img = st.file_uploader(
        "Upload Image (for Chat):",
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
          options=[("ML", "ml"), ("EN", "en")],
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
    voice_total_cost = CHAT_CREDIT_COST + (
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
          rem = deduct_credits(current_user, voice_total_cost)
          st.session_state.last_bill_banner = format_bill_summary(
              "Voice Chat + TTS", voice_total_cost, rem
          )
          st.rerun()
        except Exception as e:
          st.error(f"Error: {e}")

  unified_prompt = st.chat_input(
      "Ask anything, ask about PDF/Image, or use /kie, /fal, /rep..."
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
                "seedream/5-5-text-to-image",
                {"prompt": prompt_body, "aspect_ratio": u_ratio},
            )
            st.session_state.kie_img_bytes = img_data
            rem = deduct_credits(current_user, cost)
            st.session_state.last_bill_banner = format_bill_summary(
                "Image: Seedream 5.5", cost, rem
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
      chat_cost = CHAT_CREDIT_COST + (
          VOICE_TTS_CREDIT_COST if voice_reply_enabled else 0
      )
      if credits < chat_cost:
        st.error(f"❌ Need {chat_cost} Credits, you have {credits}.")
      else:
        with st.spinner("⏳ AI is thinking..."):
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
            contents_payload.append(raw_text)

            model_input = (
                raw_text
                if (
                    pdf_bytes is None
                    and img_bytes is None
                    and audio_bytes is None
                )
                else contents_payload
            )
            reply_text = generate_gemini_text(model_input)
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
            st.session_state.last_bill_banner = format_bill_summary(
                "Unified Chat", chat_cost, rem
            )
            st.rerun()
          except Exception as e:
            st.error(f"Error: {e}")

# ==================== KIE.AI ALL-IN-ONE STUDIO ====================
elif ai_mode == "🔥 KIE.ai All-in-One Studio":
  st.markdown("### 🔥 KIE.ai All-in-One Studio")
  kie_tab = st.tabs([
      "💬 AI Chat (Gemini 4 Neon)",
      "🎨 Images (Seedream / GPT 2.6)",
      "🎬 Video (Kling 4.0 Flash / Veo 3.1)",
      "🎵 Music (Suno V6)",
  ])

  with kie_tab[0]:
    c_model_label = st.selectbox(
        "Select Chat Model:", list(KIE_CHAT_MODELS.keys()), key="kie_chat_sel"
    )
    c_cfg = KIE_CHAT_MODELS[c_model_label]
    effort_val = st.selectbox(
        "Reasoning Effort (Gemini 4 Neon):",
        ["low", "medium", "high", "xhigh"],
        index=2,
        key="kie_neon_effort",
    )
    chat_q = st.text_area(
        "Enter your prompt:",
        placeholder="Ask anything in Malayalam or English...",
        key="kie_chat_prompt",
    )
    if st.button(f"Send ({c_cfg['cost']} Cr)", key="btn_kie_chat_send"):
      if not (chat_q or "").strip():
        st.warning("Please enter a prompt.")
      elif credits < c_cfg["cost"]:
        st.error(f"❌ Need {c_cfg['cost']} Credits.")
      else:
        with st.spinner("⏳ Generating response..."):
          try:
            ans = run_kie_chat(
                c_cfg["id"], chat_q.strip(), reasoning_effort=effort_val
            )
            rem = deduct_credits(current_user, c_cfg["cost"])
            st.session_state.last_bill_banner = format_bill_summary(
                c_model_label, c_cfg["cost"], rem
            )
            st.markdown(ans)
          except Exception as e:
            st.error(f"Error: {e}")

  with kie_tab[1]:
    img_model_label = st.selectbox(
        "Select Image Model:",
        list(KIE_IMAGE_MODELS.keys()),
        key="kie_img_sel",
    )
    img_cfg = KIE_IMAGE_MODELS[img_model_label]
    img_prompt = st.text_area(
        "Image Prompt:",
        placeholder="Describe the image you want to generate...",
        key="kie_img_prompt",
    )
    img_ar = st.selectbox(
        "Aspect Ratio:",
        ["1:1", "16:9", "9:16", "4:3", "3:4"],
        index=0,
        key="kie_img_ar",
    )
    ref_img_url = st.text_input(
        "Reference / Input Image URL (HTTPS .png or .jpg — for I2I):",
        placeholder="https://example.com/input.png",
        key="kie_img_ref_url",
    )
    if "Sunburst" in img_model_label:
      sb_bill = calculate_sunburst_credits()
      st.caption(
          f"Estimated Sunburst Charge (@ ₹95/$): **{sb_bill['credits']} Credits"
          f" (₹{sb_bill['credits']})** | Base: ₹{sb_bill['base_inr']}"
      )

    if st.button(
        f"Generate Image ({img_cfg['cost']} Cr)", key="btn_kie_gen_img"
    ):
      if not (img_prompt or "").strip():
        st.warning("Please enter a prompt.")
      elif credits < img_cfg["cost"]:
        st.error(f"❌ Need {img_cfg['cost']} Credits.")
      else:
        with st.spinner(f"🎨 Generating with {img_model_label}..."):
          try:
            payload = {
                "prompt": img_prompt.strip(),
                "aspect_ratio": img_ar,
                "output_format": "png",
            }
            if (ref_img_url or "").strip():
              clean_u = _validate_https_image_url(ref_img_url)
              payload["image_url"] = clean_u
              payload["input_urls"] = [clean_u]
            img_bytes = run_kie_task_and_download(img_cfg["id"], payload)
            st.session_state.kie_img_bytes = img_bytes
            rem = deduct_credits(current_user, img_cfg["cost"])
            st.session_state.last_bill_banner = format_bill_summary(
                img_model_label, img_cfg["cost"], rem
            )
            st.image(img_bytes, caption=img_model_label)
            st.download_button(
                "📥 Download Image",
                data=img_bytes,
                file_name="kpspoint_ai_image.png",
                mime="image/png",
                key="dl_kie_tab_img",
            )
          except Exception as e:
            st.error(f"Error: {e}")

  with kie_tab[2]:
    vid_preset = st.selectbox(
        "Select Video Model / Preset:",
        list(KIE_VIDEO_MODELS.keys()),
        key="kie_vid_sel",
    )
    vid_cfg = KIE_VIDEO_MODELS[vid_preset]
    vid_prompt = st.text_area(
        "Video Prompt:",
        placeholder="Smooth commercial camera movement...",
        key="kie_vid_prompt",
    )
    vid_first_frame = st.text_input(
        "First-Frame / Reference Image URL (HTTPS .png or .jpg):",
        placeholder="https://example.com/first-frame.png",
        key="kie_vid_frame_url",
    )
    col_vd1, col_vd2, col_vd3 = st.columns(3)
    with col_vd1:
      vid_dur = st.number_input(
          "Output Duration (s):",
          min_value=3 if "Kling 4.0 Flash" in vid_preset else 1,
          max_value=20 if "Kling 4.0 Flash" in vid_preset else 15,
          value=10 if "Kling 4.0 Flash" in vid_preset else 5,
          step=1,
          key="kie_vid_dur",
      )
    with col_vd2:
      vid_res = st.selectbox(
          "Resolution:",
          ["480p", "720p", "1080p", "4k"],
          index=1,
          key="kie_vid_res",
      )
    with col_vd3:
      ref_vid_sec = st.number_input(
          "Input Video Duration (s, if any):",
          min_value=0,
          max_value=60,
          value=0,
          step=1,
          key="kie_ref_vid_sec",
      )

    v_bill = calculate_video_credits(
        preset_key=vid_preset,
        duration_sec=int(vid_dur),
        resolution=vid_res,
        ref_video_sec=int(ref_vid_sec),
    )
    v_cost = v_bill["total_credits"]
    st.info(
        f"Estimated Charge (@ ₹95/$): **{v_cost} Credits (₹{v_cost})** | Billed"
        f" Duration: **{v_bill['billable_seconds']:g}s**"
    )

    if st.button(f"Generate Video ({v_cost} Cr)", key="btn_kie_gen_vid"):
      if not (vid_prompt or "").strip():
        st.warning("Please enter a video prompt.")
      elif credits < v_cost:
        st.error(f"❌ Need {v_cost} Credits.")
      else:
        with st.spinner(f"🎬 Generating video ({vid_preset})..."):
          try:
            v_payload = {
                "prompt": vid_prompt.strip(),
                "duration": int(vid_dur),
                "resolution": vid_res,
            }
            if (vid_first_frame or "").strip():
              clean_ff = _validate_https_image_url(vid_first_frame)
              v_payload["first_frame"] = clean_ff
              v_payload["image_url"] = clean_ff
            vid_bytes = run_kie_task_and_download(
                vid_cfg["id"], v_payload, max_wait=360
            )
            st.session_state.kie_vid_bytes = vid_bytes
            rem = deduct_credits(current_user, v_cost)
            st.session_state.last_bill_banner = format_bill_summary(
                f"{vid_preset} ({vid_dur}s)", v_cost, rem
            )
            st.video(vid_bytes)
          except Exception as e:
            st.error(f"Error: {e}")

  with kie_tab[3]:
    m_label = st.selectbox(
        "Music Model:", list(KIE_MUSIC_MODELS.keys()), key="kie_music_sel"
    )
    m_cfg = KIE_MUSIC_MODELS[m_label]
    m_prompt = st.text_area(
        "Music / Song Prompt:",
        placeholder="Upbeat acoustic Malayalam melody with soft strings...",
        key="kie_music_prompt",
    )
    if st.button(f"Generate Music ({m_cfg['cost']} Cr)", key="btn_kie_music"):
      if not (m_prompt or "").strip():
        st.warning("Please enter a music prompt.")
      elif credits < m_cfg["cost"]:
        st.error(f"❌ Need {m_cfg['cost']} Credits.")
      else:
        with st.spinner("🎵 Generating song..."):
          try:
            aud_bytes = run_kie_task_and_download(
                m_cfg["id"], {"prompt": m_prompt.strip()}, max_wait=300
            )
            st.session_state.kie_music_bytes = aud_bytes
            rem = deduct_credits(current_user, m_cfg["cost"])
            st.session_state.last_bill_banner = format_bill_summary(
                m_label, m_cfg["cost"], rem
            )
            st.audio(aud_bytes)
          except Exception as e:
            st.error(f"Error: {e}")

# ==================== FAL.AI IMAGE STUDIO ====================
elif ai_mode == "🎨 fal.ai Image Studio":
  st.markdown("### 🎨 fal.ai Image Studio")
  fal_prompt = st.text_area(
      "Prompt:",
      placeholder="Studio product photography on dark slate...",
      key="fal_prompt_in",
  )
  fal_ar = st.selectbox(
      "Aspect Ratio:",
      ["1:1", "16:9", "9:16", "4:3", "3:4"],
      index=0,
      key="fal_ar_in",
  )
  if st.button("Generate Image (6 Cr)", key="btn_fal_gen"):
    if not (fal_prompt or "").strip():
      st.warning("Please enter a prompt.")
    elif credits < 6:
      st.error("❌ Need 6 Credits.")
    else:
      with st.spinner("🎨 Generating image..."):
        try:
          img_b = generate_fal_image_bytes(fal_prompt.strip(), fal_ar)
          st.session_state.fal_img_bytes = img_b
          rem = deduct_credits(current_user, 6)
          st.session_state.last_bill_banner = format_bill_summary(
              "fal.ai Image", 6, rem
          )
          st.image(img_b)
        except Exception as e:
          st.error(f"Error: {e}")

# ==================== REPLICATE AI STUDIO ====================
elif ai_mode == "🚀 Replicate AI Studio":
  st.markdown("### 🚀 Replicate AI Studio")
  rep_slug = st.text_input(
      "Model Slug:", value="black-forest-labs/flux-schnell", key="rep_slug_in"
  )
  rep_prompt = st.text_area(
      "Prompt:",
      placeholder="Futuristic cyberpunk city at night...",
      key="rep_prompt_in",
  )
  rep_ar = st.selectbox(
      "Aspect Ratio:", ["1:1", "16:9", "9:16"], index=0, key="rep_ar_in"
  )
  if st.button("Run Replicate Model (8 Cr)", key="btn_rep_run"):
    if not (rep_prompt or "").strip():
      st.warning("Please enter a prompt.")
    elif credits < 8:
      st.error("❌ Need 8 Credits.")
    else:
      with st.spinner("🚀 Running Replicate model..."):
        try:
          kind, val = run_replicate_media(
              rep_slug.strip(),
              {"prompt": rep_prompt.strip(), "aspect_ratio": rep_ar},
          )
          rem = deduct_credits(current_user, 8)
          st.session_state.last_bill_banner = format_bill_summary(
              f"Replicate ({rep_slug.strip()})", 8, rem
          )
          if kind == "media_bytes":
            st.session_state.rep_media_bytes = val
            st.image(val)
          else:
            st.session_state.rep_text_out = val
            st.write(val)
        except Exception as e:
          st.error(f"Error: {e}")

# ==================== BILL & MODELS ====================
elif ai_mode == "🧾 Bill & Models":
  st.markdown("### 🧾 Rate Card & Models (1 Credit = ₹1 | Rate: ₹95 / USD)")
  st.dataframe(pd.DataFrame(RATE_CARD_ROWS), use_container_width=True)
  render_admin_utr_logs(current_user)
