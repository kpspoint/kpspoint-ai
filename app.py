import io
import json
import math
import time
from typing import Any

from PIL import Image
import requests
import streamlit as st

KIE_CREATE_TASK_URL = "https://api.kie.ai/api/v1/jobs/createTask"
KIE_RECORD_INFO_URL = "https://api.kie.ai/api/v1/jobs/recordInfo"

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
    "480P": 5,  # Actual: $0.04 * ₹95 = ₹3.80/s -> App: 5 Cr (₹5)/s
    "720P": 10,  # Actual: $0.08 * ₹95 = ₹7.60/s -> App: 10 Cr (₹10)/s
    "1080P": 20,  # Actual: $0.16 * ₹95 = ₹15.20/s -> App: 20 Cr (₹20)/s
}

KIE_UPSCALE_TIERS = {
    "2K (up to ~2048x2048)": {"api_tier": "2K", "credits": 3},
    "4K (up to ~4096x4096)": {"api_tier": "4K", "credits": 5},
    "8K (up to ~8192x8192)": {"api_tier": "8K", "credits": 15},
}


# --- Session State & Host App Fallbacks ---
def _init_session_state() -> None:
  st.session_state.setdefault("kie_img_bytes", None)
  st.session_state.setdefault("kie_vid_bytes", None)
  st.session_state.setdefault("kie_layers_bytes", [])
  st.session_state.setdefault("last_bill_banner", None)
  st.session_state.setdefault("demo_credits", 500)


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


def _get_current_user() -> Any:
  return globals().get("current_user", "default_user")


def _get_credits(user: Any) -> int:
  if "credits" in globals() and isinstance(
      globals()["credits"], (int, float)
  ):
    return int(globals()["credits"])
  if "get_user_credits" in globals() and callable(
      globals()["get_user_credits"]
  ):
    return int(globals()["get_user_credits"](user))
  return int(st.session_state.get("demo_credits", 0))


def _deduct_credits(user: Any, amount: int) -> int:
  if "deduct_credits" in globals() and callable(globals()["deduct_credits"]):
    return int(globals()["deduct_credits"](user, amount))
  st.session_state.demo_credits = max(
      0, int(st.session_state.demo_credits) - int(amount)
  )
  return int(st.session_state.demo_credits)


def _format_bill_summary(label: str, cost: int, remaining: int) -> str:
  if "format_bill_summary" in globals() and callable(
      globals()["format_bill_summary"]
  ):
    return str(globals()["format_bill_summary"](label, cost, remaining))
  return f"✅ {label} | Charged: {cost} Credits (₹{cost}) | Remaining: {remaining} Credits"


# --- Shared Helpers ---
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
  if "run_kie_task_and_download" in globals() and callable(
      globals()["run_kie_task_and_download"]
  ):
    pass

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
        f"KIE API Error ({res_json.get('code')}): {res_json.get('msg') or res_json}"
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
  """Returns (total_app_credits, billed_seconds) with margin at 1 Credit = ₹1 and 1 USD = ₹95."""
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
  """Returns (total_app_credits, billed_seconds) with margin at 1 Credit = ₹1 and 1 USD = ₹95."""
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
  """Returns app credits (1 Credit = ₹1, 1 USD = ₹95) with margin."""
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


# --- Unified Streamlit UI ---
def render_kie_suite() -> None:
  _init_session_state()
  user = _get_current_user()
  credits = _get_credits(user)

  if st.session_state.last_bill_banner:
    st.success(st.session_state.last_bill_banner)

  # 1. Seedream 5 Flash (Image-to-Image)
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
        "Aspect Ratio:", ["1:1", "16:9", "9:16", "4:3"], key="sd5_layer_ratio"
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
  st.subheader("✨ Seedream 5.5 — Text to Image")
  sd55_prompt = st.text_input(
      "Prompt:",
      placeholder=(
          "e.g., Minimalist wireless earbuds on dark slate with crisp typography"
          " 'KPSPOINT'"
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
        "Aspect Ratio:", ["1:1", "16:9", "9:16", "4:3", "3:4"], key="sd55_ratio"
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
    st.image(st.session_state.kie_img_bytes, caption="Latest Generated / Upscaled Image")
    st.download_button(
        "📥 Download Image",
        data=st.session_state.kie_img_bytes,
        file_name="kie_image_output.png",
        mime="image/png",
        key="dl_kie_shared_img",
    )

  st.divider()

  # 5. Google Veo 3 — 1080p / 4K / Extend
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
      f"💰 **Estimated Cost:** {kling_cost} Credits (₹{kling_cost})  |  *Billed"
      f" Duration:* {billed_sec}s"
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
  st.subheader("🎬 Wan 3.0 — All-in-One Multimodal Video (`wan/3-0-video`)")
  wan_prompt = st.text_area(
      "Prompt:",
      placeholder=(
          "e.g., Cinematic product commercial of a smart watch on wet dark stone"
          " with dramatic rim lighting and smooth camera push-in"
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
      f"💰 **Estimated Cost:** {wan_cost} Credits (₹{wan_cost})  |  *Billed"
      f" Duration:* {wan_billed_sec}s"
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
              line.strip() for line in wan_img_raw.splitlines() if line.strip()
          ]
          vid_list = [
              line.strip() for line in wan_vid_raw.splitlines() if line.strip()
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

  if st.session_state.kie_vid_bytes:
    st.video(st.session_state.kie_vid_bytes)
    st.download_button(
        "📥 Download Video",
        data=st.session_state.kie_vid_bytes,
        file_name="kie_video_output.mp4",
        mime="video/mp4",
        key="dl_kie_shared_vid",
    )


if __name__ == "__main__":
  st.set_page_config(page_title="KIE AI Studio", layout="wide")
  st.title("🚀 KIE AI Multi-Model Suite")
  render_kie_suite()
