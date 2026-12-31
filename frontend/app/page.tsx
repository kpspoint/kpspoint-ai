"use client";
import { useEffect, useRef, useState } from "react";
import Image from "next/image";
import {
  MessageSquare,
  Image as ImageIcon,
  Video,
  Music,
  LayoutDashboard,
  Menu,
  X,
  Palette,
  LogOut,
  Mic,
  Camera,
  Send,
  Paperclip,
  FileText,
  Sparkles,
  Plus,
  Loader2,
  Trash2,
  Volume2,
  Pause,
  Play,
  Square,
  Copy,
  Check,
  Coins,
  Wallet,
  CreditCard,
  QrCode,
  ChevronDown,
  ExternalLink,
  Download,
  Upload,
} from "lucide-react";
import { supabase } from "../lib/supabase"; 


const API_URL = "https://api.kpspoint.com";

type ThemeMode =
  | "aurora"
  | "dark"
  | "light"
  | "midnight-luxe"
  | "emerald-noir"
  | "rose-gold";

type GeminiChatSelection = "default" | "gemini-3.8-flash" | "gemini-4-neon";

type ChatMessage = {
  role: "user" | "assistant";
  content: string;
};

type SpeechPlayback = {
  messageKey: string;
  paused: boolean;
};

type Conversation = {
  id: string;
  title: string;
  summary?: string;
  created_at: string;
  updated_at: string;
};

const tools = [
  { name: "AI Chat", icon: MessageSquare },
  { name: "Image Studio", icon: ImageIcon },
  { name: "Video Studio", icon: Video },
  { name: "Music Studio", icon: Music },
  { name: "Models & Rates", icon: Wallet },
];

const showcaseItems: { type: string; url: string; title: string }[] = [
  {
    type: "video",
    url: "https://ekaelupvqcinktkcvogx.supabase.co/storage/v1/object/public/media_uploads/WhatsApp%20Video%202026-12-29%20at%204.21.19%20PM.mp4",
    title: "Cinematic AI Video 1"
  },
  {
    type: "video",
    url: "https://ekaelupvqcinktkcvogx.supabase.co/storage/v1/object/public/media_uploads/WhatsApp%20Video%202026-12-29%20at%204.21.20%20PM.mp4",
    title: "Cinematic AI Video 2"
  },
  {
    type: "video",
    url: "https://ekaelupvqcinktkcvogx.supabase.co/storage/v1/object/public/media_uploads/WhatsApp%20Video%202026-12-29%20at%204.21.33%20PM.mp4",
    title: "Cinematic AI Video 3"
  },
  {
    type: "video",
    url: "https://ekaelupvqcinktkcvogx.supabase.co/storage/v1/object/public/media_uploads/WhatsApp%20Video%202026-12-29%20at%204.21.34%20PM.mp4",
    title: "Cinematic AI Video 4"
  },
  {
    type: "image",
    url: "https://ekaelupvqcinktkcvogx.supabase.co/storage/v1/object/public/media_uploads/WhatsApp%20Image%202026-12-29%20at%204.21.34%20PM.jpeg",
    title: "Ultra-HD Visuals 1"
  },
  {
    type: "image",
    url: "https://ekaelupvqcinktkcvogx.supabase.co/storage/v1/object/public/media_uploads/WhatsApp%20Image%202026-12-29%20at%204.21.34%20PMd.jpeg",
    title: "Ultra-HD Visuals 2"
  },
  {
    type: "image",
    url: "https://ekaelupvqcinktkcvogx.supabase.co/storage/v1/object/public/media_uploads/WhatsApp%20Image%202026-12-29%20at%204.21.35%20PM.jpeg",
    title: "Ultra-HD Visuals 3"
  },
  {
    type: "image",
    url: "https://ekaelupvqcinktkcvogx.supabase.co/storage/v1/object/public/media_uploads/WhatsApp%20Image%202026-12-29%20at%204.21.35%20PM.jpeg",
    title: "Ultra-HD Visuals 4"
  },
  {
    type: "image",
    url: "https://ekaelupvqcinktkcvogx.supabase.co/storage/v1/object/public/media_uploads/WhatsApp%20Image%202026-12-29%20at%204.21.37%20PM.jpeg",
    title: "Ultra-HD Visuals 5"
  }
];

type ModelRate = {
  category: "Image" | "Video" | "Audio" | "Music" | "AI";
  name: string;
  modelId: string;
  rate: string;
};

const modelRateCatalog: ModelRate[] = [
  { category: "Image", name: "Nano Banana 3", modelId: "nano-banana-3", rate: "1K ₹3.80 • 2K ₹5.70 • 4K ₹8.55 • 8K ₹17.10 / image" },
  { category: "Image", name: "Nano Banana Pro", modelId: "nano-banana-pro", rate: "1K ₹12.83 • 2K ₹12.83 • 4K ₹17.10 / image" },
  { category: "Image", name: "Nano Banana 3 Layer Decomposition", modelId: "nano-banana-3-layer-decomposition", rate: "1K ₹3.80 • 2K ₹5.70 • 4K ₹8.55 • 8K ₹17.10 / image" },
  { category: "Image", name: "Nano Banana 3 Upscale", modelId: "nano-banana-3-upscale", rate: "1K ₹3.80 • 2K ₹5.70 • 4K ₹8.55 • 8K ₹17.10 / image" },
  { category: "Image", name: "Nano Banana 3 Segment", modelId: "nano-banana-3-segment", rate: "1K ₹3.80 • 2K ₹5.70 • 4K ₹8.55 • 8K ₹17.10 / image" },
  { category: "Image", name: "Kling Image 4.0", modelId: "kling-4-0/image", rate: "2K ₹10.74 • 4K ₹16.15 • 8K ₹26.89 / image • reference image approx ₹0.48 each" },
  { category: "Image", name: "Kling Long Image", modelId: "kling-4-0/long-image", rate: "E-commerce product page generation: ₹40.38–₹147.25 by length/resolution • Webpage mode rate-only: ₹94.05 (1K), ₹102.13 (2K)" },
  { category: "Image", name: "FLUX 1.1 Pro", modelId: "black-forest-labs/flux-1.1-pro", rate: "₹5.70/image • 5 ₹28.50 • 10 ₹57 • 25 ₹142.50 • 50 ₹285 • 100 ₹570" },
  { category: "Video", name: "Seedance 2.6 Flash (fal.ai)", modelId: "bytedance/seedance-2.6/flash/text-to-video", rate: "720p ₹28.93/sec • 1080p ₹58.17/sec" },
  { category: "Video", name: "Auto Subtitle", modelId: "fal-ai/workflow-utilities/auto-subtitle", rate: "₹0.071/sec • 1 minute approx ₹4.28" },
  { category: "Video", name: "Seedance Reference-to-Video", modelId: "bytedance/seedance-2.6/reference-to-video", rate: "Image input: 720p ₹71.93/sec • 1080p ₹177.39/sec • 4K ₹287.71/sec" },
  { category: "Video", name: "Kling 4.5 Preview (fal.ai)", modelId: "kling/v4.5-preview/text-to-video", rate: "480p draft ~₹9/sec • 1080p ~₹35/sec (rate notes vary by mode)" },
  { category: "Video", name: "Kling 4.5 Preview Image-to-Video", modelId: "kling-4.5-preview/image-to-video", rate: "480p ₹8.42/sec • 1080p ₹31.50/sec • image required • 3–45 sec" },
  { category: "Video", name: "Kling 4.5 Draft Conversion", modelId: "kling/v4.5-preview/draft-to-video", rate: "1080p conversion ₹41.99/sec; draft-generation fee is separate" },
  { category: "Video", name: "LTX 2.5 Fast Image-to-Video", modelId: "ltx/2-5-fast-image-to-video", rate: "1080p ₹41.99/sec" },
  { category: "Video", name: "LTX 2.5 Fast Audio-to-Video", modelId: "ltx/2-5-fast-audio-to-video", rate: "720p ₹10.26/sec • 1080p ₹14.82/sec • 1440p ₹21.66/sec" },
  { category: "Video", name: "LTX 2.5 Pro Text-to-Video", modelId: "ltx/2-5-pro-text-to-video", rate: "720p ₹13.68/sec • 1080p ₹19.38/sec" },
  { category: "Video", name: "LTX 2.5 Pro Image-to-Video", modelId: "ltx/2-5-pro-image-to-video", rate: "720p ₹13.68/sec • 1080p ₹19.38/sec" },
  { category: "Video", name: "Meta Muse 2 Image-to-Video", modelId: "meta/muse-video-2/image-to-video", rate: "Approx ₹11.40/sec • 4 sec ₹45 • 30 sec ₹342" },
  { category: "Video", name: "Meta Muse 2 Video-to-Video", modelId: "meta/muse-video-2/video-to-video", rate: "Supplied examples: ₹114–₹684 by input/output duration" },
  { category: "Video", name: "Meta Muse 2 Continue Video", modelId: "meta/muse-video-2/continue-video", rate: "Supplied examples: ₹102.60–₹684 by input/output duration" },
  { category: "Video", name: "WAN 2.1 Image-to-Video 720p", modelId: "wavespeedai/wan-2.1-i2v-720p", rate: "₹35.625/sec • output seconds × rate" },
  { category: "Video", name: "WAN 2.1 Image-to-Video 480p", modelId: "wavespeedai/wan-2.1-i2v-480p", rate: "5-second generator: ₹64.13 • 4s ₹51.30 • 10s ₹128.25 • 15s ₹192.38 • 20s ₹256.50 • 30s ₹384.75 (other durations rate-only; schema has no duration input)" },
  { category: "Video", name: "Kling 4.5 Image-to-Video (fal.ai)", modelId: "kling/v4.5-preview/image-to-video", rate: "480p Draft ₹9/sec • 1080p ₹35/sec • optional end frame" },
  { category: "Audio", name: "Seed Audio Text-to-Audio", modelId: "bytedance/seed-audio-1-5-text-to-audio", rate: "₹19.80/min • 30 sec ₹9.90" },
  { category: "Audio", name: "Seed Audio Video-to-Audio", modelId: "bytedance/seed-audio-1-5-video-to-audio", rate: "₹115.80/min • 30 sec ₹57.90" },
  { category: "Audio", name: "Seed Audio Video Dubbing", modelId: "bytedance/seed-audio-1-5-video-dubbing", rate: "₹77.40/min • 30 sec ₹38.70" },
  { category: "Audio", name: "Seed Audio Separation", modelId: "bytedance/seed-audio-1-5-audio-separation", rate: "₹6.42 per total output-track minute" },
  { category: "Audio", name: "Gemini 3.8 Flash TTS", modelId: "google/gemini-3-8-flash-tts", rate: "Approx ₹1.80/min audio • usage/token based; input cost extra" },
  { category: "Audio", name: "Gemini 3.8 Flash-Lite TTS", modelId: "google/gemini-3-8-flash-lite-tts", rate: "Approx ₹1.20/min audio • usage/token based; input cost extra" },
  { category: "Audio", name: "Gemini Live Voice", modelId: "gemini-live-1", rate: "Audio ₹5/min • live audio + video ₹8/min" },
  { category: "Music", name: "KIE Music API", modelId: "ai-music-api/generate", rate: "Normal ₹8.55 • Max mode ₹17.10 / request" },
  { category: "Music", name: "KIE Generate Voice", modelId: "ai-music-api/generate-voice", rate: "₹8.55 / ₹17.10 • rate-only; endpoint schema unavailable" },
  { category: "Music", name: "KIE Create Voice", modelId: "ai-music-api/create-voice", rate: "Free / ₹0 per request" },
  { category: "Music", name: "KIE Remove FX", modelId: "ai-music-api/remove-fx", rate: "Supplied note lists ₹8.55 normal • ₹17.10 max / request" },
  { category: "Music", name: "KIE Speech", modelId: "ai-music-api/speech", rate: "₹8.55 / request" },
  { category: "Music", name: "KIE Extend Music", modelId: "ai-music-api/extend", rate: "Normal ₹8.55 • Max ₹17.10 / request" },
  { category: "Music", name: "KIE Sound Effects", modelId: "ai-music-api/sounds", rate: "₹1.78 / request" },
  { category: "Music", name: "KIE Generate Persona", modelId: "ai-music-api/generate-persona", rate: "Free / ₹0 (as supplied)" },
  { category: "Music", name: "KIE Timestamped Lyrics", modelId: "ai-music-api/timeStamped-lyrics", rate: "₹0.36 / request" },
  { category: "Music", name: "KIE Check Voice", modelId: "ai-music-api/check-voice", rate: "Free / ₹0 (as supplied)" },
  { category: "Music", name: "KIE Replace Section", modelId: "ai-music-api/replace-section", rate: "Normal ₹3.56 • Max ₹7.13 / request" },
  { category: "Music", name: "KIE Cover Generate", modelId: "ai-music-api/cover-generate", rate: "Free / ₹0 (as supplied)" },
  { category: "Music", name: "KIE Generate Lyrics", modelId: "ai-music-api/generate-lyrics", rate: "₹1 / request" },
  { category: "Music", name: "KIE Boost Music Style", modelId: "ai-music-api/boost-music-style", rate: "₹1 / request" },
  { category: "Music", name: "KIE Add Vocals", modelId: "ai-music-api/add-vocals", rate: "Normal ₹8.55 • Max ₹17.10 / request" },
  { category: "Music", name: "KIE Separate Vocals", modelId: "ai-music-api/separate-vocals", rate: "Vocal ₹7.13 • Advanced split ₹14.25 • Multi-stem ₹35.63" },
  { category: "Music", name: "KIE Generate MIDI", modelId: "ai-music-api/generate-midi-from-audio", rate: "Free / ₹0 (as supplied)" },
  { category: "Music", name: "KIE Mashup", modelId: "ai-music-api/mashup", rate: "₹8.55 / ₹17.10 • rate-only; upload schema not verified" },
  { category: "Music", name: "KIE Create Music Video", modelId: "ai-music-api/create-music-video", rate: "₹1.43 / request" },
  { category: "Music", name: "KIE Upload & Extend Audio", modelId: "ai-music-api/upload-and-extend-audio", rate: "Normal ₹8.55 • Max ₹17.10 / request" },
  { category: "Music", name: "KIE Upload & Cover Audio", modelId: "ai-music-api/upload-and-cover-audio", rate: "Normal ₹8.55 • Max ₹17.10 / request" },
  { category: "Music", name: "KIE Add Instrumental", modelId: "ai-music-api/add-instrumental", rate: "Normal ₹8.55 • Max ₹17.10 / request" },
  { category: "Music", name: "KIE Convert to WAV", modelId: "ai-music-api/convert-to-wav-format", rate: "₹1 / request" },
  { category: "Music", name: "KIE Validation Phrase", modelId: "ai-music-api/validation-phrase", rate: "Free / ₹0 (as supplied)" },
  { category: "Music", name: "KIE Regenerate Phrase", modelId: "ai-music-api/regenerate-phrase", rate: "Free / ₹0 (as supplied)" },
  { category: "AI", name: "Gemini 3.5 Flash-Lite", modelId: "gemini-3.5-flash-lite", rate: "Input ₹0.10 / 1K tokens • output ₹0.60 / 1K tokens" },
  { category: "AI", name: "Gemini 3.8 Flash", modelId: "gemini-3.8-flash", rate: "Input ₹0.50 / 1K tokens • output ₹1.50 / 1K tokens" },
  { category: "AI", name: "Gemini 4 Neon", modelId: "gemini-4-neon", rate: "Input ₹5 / 1K tokens • output ₹5 / 1K tokens • paid tier required" },
];

const geminiChatOptions: { id: GeminiChatSelection; label: string }[] = [
  { id: "default", label: "Default model (unchanged)" },
  { id: "gemini-3.8-flash", label: "Gemini 3.8 Flash" },
  { id: "gemini-4-neon", label: "Gemini 4 Neon" },
];

const musicToolOptions = [
  { id: "ai-music-api/generate", label: "KIE — Generate Music", available: true },
  { id: "ai-music-api/generate-voice", label: "KIE — Generate Voice (schema unavailable)", available: false },
  { id: "ai-music-api/remove-fx", label: "KIE — Remove FX", available: true },
  { id: "ai-music-api/speech", label: "KIE — Speech", available: true },
  { id: "ai-music-api/extend", label: "KIE — Extend Music", available: true },
  { id: "ai-music-api/sounds", label: "KIE — Sound Effects", available: true },
  { id: "ai-music-api/generate-persona", label: "KIE — Generate Persona", available: true },
  { id: "ai-music-api/timeStamped-lyrics", label: "KIE — Timestamped Lyrics", available: true },
  { id: "ai-music-api/check-voice", label: "KIE — Check Voice", available: true },
  { id: "ai-music-api/replace-section", label: "KIE — Replace Section", available: true },
  { id: "ai-music-api/cover-generate", label: "KIE — Cover Generate", available: true },
  { id: "ai-music-api/generate-lyrics", label: "KIE — Generate Lyrics", available: true },
  { id: "ai-music-api/boost-music-style", label: "KIE — Boost Music Style", available: true },
  { id: "ai-music-api/add-vocals", label: "KIE — Add Vocals", available: true },
  { id: "ai-music-api/separate-vocals", label: "KIE — Separate Vocals", available: true },
  { id: "ai-music-api/generate-midi-from-audio", label: "KIE — Generate MIDI", available: true },
  { id: "ai-music-api/mashup", label: "KIE — Mashup (schema not verified)", available: false },
  { id: "ai-music-api/create-music-video", label: "KIE — Create Music Video", available: true },
  { id: "ai-music-api/upload-and-extend-audio", label: "KIE — Upload & Extend Audio", available: true },
  { id: "ai-music-api/upload-and-cover-audio", label: "KIE — Upload & Cover Audio", available: true },
  { id: "ai-music-api/add-instrumental", label: "KIE — Add Instrumental", available: true },
  { id: "ai-music-api/convert-to-wav-format", label: "KIE — Convert to WAV", available: true },
  { id: "ai-music-api/validation-phrase", label: "KIE — Validation Phrase (schema not available)", available: false },
  { id: "ai-music-api/regenerate-phrase", label: "KIE — Regenerate Phrase (schema not available)", available: false },
  { id: "ai-music-api/create-voice", label: "KIE — Create Voice", available: true },
  { id: "bytedance/seed-audio-1-5-text-to-audio", label: "Seed Audio — Text to Audio", available: true },
  { id: "bytedance/seed-audio-1-5-video-to-audio", label: "Seed Audio — Video to Audio", available: true },
  { id: "bytedance/seed-audio-1-5-video-dubbing", label: "Seed Audio — Video Dubbing", available: true },
  { id: "bytedance/seed-audio-1-5-audio-separation", label: "Seed Audio — Audio Separation", available: true },
];

type MusicToolField = {
  key: string;
  label: string;
  type?: "text" | "textarea" | "number" | "checkbox" | "select" | "url";
  required?: boolean;
  placeholder?: string;
  options?: string[];
};

const musicToolFields: Record<string, MusicToolField[]> = {
  "ai-music-api/generate": [
    { key: "model", label: "Music model", type: "select", options: ["V6", "V6_MINI", "V6_WILD"] },
    { key: "custom_mode", label: "Custom mode", type: "checkbox" },
    { key: "max_mode", label: "Max mode (2× rate)", type: "checkbox" },
    { key: "instrumental", label: "Instrumental", type: "checkbox" },
    { key: "prompt", label: "Song description", type: "textarea", placeholder: "Describe the song (required outside Custom Mode)" },
    { key: "title", label: "Title", type: "text", placeholder: "Custom Mode: required, up to 80 characters" },
    { key: "style", label: "Style", type: "textarea", placeholder: "Music style (up to 1,000 characters)" },
    { key: "negative_tags", label: "Negative tags", type: "text" },
    { key: "lyrics", label: "Lyrics", type: "textarea", placeholder: "Up to 5,000 characters" },
    { key: "duration", label: "Duration (10–360 sec)", type: "number" },
    { key: "vocal_gender", label: "Vocal gender", type: "select", options: ["", "m", "f"] },
    { key: "persona_id", label: "Persona ID" },
    { key: "persona_model", label: "Persona type", type: "select", options: ["style_persona", "voice_persona"] },
    { key: "audio_weight", label: "Audio weight (0–1)", type: "number" },
    { key: "style_weight", label: "Style weight (0–1)", type: "number" },
    { key: "weirdness_constraint", label: "Weirdness (0–1)", type: "number" },
    { key: "variety", label: "Variety (0–4)", type: "number" },
  ],
  "ai-music-api/create-voice": [
    { key: "task_id", label: "Validation phrase task ID", required: true },
    { key: "verify_url", label: "HTTPS validation recording URL", type: "url", required: true },
    { key: "voice_name", label: "Voice name" },
    { key: "description", label: "Voice description", type: "textarea" },
    { key: "style", label: "Voice style" },
    { key: "singer_skill_level", label: "Singer skill level", type: "select", options: ["beginner", "intermediate", "advanced", "professional"] },
  ],
  "ai-music-api/remove-fx": [
    { key: "taskId", label: "Source task ID", required: true },
    { key: "audioId", label: "Source audio ID", required: true },
  ],
  "ai-music-api/speech": [
    { key: "model", label: "Music model", type: "select", required: true, options: ["V6", "V6_MINI", "V6_WILD"] },
    { key: "custom_mode", label: "Custom mode", type: "checkbox" },
    { key: "prompt", label: "Speech text", type: "textarea", required: true },
  ],
  "ai-music-api/extend": [
    { key: "taskId", label: "Source task ID (optional)" },
    { key: "audioId", label: "Source audio ID", required: true },
    { key: "model", label: "Music model", type: "select", required: true, options: ["V6", "V6_MINI", "V6_WILD"] },
    { key: "continueAt", label: "Continue at (seconds)", type: "number", required: true },
    { key: "max_mode", label: "Max mode (2× rate)", type: "checkbox" },
    { key: "title", label: "Title" },
    { key: "style", label: "Style", type: "textarea" },
    { key: "lyrics", label: "Lyrics", type: "textarea" },
    { key: "negative_tags", label: "Negative tags" },
    { key: "vocal_gender", label: "Vocal gender", type: "select", options: ["", "m", "f"] },
    { key: "style_weight", label: "Style weight (0–1)", type: "number" },
    { key: "weirdness_constraint", label: "Weirdness (0–1)", type: "number" },
    { key: "audio_weight", label: "Audio weight (0–1)", type: "number" },
    { key: "variety", label: "Variety (0–4)", type: "number" },
    { key: "persona_id", label: "Persona ID" },
    { key: "persona_model", label: "Persona type", type: "select", options: ["style_persona", "voice_persona"] },
  ],
  "ai-music-api/sounds": [
    { key: "model", label: "Music model", type: "select", required: true, options: ["V6", "V6_MINI", "V6_WILD"] },
    { key: "prompt", label: "Sound description (max 500 characters)", type: "textarea", required: true },
    { key: "grabLyrics", label: "Fetch lyrics", type: "checkbox" },
    { key: "sound_loop", label: "Loop sound", type: "checkbox" },
    { key: "sound_tempo", label: "Tempo / BPM (1–300)", type: "number" },
    { key: "sound_key", label: "Musical key" },
  ],
  "ai-music-api/generate-persona": [
    { key: "taskId", label: "Music task ID", required: true },
    { key: "audioId", label: "Audio ID", required: true },
    { key: "name", label: "Persona name", required: true },
    { key: "description", label: "Persona description", type: "textarea", required: true },
    { key: "vocalStart", label: "Vocal start (seconds)", type: "number", required: true },
    { key: "vocalEnd", label: "Vocal end (seconds)", type: "number", required: true },
    { key: "style", label: "Style (optional)" },
  ],
  "ai-music-api/timeStamped-lyrics": [
    { key: "taskId", label: "Music task ID", required: true },
    { key: "audioId", label: "Audio ID", required: true },
  ],
  "ai-music-api/check-voice": [{ key: "task_id", label: "Validation phrase task ID", required: true }],
  "ai-music-api/replace-section": [
    { key: "taskId", label: "Music task ID", required: true },
    { key: "audioId", label: "Audio ID", required: true },
    { key: "max_mode", label: "Max mode (2× rate)", type: "checkbox" },
    { key: "prompt", label: "Replacement section description", type: "textarea", required: true },
    { key: "tags", label: "Style tags", type: "textarea", required: true },
    { key: "title", label: "Title", required: true },
    { key: "infillStartS", label: "Start time (seconds)", type: "number", required: true },
    { key: "infillEndS", label: "End time (seconds)", type: "number", required: true },
    { key: "fullLyrics", label: "Complete lyrics after replacement", type: "textarea", required: true },
    { key: "negative_tags", label: "Negative tags" },
    { key: "vocal_gender", label: "Vocal gender", type: "select", options: ["", "m", "f"] },
    { key: "style_weight", label: "Style weight (0–1)", type: "number" },
    { key: "weirdness_constraint", label: "Weirdness (0–1)", type: "number" },
    { key: "audio_weight", label: "Audio weight (0–1)", type: "number" },
    { key: "variety", label: "Variety (0–4)", type: "number" },
    { key: "persona_id", label: "Persona ID" },
  ],
  "ai-music-api/cover-generate": [{ key: "taskId", label: "Music task ID", required: true }],
  "ai-music-api/generate-lyrics": [
    { key: "prompt", label: "Lyrics topic (max 200 characters)", type: "textarea", required: true },
  ],
  "ai-music-api/boost-music-style": [
    { key: "content", label: "Style description", type: "textarea", required: true },
  ],
  "ai-music-api/add-vocals": [
    { key: "model", label: "Music model", type: "select", required: true, options: ["V6", "V6_MINI", "V6_WILD"] },
    { key: "max_mode", label: "Max mode (2× rate)", type: "checkbox" },
    { key: "uploadUrl", label: "Public HTTPS audio URL", type: "url", required: true },
    { key: "title", label: "Title", required: true },
    { key: "style", label: "Style", type: "textarea", required: true },
    { key: "lyrics", label: "Lyrics", type: "textarea" },
    { key: "negative_tags", label: "Negative tags" },
    { key: "vocal_gender", label: "Vocal gender", type: "select", options: ["", "m", "f"] },
    { key: "style_weight", label: "Style weight (0–1)", type: "number" },
    { key: "weirdness_constraint", label: "Weirdness (0–1)", type: "number" },
    { key: "audio_weight", label: "Audio weight (0–1)", type: "number" },
    { key: "variety", label: "Variety (0–4)", type: "number" },
    { key: "persona_id", label: "Persona ID" },
    { key: "persona_model", label: "Persona type", type: "select", options: ["style_persona", "voice_persona"] },
  ],
  "ai-music-api/separate-vocals": [
    { key: "taskId", label: "Music task ID", required: true },
    { key: "audioId", label: "Audio ID", required: true },
    { key: "type", label: "Separation type", type: "select", required: true, options: ["separate_vocal", "split_stem_advanced", "split_stem"] },
    { key: "stem_name", label: "Stem name (advanced split only)" },
  ],
  "ai-music-api/generate-midi-from-audio": [
    { key: "taskId", label: "Completed separation task ID", required: true },
    { key: "audioId", label: "Stem audio ID (optional)" },
  ],
  "ai-music-api/create-music-video": [
    { key: "taskId", label: "Music task ID", required: true },
    { key: "audioId", label: "Audio ID", required: true },
    { key: "author", label: "Artist name (optional)" },
    { key: "domainName", label: "Website / brand (optional)" },
  ],
  "ai-music-api/upload-and-extend-audio": [
    { key: "model", label: "Music model", type: "select", required: true, options: ["V6", "V6_MINI", "V6_WILD"] },
    { key: "max_mode", label: "Max mode (2× rate)", type: "checkbox" },
    { key: "uploadUrl", label: "Public HTTPS audio URL", type: "url", required: true },
    { key: "continueAt", label: "Continue at (seconds)", type: "number" },
    { key: "title", label: "Title" },
    { key: "style", label: "Style", type: "textarea" },
    { key: "lyrics", label: "Lyrics", type: "textarea" },
    { key: "negative_tags", label: "Negative tags" },
    { key: "vocal_gender", label: "Vocal gender", type: "select", options: ["", "m", "f"] },
    { key: "style_weight", label: "Style weight (0–1)", type: "number" },
    { key: "weirdness_constraint", label: "Weirdness (0–1)", type: "number" },
    { key: "audio_weight", label: "Audio weight (0–1)", type: "number" },
    { key: "variety", label: "Variety (0–4)", type: "number" },
    { key: "persona_id", label: "Persona ID" },
    { key: "persona_model", label: "Persona type", type: "select", options: ["style_persona", "voice_persona"] },
  ],
  "ai-music-api/upload-and-cover-audio": [
    { key: "model", label: "Music model", type: "select", required: true, options: ["V6", "V6_MINI", "V6_WILD"] },
    { key: "max_mode", label: "Max mode (2× rate)", type: "checkbox" },
    { key: "uploadUrl", label: "Public HTTPS audio URL", type: "url", required: true },
    { key: "title", label: "Title", required: true },
    { key: "style", label: "Style", type: "textarea", required: true },
    { key: "lyrics", label: "Lyrics", type: "textarea" },
    { key: "negative_tags", label: "Negative tags" },
    { key: "vocal_gender", label: "Vocal gender", type: "select", options: ["", "m", "f"] },
    { key: "style_weight", label: "Style weight (0–1)", type: "number" },
    { key: "weirdness_constraint", label: "Weirdness (0–1)", type: "number" },
    { key: "audio_weight", label: "Audio weight (0–1)", type: "number" },
    { key: "variety", label: "Variety (0–4)", type: "number" },
    { key: "persona_id", label: "Persona ID" },
    { key: "persona_model", label: "Persona type", type: "select", options: ["style_persona", "voice_persona"] },
  ],
  "ai-music-api/add-instrumental": [
    { key: "taskId", label: "Music task ID", required: true },
    { key: "audioId", label: "Audio ID", required: true },
    { key: "model", label: "Music model", type: "select", required: true, options: ["V6", "V6_MINI", "V6_WILD"] },
    { key: "max_mode", label: "Max mode (2× rate)", type: "checkbox" },
    { key: "title", label: "Title" },
    { key: "style", label: "Style", type: "textarea" },
    { key: "duration", label: "Duration (seconds)", type: "number" },
    { key: "negative_tags", label: "Negative tags" },
    { key: "vocal_gender", label: "Vocal gender", type: "select", options: ["", "m", "f"] },
    { key: "style_weight", label: "Style weight (0–1)", type: "number" },
    { key: "weirdness_constraint", label: "Weirdness (0–1)", type: "number" },
    { key: "audio_weight", label: "Audio weight (0–1)", type: "number" },
    { key: "variety", label: "Variety (0–4)", type: "number" },
    { key: "persona_id", label: "Persona ID" },
    { key: "persona_model", label: "Persona type", type: "select", options: ["style_persona", "voice_persona"] },
  ],
  "ai-music-api/convert-to-wav-format": [
    { key: "taskId", label: "Music / separation task ID", required: true },
    { key: "audioId", label: "Audio ID", required: true },
  ],
};

type ImageModelId =
  | "nano-banana-3"
  | "nano-banana-pro"
  | "nano-banana-3-layer-decomposition"
  | "nano-banana-3-upscale"
  | "kling-4-0/image"
  | "kling-4-0/long-image"
  | "black-forest-labs/flux-1.1-pro";

const imageModelOptions: { id: ImageModelId; label: string }[] = [
  { id: "nano-banana-3", label: "Nano Banana 3" },
  { id: "nano-banana-pro", label: "Nano Banana Pro" },
  {
    id: "nano-banana-3-layer-decomposition",
    label: "Nano Banana 3 Layer Decomposition",
  },
  { id: "nano-banana-3-upscale", label: "Nano Banana 3 Upscale" },
  { id: "kling-4-0/image", label: "Kling Image 4.0" },
  { id: "kling-4-0/long-image", label: "Kling Long Image — Product Page" },
  { id: "black-forest-labs/flux-1.1-pro", label: "FLUX 1.1 Pro" },
];

const imageResolutionsByModel: Record<ImageModelId, string[]> = {
  "nano-banana-3": ["1K", "2K", "4K", "8K"],
  "nano-banana-pro": ["1K", "2K", "4K"],
  "nano-banana-3-layer-decomposition": ["1K", "2K", "4K", "8K"],
  "nano-banana-3-upscale": ["1K", "2K", "4K", "8K"],
  "kling-4-0/image": ["2K", "4K", "8K"],
  "kling-4-0/long-image": ["1K", "2K"],
  "black-forest-labs/flux-1.1-pro": ["1K"],
};

const imageRatesByModel: Record<ImageModelId, Record<string, number>> = {
  "nano-banana-3": { "1K": 3.8, "2K": 5.7, "4K": 8.55, "8K": 17.1 },
  "nano-banana-pro": { "1K": 12.83, "2K": 12.83, "4K": 17.1 },
  "nano-banana-3-layer-decomposition": {
    "1K": 3.8,
    "2K": 5.7,
    "4K": 8.55,
    "8K": 17.1,
  },
  "nano-banana-3-upscale": {
    "1K": 3.8,
    "2K": 5.7,
    "4K": 8.55,
    "8K": 17.1,
  },
  "kling-4-0/image": { "2K": 10.74, "4K": 16.15, "8K": 26.89 },
  "kling-4-0/long-image": {},
  "black-forest-labs/flux-1.1-pro": { "1K": 5.7 },
};

const klingLongImageRates = {
  short: { "1K": 40.38, "2K": 48.45 },
  medium: { "1K": 80.28, "2K": 94.05 },
  long: { "1K": 133.95, "2K": 147.25 },
};

const estimateImageCharge = (
  model: ImageModelId,
  resolution: string,
  imageCount: number,
  hasReference: boolean,
  longImageLength: keyof typeof klingLongImageRates
) => {
  const unitRate =
    model === "kling-4-0/long-image"
      ? resolution === "1K"
        ? klingLongImageRates[longImageLength]["1K"]
        : resolution === "2K"
        ? klingLongImageRates[longImageLength]["2K"]
        : 0
      : imageRatesByModel[model][resolution] || 0;
  const referenceCharge =
    hasReference &&
    (model === "kling-4-0/image" || model === "kling-4-0/long-image")
      ? 0.48
      : 0;
  return unitRate * imageCount + referenceCharge;
};

const videoModelOptions: { id: string; label: string }[] = [
  { id: "seedance-2-6-flash", label: "Seedance 2.6 Flash" },
  {
    id: "bytedance/seedance-2.6/reference-to-video",
    label: "Seedance 2.6 Reference-to-Video (fal.ai)",
  },
  { id: "pixverse-v7", label: "PixVerse V7" },
  { id: "kling-4-5-preview", label: "Kling 4.5 Preview" },
  {
    id: "kling-4.5-preview/image-to-video",
    label: "Kling 4.5 Preview Image-to-Video",
  },
  { id: "muse-video-2", label: "Meta Muse Video 2" },
  {
    id: "meta/muse-video-2/image-to-video",
    label: "Meta Muse Video 2 Image-to-Video",
  },
  {
    id: "kling/v4.5-preview/image-to-video",
    label: "Kling 4.5 Image-to-Video (fal.ai)",
  },
  { id: "h3-max", label: "MiniMax H3 Max" },
  {
    id: "ltx/2-5-fast-image-to-video",
    label: "LTX 2.5 Fast Image-to-Video",
  },
  {
    id: "ltx/2-5-fast-audio-to-video",
    label: "LTX 2.5 Fast Audio-to-Video",
  },
  {
    id: "ltx/2-5-pro-text-to-video",
    label: "LTX 2.5 Pro Text-to-Video",
  },
  {
    id: "ltx/2-5-pro-image-to-video",
    label: "LTX 2.5 Pro Image-to-Video",
  },
  {
    id: "wavespeedai/wan-2.1-i2v-480p",
    label: "WAN 2.1 Image-to-Video (480p, 5 sec)",
  },
];

const getToolLabel = (name: string, t: any) => {
  if (name === "AI Chat") return t.chat;
  if (name === "Image Studio") return t.image;
  if (name === "Video Studio") return t.video;
  if (name === "Music Studio") return t.music;
  if (name === "Models & Rates") return t.modelsRates;
  if (name === "UPI Details") return "UPI Details";
  if (name === "QR Code") return "QR Code";
  return name;
};

const speechLangMap: Record<string, string> = {
  Malayalam: "ml-IN",
  English: "en-US",
  Tamil: "ta-IN",
  Hindi: "hi-IN",
  Arabic: "ar-SA",
  Urdu: "ur-PK",
  Kannada: "kn-IN",
  Telugu: "te-IN",
};

const supportedLanguages = [
  "English",
  "Malayalam",
  "Tamil",
  "Hindi",
  "Arabic",
  "Urdu",
  "Kannada",
  "Telugu",
];

export default function Home() {
  const [user, setUser] = useState<any>(null);
    const handleLogout = async () => {
    await supabase.auth.signOut();
    window.location.reload(); 
  };


  // --- NEW DEVICE ID STATE ---
  const [deviceId, setDeviceId] = useState<string>("");

  useEffect(() => {
    if (typeof window !== "undefined") {
      let storedDeviceId = localStorage.getItem("kpspoint_device_id");
      if (!storedDeviceId) {
        storedDeviceId = crypto.randomUUID();
        localStorage.setItem("kpspoint_device_id", storedDeviceId);
      }
      setDeviceId(storedDeviceId);
    }
  }, []);

  // Account / UPI state
  const [accountOpen, setAccountOpen] = useState(false);
  const [isAdmin, setIsAdmin] = useState(false);
  const [recharge, setRecharge] = useState<any>(null);
  const [utr, setUtr] = useState("");
  const [rechargeAmountInput, setRechargeAmountInput] = useState("100");
  const rechargeAmount = Number(rechargeAmountInput);
  const validRechargeAmount =
    rechargeAmountInput.trim() !== "" &&
    Number.isInteger(rechargeAmount) &&
    rechargeAmount >= 100;
  const rechargeUpiLink =
    recharge?.upi_id && validRechargeAmount
      ? `upi://pay?${new URLSearchParams({
          pa: recharge.upi_id,
          pn: "KPS POINT",
          am: String(rechargeAmount),
          cu: "INR",
          tn: `${rechargeAmount} Credits`,
        }).toString()}`
      : "";
  const dynamicQrUrl = rechargeUpiLink
    ? `https://api.qrserver.com/v1/create-qr-code/?size=300x300&data=${encodeURIComponent(
        rechargeUpiLink
      )}`
    : "";
  const [submittingUtr, setSubmittingUtr] = useState(false);
  const [copiedUpi, setCopiedUpi] = useState(false);
  const [checkingSession, setCheckingSession] = useState(true);
  const [activeTool, setActiveTool] = useState("AI Chat");
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [theme, setTheme] = useState<ThemeMode>(() => {
  if (typeof window !== "undefined") {
    const saved = localStorage.getItem("kpspoint_theme");
    if (
      saved === "aurora" ||
      saved === "dark" ||
      saved === "light" ||
      saved === "midnight-luxe" ||
      saved === "emerald-noir" ||
      saved === "rose-gold"
    ) {
      return saved as ThemeMode;
    }
  }
  return "aurora";
});
  const [language, setLanguage] = useState(() => {
    if (typeof window !== "undefined") {
      const saved = localStorage.getItem("kpspoint_language");
      if (saved && supportedLanguages.includes(saved)) return saved;
    }
    return "English";
  });
  const [languageChangePending, setLanguageChangePending] = useState(false);
  const [geminiChatSelection, setGeminiChatSelection] =
    useState<GeminiChatSelection>(() => {
      if (typeof window !== "undefined") {
        const saved = localStorage.getItem("kpspoint_chat_model");
        if (
          saved === "default" ||
          saved === "gemini-3.8-flash" ||
          saved === "gemini-4-neon"
        ) {
          return saved;
        }
      }
      return "default";
    });
  const [credits, setCredits] = useState<number | null>(null);

  // Chat state
  const [prompt, setPrompt] = useState("");
  const [chatMessages, setChatMessages] = useState<ChatMessage[]>([]);
  const [chatLoading, setChatLoading] = useState(false);
  const [attachedFile, setAttachedFile] = useState<File | null>(null);
  const [isListening, setIsListening] = useState(false);
  const [speechPlayback, setSpeechPlayback] = useState<SpeechPlayback | null>(null);
  const [copiedIndex, setCopiedIndex] = useState<number | null>(null);

  // Chat history state
  const [conversations, setConversations] = useState<Conversation[]>([]);
  const [currentConversationId, setCurrentConversationId] = useState<string | null>(null);
  const [historyLoading, setHistoryLoading] = useState(false);
  const [openingConversation, setOpeningConversation] = useState(false);

  // Image Studio state
  const [imagePrompt, setImagePrompt] = useState("");
  const [generatingImage, setGeneratingImage] = useState(false);
  const [generatedImages, setGeneratedImages] = useState<string[]>([]);
  const [imageModel, setImageModel] = useState<ImageModelId>("nano-banana-3");
  const [imageResolution, setImageResolution] = useState<"1K" | "2K" | "4K" | "8K">("1K");
  const [aspectRatio, setAspectRatio] = useState<
    | "1:1"
    | "16:9"
    | "9:16"
    | "4:3"
    | "3:4"
    | "3:2"
    | "2:3"
    | "5:4"
    | "4:5"
    | "21:9"
    | "auto"
  >("1:1");
  const [imageReferenceUrl, setImageReferenceUrl] = useState("");
  const [imageCount, setImageCount] = useState(1);
  const [imageLayerCount, setImageLayerCount] = useState(4);
  const [longImageLength, setLongImageLength] =
    useState<keyof typeof klingLongImageRates>("medium");

  // Video Studio state
  const [videoPrompt, setVideoPrompt] = useState("");
  const [videoModel, setVideoModel] = useState("seedance-2-6-flash");
  const [videoDuration, setVideoDuration] = useState("5");
  const [videoResolution, setVideoResolution] = useState("720p");
  const [videoAspectRatio, setVideoAspectRatio] = useState("16:9");
  const [videoGenerateAudio, setVideoGenerateAudio] = useState(true);
  const [videoReferenceUrl, setVideoReferenceUrl] = useState("");
  const [videoImageUrl, setVideoImageUrl] = useState("");
  const [videoEndImageUrl, setVideoEndImageUrl] = useState("");
  const [videoAudioUrl, setVideoAudioUrl] = useState("");
  const [generatedVideo, setGeneratedVideo] = useState("");
  const [generatingVideo, setGeneratingVideo] = useState(false);

  // Music Studio state
  const [musicPrompt, setMusicPrompt] = useState("");
  const [musicModel, setMusicModel] = useState("ai-music-api/generate");
  const [generatingMusic, setGeneratingMusic] = useState(false);
  const [generatedMusic, setGeneratedMusic] = useState("");
  const [musicResult, setMusicResult] = useState<{
    task_id?: string;
    audio_ids?: string[];
    media_urls?: string[];
    result?: unknown;
  } | null>(null);
  const [musicToolValues, setMusicToolValues] = useState<Record<string, string | boolean>>({
    model: "V6",
    instrumental: false,
    custom_mode: false,
    max_mode: false,
    grabLyrics: false,
    sound_loop: false,
    type: "separate_vocal",
  });
  const [audioSourceUrl, setAudioSourceUrl] = useState("");
  const [audioDurationSeconds, setAudioDurationSeconds] = useState("30");
  const [audioTrackCount, setAudioTrackCount] = useState("2");
  const [audioTargetLanguage, setAudioTargetLanguage] = useState("en");

  // Feedback
  const [error, setError] = useState("");
  const [statusMessage, setStatusMessage] = useState("");

  // Login
  const [showLoginModal, setShowLoginModal] = useState(false);
  const [loginEmail, setLoginEmail] = useState("");
  const [loginOtp, setLoginOtp] = useState("");
  const [otpSent, setOtpSent] = useState(false);
  const [loginLoading, setLoginLoading] = useState(false);
  const [loginError, setLoginError] = useState("");

  const fileInputRef = useRef<HTMLInputElement>(null);
  const cameraInputRef = useRef<HTMLInputElement>(null);
  const chatInputRef = useRef<HTMLInputElement>(null);
  const chatEndRef = useRef<HTMLDivElement>(null);
  const speechUtteranceRef = useRef<SpeechSynthesisUtterance | null>(null);

  // --- NEW MEDIA UPLOAD STATES ---
  const [uploadingMedia, setUploadingMedia] = useState(false);
  const mediaUploadRef = useRef<HTMLInputElement>(null);
  const [uploadTarget, setUploadTarget] = useState<
    "imageRef" | "videoRef" | "videoImageRef" | "videoEndImageRef" | "videoAudioRef" | null
  >(null);

  const translations: Record<string, Record<string, string>> = {
    Malayalam: {
      chat: "AI ചാറ്റ്",
      image: "ഇമേജ് സ്റ്റുഡിയോ",
      video: "വീഡിയോ സ്റ്റുഡിയോ",
      music: "മ്യൂസിക് സ്റ്റുഡിയോ",
      modelsRates: "മോഡലുകളും നിരക്കുകളും",
      history: "ചാറ്റ് ചരിത്രം",
      newChat: "പുതിയ ചാറ്റ്",
      dashboard: "ഡാഷ്ബോർഡ്",
      logout: "ലോഗ് ഔട്ട്",
      credits: "ക്രെഡിറ്റുകൾ",
      welcome: "KPS POINT AI-ലേക്ക് സ്വാഗതം",
      ask: "എന്താണ് ചോദിക്കേണ്ടത്?",
      placeholder: "നിങ്ങളുടെ ചോദ്യം ഇവിടെ എഴുതുക...",
      thinking: "AI ചിന്തിക്കുന്നു...",
      noChats: "മുൻ ചാറ്റുകൾ ഒന്നുമില്ല.",
      attach: "ഫയൽ ചേർക്കുക",
      camera: "ക്യാമറ",
      voice: "വോയ്സ് ഇൻപുട്ട്",
      listen: "ശബ്ദമായി കേൾക്കുക",
      pauseAudio: "ശബ്ദം താൽക്കാലികമായി നിർത്തുക",
      resumeAudio: "ശബ്ദം തുടരുക",
      stopAudio: "ശബ്ദം പൂർണ്ണമായി നിർത്തുക",
      send: "സന്ദേശം അയക്കുക",
      generateImage: "ചിത്രം നിർമ്മിക്കുക",
      generatingImage: "ചിത്രം തയ്യാറാക്കുന്നു...",
    },
    English: {
      chat: "AI Chat",
      image: "Image Studio",
      video: "Video Studio",
      music: "Music Studio",
      modelsRates: "Models & Rates",
      history: "Chat History",
      newChat: "New Chat",
      dashboard: "Dashboard",
      logout: "Logout",
      credits: "Credits",
      welcome: "Welcome to KPS POINT AI",
      ask: "What would you like to ask?",
      placeholder: "Type your question here...",
      thinking: "AI is thinking...",
      noChats: "No previous chats yet.",
      attach: "Attach file",
      camera: "Camera",
      voice: "Voice input",
      listen: "Listen",
      pauseAudio: "Pause audio",
      resumeAudio: "Resume audio",
      stopAudio: "Stop audio",
      send: "Send message",
      generateImage: "Generate Image",
      generatingImage: "Generating image...",
    },
    Hindi: {
      chat: "AI चैट",
      image: "इमेज स्टूडियो",
      video: "वीडियो स्टूडियो",
      music: "म्यूजिक स्टूडियो",
      modelsRates: "मॉडल और दरें",
      history: "चैट इतिहास",
      newChat: "नई चैट",
      dashboard: "डैशबोर्ड",
      logout: "लॉग आउट",
      credits: "क्रेडिट",
      welcome: "KPS POINT AI में आपका स्वागत है",
      ask: "आप क्या पूछना चाहेंगे?",
      placeholder: "अपना सवाल यहां लिखें...",
      thinking: "AI सोच रहा है...",
      noChats: "अभी तक कोई पिछली चैट नहीं है।",
      attach: "फाइल जोड़ें",
      camera: "कैमरा",
      voice: "वॉयस इनपुट",
      listen: "आवाज़ सुनें",
      pauseAudio: "आवाज़ रोकें",
      resumeAudio: "आवाज़ फिर शुरू करें",
      stopAudio: "आवाज़ बंद करें",
      send: "संदेश भेजें",
      generateImage: "इमेज बनाएं",
      generatingImage: "इमेज बनाई जा रही है...",
    },
    Arabic: {
      chat: "محادثة الذكاء الاصطناعي",
      image: "استوديو الصور",
      video: "استوديو الفيديو",
      music: "استوديو الموسيقى",
      modelsRates: "النماذج والأسعار",
      history: "سجل المحادثات",
      newChat: "محادثة جديدة",
      dashboard: "لوحة التحكم",
      logout: "تسجيل الخروج",
      credits: "الرصيد",
      welcome: "مرحباً بك في KPS POINT AI",
      ask: "ما الذي تريد أن تسأل عنه؟",
      placeholder: "اكتب سؤالك هنا...",
      thinking: "الذكاء الاصطناعي يفكر...",
      noChats: "لا توجد محادثات سابقة.",
      attach: "إرفاق ملف",
      camera: "الكاميرا",
      voice: "الإدخال الصوتي",
      listen: "استمع",
      pauseAudio: "إيقاف مؤقت للصوت",
      resumeAudio: "استئناف الصوت",
      stopAudio: "إيقاف الصوت",
      send: "إرسال الرسالة",
      generateImage: "توليد صورة",
      generatingImage: "جارٍ إنشاء الصورة...",
    },
    Urdu: {
      chat: "اے آئی چیٹ",
      image: "امیج اسٹوڈیو",
      video: "ویڈیو اسٹوڈیو",
      music: "میوزک اسٹوڈیو",
      modelsRates: "ماڈلز اور نرخ",
      history: "چیٹ کی تاریخ",
      newChat: "نئی چیٹ",
      dashboard: "ڈیش بورڈ",
      logout: "لاگ آؤٹ",
      credits: "کریڈٹس",
      welcome: "KPS POINT AI میں خوش آمدید",
      ask: "آپ کیا پوچھنا چاہتے ہیں؟",
      placeholder: "اپنا سوال یہاں لکھیں...",
      thinking: "اے آئی سوچ رہا ہے...",
      noChats: "ابھی کوئی سابقہ چیٹ نہیں ہے۔",
      attach: "فائل منسلک کریں",
      camera: "کیمرہ",
      voice: "آواز سے ان پٹ",
      listen: "آواز سنیں",
      pauseAudio: "آواز روکیں",
      resumeAudio: "آواز جاری رکھیں",
      stopAudio: "آواز بند کریں",
      send: "پیغام بھیجیں",
      generateImage: "تصویر بنائیں",
      generatingImage: "تصویر بن رہی ہے...",
    },
    Tamil: {
      chat: "AI அரட்டை",
      image: "பட ஸ்டுடியோ",
      video: "காணொளி ஸ்டுடியோ",
      music: "இசை ஸ்டுடியோ",
      modelsRates: "மாதிரிகள் மற்றும் கட்டணங்கள்",
      history: "அரட்டை வரலாறு",
      newChat: "புதிய அரட்டை",
      dashboard: "முகப்புப் பலகை",
      logout: "வெளியேறு",
      credits: "கிரெடிட்கள்",
      welcome: "KPS POINT AI-க்கு வரவேற்கிறோம்",
      ask: "என்ன கேட்க விரும்புகிறீர்கள்?",
      placeholder: "உங்கள் கேள்வியை இங்கே எழுதுங்கள்...",
      thinking: "AI யோசிக்கிறது...",
      noChats: "முந்தைய அரட்டைகள் இல்லை.",
      attach: "கோப்பை இணைக்கவும்",
      camera: "கேமரா",
      voice: "குரல் உள்ளீடு",
      listen: "கேளுங்கள்",
      pauseAudio: "ஒலியை இடைநிறுத்து",
      resumeAudio: "ஒலியைத் தொடரு",
      stopAudio: "ஒலியை நிறுத்து",
      send: "செய்தியை அனுப்பு",
      generateImage: "படத்தை உருவாக்கு",
      generatingImage: "படம் உருவாக்கப்படுகிறது...",
    },
    Kannada: {
      chat: "AI ಚಾಟ್",
      image: "ಚಿತ್ರ ಸ್ಟುಡಿಯೋ",
      video: "ವೀಡಿಯೊ ಸ್ಟುಡಿಯೋ",
      music: "ಸಂಗೀತ ಸ್ಟುಡಿಯೋ",
      modelsRates: "ಮಾದರಿಗಳು ಮತ್ತು ದರಗಳು",
      history: "ಚಾಟ್ history",
      newChat: "ಹೊಸ ಚಾಟ್",
      dashboard: "ಡ್ಯಾಶ್‌ಬೋರ್ಡ್",
      logout: "ಲಾಗ್ ಔಟ್",
      credits: "ಕ್ರೆಡಿಟ್‌ಗಳು",
      welcome: "KPS POINT AI ಗೆ ಸ್ವಾಗತ",
      ask: "ನೀವು ಏನು ಕೇಳಲು ಬಯಸುತ್ತೀರಿ?",
      placeholder: "ನಿಮ್ಮ ಪ್ರಶ್ನೆಯನ್ನು ಇಲ್ಲಿ ಬರೆಯಿರಿ...",
      thinking: "AI ಯೋಚಿಸುತ್ತಿದೆ...",
      noChats: "ಹಿಂದಿನ ಚಾಟ್‌ಗಳು ಇನ್ನೂ ಇಲ್ಲ.",
      attach: "ಫೈಲ್ ಲಗತ್ತಿಸಿ",
      camera: "ಕ್ಯಾಮೆರಾ",
      voice: "ಧ್ವನಿ ಇನ್‌ಪುಟ್",
      listen: "ಕೇಳಿ",
      pauseAudio: "ಆಡಿಯೊ ವಿರಾಮಗೊಳಿಸಿ",
      resumeAudio: "ಆಡಿಯೊ ಮುಂದುವರಿಸಿ",
      stopAudio: "ಆಡಿಯೊ ನಿಲ್ಲಿಸಿ",
      send: "ಸಂದೇಶ ಕಳುಹಿಸಿ",
      generateImage: "ಚಿತ್ರ ರಚಿಸಿ",
      generatingImage: "ಚಿತ್ರ ರಚಿಸಲಾಗುತ್ತಿದೆ...",
    },
    Telugu: {
      chat: "AI చాట్",
      image: "చిత్ర స్టూడియో",
      video: "వీడియో స్టూడియో",
      music: "సంగీత స్టూడియో",
      modelsRates: "మోడళ్లు మరియు ధరలు",
      history: "చాట్ చరిత్ర",
      newChat: "కొత్త చాట్",
      dashboard: "డాష్‌బోర్డ్",
      logout: "లాగ్ అవుట్",
      credits: "క్రెడిట్‌లు",
      welcome: "KPS POINT AIకి స్వాగతం",
      ask: "మీరు ఏమి అడగాలనుకుంటున్నారు?",
      placeholder: "మీ ప్రశ్నను ఇక్కడ రాయండి...",
      thinking: "AI ఆలోచిస్తోంది...",
      noChats: "ఇంకా పాత చాట్‌లు లేవు.",
      attach: "ఫైల్ జోడించండి",
      camera: "కెమెరా",
      voice: "వాయిస్ ఇన్‌పుట్",
      listen: "వినండి",
      pauseAudio: "ఆడియోను పాజ్ చేయండి",
      resumeAudio: "ఆడియోను కొనసాగించండి",
      stopAudio: "ఆడియోను ఆపండి",
      send: "సందేశం పంపండి",
      generateImage: "చిత్రాన్ని రూపొందించండి",
      generatingImage: "చిత్రం రూపొందుతోంది...",
    },
  };
  const t = translations[language] || translations.English;

  const studioTranslations: Record<string, Record<string, string>> = {
    English: {
      studioLabel: "Creative Studio",
      imageIntro: "Choose a model, set the output, and review your image before saving.",
      videoIntro: "Set your video options and review the estimated credits before generating.",
      imagePrompt: "Describe the image you want to generate...",
      videoPrompt: "Describe your video...",
      referenceImage: "Reference image URL",
      required: "required",
      optional: "optional",
      openImage: "Open image",
      providerAccess: "Use a public HTTPS URL the provider can access.",
      providerDefault: "Provider-default image resolution",
      imageCount: "Number of images (1–10)",
      imageLayers: "Number of layers (2–10)",
      productPageLength: "Product page length",
      short: "Short",
      medium: "Medium",
      long: "Long",
      estimatedCharge: "Estimated charge",
      availableCredits: "Available credits",
      loginToView: "Login to view",
      estimatedBalance: "Estimated balance after",
      imageChargeNote: "Charge depends on the selected model and resolution.",
      videoRates: "Video model rates",
      finalChargeNote: "The final charge is returned by the API after successful generation.",
      durationSeconds: "Duration (seconds)",
      resolution: "Resolution",
      aspectRatio: "Aspect Ratio",
      audio: "Audio",
      generateAudioOn: "Generate audio: On",
      generateAudioOff: "Generate audio: Off",
      generateVideo: "Generate Video",
      generatingVideo: "Generating Video...",
      generatedVideo: "Generated Video",
      previewVideo: "Preview your video or open it to save a copy.",
      openVideo: "Open / Save",
      catalogTitle: "AI Models & Rates",
      customerPricing: "Customer pricing",
      catalogNote: "1 credit = ₹1. Prices below are copied from the supplied rate notes. Rate display does not mean generation is enabled for that model.",
      availableIn: "Available in",
      rateOnly: "Rate only",
      generatePlusRate: "Generate + rate",
      imageSuccess: "Image generated successfully.",
      videoSuccess: "Video generated successfully!",
      categoryImage: "Image",
      categoryVideo: "Video",
      categoryAudio: "Audio",
      categoryMusic: "Music",
      categoryAI: "AI",
      usageImage: "In Image Studio, choose this model, enter a prompt, set image options, and provide a public HTTPS reference image if required.",
      usageVideo: "In Video Studio, choose this model, enter a prompt, add any required public HTTPS image/audio/video URL, set duration and resolution, then generate.",
      usageMusic: "In Music Studio, choose the tool, complete required fields or source-media URL, review the charge, then generate.",
      usageAudio: "In Music Studio, select the audio tool, provide the required source audio/video or prompt, and generate.",
      usageAI: "In AI Chat, select this model and send a prompt. Chat history and system instructions count as input tokens.",
      rateOnlyExplanation: "Listed for pricing only; generation is not enabled.",
      neonPaidTier: "Gemini 4 Neon requires a paid Google API tier.",
      inputRate: "Input",
      outputRate: "Output",
      tokens: "tokens",
      defaultModelRate: "Input ₹0.10 / 1K tokens • output ₹0.60 / 1K tokens",
      rateDisclaimer: "Provider prices can change; confirm them before billing customers.",
    },
    Malayalam: {
      studioLabel: "ക്രിയേറ്റീവ് സ്റ്റുഡിയോ",
      imageIntro: "മോഡൽ തിരഞ്ഞെടുത്ത് ഔട്ട്പുട്ട് ക്രമീകരിച്ച് സേവ് ചെയ്യുന്നതിന് മുമ്പ് ചിത്രം പരിശോധിക്കുക.",
      videoIntro: "വീഡിയോ ഓപ്ഷനുകൾ ക്രമീകരിച്ച് സൃഷ്ടിക്കുന്നതിന് മുമ്പ് കണക്കാക്കിയ ക്രെഡിറ്റുകൾ പരിശോധിക്കുക.",
      imagePrompt: "നിർമ്മിക്കേണ്ട ചിത്രം വിവരിക്കുക...",
      videoPrompt: "നിങ്ങൾ സൃഷ്ടിക്കാൻ ആഗ്രഹിക്കുന്ന വീഡിയോ വിവരിക്കുക...",
      referenceImage: "റഫറൻസ് ചിത്രത്തിന്റെ URL",
      required: "ആവശ്യമാണ്",
      optional: "ഐച്ഛികം",
      openImage: "ചിത്രം തുറക്കുക",
      providerAccess: "പ്രൊവൈഡർക്ക് തുറക്കാനാകുന്ന പൊതു HTTPS URL നൽകുക.",
      providerDefault: "പ്രൊവൈഡർ നിശ്ചയിക്കുന്ന ചിത്ര റെസല്യൂഷൻ",
      imageCount: "ചിത്രങ്ങളുടെ എണ്ണം (1–10)",
      imageLayers: "ലെയറുകളുടെ എണ്ണം (2–10)",
      productPageLength: "ഉൽപ്പന്ന പേജിന്റെ നീളം",
      short: "ചെറുത്",
      medium: "ഇടത്തരം",
      long: "നീളം കൂടിയത്",
      estimatedCharge: "കണക്കാക്കിയ ചാർജ്",
      availableCredits: "ലഭ്യമായ ക്രെഡിറ്റുകൾ",
      loginToView: "കാണാൻ ലോഗിൻ ചെയ്യുക",
      estimatedBalance: "ശേഷിക്കുന്ന കണക്കാക്കിയ ബാലൻസ്",
      imageChargeNote: "തിരഞ്ഞെടുത്ത മോഡലും റെസല്യൂഷനും അനുസരിച്ച് ചാർജ് മാറും.",
      videoRates: "വീഡിയോ മോഡൽ നിരക്കുകൾ",
      finalChargeNote: "വിജയകരമായ generation-ന് ശേഷം API അന്തിമ ചാർജ് നൽകും.",
      durationSeconds: "ദൈർഘ്യം (സെക്കൻഡുകൾ)",
      resolution: "റെസല്യൂഷൻ",
      aspectRatio: "ആസ്പെക്റ്റ് റേഷ്യോ",
      audio: "ഓഡിയോ",
      generateAudioOn: "ഓഡിയോ സൃഷ്ടിക്കുക: ഓൺ",
      generateAudioOff: "ഓഡിയോ സൃഷ്ടിക്കുക: ഓഫ്",
      generateVideo: "വീഡിയോ സൃഷ്ടിക്കുക",
      generatingVideo: "വീഡിയോ സൃഷ്ടിക്കുന്നു...",
      generatedVideo: "സൃഷ്ടിച്ച വീഡിയോ",
      previewVideo: "വീഡിയോ പ്രിവ്യൂ ചെയ്യുക അല്ലെങ്കിൽ സേവ് ചെയ്യാൻ തുറക്കുക.",
      openVideo: "തുറക്കുക / സേവ് ചെയ്യുക",
      catalogTitle: "AI മോഡലുകളും നിരക്കുകളും",
      customerPricing: "ഉപഭോക്തൃ നിരക്കുകൾ",
      catalogNote: "1 ക്രെഡിറ്റ് = ₹1. താഴെയുള്ള നിരക്കുകൾ നൽകിയ നിരക്ക് കുറിപ്പുകളിൽ നിന്നുള്ളതാണ്. നിരക്ക് കാണിക്കുന്നത് മോഡൽ പ്രവർത്തനക്ഷമമാണെന്ന് അർത്ഥമല്ല.",
      availableIn: "ലഭ്യമാണ്",
      rateOnly: "നിരക്ക് മാത്രം",
      generatePlusRate: "സൃഷ്ടിക്കാം + നിരക്ക്",
      imageSuccess: "ചിത്രം വിജയകരമായി സൃഷ്ടിച്ചു.",
      videoSuccess: "വീഡിയോ വിജയകരമായി സൃഷ്ടിച്ചു.",
      categoryImage: "ചിത്രം",
      categoryVideo: "വീഡിയോ",
      categoryAudio: "ഓഡിയോ",
      categoryMusic: "സംഗീതം",
      categoryAI: "AI",
      usageImage: "Image Studio-യിൽ ഈ മോഡൽ തിരഞ്ഞെടുത്ത് prompt നൽകുക; ആവശ്യമായാൽ പൊതുവായി തുറക്കാവുന്ന HTTPS റഫറൻസ് ചിത്രം നൽകുകയും ഔട്ട്പുട്ട് ഓപ്ഷനുകൾ ക്രമീകരിക്കുകയും ചെയ്യുക.",
      usageVideo: "Video Studio-യിൽ മോഡൽ തിരഞ്ഞെടുത്ത് prompt നൽകുക; ആവശ്യമായ HTTPS ചിത്രം/ഓഡിയോ/വീഡിയോ URL നൽകി ദൈർഘ്യവും റെസല്യൂഷനും ക്രമീകരിച്ച് സൃഷ്ടിക്കുക.",
      usageMusic: "Music Studio-യിൽ ഈ ടൂൾ തിരഞ്ഞെടുത്ത് ആവശ്യമായ വിവരങ്ങളോ മീഡിയ URL-ഓ നൽകി ചാർജ് പരിശോധിച്ച് സൃഷ്ടിക്കുക.",
      usageAudio: "Music Studio-യിൽ ഓഡിയോ ടൂൾ തിരഞ്ഞെടുത്ത് ആവശ്യമായ ഓഡിയോ/വീഡിയോ URL അല്ലെങ്കിൽ prompt നൽകി സൃഷ്ടിക്കുക.",
      usageAI: "AI Chat-ൽ ഈ മോഡൽ തിരഞ്ഞെടുത്ത് ചോദ്യം അയയ്ക്കുക. മുൻ ചാറ്റും system നിർദ്ദേശങ്ങളും input tokens-ൽ ഉൾപ്പെടും.",
      rateOnlyExplanation: "നിരക്ക് വിവരത്തിനായി മാത്രം; ഇവിടെ generation ലഭ്യമല്ല.",
      neonPaidTier: "Gemini 4 Neon ഉപയോഗിക്കാൻ പണമടച്ച Google API tier ആവശ്യമാണ്.",
      inputRate: "ഇൻപുട്ട്",
      outputRate: "ഔട്ട്പുട്ട്",
      tokens: "ടോക്കണുകൾ",
      defaultModelRate: "ഇൻപുട്ട് ₹0.10 / 1K ടോക്കണുകൾ • ഔട്ട്പുട്ട് ₹0.60 / 1K ടോക്കണുകൾ",
      rateDisclaimer: "പ്രൊവൈഡർ നിരക്കുകൾ മാറാം; ഉപഭോക്താക്കളിൽ നിന്ന് ഈടാക്കുന്നതിന് മുമ്പ് പരിശോധിക്കുക.",
    },
    Tamil: {
      studioLabel: "படைப்பு ஸ்டுடியோ",
      imageIntro: "மாதிரியைத் தேர்ந்தெடுத்து, வெளியீட்டை அமைத்து, சேமிப்பதற்கு முன் படத்தைப் பாருங்கள்.",
      videoIntro: "வீடியோ விருப்பங்களை அமைத்து, உருவாக்குவதற்கு முன் மதிப்பிடப்பட்ட கிரெடிட்களைப் பாருங்கள்.",
      imagePrompt: "உருவாக்க வேண்டிய படத்தை விவரிக்கவும்...",
      videoPrompt: "நீங்கள் விரும்பும் காணொளியை விவரிக்கவும்...",
      referenceImage: "குறிப்பு பட URL",
      required: "கட்டாயம்",
      optional: "விருப்பம்",
      openImage: "படத்தைத் திற",
      providerAccess: "சேவை வழங்குநர் அணுகக்கூடிய பொது HTTPS URL-ஐப் பயன்படுத்தவும்.",
      providerDefault: "சேவை வழங்குநரின் இயல்புநிலை படத் தெளிவுத்திறன்",
      imageCount: "படங்களின் எண்ணிக்கை (1–10)",
      imageLayers: "அடுக்குகளின் எண்ணிக்கை (2–10)",
      productPageLength: "தயாரிப்பு பக்க நீளம்",
      short: "குறுகிய",
      medium: "நடுத்தர",
      long: "நீளமான",
      estimatedCharge: "மதிப்பிடப்பட்ட கட்டணம்",
      availableCredits: "கிடைக்கும் கிரெடிட்கள்",
      loginToView: "பார்க்க உள்நுழையவும்",
      estimatedBalance: "பிறகு மதிப்பிடப்படும் இருப்பு",
      imageChargeNote: "தேர்ந்தெடுத்த மாதிரி மற்றும் தெளிவுத்திறனைப் பொறுத்து கட்டணம் மாறும்.",
      videoRates: "வீடியோ மாதிரி கட்டணங்கள்",
      finalChargeNote: "உருவாக்கம் வெற்றியடைந்ததும் API இறுதிக் கட்டணத்தை வழங்கும்.",
      durationSeconds: "கால அளவு (விநாடிகள்)",
      resolution: "தெளிவுத்திறன்",
      aspectRatio: "காட்சி விகிதம்",
      audio: "ஒலி",
      generateAudioOn: "ஒலியை உருவாக்கு: இயக்கம்",
      generateAudioOff: "ஒலியை உருவாக்கு: முடக்கம்",
      generateVideo: "காணொளியை உருவாக்கு",
      generatingVideo: "காணொளி உருவாகிறது...",
      generatedVideo: "உருவாக்கிய காணொளி",
      previewVideo: "காணொளியைப் பார்க்கவும் அல்லது சேமிக்கத் திறக்கவும்.",
      openVideo: "திற / சேமி",
      catalogTitle: "AI மாதிரிகள் மற்றும் கட்டணங்கள்",
      customerPricing: "வாடிக்கையாளர் கட்டணங்கள்",
      catalogNote: "1 கிரெடிட் = ₹1. கீழுள்ள கட்டணங்கள் வழங்கப்பட்ட குறிப்புகளிலிருந்து எடுக்கப்பட்டவை. கட்டணம் காட்டப்படுவது உருவாக்கம் இயக்கப்பட்டதைக் குறிக்காது.",
      availableIn: "கிடைக்கும் இடம்",
      rateOnly: "கட்டணம் மட்டும்",
      generatePlusRate: "உருவாக்கம் + கட்டணம்",
      imageSuccess: "படம் வெற்றிகரமாக உருவாக்கப்பட்டது.",
      videoSuccess: "காணொளி வெற்றிகரமாக உருவாக்கப்பட்டது.",
      categoryImage: "படம்",
      categoryVideo: "காணொளி",
      categoryAudio: "ஒலி",
      categoryMusic: "இசை",
      categoryAI: "AI",
      usageImage: "Image Studio-வில் இந்த மாதிரியைத் தேர்ந்தெடுத்து prompt எழுதவும்; தேவைப்பட்டால் பொதுவாக அணுகக்கூடிய HTTPS குறிப்பு படத்தை வழங்கி வெளியீட்டு விருப்பங்களை அமைக்கவும்.",
      usageVideo: "Video Studio-வில் மாதிரியைத் தேர்ந்தெடுத்து prompt எழுதவும்; தேவையான HTTPS படம்/ஒலி/காணொளி URL-ஐச் சேர்த்து கால அளவு மற்றும் தெளிவுத்திறனை அமைத்து உருவாக்கவும்.",
      usageMusic: "Music Studio-வில் கருவியைத் தேர்ந்தெடுத்து தேவையான புலங்கள் அல்லது மூல ஊடக URL-ஐ நிரப்பி கட்டணத்தைப் பார்த்து உருவாக்கவும்.",
      usageAudio: "Music Studio-வில் ஒலி கருவியைத் தேர்ந்தெடுத்து தேவையான ஒலி/காணொளி URL அல்லது prompt-ஐ வழங்கி உருவாக்கவும்.",
      usageAI: "AI Chat-ல் இந்த மாதிரியைத் தேர்ந்தெடுத்து prompt அனுப்பவும். முந்தைய உரையாடலும் system வழிமுறைகளும் input tokens-ல் சேரும்.",
      rateOnlyExplanation: "கட்டணத் தகவலுக்காக மட்டும் பட்டியலிடப்பட்டுள்ளது; இங்கு உருவாக்கம் இயங்காது.",
      neonPaidTier: "Gemini 4 Neon-க்கு கட்டண Google API tier தேவை.",
      inputRate: "உள்ளீடு",
      outputRate: "வெளியீடு",
      tokens: "tokens",
      defaultModelRate: "உள்ளீடு ₹0.10 / 1K டோக்கன்கள் • வெளியீடு ₹0.60 / 1K டோக்கன்கள்",
      rateDisclaimer: "சேவை வழங்குநர் விலைகள் மாறலாம்; வாடிக்கையாளரிடம் கட்டணம் பெறும் முன் சரிபார்க்கவும்.",
    },
    Hindi: {
      studioLabel: "क्रिएटिव स्टूडियो",
      imageIntro: "मॉडल चुनें, आउटपुट सेट करें और सहेजने से पहले चित्र देखें।",
      videoIntro: "वीडियो विकल्प सेट करें और बनाने से पहले अनुमानित क्रेडिट देखें।",
      imagePrompt: "बनाने वाले चित्र का वर्णन करें...",
      videoPrompt: "अपने वीडियो का वर्णन करें...",
      referenceImage: "संदर्भ चित्र URL",
      required: "ज़रूरी",
      optional: "वैकल्पिक",
      openImage: "चित्र खोलें",
      providerAccess: "ऐसा सार्वजनिक HTTPS URL दें जिसे सेवा प्रदाता खोल सके।",
      providerDefault: "प्रदाता का डिफ़ॉल्ट चित्र रिज़ॉल्यूशन",
      imageCount: "चित्रों की संख्या (1–10)",
      imageLayers: "लेयरों की संख्या (2–10)",
      productPageLength: "उत्पाद पृष्ठ की लंबाई",
      short: "छोटा",
      medium: "मध्यम",
      long: "लंबा",
      estimatedCharge: "अनुमानित शुल्क",
      availableCredits: "उपलब्ध क्रेडिट",
      loginToView: "देखने के लिए लॉगिन करें",
      estimatedBalance: "बाद का अनुमानित बैलेंस",
      imageChargeNote: "शुल्क चुने गए मॉडल और रिज़ॉल्यूशन पर निर्भर है।",
      videoRates: "वीडियो मॉडल दरें",
      finalChargeNote: "सफल जनरेशन के बाद API अंतिम शुल्क लौटाएगा।",
      durationSeconds: "अवधि (सेकंड)",
      resolution: "रिज़ॉल्यूशन",
      aspectRatio: "आस्पेक्ट अनुपात",
      audio: "ऑडियो",
      generateAudioOn: "ऑडियो बनाएं: चालू",
      generateAudioOff: "ऑडियो बनाएं: बंद",
      generateVideo: "वीडियो बनाएं",
      generatingVideo: "वीडियो बनाया जा रहा है...",
      generatedVideo: "बनाया गया वीडियो",
      previewVideo: "वीडियो देखें या कॉपी सहेजने के लिए खोलें।",
      openVideo: "खोलें / सहेजें",
      catalogTitle: "AI मॉडल और दरें",
      customerPricing: "ग्राहक दरें",
      catalogNote: "1 क्रेडिट = ₹1। नीचे की दरें दिए गए दर नोट्स से ली गई हैं। दर दिखने का अर्थ यह नहीं कि मॉडल पर जनरेशन उपलब्ध है।",
      availableIn: "उपलब्ध",
      rateOnly: "केवल दर",
      generatePlusRate: "जनरेट + दर",
      imageSuccess: "चित्र सफलतापूर्वक बनाया गया।",
      videoSuccess: "वीडियो सफलतापूर्वक बनाया गया।",
      categoryImage: "चित्र",
      categoryVideo: "वीडियो",
      categoryAudio: "ऑडियो",
      categoryMusic: "संगीत",
      categoryAI: "AI",
      usageImage: "Image Studio में यह मॉडल चुनें, prompt लिखें, विकल्प सेट करें और ज़रूरत पड़ने पर सार्वजनिक HTTPS संदर्भ चित्र दें।",
      usageVideo: "Video Studio में मॉडल चुनें, prompt लिखें, ज़रूरी HTTPS चित्र/ऑडियो/वीडियो URL दें और अवधि व रिज़ॉल्यूशन सेट करके जनरेट करें।",
      usageMusic: "Music Studio में टूल चुनें, ज़रूरी जानकारी या स्रोत मीडिया URL भरें, शुल्क देखें और जनरेट करें।",
      usageAudio: "Music Studio में ऑडियो टूल चुनें और आवश्यक स्रोत ऑडियो/वीडियो URL या prompt देकर जनरेट करें।",
      usageAI: "AI Chat में यह मॉडल चुनकर prompt भेजें। पिछली चैट और system निर्देश input tokens में गिने जाते हैं।",
      rateOnlyExplanation: "केवल मूल्य जानकारी के लिए सूचीबद्ध; यहां जनरेशन उपलब्ध नहीं है।",
      neonPaidTier: "Gemini 4 Neon के लिए Google API का paid tier चाहिए।",
      inputRate: "इनपुट",
      outputRate: "आउटपुट",
      tokens: "टोकन",
      defaultModelRate: "इनपुट ₹0.10 / 1K टोकन • आउटपुट ₹0.60 / 1K टोकन",
      rateDisclaimer: "प्रदाता की कीमतें बदल सकती हैं; ग्राहक से शुल्क लेने से पहले जांच लें।",
    },
    Arabic: {
      studioLabel: "استوديو الإبداع",
      imageIntro: "اختر نموذجاً واضبط المخرجات وراجع الصورة قبل حفظها.",
      videoIntro: "اضبط خيارات الفيديو وراجع الرصيد التقديري قبل الإنشاء.",
      imagePrompt: "صف الصورة التي تريد إنشاءها...",
      videoPrompt: "صف الفيديو الذي تريده...",
      referenceImage: "رابط الصورة المرجعية",
      required: "مطلوب",
      optional: "اختياري",
      openImage: "افتح الصورة",
      providerAccess: "استخدم رابط HTTPS عاماً يمكن لمزود الخدمة الوصول إليه.",
      providerDefault: "دقة الصورة الافتراضية للمزود",
      imageCount: "عدد الصور (1–10)",
      imageLayers: "عدد الطبقات (2–10)",
      productPageLength: "طول صفحة المنتج",
      short: "قصير",
      medium: "متوسط",
      long: "طويل",
      estimatedCharge: "التكلفة المقدرة",
      availableCredits: "الرصيد المتاح",
      loginToView: "سجّل الدخول للعرض",
      estimatedBalance: "الرصيد التقديري بعد ذلك",
      imageChargeNote: "تعتمد التكلفة على النموذج والدقة المختارين.",
      videoRates: "أسعار نماذج الفيديو",
      finalChargeNote: "تعيد الواجهة البرمجية التكلفة النهائية بعد نجاح الإنشاء.",
      durationSeconds: "المدة (بالثواني)",
      resolution: "الدقة",
      aspectRatio: "نسبة العرض إلى الارتفاع",
      audio: "الصوت",
      generateAudioOn: "إنشاء صوت: تشغيل",
      generateAudioOff: "إنشاء صوت: إيقاف",
      generateVideo: "إنشاء فيديو",
      generatingVideo: "جارٍ إنشاء الفيديو...",
      generatedVideo: "الفيديو المنشأ",
      previewVideo: "عاين الفيديو أو افتحه لحفظ نسخة.",
      openVideo: "فتح / حفظ",
      catalogTitle: "نماذج الذكاء الاصطناعي والأسعار",
      customerPricing: "أسعار العملاء",
      catalogNote: "رصيد واحد = ₹1. الأسعار أدناه من ملاحظات الأسعار المقدمة. عرض السعر لا يعني أن الإنشاء متاح لهذا النموذج.",
      availableIn: "متاح في",
      rateOnly: "السعر فقط",
      generatePlusRate: "إنشاء + سعر",
      imageSuccess: "تم إنشاء الصورة بنجاح.",
      videoSuccess: "تم إنشاء الفيديو بنجاح.",
      categoryImage: "صورة",
      categoryVideo: "فيديو",
      categoryAudio: "صوت",
      categoryMusic: "موسيقى",
      categoryAI: "ذكاء اصطناعي",
      usageImage: "في استوديو الصور، اختر النموذج واكتب الوصف واضبط الخيارات، وأضف رابط HTTPS عاماً للصورة المرجعية عند الحاجة.",
      usageVideo: "في استوديو الفيديو، اختر النموذج واكتب الوصف وأضف رابط HTTPS المطلوب للصورة أو الصوت أو الفيديو، ثم اضبط المدة والدقة.",
      usageMusic: "في استوديو الموسيقى، اختر الأداة وأكمل الحقول المطلوبة أو رابط الوسائط، وراجع التكلفة ثم أنشئ.",
      usageAudio: "في استوديو الموسيقى، اختر أداة الصوت وقدّم رابط الصوت أو الفيديو المطلوب أو الوصف.",
      usageAI: "في محادثة الذكاء الاصطناعي، اختر النموذج وأرسل طلبك. تُحسب رسائل المحادثة السابقة وتعليمات النظام ضمن رموز الإدخال.",
      rateOnlyExplanation: "مدرج لمعرفة السعر فقط؛ الإنشاء غير متاح هنا.",
      neonPaidTier: "يتطلب Gemini 4 Neon خطة Google API مدفوعة.",
      inputRate: "الإدخال",
      outputRate: "الإخراج",
      tokens: "رمز",
      defaultModelRate: "الإدخال ₹0.10 / 1K رمز • الإخراج ₹0.60 / 1K رمز",
      rateDisclaimer: "قد تتغير أسعار المزود؛ تحقق منها قبل تحصيل الرسوم من العملاء.",
    },
    Urdu: {
      studioLabel: "تخلیقی اسٹوڈیو",
      imageIntro: "ماڈل منتخب کریں، آؤٹ پٹ ترتیب دیں اور محفوظ کرنے سے پہلے تصویر دیکھیں۔",
      videoIntro: "ویڈیو کے اختیارات ترتیب دیں اور بنانے سے پہلے اندازاً کریڈٹس دیکھیں۔",
      imagePrompt: "بنائی جانے والی تصویر کی وضاحت کریں...",
      videoPrompt: "اپنی ویڈیو کی وضاحت کریں...",
      referenceImage: "حوالہ تصویر کا URL",
      required: "ضروری",
      optional: "اختیاری",
      openImage: "تصویر کھولیں",
      providerAccess: "ایسا عوامی HTTPS URL استعمال کریں جس تک سروس فراہم کنندہ پہنچ سکے۔",
      providerDefault: "فراہم کنندہ کی طے شدہ تصویر ریزولوشن",
      imageCount: "تصاویر کی تعداد (1–10)",
      imageLayers: "تہوں کی تعداد (2–10)",
      productPageLength: "پروڈکٹ صفحے کی لمبائی",
      short: "مختصر",
      medium: "درمیانہ",
      long: "طویل",
      estimatedCharge: "تخمینی چارج",
      availableCredits: "دستیاب کریڈٹس",
      loginToView: "دیکھنے کے لیے لاگ اِن کریں",
      estimatedBalance: "بعد کا تخمینی بیلنس",
      imageChargeNote: "چارج منتخب ماڈل اور ریزولوشن پر منحصر ہے۔",
      videoRates: "ویڈیو ماڈل کے نرخ",
      finalChargeNote: "کامیاب تخلیق کے بعد API حتمی چارج واپس کرے گا۔",
      durationSeconds: "دورانیہ (سیکنڈ)",
      resolution: "ریزولوشن",
      aspectRatio: "اسپیکٹ ریشو",
      audio: "آڈیو",
      generateAudioOn: "آڈیو بنائیں: آن",
      generateAudioOff: "آڈیو بنائیں: آف",
      generateVideo: "ویڈیو بنائیں",
      generatingVideo: "ویڈیو بن رہی ہے...",
      generatedVideo: "بنائی گئی ویڈیو",
      previewVideo: "ویڈیو دیکھیں یا محفوظ کرنے کے لیے کھولیں۔",
      openVideo: "کھولیں / محفوظ کریں",
      catalogTitle: "AI ماڈلز اور نرخ",
      customerPricing: "صارفین کے نرخ",
      catalogNote: "1 کریڈٹ = ₹1۔ نیچے دیے گئے نرخ فراہم کردہ نوٹس سے لیے گئے ہیں۔ نرخ دکھنے کا مطلب یہ نہیں کہ اس ماڈل پر جنریشن دستیاب ہے۔",
      availableIn: "دستیاب ہے",
      rateOnly: "صرف نرخ",
      generatePlusRate: "جنریشن + نرخ",
      imageSuccess: "تصویر کامیابی سے بن گئی۔",
      videoSuccess: "ویڈیو کامیابی سے بن گئی۔",
      categoryImage: "تصویر",
      categoryVideo: "ویڈیو",
      categoryAudio: "آڈیو",
      categoryMusic: "موسیقی",
      categoryAI: "اے آئی",
      usageImage: "Image Studio میں یہ ماڈل منتخب کریں، prompt لکھیں، اختیارات طے کریں اور ضرورت پڑنے پر عوامی HTTPS حوالہ تصویر دیں۔",
      usageVideo: "Video Studio میں ماڈل اور prompt منتخب کریں، مطلوبہ HTTPS تصویر/آڈیو/ویڈیو URL دیں، پھر دورانیہ اور ریزولوشن طے کرکے بنائیں۔",
      usageMusic: "Music Studio میں ٹول منتخب کریں، مطلوبہ معلومات یا ماخذ میڈیا URL دیں، چارج دیکھیں اور بنائیں۔",
      usageAudio: "Music Studio میں آڈیو ٹول منتخب کرکے مطلوبہ آڈیو/ویڈیو URL یا prompt دیں اور بنائیں۔",
      usageAI: "AI Chat میں یہ ماڈل منتخب کرکے prompt بھیجیں۔ پچھلی چیٹ اور system ہدایات input tokens میں شمار ہوتی ہیں۔",
      rateOnlyExplanation: "صرف قیمت کی معلومات کے لیے درج ہے؛ یہاں تخلیق دستیاب نہیں۔",
      neonPaidTier: "Gemini 4 Neon کے لیے Google API کا paid tier درکار ہے۔",
      inputRate: "ان پٹ",
      outputRate: "آؤٹ پٹ",
      tokens: "ٹوکن",
      defaultModelRate: "ان پٹ ₹0.10 / 1K ٹوکن • آؤٹ پٹ ₹0.60 / 1K ٹوکن",
      rateDisclaimer: "فراہم کنندہ کے نرخ بدل سکتے ہیں؛ صارفین سے چارج کرنے سے پہلے تصدیق کریں۔",
    },
    Kannada: {
      studioLabel: "ಸೃಜನಾತ್ಮಕ ಸ್ಟುಡಿಯೋ",
      imageIntro: "ಮಾದರಿಯನ್ನು ಆಯ್ಕೆಮಾಡಿ, ಔಟ್‌ಪುಟ್ ಹೊಂದಿಸಿ ಮತ್ತು ಉಳಿಸುವ ಮೊದಲು ಚಿತ್ರವನ್ನು ಪರಿಶೀಲಿಸಿ.",
      videoIntro: "ವೀಡಿಯೊ ಆಯ್ಕೆಗಳನ್ನು ಹೊಂದಿಸಿ ಮತ್ತು ರಚಿಸುವ ಮೊದಲು ಅಂದಾಜು ಕ್ರೆಡಿಟ್‌ಗಳನ್ನು ಪರಿಶೀಲಿಸಿ.",
      imagePrompt: "ರಚಿಸಬೇಕಾದ ಚಿತ್ರವನ್ನು ವಿವರಿಸಿ...",
      videoPrompt: "ನಿಮ್ಮ ವೀಡಿಯೊವನ್ನು ವಿವರಿಸಿ...",
      referenceImage: "ಉಲ್ಲೇಖ ಚಿತ್ರದ URL",
      required: "ಕಡ್ಡಾಯ",
      optional: "ಐಚ್ಛಿಕ",
      openImage: "ಚಿತ್ರ ತೆರೆಯಿರಿ",
      providerAccess: "ಪೂರೈಕೆದಾರರು ಪ್ರವೇಶಿಸಬಹುದಾದ ಸಾರ್ವಜನಿಕ HTTPS URL ಬಳಸಿ.",
      providerDefault: "ಪೂರೈಕೆದಾರರ ಡೀಫಾಲ್ಟ್ ಚಿತ್ರ ರೆಸಲ್ಯೂಶನ್",
      imageCount: "ಚಿತ್ರಗಳ ಸಂಖ್ಯೆ (1–10)",
      imageLayers: "ಪದರಗಳ ಸಂಖ್ಯೆ (2–10)",
      productPageLength: "ಉತ್ಪನ್ನ ಪುಟದ ಉದ್ದ",
      short: "ಚಿಕ್ಕದು",
      medium: "ಮಧ್ಯಮ",
      long: "ಉದ್ದ",
      estimatedCharge: "ಅಂದಾಜು ಶುಲ್ಕ",
      availableCredits: "ಲಭ್ಯವಿರುವ ಕ್ರೆಡಿಟ್‌ಗಳು",
      loginToView: "ನೋಡಲು ಲಾಗಿನ್ ಮಾಡಿ",
      estimatedBalance: "ನಂತರದ ಅಂದಾಜು ಬ್ಯಾಲೆನ್ಸ್",
      imageChargeNote: "ಶುಲ್ಕವು ಆಯ್ಕೆ ಮಾಡಿದ ಮಾದರಿ ಮತ್ತು ರೆಸಲ್ಯೂಶನ್ ಮೇಲೆ ಅವಲಂಬಿತವಾಗಿದೆ.",
      videoRates: "ವೀಡಿಯೊ ಮಾದರಿ ದರಗಳು",
      finalChargeNote: "ಯಶಸ್ವಿ ರಚನೆಯ ನಂತರ API ಅಂತಿಮ ಶುಲ್ಕವನ್ನು ನೀಡುತ್ತದೆ.",
      durationSeconds: "ಅವಧಿ (ಸೆಕೆಂಡುಗಳು)",
      resolution: "ರೆಸಲ್ಯೂಶನ್",
      aspectRatio: "ಆಸ್ಪೆಕ್ಟ್ ಅನುಪಾತ",
      audio: "ಆಡಿಯೊ",
      generateAudioOn: "ಆಡಿಯೊ ರಚಿಸಿ: ಆನ್",
      generateAudioOff: "ಆಡಿಯೊ ರಚಿಸಿ: ಆಫ್",
      generateVideo: "ವೀಡಿಯೊ ರಚಿಸಿ",
      generatingVideo: "ವೀಡಿಯೊ ರಚಿಸಲಾಗುತ್ತಿದೆ...",
      generatedVideo: "ರಚಿಸಿದ ವೀಡಿಯೊ",
      previewVideo: "ವೀಡಿಯೊ ಪೂರ್ವವೀಕ್ಷಿಸಿ ಅಥವಾ ಉಳಿಸಲು ತೆರೆಯಿರಿ.",
      openVideo: "ತೆರೆಯಿರಿ / ಉಳಿಸಿ",
      catalogTitle: "AI ಮಾದರಿಗಳು ಮತ್ತು ದರಗಳು",
      customerPricing: "ಗ್ರಾಹಕರ ದರಗಳು",
      catalogNote: "1 ಕ್ರೆಡಿಟ್ = ₹1. ಕೆಳಗಿನ ದರಗಳು ನೀಡಲಾದ ದರ ಟಿಪ್ಪಣಿಗಳಿಂದ ಪಡೆದವು. ದರ ಕಾಣಿಸುವುದರಿಂದ ಆ ಮಾದರಿಯಲ್ಲಿ ರಚನೆ ಲಭ್ಯವಿದೆ ಎಂದರ್ಥವಲ್ಲ.",
      availableIn: "ಇಲ್ಲಿ ಲಭ್ಯ",
      rateOnly: "ದರ ಮಾತ್ರ",
      generatePlusRate: "ರಚನೆ + ದರ",
      imageSuccess: "ಚಿತ್ರ ಯಶಸ್ವಿಯಾಗಿ ರಚಿಸಲಾಗಿದೆ.",
      videoSuccess: "ವೀಡಿಯೊ ಯಶಸ್ವಿಯಾಗಿ ರಚಿಸಲಾಗಿದೆ.",
      categoryImage: "ಚಿತ್ರ",
      categoryVideo: "ವೀಡಿಯೊ",
      categoryAudio: "ಆಡಿಯೊ",
      categoryMusic: "ಸಂಗೀತ",
      categoryAI: "AI",
      usageImage: "Image Studioನಲ್ಲಿ ಮಾದರಿಯನ್ನು ಆಯ್ಕೆಮಾಡಿ, prompt ನೀಡಿ, ಆಯ್ಕೆಗಳನ್ನು ಹೊಂದಿಸಿ ಮತ್ತು ಅಗತ್ಯವಿದ್ದರೆ ಸಾರ್ವಜನಿಕ HTTPS ಉಲ್ಲೇಖ ಚಿತ್ರವನ್ನು ನೀಡಿ.",
      usageVideo: "Video Studioನಲ್ಲಿ ಮಾದರಿ ಮತ್ತು prompt ಆಯ್ಕೆಮಾಡಿ, ಅಗತ್ಯ HTTPS ಚಿತ್ರ/ಆಡಿಯೊ/ವೀಡಿಯೊ URL ನೀಡಿ, ಅವಧಿ ಮತ್ತು ರೆಸಲ್ಯೂಶನ್ ಹೊಂದಿಸಿ ರಚಿಸಿ.",
      usageMusic: "Music Studioನಲ್ಲಿ ಉಪಕರಣ ಆಯ್ಕೆಮಾಡಿ, ಅಗತ್ಯ ವಿವರಗಳು ಅಥವಾ ಮೂಲ ಮಾಧ್ಯಮ URL ನೀಡಿ, ಶುಲ್ಕ ಪರಿಶೀಲಿಸಿ ರಚಿಸಿ.",
      usageAudio: "Music Studioನಲ್ಲಿ ಆಡಿಯೊ ಉಪಕರಣ ಆಯ್ಕೆಮಾಡಿ, ಅಗತ್ಯ ಮೂಲ ಆಡಿಯೊ/ವೀಡಿಯೊ URL ಅಥವಾ prompt ನೀಡಿ ರಚಿಸಿ.",
      usageAI: "AI Chatನಲ್ಲಿ ಈ ಮಾದರಿ ಆಯ್ಕೆಮಾಡಿ prompt ಕಳುಹಿಸಿ. ಹಿಂದಿನ ಚಾಟ್ ಮತ್ತು system ಸೂಚನೆಗಳು input tokensನಲ್ಲಿ ಸೇರುತ್ತವೆ.",
      rateOnlyExplanation: "ದರ ಮಾಹಿತಿಗಾಗಿ ಮಾತ್ರ; ಇಲ್ಲಿ ರಚನೆ ಲಭ್ಯವಿಲ್ಲ.",
      neonPaidTier: "Gemini 4 Neonಗೆ ಪಾವತಿಸಿದ Google API tier ಅಗತ್ಯ.",
      inputRate: "ಇನ್‌ಪುಟ್",
      outputRate: "ಔಟ್‌ಪುಟ್",
      tokens: "ಟೋಕನ್‌ಗಳು",
      defaultModelRate: "ಇನ್‌ಪುಟ್ ₹0.10 / 1K ಟೋಕನ್‌ಗಳು • ಔಟ್‌ಪುಟ್ ₹0.60 / 1K ಟೋಕನ್‌ಗಳು",
      rateDisclaimer: "ಪೂರೈಕೆದಾರರ ದರಗಳು ಬದಲಾಗಬಹುದು; ಗ್ರಾಹಕರಿಗೆ ಶುಲ್ಕ ವಿಧಿಸುವ ಮೊದಲು ಪರಿಶೀಲಿಸಿ.",
    },
    Telugu: {
      studioLabel: "క్రియేటివ్ స్టూడియో",
      imageIntro: "మోడల్ ఎంచుకుని, అవుట్‌పుట్ సెట్ చేసి, సేవ్ చేయడానికి ముందు చిత్రాన్ని చూడండి.",
      videoIntro: "వీడియో ఎంపికలను సెట్ చేసి, రూపొందించే ముందు అంచనా క్రెడిట్‌లను చూడండి.",
      imagePrompt: "రూపొందించాలనుకుంటున్న చిత్రాన్ని వివరించండి...",
      videoPrompt: "మీ వీడియోను వివరించండి...",
      referenceImage: "రిఫరెన్స్ చిత్రం URL",
      required: "తప్పనిసరి",
      optional: "ఐచ్ఛికం",
      openImage: "చిత్రాన్ని తెరవండి",
      providerAccess: "ప్రొవైడర్ యాక్సెస్ చేయగల పబ్లిక్ HTTPS URL ఉపయోగించండి.",
      providerDefault: "ప్రొవైడర్ డిఫాల్ట్ చిత్ర రిజల్యూషన్",
      imageCount: "చిత్రాల సంఖ్య (1–10)",
      imageLayers: "లేయర్ల సంఖ్య (2–10)",
      productPageLength: "ఉత్పత్తి పేజీ పొడవు",
      short: "చిన్నది",
      medium: "మధ్యస్థం",
      long: "పొడవు",
      estimatedCharge: "అంచనా ఛార్జీ",
      availableCredits: "అందుబాటులో ఉన్న క్రెడిట్‌లు",
      loginToView: "చూడటానికి లాగిన్ అవ్వండి",
      estimatedBalance: "తర్వాత అంచనా బ్యాలెన్స్",
      imageChargeNote: "ఎంచుకున్న మోడల్ మరియు రిజల్యూషన్‌పై ఛార్జీ ఆధారపడి ఉంటుంది.",
      videoRates: "వీడియో మోడల్ రేట్లు",
      finalChargeNote: "విజయవంతమైన జనరేషన్ తర్వాత API తుది ఛార్జీని అందిస్తుంది.",
      durationSeconds: "వ్యవధి (సెకన్లు)",
      resolution: "రిజల్యూషన్",
      aspectRatio: "ఆస్పెక్ట్ రేషియో",
      audio: "ఆడియో",
      generateAudioOn: "ఆడియో రూపొందించు: ఆన్",
      generateAudioOff: "ఆడియో రూపొందించు: ఆఫ్",
      generateVideo: "వీడియోను రూపొందించండి",
      generatingVideo: "వీడియో రూపొందుతోంది...",
      generatedVideo: "రూపొందించిన వీడియో",
      previewVideo: "వీడియోను ప్రివ్యూ చేయండి లేదా సేవ్ చేయడానికి తెరవండి.",
      openVideo: "తెరవండి / సేవ్ చేయండి",
      catalogTitle: "AI మోడళ్లు మరియు రేట్లు",
      customerPricing: "కస్టమర్ ధరలు",
      catalogNote: "1 క్రెడిట్ = ₹1. దిగువ ధరలు అందించిన రేట్ నోట్స్ నుండి తీసుకున్నవి. ధర చూపడం అంటే ఆ మోడల్‌కు జనరేషన్ అందుబాటులో ఉందని కాదు.",
      availableIn: "ఇక్కడ అందుబాటులో ఉంది",
      rateOnly: "ధర మాత్రమే",
      generatePlusRate: "జనరేట్ + ధర",
      imageSuccess: "చిత్రం విజయవంతంగా రూపొందించబడింది.",
      videoSuccess: "వీడియో విజయవంతంగా రూపొందించబడింది.",
      categoryImage: "చిత్రం",
      categoryVideo: "వీడియో",
      categoryAudio: "ఆడియో",
      categoryMusic: "సంగీతం",
      categoryAI: "AI",
      usageImage: "Image Studioలో ఈ మోడల్ ఎంచుకుని prompt ఇవ్వండి; అవసరమైతే అందరికీ అందుబాటులో ఉండే HTTPS రిఫరెన్స్ చిత్రాన్ని ఇచ్చి ఎంపికలను సెట్ చేయండి.",
      usageVideo: "Video Studioలో మోడల్, prompt ఎంచుకుని అవసరమైన HTTPS చిత్రం/ఆడియో/వీడియో URL ఇవ్వండి; వ్యవధి, రిజల్యూషన్ సెట్ చేసి రూపొందించండి.",
      usageMusic: "Music Studioలో టూల్ ఎంచుకుని అవసరమైన వివరాలు లేదా మూల మీడియా URL ఇచ్చి ఛార్జీ చూసి రూపొందించండి.",
      usageAudio: "Music Studioలో ఆడియో టూల్ ఎంచుకుని అవసరమైన ఆడియో/వీడియో URL లేదా prompt ఇచ్చి రూపొందించండి.",
      usageAI: "AI Chatలో ఈ మోడల్ ఎంచుకుని prompt పంపండి. గత చాట్, system సూచనలు input tokensలో లెక్కవుతాయి.",
      rateOnlyExplanation: "ధర సమాచారం కోసం మాత్రమే; ఇక్కడ జనరేషన్ అందుబాటులో లేదు.",
      neonPaidTier: "Gemini 4 Neonకు చెల్లింపు Google API tier అవసరం.",
      inputRate: "ఇన్‌పుట్",
      outputRate: "అవుట్‌పుట్",
      tokens: "టోకెన్లు",
      defaultModelRate: "ఇన్‌ಪುట్ ₹0.10 / 1K టోకెన్లు • అవుట్‌పుట్ ₹0.60 / 1K టోకెన్లు",
      rateDisclaimer: "ప్రొవైడర్ ధరలు మారవచ్చు; కస్టమర్‌కు ఛార్జీ చేసే ముందు తనిఖీ చేయండి.",
    },
  };

  const studio = studioTranslations[language] || studioTranslations.English;

  const ui = {
    aurora: {
      shell: "bg-[#060914] text-slate-100",
      sidebar: "border-cyan-300/10 bg-[#090f1f]/95 shadow-2xl shadow-black/30",
      header: "border-cyan-300/10 bg-[#080d1b]/90",
      surface: "border-white/10 bg-[#10192d]/85",
      card: "border-white/10 bg-[#111a2e]/90 shadow-xl shadow-black/10",
      muted: "text-slate-400",
      input: "border-white/10 bg-[#10192d] text-white placeholder:text-slate-400",
      dock: "border-cyan-400/20 bg-[#0e1629]/95 shadow-cyan-950/30",
      accentBtn: "from-cyan-500 to-blue-600 hover:from-cyan-400 hover:to-blue-500",
      activeNav: "border-cyan-400/25 bg-cyan-500/10 text-cyan-200",
      userBubble: "border-cyan-400/25 bg-gradient-to-br from-cyan-600/25 to-blue-600/15 text-white",
      accentText: "text-cyan-400",
      accentTint: "bg-cyan-500/10",
      glow: "bg-cyan-500/10",
      glowAlt: "bg-indigo-500/10",
    },
    dark: {
      shell: "bg-[#080b12] text-white",
      sidebar: "border-white/[0.07] bg-[#0d131d]",
      header: "border-white/[0.07] bg-[#080b12]/95",
      surface: "border-white/10 bg-[#121824]",
      card: "border-white/[0.08] bg-[#121824]",
      muted: "text-slate-400",
      input: "border-white/10 bg-[#121824] text-white placeholder:text-slate-400",
      dock: "border-white/[0.09] bg-[#121824]",
      accentBtn: "from-blue-600 to-indigo-600 hover:from-blue-500 hover:to-indigo-500",
      activeNav: "border-white/[0.08] bg-white/[0.08] text-white",
      userBubble: "border-blue-500/25 bg-gradient-to-br from-blue-600/25 to-indigo-600/15 text-white",
      accentText: "text-blue-400",
      accentTint: "bg-blue-500/10",
      glow: "bg-blue-500/10",
      glowAlt: "bg-indigo-500/10",
    },
    light: {
      shell: "bg-[#f4f7fb] text-slate-900",
      sidebar: "border-slate-200 bg-white",
      header: "border-slate-200 bg-white/90",
      surface: "border-slate-200 bg-white text-slate-900",
      card: "border-slate-200 bg-white text-slate-900",
      muted: "text-slate-600",
      input: "border-slate-200 bg-white text-slate-900 placeholder:text-slate-500",
      dock: "border-slate-300 bg-white shadow-slate-200/70",
      accentBtn: "from-blue-600 to-indigo-600 hover:from-blue-500 hover:to-indigo-500",
      activeNav: "border-blue-200 bg-blue-50 text-blue-700",
      userBubble: "border-blue-200 bg-blue-600 text-white",
      accentText: "text-blue-700",
      accentTint: "bg-blue-500/10",
      glow: "bg-blue-500/10",
      glowAlt: "bg-indigo-500/10",
    },
    "midnight-luxe": {
      shell: "bg-[#070706] text-[#f6f0e5]",
      sidebar: "border-amber-200/10 bg-[#0d0c0a]/95 shadow-2xl shadow-black/50",
      header: "border-amber-200/10 bg-[#0a0908]/92",
      surface: "border-amber-100/10 bg-[#15120e]/90",
      card: "border-amber-100/10 bg-[#100f0c]/95 shadow-xl shadow-black/30",
      muted: "text-stone-400",
      input: "border-amber-100/10 bg-[#15120e] text-[#f6f0e5] placeholder:text-stone-500",
      dock: "border-amber-200/15 bg-[#100e0b]/95 shadow-amber-950/30",
      accentBtn: "from-amber-400 to-yellow-700 hover:from-amber-300 hover:to-yellow-600",
      activeNav: "border-amber-200/20 bg-amber-400/10 text-amber-100",
      userBubble: "border-amber-200/20 bg-gradient-to-br from-amber-500/20 to-yellow-700/10 text-white",
      accentText: "text-amber-300",
      accentTint: "bg-amber-400/10",
      glow: "bg-amber-400/10",
      glowAlt: "bg-orange-500/10",
    },
    "emerald-noir": {
      shell: "bg-[#050d0b] text-[#e6f4ee]",
      sidebar: "border-emerald-200/10 bg-[#07130f]/95 shadow-2xl shadow-black/40",
      header: "border-emerald-200/10 bg-[#07110e]/95",
      surface: "border-emerald-100/10 bg-[#102019]/90",
      card: "border-emerald-100/10 bg-[#0c1913]/95 shadow-xl shadow-black/30",
      muted: "text-emerald-100/60",
      input: "border-emerald-100/10 bg-[#102019] text-[#e6f4ee] placeholder:text-emerald-100/45",
      dock: "border-emerald-200/15 bg-[#0c1913]/95 shadow-emerald-950/30",
      accentBtn: "from-emerald-500 to-teal-700 hover:from-emerald-400 hover:to-teal-600",
      activeNav: "border-emerald-200/20 bg-emerald-400/10 text-emerald-100",
      userBubble: "border-emerald-200/20 bg-gradient-to-br from-emerald-500/20 to-teal-700/10 text-white",
      accentText: "text-emerald-300",
      accentTint: "bg-emerald-400/10",
      glow: "bg-emerald-500/10",
      glowAlt: "bg-teal-500/10",
    },
    "rose-gold": {
      shell: "bg-[#10090d] text-[#fff0f2]",
      sidebar: "border-rose-200/10 bg-[#190d13]/95 shadow-2xl shadow-black/40",
      header: "border-rose-200/10 bg-[#140a10]/95",
      surface: "border-rose-100/10 bg-[#24131b]/90",
      card: "border-rose-100/10 bg-[#1b0f15]/95 shadow-xl shadow-black/30",
      muted: "text-rose-100/60",
      input: "border-rose-100/10 bg-[#24131b] text-[#fff0f2] placeholder:text-rose-100/45",
      dock: "border-rose-200/15 bg-[#1b0f15]/95 shadow-rose-950/30",
      accentBtn: "from-rose-500 to-pink-700 hover:from-rose-400 hover:to-pink-600",
      activeNav: "border-rose-200/20 bg-rose-400/10 text-rose-100",
      userBubble: "border-rose-200/20 bg-gradient-to-br from-rose-500/20 to-pink-700/10 text-white",
      accentText: "text-rose-300",
      accentTint: "bg-rose-400/10",
      glow: "bg-rose-500/10",
      glowAlt: "bg-pink-500/10",
    },
  }[theme];

  // Save language
  useEffect(() => {
    localStorage.setItem("kpspoint_language", language);
    window.dispatchEvent(new Event("kpspoint-language-change"));
  }, [language]);

  useEffect(() => {
    localStorage.setItem("kpspoint_theme", theme);
  }, [theme]);

  useEffect(() => {
    localStorage.setItem("kpspoint_chat_model", geminiChatSelection);
  }, [geminiChatSelection]);

  // Supabase session
  useEffect(() => {
    let mounted = true;
    supabase.auth.getSession().then(({ data: { session } }) => {
      if (!mounted) return;
      setUser(session?.user ?? null);
      setCheckingSession(false);
    });

    const {
      data: { subscription },
    } = supabase.auth.onAuthStateChange((_event, session) => {
      if (!mounted) return;
      setUser(session?.user ?? null);
      setCheckingSession(false);
    });

    return () => {
      mounted = false;
      subscription.unsubscribe();
    };
  }, []);

  // Credits + Account / UPI details
  useEffect(() => {
    if (!user?.email) {
      setCredits(null);
      setRecharge(null);
      setIsAdmin(false);
      return;
    }

    let cancelled = false;
    async function loadCredits() {
      try {
        const {
          data: { session },
        } = await supabase.auth.getSession();
        if (!session?.access_token) return;

        const res = await fetch(`${API_URL}/credits`, {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
            Authorization: `Bearer ${session.access_token}`,
          },
          body: JSON.stringify({ email: user.email }),
        });
        const data = await res.json().catch(() => ({}));
        if (!res.ok) {
          throw new Error(data.detail || "Unable to load account.");
        }
        if (cancelled) return;

        if (typeof data.credits === "number") {
          setCredits(data.credits);
        }
        setRecharge(data.recharge || null);
        setIsAdmin(data.is_admin === true);
      } catch (err) {
        console.error("Account loading error:", err);
      }
    }
    loadCredits();
    return () => {
      cancelled = true;
    };
  }, [user]);

  // Load chat history
  useEffect(() => {
    if (user?.email) {
      loadConversations();
    } else {
      setConversations([]);
      setCurrentConversationId(null);
      setChatMessages([]);
    }
  }, [user?.email]);

  // Scroll chat
  useEffect(() => {
    chatEndRef.current?.scrollIntoView({
      behavior: "smooth",
      block: "end",
    });
  }, [chatMessages, chatLoading]);

  const loadConversations = async () => {
    if (!user?.email) {
      setConversations([]);
      return;
    }
    setHistoryLoading(true);
    try {
      const {
        data: { session },
      } = await supabase.auth.getSession();
      if (!session?.access_token) return;

      const response = await fetch(
        `${API_URL}/conversations?email=${encodeURIComponent(user.email)}`,
        {
          headers: {
            Authorization: `Bearer ${session.access_token}`,
          },
        }
      );
      const data = await response.json().catch(() => ({}));
      if (!response.ok) {
        throw new Error(data.detail || "Unable to load chat history.");
      }
      setConversations(
        Array.isArray(data.conversations) ? data.conversations : []
      );
    } catch (err) {
      console.error("Chat history error:", err);
    } finally {
      setHistoryLoading(false);
    }
  };

  const openConversation = async (conversationId: string) => {
    if (!user?.email || openingConversation) return;
    setOpeningConversation(true);
    setError("");
    setStatusMessage("");
    try {
      const {
        data: { session },
      } = await supabase.auth.getSession();
      if (!session?.access_token) {
        openLoginModal();
        return;
      }
      const response = await fetch(
        `${API_URL}/conversations/${encodeURIComponent(
          conversationId
        )}/messages?email=${encodeURIComponent(user.email)}`,
        {
          headers: {
            Authorization: `Bearer ${session.access_token}`,
          },
        }
      );
      const data = await response.json().catch(() => ({}));
      if (!response.ok) {
        throw new Error(data.detail || "Unable to open this conversation.");
      }

      const messages: ChatMessage[] = (data.messages || [])
        .filter(
          (message: any) =>
            (message.role === "user" || message.role === "assistant") &&
            typeof message.content === "string"
        )
        .map((message: any) => ({
          role: message.role,
          content: message.content,
        }));

      setCurrentConversationId(conversationId);
      setChatMessages(messages);
      setPrompt("");
      setAttachedFile(null);
      setActiveTool("AI Chat");
      setSidebarOpen(false);
    } catch (err: any) {
      setError(err?.message || "Unable to open chat.");
    } finally {
      setOpeningConversation(false);
    }
  };

  const openLoginModal = () => {
    setLoginError("");
    setShowLoginModal(true);
  };

const sendLoginOtp = async () => {
  const cleanEmail = loginEmail.trim().toLowerCase();
  if (!cleanEmail) {
    setLoginError("Please enter your email address.");
    return;
  }

  // --- FAKE EMAIL BLOCKER ---
  const fakeDomains = [
    "tempmail.com", "10minutemail.com", "yopmail.com",
    "guerrillamail.com", "mailinator.com", "throwawaymail.com",
    "temp-mail.org", "fakeinbox.com", "tempmail.net", "dispostable.com"
  ];
  const emailDomain = cleanEmail.split('@')[1];
  if (fakeDomains.includes(emailDomain)) {
    setLoginError("Temporary or fake emails are not allowed.");
    return;
  }

  setLoginLoading(true);
  setLoginError("");
  
  try {
    const { error: otpError } = await supabase.auth.signInWithOtp({
      email: cleanEmail,
      options: { 
        shouldCreateUser: true,
        emailRedirectTo: typeof window !== "undefined" ? window.location.origin : undefined,
      },
    });

    if (otpError) {
      console.error("Supabase OTP Error:", otpError); // ഇത് ബ്രൗസർ കൺസോളിൽ കാണാം
      throw otpError;
    }
    
    setLoginEmail(cleanEmail);
    setOtpSent(true);
  } catch (err: any) {
    setLoginError(err?.message || "Unable to send OTP. Please check console for details.");
  } finally {
    setLoginLoading(false);
  }
};

const verifyLoginOtp = async () => {
  const token = loginOtp.trim();
  if (!token) {
    setLoginError("Please enter the OTP from your email.");
    return;
  }

  setLoginLoading(true);
  setLoginError("");
  
  try {
    const { data, error: verifyError } = await supabase.auth.verifyOtp({
      email: loginEmail.trim().toLowerCase(),
      token,
      type: "email",
    });

    if (verifyError) {
      console.error("Supabase Verify Error:", verifyError); // ഇത് ബ്രൗസർ കൺസോളിൽ കാണാം
      throw verifyError;
    }

    // --- DEVICE BINDING LOGIC ---
    if (data.session && data.user) {
      const deviceCheck = await fetch(`${API_URL}/verify-device`, {
        method: "POST",
        headers: { 
          "Content-Type": "application/json", 
          Authorization: `Bearer ${data.session.access_token}` 
        },
        body: JSON.stringify({ email: data.user.email, device_id: deviceId })
      });
      
      if (!deviceCheck.ok) {
        const errData = await deviceCheck.json();
        await supabase.auth.signOut();
        throw new Error(errData.detail || "This account is already logged in on another device.");
      }
    }

    setShowLoginModal(false);
    setOtpSent(false);
    setLoginEmail("");
    setLoginOtp("");
    window.location.reload(); // ലോഗിൻ സക്സസ് ആയാൽ പേജ് റീലോഡ് ചെയ്യുക
  } catch (err: any) {
    setLoginError(err?.message || "OTP verification failed.");
  } finally {
    setLoginLoading(false);
  }
};

           // --- DEVICE BINDING LOGIC / PREPARATION ---
      if (data.session && data.user) {
        const deviceCheck = await fetch(`${API_URL}/verify-device`, {
           method: "POST",
           headers: { "Content-Type": "application/json", Authorization: `Bearer ${data.session.access_token}` },
           body: JSON.stringify({ email: data.user.email, device_id: deviceId })
        });
        if (!deviceCheck.ok) {
           const errData = await deviceCheck.json();
           await supabase.auth.signOut();
           throw new Error(errData.detail || "This account is already logged in on another device.");
        }
      }

      setShowLoginModal(false);
      setOtpSent(false);
      setLoginEmail("");
      setLoginOtp("");
    } catch (err: any) {
      setLoginError(err?.message || "OTP verification failed.");
    } finally {
      setLoginLoading(false);
    }
  };

  const copyUpiId = async () => {
    if (!recharge?.upi_id) return;
    try {
      await navigator.clipboard.writeText(recharge.upi_id);
      setCopiedUpi(true);
      setTimeout(() => setCopiedUpi(false), 2000);
    } catch {
      setError("Unable to copy UPI ID. Please copy it manually.");
    }
  };

  const submitUpiUtr = async () => {
    if (!validRechargeAmount) {
      setError("Please select a valid recharge amount (minimum ₹100).");
      return;
    }
    const cleanUtr = utr.trim().toUpperCase();
    if (!user?.email) {
      openLoginModal();
      return;
    }
    if (!cleanUtr || cleanUtr.length < 6) {
      setError("Please enter a valid UPI UTR / Transaction ID.");
      return;
    }
    if (!recharge) {
      setError("UPI payment details are not available. Please refresh.");
      return;
    }
    setSubmittingUtr(true);
    setError("");
    setStatusMessage("");
    try {
      const {
        data: { session },
      } = await supabase.auth.getSession();
      if (!session?.access_token) {
        openLoginModal();
        throw new Error("Your login session has expired.");
      }

      const response = await fetch(`${API_URL}/submit-upi-utr`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${session.access_token}`,
        },
        body: JSON.stringify({
          email: user.email,
          utr: cleanUtr,
          amount_inr: rechargeAmount,
        }),
      });
      const data = await response.json().catch(() => ({}));
      if (!response.ok) {
        throw new Error(
          data.detail || "Unable to submit UTR. Please try again."
        );
      }
      setUtr("");
      setStatusMessage(
        `UTR ${data.utr || cleanUtr} submitted successfully. Your payment is pending Admin verification. Credits will be added after approval.`
      );
    } catch (err: any) {
      setError(err?.message || "Unable to submit UTR.");
    } finally {
      setSubmittingUtr(false);
    }
  };

  const startNewChat = () => {
    setCurrentConversationId(null);
    setChatMessages([]);
    setPrompt("");
    setAttachedFile(null);
    setError("");
    setStatusMessage("");
    setActiveTool("AI Chat");
    setSidebarOpen(false);
  };

  // --- MEDIA UPLOAD HANDLER WITH 20MB LIMIT ---
  const handleMediaUpload = async (event: React.ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0];
    if (!file || !uploadTarget) return;

    if (!user?.email) {
      openLoginModal();
      return;
    }

    // CHECK FILE SIZE (MAX 20 MB)
    const MAX_FILE_SIZE = 20 * 1024 * 1024; // 20 MB
    if (file.size > MAX_FILE_SIZE) {
      setError("File is too large. Please upload a file smaller than 20MB.");
      setUploadTarget(null);
      if (mediaUploadRef.current) mediaUploadRef.current.value = "";
      return;
    }

    setUploadingMedia(true);
    setError("");
    setStatusMessage("Uploading file...");

    try {
      const fileExt = file.name.split('.').pop();
      const fileName = `${crypto.randomUUID()}.${fileExt}`;
      const filePath = `${user.email}/${fileName}`; // Folder by user email

      // Note: the 'media_uploads' bucket needs to be created inside your Supabase dashboard and set as PUBLIC
      const { error: uploadError } = await supabase.storage
        .from('media_uploads')
        .upload(filePath, file);

      if (uploadError) throw uploadError;

      const { data: publicUrlData } = supabase.storage
        .from('media_uploads')
        .getPublicUrl(filePath);

      const publicUrl = publicUrlData.publicUrl;

      // Map to correct input box depending on what button was clicked
      if (uploadTarget === "imageRef") setImageReferenceUrl(publicUrl);
      else if (uploadTarget === "videoRef") setVideoReferenceUrl(publicUrl);
      else if (uploadTarget === "videoImageRef") setVideoImageUrl(publicUrl);
      else if (uploadTarget === "videoEndImageRef") setVideoEndImageUrl(publicUrl);
      else if (uploadTarget === "videoAudioRef") setVideoAudioUrl(publicUrl);

      setStatusMessage("File uploaded successfully!");
    } catch (err: any) {
      setError(err.message || "Failed to upload file. Check if 'media_uploads' bucket is public.");
    } finally {
      setUploadingMedia(false);
      setUploadTarget(null);
      if (mediaUploadRef.current) mediaUploadRef.current.value = "";
    }
  };

  const handleFileSelect = (file?: File) => {
    if (!file) return;
    if (!user?.email) {
      openLoginModal();
      return;
    }
    const allowedTypes = [
      "image/jpeg",
      "image/png",
      "image/webp",
      "application/pdf",
    ];
    if (!allowedTypes.includes(file.type)) {
      setError("Please attach a JPG, PNG, WebP image or PDF file.");
      return;
    }
    if (file.size > 20 * 1024 * 1024) {
      setError("File size must be less than 20 MB.");
      return;
    }
    setError("");
    setAttachedFile(file);
  };

  const startVoiceInput = () => {
    if (!user?.email) {
      openLoginModal();
      return;
    }
    const w = window as any;
    const SpeechRecognition =
      w.SpeechRecognition || w.webkitSpeechRecognition;
    if (!SpeechRecognition) {
      setError("Voice input is not supported. Please use Chrome.");
      return;
    }
    const recognition = new SpeechRecognition();
    recognition.lang = speechLangMap[language] || "en-US";
    recognition.interimResults = false;
    recognition.continuous = false;
    recognition.onstart = () => {
      setIsListening(true);
      setError("");
    };
    recognition.onresult = (event: any) => {
      const transcript = event.results?.[0]?.[0]?.transcript || "";
      if (transcript) {
        setPrompt((prev) =>
          prev ? `${prev} ${transcript}` : transcript
        );
      }
    };
    recognition.onerror = () => {
      setError("Voice input failed. Please try again.");
      setIsListening(false);
    };
    recognition.onend = () => setIsListening(false);
    recognition.start();
  };

  const detectSpeechLanguage = (content: string) => {
    if (/[\u0D00-\u0D7F]/.test(content)) return "ml-IN";
    if (/[\u0900-\u097F]/.test(content)) return "hi-IN";
    if (/[\u0600-\u06FF]/.test(content)) {
      if (/[\u0679\u0688\u0691\u06BA\u06BE\u06C1\u06D2]/.test(content)) {
        return "ur-PK";
      }
      return "ar-SA";
    }
    return "en-US";
  };

  useEffect(() => {
    if (!("speechSynthesis" in window)) return;
    window.speechSynthesis.cancel();
    speechUtteranceRef.current = null;
    setSpeechPlayback(null);
  }, [currentConversationId]);

  useEffect(
    () => () => {
      if ("speechSynthesis" in window) {
        window.speechSynthesis.cancel();
      }
    },
    []
  );

  const stopSpeaking = () => {
    if ("speechSynthesis" in window) {
      window.speechSynthesis.cancel();
    }
    speechUtteranceRef.current = null;
    setSpeechPlayback(null);
  };

  const speakText = (content: string, messageKey: string) => {
    if (!("speechSynthesis" in window)) {
      setError("Audio playback is not supported in this browser.");
      return;
    }
    const speechSynthesis = window.speechSynthesis;
    if (
      speechPlayback?.messageKey === messageKey &&
      speechUtteranceRef.current
    ) {
      if (speechSynthesis.paused) {
        speechSynthesis.resume();
        setSpeechPlayback({ messageKey, paused: false });
        return;
      }
      if (speechSynthesis.speaking) {
        speechSynthesis.pause();
        setSpeechPlayback({ messageKey, paused: true });
        return;
      }
    }
    speechUtteranceRef.current = null;
    speechSynthesis.cancel();

    try {
      const utterance = new SpeechSynthesisUtterance(content);
      utterance.lang = detectSpeechLanguage(content);
      utterance.onstart = () => {
        if (speechUtteranceRef.current === utterance) {
          setSpeechPlayback({ messageKey, paused: false });
        }
      };
      utterance.onpause = () => {
        if (speechUtteranceRef.current === utterance) {
          setSpeechPlayback({ messageKey, paused: true });
        }
      };
      utterance.onresume = () => {
        if (speechUtteranceRef.current === utterance) {
          setSpeechPlayback({ messageKey, paused: false });
        }
      };
      utterance.onend = () => {
        if (speechUtteranceRef.current === utterance) {
          speechUtteranceRef.current = null;
          setSpeechPlayback(null);
        }
      };
      utterance.onerror = (event) => {
        if (speechUtteranceRef.current !== utterance) return;
        speechUtteranceRef.current = null;
        setSpeechPlayback(null);
        if (event.error !== "canceled" && event.error !== "interrupted") {
          setError("Audio playback failed. Please try again.");
        }
      };
      speechUtteranceRef.current = utterance;
      setError("");
      setSpeechPlayback({ messageKey, paused: false });
      speechSynthesis.speak(utterance);
    } catch {
      speechUtteranceRef.current = null;
      setSpeechPlayback(null);
      setError("Audio playback failed. Please try again.");
    }
  };

  const copyText = async (content: string, index: number) => {
    try {
      await navigator.clipboard.writeText(content);
      setCopiedIndex(index);
      window.setTimeout(() => {
        setCopiedIndex(null);
      }, 2000);
    } catch {
      setError("Unable to copy text. Please try again.");
    }
  };

  const handleSendChat = async () => {
    if ((!prompt.trim() && !attachedFile) || chatLoading) return;
    if (!user?.email) {
      openLoginModal();
      return;
    }
    const currentPrompt = prompt.trim();
    const currentFile = attachedFile;
    setError("");
    setStatusMessage("");
    setChatLoading(true);
    setChatMessages((prev) => [
      ...prev,
      {
        role: "user",
        content:
          currentPrompt ||
          (currentFile ? `Attached file: ${currentFile.name}` : ""),
      },
    ]);
    setPrompt("");
    setAttachedFile(null);

    try {
      const {
        data: { session },
      } = await supabase.auth.getSession();
      if (!session?.access_token || !session.user.email) {
        setUser(null);
        openLoginModal();
        throw new Error("Your session has expired. Please login again.");
      }
      const formData = new FormData();
      formData.append(
        "prompt",
        currentPrompt ||
          "Please analyze the attached file and explain its contents."
      );
      formData.append("email", session.user.email);
      formData.append("language", language);
      formData.append("language_change", String(languageChangePending));
      if (geminiChatSelection !== "default") {
        formData.append("model", geminiChatSelection);
      }
      if (currentConversationId) {
        formData.append("conversation_id", currentConversationId);
      }
      if (currentFile) {
        formData.append("file", currentFile);
      }
      const response = await fetch(`${API_URL}/chat`, {
        method: "POST",
        headers: {
          Authorization: `Bearer ${session.access_token}`,
        },
        body: formData,
      });
      const data = await response.json().catch(() => ({}));
      if (!response.ok) {
        const detail =
          typeof data.detail === "string"
            ? data.detail
            : data.message;
        throw new Error(detail || "AI request failed.");
      }
      const reply =
        data.reply ||
        data.response ||
        data.answer ||
        data.message ||
        "AI response received.";
      setChatMessages((prev) => [
        ...prev,
        {
          role: "assistant",
          content: String(reply),
        },
      ]);
      setLanguageChangePending(false);
      if (data.conversation_id) {
        setCurrentConversationId(data.conversation_id);
      }
      if (typeof data.remaining_credits === "number") {
        setCredits(data.remaining_credits);
      }
      await loadConversations();
    } catch (err: any) {
      setError(err?.message || "Something went wrong.");
      setChatMessages((prev) => [
        ...prev,
        {
          role: "assistant",
          content:
            "Sorry, I could not complete your request. Please try again.",
        },
      ]);
    } finally {
      setChatLoading(false);
      chatInputRef.current?.focus();
    }
  };

  const imagePromptRequired = imageModel !== "nano-banana-3-upscale";
  const imageReferenceRequired = [
    "nano-banana-3-layer-decomposition",
    "nano-banana-3-upscale",
    "kling-4-0/long-image",
  ].includes(imageModel);
  const requestedImageCount =
    imageModel === "kling-4-0/image" ? imageCount : 1;
  const estimatedImageCharge = estimateImageCharge(
    imageModel,
    imageResolution,
    requestedImageCount,
    Boolean(imageReferenceUrl.trim()),
    longImageLength
  );

  const handleGenerateImage = async () => {
    if (
      generatingImage ||
      (imagePromptRequired && !imagePrompt.trim()) ||
      (imageReferenceRequired && !imageReferenceUrl.trim())
    ) {
      return;
    }
    if (!user?.email) {
      openLoginModal();
      return;
    }
    setGeneratingImage(true);
    setError("");
    setStatusMessage("");
    setGeneratedImages([]);

    try {
      const {
        data: { session },
      } = await supabase.auth.getSession();
      if (!session?.access_token) {
        openLoginModal();
        throw new Error("Session expired. Please login again.");
      }
      const res = await fetch(`${API_URL}/generate-image-kie`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${session.access_token}`,
        },
        body: JSON.stringify({
          email: user.email,
          prompt: imagePrompt.trim(),
          model: imageModel,
          resolution: imageResolution,
          aspect_ratio: aspectRatio,
          background: "auto",
          image_url: imageReferenceUrl.trim() || null,
          image_count: requestedImageCount,
          num_layers: imageLayerCount,
          long_image_length: longImageLength,
        }),
      });
      const data = await res.json().catch(() => ({}));
      if (!res.ok || data.success === false) {
        throw new Error(data.detail || "Image generation failed.");
      }

      const imageUrls = Array.isArray(data.image_urls)
        ? data.image_urls.filter(
            (url: unknown): url is string => typeof url === "string"
          )
        : data.image_url
        ? [data.image_url]
        : [];
      if (imageUrls.length === 0) {
        throw new Error("Image URL was not returned by the API.");
      }
      setGeneratedImages(imageUrls);

      if (typeof data.remaining_credits === "number") {
        setCredits(data.remaining_credits);
      }
      setStatusMessage(
        typeof data.charged_credits === "number" &&
        typeof data.remaining_credits === "number"
          ? `${studio.imageSuccess} • ${requestedImageCount} output${
              requestedImageCount === 1 ? "" : "s"
            } • ${data.charged_credits.toFixed(
              2
            )} credits used • ${data.remaining_credits.toFixed(
              2
            )} credits left.`
          : studio.imageSuccess
      );
    } catch (err: any) {
      setError(err?.message || "Unable to generate image.");
    } finally {
      setGeneratingImage(false);
    }
  };

  const videoImageInputRequired = [
    "bytedance/seedance-2.6/reference-to-video",
    "meta/muse-video-2/image-to-video",
    "kling/v4.5-preview/image-to-video",
    "kling-4.5-preview/image-to-video",
    "ltx/2-5-fast-image-to-video",
    "ltx/2-5-fast-audio-to-video",
    "ltx/2-5-pro-image-to-video",
    "wavespeedai/wan-2.1-i2v-480p",
  ].includes(videoModel);
  const videoAudioInputRequired =
    videoModel === "ltx/2-5-fast-audio-to-video";

  const handleGenerateVideo = async () => {
    if (
      !videoPrompt.trim() ||
      generatingVideo ||
      (videoImageInputRequired && !videoImageUrl.trim()) ||
      (videoAudioInputRequired && !videoAudioUrl.trim())
    ) {
      return;
    }
    if (!user?.email) {
      openLoginModal();
      return;
    }
    setGeneratingVideo(true);
    setError("");
    setStatusMessage("");
    setGeneratedVideo("");

    try {
      const {
        data: { session },
      } = await supabase.auth.getSession();
      if (!session?.access_token) {
        openLoginModal();
        throw new Error("Session expired. Please login again.");
      }
      const response = await fetch(`${API_URL}/generate-video-studio`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${session.access_token}`,
        },
        body: JSON.stringify({
          email: user.email,
          prompt: videoPrompt.trim(),
          model: videoModel,
          duration: Number(videoDuration),
          resolution: videoResolution,
          aspect_ratio: videoAspectRatio,
          generate_audio: videoGenerateAudio,
          video_url:
            videoModel === "seedance-2-6-flash"
              ? videoReferenceUrl.trim() || null
              : null,
          image_url: videoImageInputRequired
            ? videoImageUrl.trim() || null
            : null,
          end_image_url:
            videoModel === "kling/v4.5-preview/image-to-video"
              ? videoEndImageUrl.trim() || null
              : null,
          audio_url: videoAudioInputRequired
            ? videoAudioUrl.trim() || null
            : null,
        }),
      });
      const data = await response.json().catch(() => ({}));
      if (!response.ok) {
        throw new Error(
          data.detail || data.error || "Video generation failed."
        );
      }
      const videoUrl = data.video_url || data.url;
      if (!videoUrl) {
        throw new Error("Video URL was not returned by the API.");
      }
      setGeneratedVideo(videoUrl);

      if (typeof data.remaining_credits === "number") {
        setCredits(data.remaining_credits);
      }
      setStatusMessage(
        typeof data.charged_credits === "number" &&
        typeof data.remaining_credits === "number"
          ? `${studio.videoSuccess} • ${data.charged_credits.toFixed(
              2
            )} credits used • ${data.remaining_credits.toFixed(
              2
            )} credits left.`
          : studio.videoSuccess
      );
    } catch (err: any) {
      setError(err?.message || "Video generation failed.");
    } finally {
      setGeneratingVideo(false);
    }
  };

  const handleGenerateMusic = async () => {
    if (generatingMusic) return;
    const isKieMusic = musicModel.startsWith("ai-music-api/");
    const toolFields = musicToolFields[musicModel] || [];
    const isCustomMode = musicToolValues.custom_mode === true;
    const missingRequired = toolFields.some((field) => {
      if (!field.required) return false;
      const value = field.key === "prompt" ? musicPrompt : musicToolValues[field.key];
      return value === undefined || value === "" || value === false ||
        (typeof value === "string" && !value.trim());
    });
    const promptRequired = (
      musicModel === "ai-music-api/generate" ||
      musicModel === "bytedance/seed-audio-1-5-text-to-audio" ||
      musicModel === "bytedance/seed-audio-1-5-video-to-audio"
    ) && !musicPrompt.trim() && !(musicModel === "ai-music-api/generate" && isCustomMode);
    const customModeMissing =
      musicModel === "ai-music-api/generate" &&
      isCustomMode &&
      (!String(musicToolValues.title || "").trim() ||
        !["style", "lyrics", "negative_tags"].some((key) =>
          String(musicToolValues[key] || "").trim()
        ));
    if (missingRequired || promptRequired || customModeMissing) {
      setError(
        customModeMissing
          ? "Custom Mode needs a title and at least one of style, lyrics, or negative tags."
          : "Complete the required fields before generating."
      );
      return;
    }
    if (!user?.email) {
      openLoginModal();
      return;
    }
    setGeneratingMusic(true);
    setError("");
    setStatusMessage("");
    setGeneratedMusic("");
    setMusicResult(null);

    try {
      const {
        data: { session },
      } = await supabase.auth.getSession();
      if (!session?.access_token) {
        openLoginModal();
        throw new Error("Session expired. Please login again.");
      }
      const response = await fetch(
        `${API_URL}/${isKieMusic ? "music-tool" : "generate-audio"}`,
        {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
            Authorization: `Bearer ${session.access_token}`,
          },
          body: JSON.stringify(
            isKieMusic
              ? (() => {
                  const parameters: Record<string, string | number | boolean> = {};
                  for (const field of toolFields) {
                    let value: string | boolean | undefined =
                      field.key === "prompt" ? musicPrompt : musicToolValues[field.key];
                    if (value === undefined || value === "") continue;
                    if (
                      musicModel === "ai-music-api/generate" &&
                      !isCustomMode &&
                      [
                        "title", "style", "negative_tags", "lyrics", "duration",
                        "persona_id", "persona_model", "vocal_gender",
                        "audio_weight", "style_weight", "weirdness_constraint", "variety",
                      ].includes(field.key)
                    ) {
                      continue;
                    }
                    if (typeof value === "string") {
                      value = value.trim();
                      if (!value) continue;
                      if (field.type === "number") {
                        const numeric = Number(value);
                        if (!Number.isFinite(numeric)) continue;
                        parameters[field.key] = numeric;
                        continue;
                      }
                    }
                    parameters[field.key] = value;
                  }
                  if (musicModel === "ai-music-api/generate") {
                    parameters.custom_mode = isCustomMode;
                    parameters.instrumental = musicToolValues.instrumental === true;
                    parameters.model = String(musicToolValues.model || "V6");
                  }
                  return {
                    email: user.email,
                    model: musicModel,
                    parameters,
                  };
                })()
              : {
                  email: user.email,
                  prompt: musicPrompt.trim(),
                  model: musicModel,
                  source_url: audioSourceUrl.trim() || null,
                  duration_seconds: Number(audioDurationSeconds),
                  track_count: Number(audioTrackCount),
                  target_language: audioTargetLanguage,
                }
          ),
        }
      );
      const data = await response.json().catch(() => ({}));
      if (!response.ok) {
        throw new Error(data.detail || "Music generation failed.");
      }

      const musicUrl = data.audio_url || data.music_url || data.url;
      if (!musicUrl && !isKieMusic) {
        throw new Error("Music URL was not returned by the API.");
      }

      if (isKieMusic) {
        setMusicResult(data);
        const previewModels = new Set([
          "ai-music-api/generate",
          "ai-music-api/remove-fx",
          "ai-music-api/speech",
          "ai-music-api/extend",
          "ai-music-api/sounds",
          "ai-music-api/add-vocals",
          "ai-music-api/separate-vocals",
          "ai-music-api/create-music-video",
          "ai-music-api/upload-and-extend-audio",
          "ai-music-api/upload-and-cover-audio",
          "ai-music-api/add-instrumental",
          "ai-music-api/convert-to-wav-format",
        ]);
        if (previewModels.has(musicModel) && typeof musicUrl === "string") {
          setGeneratedMusic(musicUrl);
        }
      } else if (typeof musicUrl === "string") {
        setGeneratedMusic(musicUrl);
      }

      if (typeof data.remaining_credits === "number") {
        setCredits(data.remaining_credits);
      }
      setStatusMessage(
        typeof data.charged_credits === "number"
          ? `Completed • ${data.charged_credits.toFixed(
              2
            )} credits used • ${Number(data.remaining_credits || 0).toFixed(
              2
            )} credits left.`
          : "Music task completed successfully!"
      );
    } catch (err: any) {
      setError(err?.message || "Music generation failed.");
    } finally {
      setGeneratingMusic(false);
    }
  };

  const videoRateByModel: Record<string, Record<string, number>> = {
    "seedance-2-6-flash": {
      "720p": videoReferenceUrl ? 38.48 : 63.18,
      "1080p": videoReferenceUrl ? 95.48 : 159.13,
      "4k": videoReferenceUrl ? 157.23 : 253.65,
    },
    "bytedance/seedance-2.6/reference-to-video": {
      "720p": 71.93,
      "1080p": 177.39,
      "4k": 287.71,
    },
    "pixverse-v7": { "480p": 7, "720p": 14, "1080p": 27, "2k": 51 },
    "kling-4-5-preview": { "480p": 8.42, "1080p": 31.5 },
    "kling-4.5-preview/image-to-video": { "480p": 8.42, "1080p": 31.5 },
    "meta/muse-video-2/image-to-video": { "720p": 11.4 },
    "kling/v4.5-preview/image-to-video": { "480p": 9, "1080p": 35 },
    "muse-video-2": { "720p": 15.2 },
    "h3-max": { "480P": 9.5, "768P": 15.2, "1080P": 30.4 },
    "ltx/2-5-fast-image-to-video": { "1080p": 41.99 },
    "ltx/2-5-fast-audio-to-video": {
      "720p": 10.26,
      "1080p": 14.82,
      "1440p": 21.66,
    },
    "ltx/2-5-pro-text-to-video": { "720p": 13.68, "1080p": 19.38 },
    "ltx/2-5-pro-image-to-video": { "720p": 13.68, "1080p": 19.38 },
    "wavespeedai/wan-2.1-i2v-480p": { "480p": 12.825 },
  };

  const videoRate =
    videoRateByModel[videoModel]?.[videoResolution] ??
    videoRateByModel[videoModel]?.[videoResolution.toLowerCase()] ??
    0;
  const estimatedVideoCharge = (Number(videoDuration) * videoRate).toFixed(2);

  const estimatedAudioCharge =
    musicModel === "ai-music-api/generate"
      ? musicToolValues.max_mode === true ? "17.10" : "8.55"
      : musicModel === "ai-music-api/remove-fx"
      ? "8.55"
      : musicModel === "ai-music-api/extend" ||
        musicModel === "ai-music-api/add-vocals" ||
        musicModel === "ai-music-api/upload-and-extend-audio" ||
        musicModel === "ai-music-api/upload-and-cover-audio" ||
        musicModel === "ai-music-api/add-instrumental"
      ? musicToolValues.max_mode === true ? "17.10" : "8.55"
      : musicModel === "ai-music-api/replace-section"
      ? musicToolValues.max_mode === true ? "7.13" : "3.56"
      : musicModel === "ai-music-api/separate-vocals"
      ? musicToolValues.type === "split_stem"
        ? "35.63"
        : musicToolValues.type === "split_stem_advanced" ? "14.25" : "7.13"
      : musicModel === "ai-music-api/speech"
      ? "8.55"
      : musicModel === "ai-music-api/sounds"
      ? "1.78"
      : musicModel === "ai-music-api/generate-persona" ||
        musicModel === "ai-music-api/check-voice" ||
        musicModel === "ai-music-api/cover-generate" ||
        musicModel === "ai-music-api/generate-midi-from-audio"
      ? "0.00"
      : musicModel === "ai-music-api/timeStamped-lyrics"
      ? "0.36"
      : musicModel === "ai-music-api/generate-lyrics" ||
        musicModel === "ai-music-api/boost-music-style" ||
        musicModel === "ai-music-api/convert-to-wav-format"
      ? "1.00"
      : musicModel === "ai-music-api/create-music-video"
      ? "1.43"
      : musicModel === "bytedance/seed-audio-1-5-text-to-audio"
      ? (Number(audioDurationSeconds) * 0.33).toFixed(2)
      : musicModel === "bytedance/seed-audio-1-5-video-to-audio"
      ? (Number(audioDurationSeconds) * 1.93).toFixed(2)
      : musicModel === "bytedance/seed-audio-1-5-video-dubbing"
      ? (Number(audioDurationSeconds) * 1.29).toFixed(2)
      : (
          (Number(audioDurationSeconds) * Number(audioTrackCount) * 6.42) /
          60
        ).toFixed(2);

  if (checkingSession) {
    return (
      <main className="flex h-screen items-center justify-center bg-[#070a14] text-white">
        <Loader2 className="animate-spin text-cyan-400" size={32} />
      </main>
    );
  }

  return (
    <main
      dir={language === "Arabic" || language === "Urdu" ? "rtl" : "ltr"}
      className={`h-[100dvh] w-screen overflow-hidden font-sans antialiased ${ui.shell}`}
    >
      {/* HIDDEN MEDIA UPLOAD INPUT (Used across Image and Video Studios) */}
      <input
        ref={mediaUploadRef}
        type="file"
        accept="image/*,video/*,audio/*"
        className="hidden"
        onChange={handleMediaUpload}
      />

      <div className="flex h-full w-full overflow-hidden">
        {sidebarOpen && (
          <button
            aria-label="Close menu"
            onClick={() => setSidebarOpen(false)}
            className="fixed inset-0 z-40 bg-black/70 backdrop-blur-sm lg:hidden"
          />
        )}

        {/* SIDEBAR */}
        <aside
          className={`fixed inset-y-0 left-0 z-50 flex w-[270px] flex-col border-r transition-transform duration-300 lg:static lg:translate-x-0 ${
            ui.sidebar
          } ${sidebarOpen ? "translate-x-0" : "-translate-x-full"}`}
        >
          <div className="flex h-32 flex-shrink-0 items-center justify-between border-b border-white/10 px-5">
            <Image
              src="/kpspoint-logo.png"
              alt="KPS POINT"
              width={255}
              height={116}
              priority
              className="h-auto max-h-28 w-auto object-contain"
            />
            <button
              onClick={() => setSidebarOpen(false)}
              className={`rounded-lg p-2 lg:hidden ${ui.muted}`}
              aria-label="Close menu"
            >
              <X size={20} />
            </button>
          </div>
          <div className="flex-shrink-0 px-4 pt-5">
            <button
              onClick={() => {
                setActiveTool("AI Chat");
                setSidebarOpen(false);
              }}
              className={`mb-2 flex w-full items-center gap-3 rounded-xl border px-3 py-3 text-sm font-medium transition ${ui.activeNav}`}
            >
              <LayoutDashboard size={18} />
              {t.dashboard}
            </button>
            <nav className="mt-2 space-y-1">
              {tools.map((tool) => {
                const Icon = tool.icon;
                const selected = activeTool === tool.name;
                return (
                  <button
                    key={tool.name}
                    onClick={() => {
                      setActiveTool(tool.name);
                      setSidebarOpen(false);
                      setError("");
                      setStatusMessage("");
                    }}
                    className={`flex w-full items-center gap-3 rounded-xl border px-3 py-3 text-sm transition ${
                      selected
                        ? ui.activeNav
                        : `border-transparent ${ui.muted} hover:bg-white/5`
                    }`}
                  >
                    <Icon size={18} />
                    {getToolLabel(tool.name, t)}
                  </button>
                );
              })}
            </nav>
            {/* ACCOUNT MENU */}
            <div className="mt-3">
              <button
                type="button"
                onClick={() => setAccountOpen((prev) => !prev)}
                className={`flex w-full items-center justify-between rounded-xl border px-3 py-3 text-sm transition ${
                  activeTool === "UPI Details" || activeTool === "QR Code"
                    ? ui.activeNav
                    : `border-transparent ${ui.muted} hover:bg-white/5`
                }`}
              >
                <span className="flex items-center gap-3">
                  <Wallet size={18} />
                  Account
                </span>
                <ChevronDown
                  size={16}
                  className={`transition-transform ${
                    accountOpen ? "rotate-180" : ""
                  }`}
                />
              </button>
              {accountOpen && (
                <div className="ml-4 mt-1 space-y-1 border-l border-white/10 pl-3">
                  <button
                    type="button"
                    onClick={() => {
                      if (!user) {
                        openLoginModal();
                        return;
                      }
                      setActiveTool("UPI Details");
                      setSidebarOpen(false);
                      setError("");
                      setStatusMessage("");
                    }}
                    className={`flex w-full items-center gap-3 rounded-lg border px-3 py-2.5 text-xs transition ${
                      activeTool === "UPI Details"
                        ? ui.activeNav
                        : `border-transparent ${ui.muted} hover:bg-white/5`
                    }`}
                  >
                    <CreditCard size={16} />
                    UPI Details
                  </button>
                  <button
                    type="button"
                    onClick={() => {
                      if (!user) {
                        openLoginModal();
                        return;
                      }
                      setActiveTool("QR Code");
                      setSidebarOpen(false);
                      setError("");
                      setStatusMessage("");
                    }}
                    className={`flex w-full items-center gap-3 rounded-lg border px-3 py-2.5 text-xs transition ${
                      activeTool === "QR Code"
                        ? ui.activeNav
                        : `border-transparent ${ui.muted} hover:bg-white/5`
                    }`}
                  >
                    <QrCode size={16} />
                    QR Code
                  </button>
                </div>
              )}
            </div>
          </div>
          {/* CHAT HISTORY */}
          <div className="flex-1 overflow-y-auto px-4 pt-5">
            <div className="mb-3 flex items-center justify-between">
              <p
                className={`px-2 text-[10px] font-semibold uppercase tracking-[2px] ${ui.muted}`}
              >
                {t.history}
              </p>
              <button
                type="button"
                onClick={startNewChat}
                className="flex items-center gap-1 rounded-lg bg-cyan-500/10 px-2.5 py-1.5 text-xs text-cyan-300 transition hover:bg-cyan-500/20"
              >
                <Plus size={14} />
                {t.newChat}
              </button>
            </div>
            {!user?.email ? (
              <p className={`px-2 text-xs ${ui.muted}`}>
                Login to view your chat history.
              </p>
            ) : historyLoading ? (
              <div className={`flex items-center gap-2 px-2 py-3 text-xs ${ui.muted}`}>
                <Loader2 size={14} className="animate-spin" />
                Loading chats...
              </div>
            ) : conversations.length === 0 ? (
              <p className={`px-2 text-xs ${ui.muted}`}>{t.noChats}</p>
            ) : (
              <div className="space-y-1">
                {conversations.map((conversation) => {
                  const selected =
                    currentConversationId === conversation.id;
                  return (
                    <button
                      key={conversation.id}
                      type="button"
                      disabled={openingConversation}
                      onClick={() => openConversation(conversation.id)}
                      className={`flex w-full items-center gap-2 rounded-lg border px-3 py-2.5 text-left text-xs transition ${
                        selected
                          ? "border-cyan-400/20 bg-cyan-500/15 text-cyan-300"
                          : `border-transparent ${ui.muted} hover:bg-white/5`
                      }`}
                    >
                      <MessageSquare
                        size={15}
                        className="flex-shrink-0"
                      />
                      <span className="min-w-0 flex-1 truncate">
                        {conversation.title || "New Chat"}
                      </span>
                      {selected && (
                        <span className="h-1.5 w-1.5 flex-shrink-0 rounded-full bg-cyan-400" />
                      )}
                    </button>
                  );
                })}
              </div>
            )}
          </div>
          <div className="flex-shrink-0 border-t border-white/10 p-4">
            {user ? (
              <div className="flex items-center justify-between">
                <span
                  className="max-w-[175px] truncate text-xs"
                  title={user.email}
                >
                  {user.email}
                </span>
                <button
                  onClick={handleLogout}
                  className="rounded p-1.5 text-slate-400 transition hover:text-red-400"
                  title={t.logout}
                >
                  <LogOut size={16} />
                </button>
              </div>
            ) : (
              <button
                onClick={openLoginModal}
                className={`w-full rounded-xl border py-2.5 text-xs font-medium ${ui.surface}`}
              >
                <LogOut size={16} />
              </button>
            )}
          </div>
        </aside>

        {/* MAIN AREA */}
        <div className="flex h-full flex-1 flex-col overflow-hidden">
          <header
            className={`sticky top-0 z-30 flex h-[calc(4rem_+_env(safe-area-inset-top))] flex-shrink-0 items-center justify-between border-b px-2 pt-[env(safe-area-inset-top)] backdrop-blur-2xl shadow-lg shadow-black/10 sm:h-20 sm:px-6 ${ui.header}`}
          >
            <div className="flex min-w-0 flex-1 items-center gap-2 sm:gap-3">
              <button
                onClick={() => setSidebarOpen(true)}
                className={`rounded-lg p-2 lg:hidden ${ui.muted}`}
                aria-label="Open menu"
              >
                <Menu size={20} />
              </button>
              <div className="min-w-0">
                <h1 className="truncate text-lg font-bold tracking-tight sm:text-2xl">
                  {getToolLabel(activeTool, t)}
                </h1>
                <p className={`hidden text-[11px] sm:block ${ui.muted}`}>
                  KPS POINT AI Studio
                </p>
              </div>
            </div>
            <div className="ml-2 flex flex-shrink-0 items-center gap-1 sm:gap-3">
              {user && credits !== null && (
                <div
                  className={`flex items-center gap-1.5 rounded-full border px-3 py-1.5 text-xs ${ui.surface}`}
                >
                  <Coins size={14} className="text-amber-400" />
                  <span>{credits}</span>
                </div>
              )}
              <label className="flex items-center gap-1">
                <Palette size={16} aria-hidden="true" className={ui.accentText} />
                <select
                  value={theme}
                  onChange={(e) =>
                    setTheme(e.target.value as ThemeMode)
                  }
                  aria-label="Theme"
                  className={`max-w-[74px] rounded-lg border px-1.5 py-2 text-[11px] outline-none sm:max-w-[150px] sm:px-2.5 sm:text-xs ${ui.surface}`}
                >
                  <option value="aurora">Aurora</option>
                  <option value="dark">Obsidian</option>
                  <option value="midnight-luxe">Midnight Luxe</option>
                  <option value="light">Light</option>
                  <option value="emerald-noir">Emerald Noir</option>
                  <option value="rose-gold">Rose Gold</option>
                </select>
              </label>
              <select
                value={language}
                onChange={(e) => {
                  const nextLanguage = e.target.value;
                  if (nextLanguage !== language) {
                    setLanguageChangePending(true);
                  }
                  setLanguage(nextLanguage);
                }}
                aria-label="Language"
                className={`max-w-[82px] rounded-lg border px-1.5 py-2 text-xs outline-none sm:max-w-none sm:px-2.5 ${ui.surface}`}
              >
                <option value="English">English</option>
                <option value="Malayalam">മലയാളം</option>
                <option value="Tamil">தமிழ்</option>
                <option value="Hindi">हिन्दी</option>
                <option value="Arabic">العربية</option>
                <option value="Urdu">اردو</option>
                <option value="Kannada">ಕನ್ನಡ</option>
                <option value="Telugu">తెలుగు</option>
              </select>
            </div>
          </header>
          <div className="site-readable relative flex flex-1 flex-col justify-between overflow-y-auto p-4 sm:p-6">
            {theme !== "light" && (
              <div className="pointer-events-none absolute inset-0 overflow-hidden">
                <div className={`absolute -left-24 top-10 h-72 w-72 rounded-full blur-[120px] ${ui.glow}`} />
                <div className={`absolute -right-24 bottom-16 h-72 w-72 rounded-full blur-[120px] ${ui.glowAlt}`} />
              </div>
            )}
            <div className="relative mx-auto w-full max-w-3xl">
              {/* AI CHAT */}
              {activeTool === "AI Chat" && (
                <div className="space-y-5">
                  {chatMessages.length === 0 && (
                    <div className="py-10 text-center sm:py-14">
                      <div
                        className={`mx-auto mb-5 flex h-28 w-28 items-center justify-center rounded-3xl border shadow-lg ${ui.card}`}
                      >
                        <Image
                          src="/kpspoint-logo.png"
                          alt="KPS POINT"
                          width={88}
                          height={88}
                          className="h-24 w-24 object-contain"
                        />
                      </div>
                      <h2 className="mb-2 text-3xl font-bold tracking-tight sm:text-4xl">
                        {t.welcome}
                      </h2>
                      <p className={`text-base ${ui.muted}`}>{t.ask}</p>
                      {!user && (
                        <button
                          onClick={openLoginModal}
                          className={`mt-5 rounded-xl bg-gradient-to-r px-5 py-2.5 text-sm font-medium text-white ${ui.accentBtn}`}
                        >
                          Login to use AI
                        </button>
                      )}
                    </div>
                  )}
                  {chatMessages.map((msg, index) => {
                    const messageKey = `${currentConversationId || "new"}-${index}`;
                    const isSpeechActive =
                      speechPlayback?.messageKey === messageKey;
                    const speechTitle = isSpeechActive
                      ? speechPlayback?.paused
                        ? t.resumeAudio
                        : t.pauseAudio
                      : t.listen;

                    return (
                      <div
                        key={messageKey}
                        className={`flex ${
                          msg.role === "user"
                            ? "justify-end"
                            : "justify-start"
                        }`}
                      >
                        <div
                          className={`max-w-[90%] rounded-2xl border p-4 text-sm leading-7 sm:max-w-[85%] ${
                            msg.role === "user"
                              ? `rounded-br-md ${ui.userBubble}`
                              : `rounded-bl-md ${ui.card}`
                          }`}
                        >
                          {msg.role === "assistant" && (
                            <div className="mb-2 flex items-center justify-between gap-3 text-xs font-medium text-cyan-400">
                              <span className="flex items-center gap-1.5">
                                <Sparkles size={14} />
                                KPS POINT AI
                              </span>
                              <span className="flex items-center gap-1">
                                <button
                                  type="button"
                                  onClick={() =>
                                    speakText(msg.content, messageKey)
                                  }
                                  className="rounded p-1 hover:bg-white/10"
                                  title={speechTitle}
                                  aria-label={speechTitle}
                                >
                                  {isSpeechActive && !speechPlayback?.paused ? (
                                    <Pause size={14} />
                                  ) : isSpeechActive ? (
                                    <Play size={14} />
                                  ) : (
                                    <Volume2 size={14} />
                                  )}
                                </button>
                                {isSpeechActive && (
                                  <button
                                    type="button"
                                    onClick={stopSpeaking}
                                    className="rounded p-1 hover:bg-white/10"
                                    title={t.stopAudio}
                                    aria-label={t.stopAudio}
                                  >
                                    <Square size={12} />
                                  </button>
                                )}
                                <button
                                  type="button"
                                  onClick={() =>
                                    copyText(msg.content, index)
                                  }
                                  className="rounded p-1 hover:bg-white/10"
                                  title="Copy"
                                >
                                  {copiedIndex === index ? (
                                    <Check size={14} />
                                  ) : (
                                    <Copy size={14} />
                                  )}
                                </button>
                              </span>
                            </div>
                          )}
                          <p className="whitespace-pre-wrap break-words">
                            {msg.content}
                          </p>
                        </div>
                      </div>
                    );
                  })}
                  {chatLoading && (
                    <div className="flex justify-start">
                      <div
                        className={`flex items-center gap-3 rounded-2xl border px-4 py-3 text-sm ${ui.card} ${ui.muted}`}
                      >
                        <Loader2
                          size={17}
                          className={`animate-spin ${ui.accentText}`}
                        />
                        {t.thinking}
                      </div>
                    </div>
                  )}
                  <div ref={chatEndRef} />
                </div>
              )}

              {/* MODELS & RATES */}
              {activeTool === "Models & Rates" && (
                <section className="mx-auto w-full max-w-6xl space-y-6">
                  <div className={`rounded-2xl border p-6 shadow-2xl shadow-cyan-950/20 sm:p-8 ${ui.card}`}>
                    <p className={`mb-2 text-xs font-semibold uppercase tracking-[0.2em] ${ui.accentText}`}>
                      {studio.customerPricing}
                    </p>
                    <h2 className="text-2xl font-bold tracking-tight sm:text-3xl">
                      {studio.catalogTitle}
                    </h2>
                    <p className={`mt-2 text-base ${ui.muted}`}>
                      {studio.catalogNote}
                    </p>
                  </div>
                  <div className="grid grid-cols-1 gap-4 md:grid-cols-2 xl:grid-cols-3">
                    {modelRateCatalog.map((item) => {
                      const generationEnabled = imageModelOptions.some(
                        (model) => model.id === item.modelId
                      ) || videoModelOptions.some(
                        (model) => model.id === item.modelId
                      ) || (
                        item.category === "AI" &&
                        (item.modelId === "gemini-3.5-flash-lite" ||
                          geminiChatOptions.some((model) => model.id === item.modelId))
                      ) || musicToolOptions.some(
                        (option) =>
                          option.id === item.modelId && option.available
                      );
                      const availableIn =
                        item.category === "Image"
                          ? t.image
                          : item.category === "Video"
                          ? t.video
                          : item.category === "Music" || item.category === "Audio"
                          ? t.music
                          : t.chat;
                      const categoryLabel = studio[`category${item.category}`];
                      const rateText =
                        item.modelId === "gemini-3.5-flash-lite"
                          ? studio.defaultModelRate
                          : item.modelId === "gemini-3.8-flash"
                          ? `${studio.inputRate} ₹0.50 / 1K ${studio.tokens} • ${studio.outputRate} ₹1.50 / 1K ${studio.tokens}`
                          : item.modelId === "gemini-4-neon"
                          ? `${studio.inputRate} ₹5 / 1K ${studio.tokens} • ${studio.outputRate} ₹5 / 1K ${studio.tokens}`
                          : item.rate;
                      const usageGuide = generationEnabled
                        ? studio[`usage${item.category}`]
                        : studio.rateOnlyExplanation;

                      return (
                        <article
                          key={item.modelId}
                          className={`rounded-2xl border p-5 shadow-lg shadow-black/10 transition hover:-translate-y-0.5 hover:border-cyan-400/30 ${ui.card}`}
                        >
                          <div className="mb-3 flex items-center justify-between gap-2">
                            <span className="rounded-full border border-cyan-400/20 bg-cyan-500/10 px-2.5 py-1 text-xs font-semibold text-cyan-300">
                              {categoryLabel}
                            </span>
                            <span
                              className={`text-xs ${
                                generationEnabled
                                  ? "text-emerald-400"
                                  : "text-amber-400"
                              }`}
                            >
                              {generationEnabled
                                ? studio.generatePlusRate
                                : studio.rateOnly}
                            </span>
                          </div>
                          <h3 className="text-xl font-semibold leading-snug">
                            {item.name}
                          </h3>
                          <code className={`mt-1 block break-all text-xs ${ui.muted}`}>
                            {item.modelId}
                          </code>
                          <p className="mt-4 text-lg font-medium leading-relaxed">
                            {rateText}
                            {item.modelId === "gemini-4-neon" && (
                              <span className={`mt-1 block text-sm ${ui.muted}`}>
                                {studio.neonPaidTier}
                              </span>
                            )}
                          </p>
                          <p className={`mt-3 text-sm ${ui.muted}`}>
                            {generationEnabled
                              ? `${studio.availableIn} ${availableIn}. ${usageGuide}`
                              : usageGuide}
                          </p>
                        </article>
                      );
                    })}
                  </div>
                  <p className={`text-sm ${ui.muted}`}>
                    {studio.rateDisclaimer}
                  </p>
                </section>
              )}

              {activeTool === "Models & Rates" && (
  <section className="mx-auto w-full max-w-5xl py-10 px-4">
    <h2 className="text-center text-3xl font-extrabold text-white mb-10 tracking-tight">
      Explore Our <span className="text-transparent bg-clip-text bg-gradient-to-r from-cyan-400 to-indigo-500">Premium AI Models</span>
    </h2>
    
    <div className="grid grid-cols-1 md:grid-cols-2 gap-8">
      {showcaseItems.map((item, index) => (
        <div key={index} className="group relative overflow-hidden rounded-3xl border border-white/10 bg-[#0f172a]/50 p-1 hover:border-cyan-500/50 transition duration-500">
          <div className="absolute inset-0 bg-gradient-to-br from-cyan-500/20 to-transparent opacity-0 group-hover:opacity-100 transition-opacity duration-500" />
          
          {item.type === "video" ? (
            <video src={item.url} autoPlay muted loop playsInline className="w-full h-64 object-cover rounded-2xl" />
          ) : (
            <img src={item.url} alt={item.title} className="w-full h-64 object-cover rounded-2xl" />
          )}
          
          <div className="p-5">
            <h3 className="text-xl font-bold text-white mb-2">{item.title}</h3>
            <p className="text-sm text-slate-400">Experience the power of our latest generation models.</p>
          </div>
        </div>
      ))}
    </div>
  </section>
)}


              {/* IMAGE STUDIO */}
              {activeTool === "Image Studio" && (
                <div
                  className={`space-y-4 rounded-2xl border p-5 sm:p-6 ${ui.card}`}
                >
                  <div className="flex items-center gap-4 rounded-xl border border-cyan-400/15 bg-gradient-to-r from-cyan-500/10 via-transparent to-transparent p-4 sm:p-5">
                    <div className="rounded-xl bg-cyan-400/10 p-3 text-cyan-300">
                      <ImageIcon size={25} />
                    </div>
                    <div className="min-w-0">
                      <p className="text-[10px] font-semibold uppercase tracking-[0.2em] text-cyan-300">
                        {studio.studioLabel}
                      </p>
                      <h2 className="mt-1 text-xl font-bold sm:text-2xl">
                        {t.image}
                      </h2>
                      <p className={`mt-1 text-xs sm:text-sm ${ui.muted}`}>
                        {studio.imageIntro}
                      </p>
                    </div>
                  </div>
                  <select
                    value={imageModel}
                    onChange={(e) => {
                      const selectedModel = e.target.value as ImageModelId;
                      setImageModel(selectedModel);
                      if (selectedModel === "black-forest-labs/flux-1.1-pro") {
                        setImageReferenceUrl("");
                      }
                      setImageResolution(
                        imageResolutionsByModel[selectedModel][0] as
                          | "1K"
                          | "2K"
                          | "4K"
                          | "8K"
                      );
                    }}
                    aria-label="Image generation model"
                    className={`w-full rounded-xl border px-3 py-3 text-sm outline-none ${ui.surface}`}
                  >
                    {imageModelOptions.map((model) => (
                      <option key={model.id} value={model.id}>
                        {model.label}
                      </option>
                    ))}
                  </select>
                  {imagePromptRequired && (
                    <textarea
                      rows={3}
                      value={imagePrompt}
                      onChange={(e) => setImagePrompt(e.target.value)}
                      placeholder={studio.imagePrompt}
                      className={`w-full rounded-xl border p-3.5 text-sm outline-none ${ui.surface}`}
                    />
                  )}
                  <div className="grid gap-3 sm:grid-cols-2">
                    {imageModel !== "black-forest-labs/flux-1.1-pro" && (
                      <label className="space-y-1.5 text-sm">
                        <span className={ui.muted}>
                          {studio.referenceImage}{" "}
                          {imageReferenceRequired
                            ? `(${studio.required})`
                            : `(${studio.optional})`}
                        </span>
                        
                        {/* --- UPLOAD BUTTON IMPLEMENTED HERE --- */}
                        <div className="flex gap-2">
                          <input
                            type="url"
                            value={imageReferenceUrl}
                            onChange={(e) => setImageReferenceUrl(e.target.value)}
                            placeholder="https://... or click Upload"
                            className={`flex-1 rounded-xl border px-3 py-2.5 text-sm outline-none ${ui.surface}`}
                          />
                          <button
                            type="button"
                            onClick={() => {
                              setUploadTarget("imageRef");
                              mediaUploadRef.current?.click();
                            }}
                            disabled={uploadingMedia}
                            className={`flex items-center gap-2 rounded-xl px-4 py-2.5 text-sm font-semibold text-white transition ${ui.accentBtn}`}
                            title="Upload Image (Max 20MB)"
                          >
                            {uploadingMedia && uploadTarget === "imageRef" ? (
                              <Loader2 size={16} className="animate-spin" />
                            ) : (
                              <Upload size={16} />
                            )}
                            Upload
                          </button>
                        </div>
                      </label>
                    )}

                    {imageReferenceUrl.trim() && imageModel !== "black-forest-labs/flux-1.1-pro" && (
                      <div className={`flex items-center gap-3 rounded-xl border p-3 sm:col-span-2 ${ui.surface}`}>
                        <img
                          src={imageReferenceUrl.trim()}
                          alt="Reference image preview"
                          className="h-16 w-16 rounded-lg object-cover"
                          onError={(event) => {
                            event.currentTarget.style.visibility = "hidden";
                          }}
                        />
                        <div className="min-w-0">
                          <p className="text-xs font-semibold">Reference image</p>
                          <a
                            href={imageReferenceUrl.trim()}
                            target="_blank"
                            rel="noopener noreferrer"
                            className={`mt-1 block truncate text-xs underline ${ui.accentText}`}
                          >
                            {studio.openImage}
                          </a>
                          <p className={`mt-1 text-[11px] ${ui.muted}`}>
                            {studio.providerAccess}
                          </p>
                        </div>
                      </div>
                    )}

                    {imageModel !== "black-forest-labs/flux-1.1-pro" ? (
                      <select
                        value={imageResolution}
                        onChange={(e) =>
                          setImageResolution(e.target.value as "1K" | "2K" | "4K" | "8K")
                        }
                        aria-label="Image resolution"
                        className={`rounded-xl border px-3 py-2 text-xs outline-none ${ui.surface}`}
                      >
                        {imageResolutionsByModel[imageModel].map((resolution) => (
                          <option key={resolution} value={resolution}>
                            {resolution}
                          </option>
                        ))}
                      </select>
                    ) : (
                      <p className={`self-center text-sm ${ui.muted}`}>
                        {studio.providerDefault}
                      </p>
                    )}

                    {[
                      "nano-banana-3",
                      "nano-banana-pro",
                      "kling-4-0/image",
                      "black-forest-labs/flux-1.1-pro",
                    ].includes(imageModel) && (
                      <select
                        value={aspectRatio}
                        onChange={(e) =>
                          setAspectRatio(e.target.value as typeof aspectRatio)
                        }
                        aria-label="Image aspect ratio"
                        className={`rounded-xl border px-3 py-2 text-xs outline-none ${ui.surface}`}
                      >
                        {imageModel !== "black-forest-labs/flux-1.1-pro" && (
                          <option value="auto">Auto</option>
                        )}
                        <option value="1:1">1:1 Square</option>
                        <option value="16:9">16:9 Landscape</option>
                        <option value="9:16">9:16 Portrait</option>
                        <option value="4:3">4:3</option>
                        <option value="3:4">3:4</option>
                      </select>
                    )}
                    {imageModel === "kling-4-0/image" && (
                      <label className="space-y-1.5 text-sm">
                        <span className={ui.muted}>{studio.imageCount}</span>
                        <input
                          type="number"
                          min={1}
                          max={10}
                          value={imageCount}
                          onChange={(e) =>
                            setImageCount(
                              Math.min(10, Math.max(1, Number(e.target.value) || 1))
                            )
                          }
                          className={`w-full rounded-xl border px-3 py-2.5 text-sm outline-none ${ui.surface}`}
                        />
                      </label>
                    )}
                    {imageModel === "nano-banana-3-layer-decomposition" && (
                      <label className="space-y-1.5 text-sm">
                        <span className={ui.muted}>{studio.imageLayers}</span>
                        <input
                          type="number"
                          min={2}
                          max={10}
                          value={imageLayerCount}
                          onChange={(e) =>
                            setImageLayerCount(
                              Math.min(10, Math.max(2, Number(e.target.value) || 2))
                            )
                          }
                          className={`w-full rounded-xl border px-3 py-2.5 text-sm outline-none ${ui.surface}`}
                        />
                      </label>
                    )}
                    {imageModel === "kling-4-0/long-image" && (
                      <label className="space-y-1.5 text-sm">
                        <span className={ui.muted}>{studio.productPageLength}</span>
                        <select
                          value={longImageLength}
                          onChange={(e) =>
                            setLongImageLength(
                              e.target.value as keyof typeof klingLongImageRates
                            )
                          }
                          className={`w-full rounded-xl border px-3 py-2.5 text-sm outline-none ${ui.surface}`}
                        >
                          <option value="short">{studio.short}</option>
                          <option value="medium">{studio.medium}</option>
                          <option value="long">{studio.long}</option>
                        </select>
                      </label>
                    )}
                  </div>

                  <div className={`flex flex-wrap items-center justify-between gap-3 rounded-xl border p-4 ${ui.surface}`}>
                    <div className="grid w-full grid-cols-1 gap-3 sm:grid-cols-3">
                      <div>
                        <p className={`text-xs ${ui.muted}`}>{studio.estimatedCharge}</p>
                        <p className="text-sm font-semibold">
                          ₹{estimatedImageCharge.toFixed(2)}
                        </p>
                        <p className={`mt-1 text-xs ${ui.muted}`}>
                          {imageModel === "kling-4-0/image"
                            ? `${requestedImageCount} image(s); reference-image fee included if supplied.`
                            : imageModel === "kling-4-0/long-image"
                            ? "Product-page price plus reference-image fee."
                            : studio.imageChargeNote}
                        </p>
                      </div>
                      <div>
                        <p className={`text-xs ${ui.muted}`}>{studio.availableCredits}</p>
                        <p className="text-sm font-semibold">
                          {credits === null ? studio.loginToView : credits.toFixed(2)}
                        </p>
                      </div>
                      <div>
                        <p className={`text-xs ${ui.muted}`}>{studio.estimatedBalance}</p>
                        <p className={`text-sm font-semibold ${
                          credits !== null && credits < estimatedImageCharge
                            ? "text-amber-400"
                            : ""
                        }`}>
                          {credits === null
                            ? "—"
                            : (credits - estimatedImageCharge).toFixed(2)}
                        </p>
                      </div>
                    </div>
                    <button
                      type="button"
                      onClick={handleGenerateImage}
                      disabled={
                        generatingImage ||
                        (imagePromptRequired && !imagePrompt.trim()) ||
                        (imageReferenceRequired && !imageReferenceUrl.trim())
                      }
                      className={`ml-auto flex items-center gap-2 rounded-xl bg-gradient-to-r px-5 py-2.5 text-sm font-semibold text-white disabled:opacity-50 ${ui.accentBtn}`}
                    >
                      {generatingImage && (
                        <Loader2 size={16} className="animate-spin" />
                      )}
                      {generatingImage
                        ? t.generatingImage
                        : t.generateImage}
                    </button>
                  </div>
                  <p className={`text-xs ${ui.muted}`}>
                    Reference images must be available at a public HTTPS URL. FLUX 1.1 Pro uses
                    prompt upsampling; Nano Banana 3 Segment and Kling webpage mode remain rate-only
                    because their generation schemas were not provided. Max upload size is 20MB.
                  </p>

                  {generatedImages.length > 0 && (
                    <div className="grid gap-3 sm:grid-cols-2">
                      {generatedImages.map((imageUrl, index) => (
                        <div
                          key={`${imageUrl}-${index}`}
                          className={`overflow-hidden rounded-xl border ${ui.surface}`}
                        >
                          <img
                            src={imageUrl}
                            alt={`Generated AI image ${index + 1}`}
                            className="h-auto w-full object-cover"
                          />
                          <div className="flex items-center justify-between gap-3 p-3">
                            <span className={`text-xs font-medium ${ui.muted}`}>
                              Image {index + 1}
                            </span>
                            <a
                              href={imageUrl}
                              target="_blank"
                              rel="noopener noreferrer"
                              className={`inline-flex items-center gap-1.5 rounded-lg px-3 py-2 text-xs font-semibold ${ui.accentTint} ${ui.accentText}`}
                            >
                              <Download size={14} />
                              {studio.openImage}
                            </a>
                          </div>
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              )}

              {/* UPI DETAILS */}
              {activeTool === "UPI Details" && (
                <div className="space-y-5">
                  <div className={`rounded-2xl border p-5 sm:p-6 ${ui.card}`}>
                    <div className="mb-4 flex items-center gap-3">
                      <div className={`rounded-xl p-3 ${ui.accentTint} ${ui.accentText}`}>
                        <Wallet size={24} />
                      </div>
                      <div>
                        <h2 className="text-xl font-bold">
                          Account / UPI Details
                        </h2>
                        <p className={`text-xs ${ui.muted}`}>
                          Recharge your KPS POINT AI credits
                        </p>
                      </div>
                    </div>
                    {!user ? (
                      <button
                        onClick={openLoginModal}
                        className={`rounded-xl bg-gradient-to-r px-5 py-3 text-sm font-semibold text-white ${ui.accentBtn}`}
                      >
                        Login to recharge
                      </button>
                    ) : !recharge ? (
                      <div className={`flex items-center gap-2 text-sm ${ui.muted}`}>
                        <Loader2 size={17} className="animate-spin" />
                        Loading UPI details...
                      </div>
                    ) : (
                      <>
                        <div className="mb-5">
                          <div className={`rounded-2xl border p-5 ${ui.surface}`}>
                            <p className={`mb-4 text-center text-sm font-semibold ${ui.muted}`}>
                              Enter Recharge Amount
                            </p>
                            <input
                              type="number"
                              min="100"
                              step="1"
                              value={rechargeAmountInput}
                              onChange={(e) =>
                                setRechargeAmountInput(e.target.value)
                              }
                              className="w-full rounded-xl border bg-transparent px-4 py-3 text-lg font-bold outline-none"
                              placeholder="Minimum ₹100"
                            />
                            <p className={`mt-2 text-center text-sm ${ui.muted}`}>
                              Minimum ₹100 · ₹1 = 1 Credit
                            </p>
                            <div className="mt-4 text-center">
                              <p className="text-3xl font-bold">
                                {validRechargeAmount
                                  ? `₹${rechargeAmount.toLocaleString(
                                      "en-IN"
                                    )}`
                                  : "—"}
                              </p>
                              <p className={`mt-1 text-sm ${ui.muted}`}>
                                {validRechargeAmount
                                  ? `${rechargeAmount.toLocaleString(
                                      "en-IN"
                                    )} Credits`
                                  : "Enter a valid amount"}
                              </p>
                            </div>
                          </div>
                        </div>
                        <div className="grid grid-cols-2 gap-3">
                          <div className={`rounded-xl border p-4 ${ui.surface}`}>
                            <p className={`text-xs ${ui.muted}`}>
                              Payment Amount
                            </p>
                            <p className="mt-2 text-2xl font-bold">
                              ₹{validRechargeAmount ? rechargeAmount : 0}
                            </p>
                          </div>
                          <div className={`rounded-xl border p-4 ${ui.surface}`}>
                            <p className={`text-xs ${ui.muted}`}>
                              Credits You Get
                            </p>
                            <p className={`mt-2 text-2xl font-bold ${ui.accentText}`}>
                              {validRechargeAmount ? rechargeAmount : 0}
                            </p>
                          </div>
                        </div>
                        <div className="mt-5">
                          <label className={`mb-2 block text-xs ${ui.muted}`}>
                            Admin UPI ID
                          </label>
                          <div
                            className={`flex items-center gap-2 rounded-xl border p-3 ${ui.surface}`}
                          >
                            <span className="min-w-0 flex-1 break-all text-sm font-semibold">
                              {recharge.upi_id}
                            </span>
                            <button
                              type="button"
                              onClick={copyUpiId}
                              className={`flex flex-shrink-0 items-center gap-1 rounded-lg px-3 py-2 text-xs ${ui.accentTint} ${ui.accentText}`}
                            >
                              {copiedUpi ? (
                                <Check size={15} />
                              ) : (
                                <Copy size={15} />
                              )}
                              {copiedUpi ? "Copied" : "Copy"}
                            </button>
                          </div>
                        </div>
                        <div className="mt-5 grid gap-3 sm:grid-cols-2">
                          <button
                            type="button"
                            disabled={!validRechargeAmount}
                            onClick={() => setActiveTool("QR Code")}
                            className={`flex items-center justify-center gap-2 rounded-xl border px-4 py-3 text-sm disabled:opacity-50 ${ui.surface}`}
                          >
                            <QrCode size={18} />
                            View QR Code
                          </button>
                          <a
                            href={
                              validRechargeAmount ? rechargeUpiLink : undefined
                            }
                            onClick={(e) => {
                              if (!validRechargeAmount) e.preventDefault();
                            }}
                            className={`flex items-center justify-center gap-2 rounded-xl bg-gradient-to-r px-4 py-3 text-sm font-semibold text-white disabled:opacity-50 ${
                              ui.accentBtn
                            } ${
                              !validRechargeAmount
                                ? "pointer-events-none opacity-50"
                                : ""
                            }`}
                          >
                            Pay using UPI App
                            <ExternalLink size={16} />
                          </a>
                        </div>
                        {/* UTR SUBMIT SECTION */}
                        <div className="mt-6 border-t border-white/10 pt-5 text-left">
                          <label className={`mb-2 block text-xs ${ui.muted}`}>
                            Enter UPI UTR / Transaction ID after payment
                          </label>
                          <div className="flex flex-col gap-3 sm:flex-row">
                            <input
                              type="text"
                              value={utr}
                              onChange={(e) => setUtr(e.target.value)}
                              placeholder="12-digit UTR / Ref No."
                              className={`flex-1 rounded-xl border px-4 py-3 text-sm outline-none ${ui.input}`}
                            />
                            <button
                              type="button"
                              onClick={submitUpiUtr}
                              disabled={
                                submittingUtr ||
                                !utr.trim() ||
                                !validRechargeAmount
                              }
                              className={`flex items-center justify-center gap-2 rounded-xl bg-gradient-to-r px-6 py-3 text-sm font-semibold text-white disabled:opacity-50 ${ui.accentBtn}`}
                            >
                              {submittingUtr && (
                                <Loader2 size={16} className="animate-spin" />
                              )}
                              {submittingUtr
                                ? "Submitting..."
                                : "Submit UTR"}
                            </button>
                          </div>
                        </div>
                      </>
                    )}
                  </div>
                </div>
              )}

              {/* QR CODE */}
              {activeTool === "QR Code" && (
                <div
                  className={`rounded-2xl border p-5 text-center sm:p-7 ${ui.card}`}
                >
                  <div className="mb-4 flex items-center justify-center gap-2">
                    <QrCode size={23} className={ui.accentText} />
                    <h2 className="text-xl font-bold">UPI QR Code</h2>
                  </div>
                  {dynamicQrUrl ? (
                    <div className="mx-auto w-fit rounded-2xl bg-white p-4">
                      <img
                        src={dynamicQrUrl}
                        alt="QR"
                        className="mx-auto h-64 w-64 object-contain"
                      />
                    </div>
                  ) : (
                    <p className="text-sm text-red-400">
                      QR Code is not available. Please enter a valid amount.
                    </p>
                  )}
                </div>
              )}

              {/* VIDEO STUDIO */}
              {activeTool === "Video Studio" && (
                <div className={`space-y-5 rounded-2xl border p-5 ${ui.card}`}>
                  <div className="flex items-center gap-4 rounded-xl border border-cyan-400/15 bg-gradient-to-r from-cyan-500/10 via-transparent to-transparent p-4 sm:p-5">
                    <div className="rounded-xl bg-cyan-400/10 p-3 text-cyan-300">
                      <Video size={25} />
                    </div>
                    <div className="min-w-0">
                      <p className="text-[10px] font-semibold uppercase tracking-[0.2em] text-cyan-300">
                        {studio.studioLabel}
                      </p>
                      <h2 className="mt-1 text-xl font-bold sm:text-2xl">
                        {t.video}
                      </h2>
                      <p className={`mt-1 text-xs sm:text-sm ${ui.muted}`}>
                        {studio.videoIntro}
                      </p>
                    </div>
                  </div>
                  <textarea
                    value={videoPrompt}
                    onChange={(e) => setVideoPrompt(e.target.value)}
                    placeholder={studio.videoPrompt}
                    rows={5}
                    maxLength={32000}
                    className={`w-full rounded-xl border p-4 ${ui.input}`}
                  />
                  {videoModel === "seedance-2-6-flash" && (
                    <div className="flex gap-2">
                      <input
                        type="url"
                        value={videoReferenceUrl}
                        onChange={(e) => setVideoReferenceUrl(e.target.value)}
                        placeholder="Optional public HTTPS reference video URL"
                        className={`flex-1 rounded-xl border p-3 text-sm ${ui.input}`}
                      />
                      <button
                        type="button"
                        onClick={() => {
                          setUploadTarget("videoRef");
                          mediaUploadRef.current?.click();
                        }}
                        disabled={uploadingMedia}
                        className={`flex items-center gap-2 rounded-xl px-4 py-2.5 text-sm font-semibold text-white ${ui.accentBtn}`}
                        title="Upload Video (Max 20MB)"
                      >
                        {uploadingMedia && uploadTarget === "videoRef" ? (
                          <Loader2 size={16} className="animate-spin" />
                        ) : (
                          <Upload size={16} />
                        )}
                      </button>
                    </div>
                  )}

                  {videoImageInputRequired && (
                    <div className="space-y-2">
                      <label className="block text-sm font-medium">
                        {videoModel === "kling/v4.5-preview/image-to-video"
                          ? `Start image URL (${studio.required})`
                          : `${studio.referenceImage} (${studio.required})`}
                      </label>
                      
                      {/* --- UPLOAD BUTTON IMPLEMENTED HERE --- */}
                      <div className="flex gap-2">
                        <input
                          type="url"
                          value={videoImageUrl}
                          onChange={(e) => setVideoImageUrl(e.target.value)}
                          placeholder="Public HTTPS image URL or click Upload"
                          className={`flex-1 rounded-xl border p-3 text-sm ${ui.input}`}
                        />
                        <button
                          type="button"
                          onClick={() => {
                            setUploadTarget("videoImageRef");
                            mediaUploadRef.current?.click();
                          }}
                          disabled={uploadingMedia}
                          className={`flex items-center gap-2 rounded-xl px-4 py-2.5 text-sm font-semibold text-white ${ui.accentBtn}`}
                          title="Upload Image (Max 20MB)"
                        >
                          {uploadingMedia && uploadTarget === "videoImageRef" ? (
                            <Loader2 size={16} className="animate-spin" />
                          ) : (
                            <Upload size={16} />
                          )}
                          Upload
                        </button>
                      </div>

                      {videoImageUrl.trim() && (
                        <div className={`flex items-center gap-3 rounded-xl border p-3 ${ui.surface}`}>
                          <img
                            src={videoImageUrl.trim()}
                            alt="Video source image preview"
                            className="h-16 w-16 rounded-lg object-cover"
                            onError={(event) => {
                              event.currentTarget.style.visibility = "hidden";
                            }}
                          />
                          <div className="min-w-0">
                            <p className="text-xs font-semibold">Start image</p>
                            <a
                              href={videoImageUrl.trim()}
                              target="_blank"
                              rel="noopener noreferrer"
                              className={`mt-1 block truncate text-xs underline ${ui.accentText}`}
                            >
                              Open image
                            </a>
                            <p className={`mt-1 text-[11px] ${ui.muted}`}>
                              The provider must be able to access this HTTPS URL.
                            </p>
                          </div>
                        </div>
                      )}
                    </div>
                  )}

                  {videoModel === "kling/v4.5-preview/image-to-video" && (
                    <div className="flex gap-2">
                      <input
                        type="url"
                        value={videoEndImageUrl}
                        onChange={(e) => setVideoEndImageUrl(e.target.value)}
                        placeholder="Optional public HTTPS end-image URL"
                        className={`flex-1 rounded-xl border p-3 text-sm ${ui.input}`}
                      />
                      <button
                        type="button"
                        onClick={() => {
                          setUploadTarget("videoEndImageRef");
                          mediaUploadRef.current?.click();
                        }}
                        disabled={uploadingMedia}
                        className={`flex items-center gap-2 rounded-xl px-4 py-2.5 text-sm font-semibold text-white ${ui.accentBtn}`}
                        title="Upload End Image (Max 20MB)"
                      >
                        {uploadingMedia && uploadTarget === "videoEndImageRef" ? (
                          <Loader2 size={16} className="animate-spin" />
                        ) : (
                          <Upload size={16} />
                        )}
                      </button>
                    </div>
                  )}

                  {videoAudioInputRequired && (
                    <div className="flex gap-2">
                      <input
                        type="url"
                        value={videoAudioUrl}
                        onChange={(e) => setVideoAudioUrl(e.target.value)}
                        placeholder="Required public HTTPS audio URL"
                        className={`flex-1 rounded-xl border p-3 text-sm ${ui.input}`}
                      />
                      <button
                        type="button"
                        onClick={() => {
                          setUploadTarget("videoAudioRef");
                          mediaUploadRef.current?.click();
                        }}
                        disabled={uploadingMedia}
                        className={`flex items-center gap-2 rounded-xl px-4 py-2.5 text-sm font-semibold text-white ${ui.accentBtn}`}
                        title="Upload Audio (Max 20MB)"
                      >
                        {uploadingMedia && uploadTarget === "videoAudioRef" ? (
                          <Loader2 size={16} className="animate-spin" />
                        ) : (
                          <Upload size={16} />
                        )}
                      </button>
                    </div>
                  )}

                  <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
                    <div>
                      <label className="mb-2 block text-sm font-medium">
                        AI Model
                      </label>
                      <select
                        value={videoModel}
                        onChange={(e) => {
                          const nextModel = e.target.value;
                          setVideoModel(nextModel);
                          setVideoDuration(
                            nextModel === "wavespeedai/wan-2.1-i2v-480p"
                              ? "5"
                              : nextModel === "pixverse-v7" ||
                                nextModel.startsWith("ltx/")
                              ? "10"
                              : "5"
                          );
                          if (nextModel === "h3-max") setVideoResolution("768P");
                          else if (
                            nextModel === "kling-4-5-preview" ||
                            nextModel === "kling-4.5-preview/image-to-video" ||
                            nextModel === "kling/v4.5-preview/image-to-video"
                          ) setVideoResolution("1080p");
                          else if (nextModel === "pixverse-v7") setVideoResolution("720p");
                          else if (nextModel === "ltx/2-5-fast-image-to-video") setVideoResolution("1080p");
                          else if (nextModel === "ltx/2-5-fast-audio-to-video") setVideoResolution("720p");
                          else if (nextModel === "wavespeedai/wan-2.1-i2v-480p") setVideoResolution("480p");
                          else if (
                            nextModel === "ltx/2-5-pro-text-to-video" ||
                            nextModel === "ltx/2-5-pro-image-to-video"
                          ) setVideoResolution("1080p");
                          else setVideoResolution("720p");
                        }}
                        className={`w-full rounded-xl border p-3 ${ui.input}`}
                      >
                        {videoModelOptions.map((model) => (
                          <option key={model.id} value={model.id}>
                            {model.label}
                          </option>
                        ))}
                      </select>
                    </div>
                    <div>
                      <label className="mb-2 block text-sm font-medium">
                        {videoAudioInputRequired
                          ? "Source audio duration (seconds; for billing)"
                          : videoModel === "wavespeedai/wan-2.1-i2v-480p"
                          ? "Duration (fixed at 5 seconds by provider)"
                          : studio.durationSeconds}
                      </label>
                      <input
                        type="number"
                        min={
                          videoModel === "wavespeedai/wan-2.1-i2v-480p"
                            ? 5
                            : videoModel === "pixverse-v7" ||
                              videoModel === "kling-4-5-preview" ||
                              videoModel === "kling-4.5-preview/image-to-video" ||
                              videoModel === "kling/v4.5-preview/image-to-video"
                            ? 3
                            : videoModel === "h3-max" ||
                              videoModel === "ltx/2-5-fast-audio-to-video"
                            ? 1
                            : videoModel.startsWith("ltx/")
                            ? 1
                            : 4
                        }
                        max={
                          videoModel === "wavespeedai/wan-2.1-i2v-480p"
                            ? 5
                            : videoModel === "pixverse-v7"
                            ? 60
                            : videoModel === "kling-4-5-preview" ||
                              videoModel === "kling-4.5-preview/image-to-video" ||
                              videoModel === "kling/v4.5-preview/image-to-video"
                            ? 45
                            : videoModel === "h3-max"
                            ? 15
                            : videoModel === "ltx/2-5-fast-audio-to-video"
                            ? 50
                            : videoModel.startsWith("ltx/")
                            ? 10
                            : 30
                        }
                        step={1}
                        value={videoDuration}
                        onChange={(e) => setVideoDuration(e.target.value)}
                        disabled={videoModel === "wavespeedai/wan-2.1-i2v-480p"}
                        className={`w-full rounded-xl border p-3 ${ui.input}`}
                      />
                      {videoAudioInputRequired && (
                        <p className={`mt-1 text-xs ${ui.muted}`}>
                          Enter the exact linked audio length; the estimate and charge use this value.
                        </p>
                      )}
                    </div>
                  </div>
                  <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
                    <div>
                      <label className="mb-2 block text-sm font-medium">{studio.resolution}</label>
                      <select
                        value={videoResolution}
                        onChange={(e) => setVideoResolution(e.target.value)}
                        className={`w-full rounded-xl border p-3 ${ui.input}`}
                      >
                        {videoModel === "h3-max" ? (
                          <>
                            <option value="480P">480P</option>
                            <option value="768P">768P</option>
                            <option value="1080P">1080P</option>
                          </>
                        ) : videoModel === "kling-4-5-preview" ||
                          videoModel === "kling-4.5-preview/image-to-video" ||
                          videoModel === "kling/v4.5-preview/image-to-video" ? (
                          <>
                            <option value="480p">480p</option>
                            <option value="1080p">1080p</option>
                          </>
                        ) : videoModel === "pixverse-v7" ? (
                          <>
                            <option value="480p">480p</option>
                            <option value="720p">720p</option>
                            <option value="1080p">1080p</option>
                            <option value="2k">2K</option>
                          </>
                        ) : videoModel === "seedance-2-6-flash" ||
                          videoModel === "bytedance/seedance-2.6/reference-to-video" ? (
                          <>
                            <option value="720p">720p</option>
                            <option value="1080p">1080p</option>
                            <option value="4k">4K</option>
                          </>
                        ) : videoModel === "ltx/2-5-fast-image-to-video" ? (
                          <option value="1080p">1080p</option>
                        ) : videoModel === "ltx/2-5-fast-audio-to-video" ? (
                          <>
                            <option value="720p">720p</option>
                            <option value="1080p">1080p</option>
                            <option value="1440p">1440p</option>
                          </>
                        ) : videoModel === "ltx/2-5-pro-text-to-video" ||
                          videoModel === "ltx/2-5-pro-image-to-video" ? (
                          <>
                            <option value="720p">720p</option>
                            <option value="1080p">1080p</option>
                          </>
                        ) : videoModel === "wavespeedai/wan-2.1-i2v-480p" ? (
                          <option value="480p">480p</option>
                        ) : (
                          <>
                            <option value="720p">720p</option>
                          </>
                        )}
                      </select>
                    </div>
                    {videoModel === "wavespeedai/wan-2.1-i2v-480p" ? (
                      <div>
                        <label className="mb-2 block text-sm font-medium">{studio.aspectRatio}</label>
                        <select
                          value={videoAspectRatio}
                          onChange={(e) => setVideoAspectRatio(e.target.value)}
                          className={`w-full rounded-xl border p-3 ${ui.input}`}
                        >
                          <option value="16:9">16:9</option>
                          <option value="9:16">9:16</option>
                        </select>
                      </div>
                    ) : ![
                        "kling-4.5-preview/image-to-video",
                        "kling/v4.5-preview/image-to-video",
                        "ltx/2-5-fast-image-to-video",
                        "ltx/2-5-fast-audio-to-video",
                        "ltx/2-5-pro-image-to-video",
                      ].includes(videoModel) && (
                      <div>
                        <label className="mb-2 block text-sm font-medium">{studio.aspectRatio}</label>
                        <select
                          value={videoAspectRatio}
                          onChange={(e) => setVideoAspectRatio(e.target.value)}
                          className={`w-full rounded-xl border p-3 ${ui.input}`}
                        >
                          <option value="16:9">16:9</option>
                          <option value="9:16">9:16</option>
                          <option value="1:1">1:1</option>
                          <option value="4:3">4:3</option>
                          <option value="3:4">3:4</option>
                          <option value="21:9">21:9</option>
                        </select>
                      </div>
                    )}
                    {!videoModel.startsWith("ltx/") &&
                      videoModel !== "wavespeedai/wan-2.1-i2v-480p" &&
                      videoModel !== "kling-4.5-preview/image-to-video" &&
                      videoModel !== "kling/v4.5-preview/image-to-video" &&
                      !videoModel.startsWith("meta/muse-video-2") && (
                      <div>
                        <label className="mb-2 block text-sm font-medium">{studio.audio}</label>
                        <button
                          type="button"
                          onClick={() => setVideoGenerateAudio((value) => !value)}
                          className={`w-full rounded-xl border p-3 text-left ${
                            videoGenerateAudio
                              ? "border-cyan-400/60 bg-cyan-500/10"
                              : ui.surface
                          }`}
                        >
                          {videoGenerateAudio
                            ? studio.generateAudioOn
                            : studio.generateAudioOff}
                        </button>
                      </div>
                    )}
                  </div>
                  <div className={`rounded-xl border p-4 ${ui.surface}`}>
                    <h3 className="mb-3 text-sm font-bold">{studio.videoRates}</h3>
                    <div className="grid grid-cols-1 gap-2 text-xs sm:grid-cols-2">
                      {[
                        ["Seedance 2.6 Flash", "No reference: 720p ₹63.18/sec • 1080p ₹159.13/sec • 4K ₹253.65/sec. With reference video: ₹38.48/₹95.48/₹157.23 per sec."],
                        ["PixVerse V7", "480p ₹7/sec • 720p ₹14/sec • 1080p ₹27/sec • 2K ₹51/sec"],
                        ["Kling 4.5 Preview", "480p ₹8.42/sec • 1080p ₹31.50/sec"],
                        ["Kling 4.5 Preview Image-to-Video", "480p ₹8.42/sec • 1080p ₹31.50/sec • 3–45 sec"],
                        ["Meta Muse Video 2 Image-to-Video", "720p ₹11.40/sec • 4–30 sec"],
                        ["Kling 4.5 Image-to-Video (fal.ai)", "480p Draft ₹9/sec • 1080p ₹35/sec • 3–45 sec"],
                        ["Muse Video 2", "720p ₹15.20/sec"],
                        ["MiniMax H3 Max", "480P ₹9.50/sec • 768P ₹15.20/sec • 1080P ₹30.40/sec"],
                        ["LTX 2.5 Fast Image-to-Video", "1080p ₹41.99/sec"],
                        ["LTX 2.5 Fast Audio-to-Video", "720p ₹10.26/sec • 1080p ₹14.82/sec • 1440p ₹21.66/sec"],
                        ["LTX 2.5 Pro Text-to-Video", "720p ₹13.68/sec • 1080p ₹19.38/sec"],
                        ["LTX 2.5 Pro Image-to-Video", "720p ₹13.68/sec • 1080p ₹19.38/sec"],
                        ["WAN 2.1 Image-to-Video 480p", "5-second generator: ₹64.13. Rate examples: 4 sec ₹51.30 • 10 sec ₹128.25 • 15 sec ₹192.38 • 20 sec ₹256.50 • 30 sec ₹384.75. Other durations are rate-only because the supplied API schema has no duration input."],
                      ].map(([name, rate]) => (
                        <div key={name} className="rounded-lg border border-white/10 p-3">
                          <span className="block font-semibold">{name}</span>
                          <span className={ui.muted}>{rate}</span>
                        </div>
                      ))}
                    </div>
                    <div className="mt-4 grid grid-cols-1 gap-3 border-t border-white/10 pt-4 sm:grid-cols-3">
                      <div>
                        <p className={`text-xs ${ui.muted}`}>{studio.estimatedCharge}</p>
                        <p className="mt-1 text-base font-bold">₹{estimatedVideoCharge}</p>
                        <p className={`mt-1 text-[11px] ${ui.muted}`}>
                          {studio.finalChargeNote}
                        </p>
                      </div>
                      <div>
                        <p className={`text-xs ${ui.muted}`}>{studio.availableCredits}</p>
                        <p className="mt-1 text-base font-bold">
                          {credits === null ? studio.loginToView : credits.toFixed(2)}
                        </p>
                      </div>
                      <div>
                        <p className={`text-xs ${ui.muted}`}>{studio.estimatedBalance}</p>
                        <p className={`mt-1 text-base font-bold ${
                          credits !== null && credits < Number(estimatedVideoCharge)
                            ? "text-amber-400"
                            : ""
                        }`}>
                          {credits === null
                            ? "—"
                            : (credits - Number(estimatedVideoCharge)).toFixed(2)}
                        </p>
                      </div>
                    </div>
                  </div>
                  <button
                    onClick={handleGenerateVideo}
                    disabled={
                      generatingVideo ||
                      !videoPrompt.trim() ||
                      (videoImageInputRequired && !videoImageUrl.trim()) ||
                      (videoAudioInputRequired && !videoAudioUrl.trim())
                    }
                    className="w-full rounded-xl bg-cyan-600 p-4 font-bold text-white disabled:opacity-50"
                  >
                    {generatingVideo
                      ? studio.generatingVideo
                      : studio.generateVideo}
                  </button>
                  {generatedVideo && (
                    <div className={`space-y-3 rounded-xl border p-4 ${ui.surface}`}>
                      <div className="flex flex-wrap items-center justify-between gap-3">
                        <div>
                          <h3 className="font-bold">{studio.generatedVideo}</h3>
                          <p className={`mt-1 text-xs ${ui.muted}`}>
                            {studio.previewVideo}
                          </p>
                        </div>
                        <a
                          href={generatedVideo}
                          target="_blank"
                          rel="noopener noreferrer"
                          className={`inline-flex items-center gap-1.5 rounded-lg px-3 py-2 text-xs font-semibold ${ui.accentTint} ${ui.accentText}`}
                        >
                          <Download size={14} />
                          {studio.openVideo}
                        </a>
                      </div>
                      <video
                        src={generatedVideo}
                        controls
                        playsInline
                        preload="metadata"
                        className="max-h-[70vh] w-full rounded-xl bg-black"
                      />
                    </div>
                  )}
                </div>
              )}

              {/* MUSIC STUDIO */}
              {activeTool === "Music Studio" && (
                <div
                  className={`space-y-5 rounded-2xl border p-5 sm:p-6 ${ui.card}`}
                >
                  <div className="flex items-center gap-3">
                    <Music size={30} className="text-indigo-400" />
                    <div>
                      <h2 className="text-xl font-bold">{t.music}</h2>
                      <p className={`text-sm ${ui.muted}`}>
                        AI Music & Audio Generation Studio
                      </p>
                    </div>
                  </div>
                  <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
                    <div>
                      <label className="mb-2 block text-sm font-medium">
                        Music / Audio tool
                      </label>
                      <select
                        value={musicModel}
                        onChange={(e) => setMusicModel(e.target.value)}
                        className={`w-full rounded-xl border p-3 ${ui.input}`}
                      >
                        {musicToolOptions.map((option) => (
                          <option key={option.id} value={option.id} disabled={!option.available}>
                            {option.label}
                          </option>
                        ))}
                      </select>
                    </div>
                  </div>
                  {musicModel.startsWith("bytedance/") &&
                    musicModel !== "bytedance/seed-audio-1-5-audio-separation" &&
                    musicModel !== "bytedance/seed-audio-1-5-video-dubbing" && (
                      <textarea
                        rows={4}
                        value={musicPrompt}
                        onChange={(e) => setMusicPrompt(e.target.value)}
                        placeholder="Describe the music or audio you want to generate..."
                        className={`w-full rounded-xl border p-4 ${ui.input}`}
                      />
                    )}
                  {musicModel.startsWith("ai-music-api/") && (
                    <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
                      {(musicToolFields[musicModel] || []).map((field) => {
                        const value =
                          field.key === "prompt"
                            ? musicPrompt
                            : musicToolValues[field.key] ?? "";
                        const commonProps = {
                          id: `music-${field.key}`,
                          required: field.required,
                          className: `w-full rounded-xl border p-3 text-sm ${ui.input}`,
                        };
                        return (
                          <div key={field.key} className={field.type === "textarea" ? "sm:col-span-2" : ""}>
                            {field.type === "checkbox" ? (
                              <label className="flex min-h-11 items-center gap-2 text-sm">
                                <input
                                  type="checkbox"
                                  checked={value === true}
                                  onChange={(event) =>
                                    setMusicToolValues((current) => ({
                                      ...current,
                                      [field.key]: event.target.checked,
                                    }))
                                  }
                                  className="h-4 w-4 accent-indigo-500"
                                />
                                {field.label}
                              </label>
                            ) : (
                              <>
                                <label htmlFor={`music-${field.key}`} className="mb-1.5 block text-sm font-medium">
                                  {field.label}{field.required ? " *" : ""}
                                </label>
                                {field.type === "textarea" ? (
                                  <textarea
                                    {...commonProps}
                                    rows={field.key === "lyrics" ? 6 : 3}
                                    value={String(value)}
                                    placeholder={field.placeholder}
                                    onChange={(event) =>
                                      field.key === "prompt"
                                        ? setMusicPrompt(event.target.value)
                                        : setMusicToolValues((current) => ({
                                            ...current,
                                            [field.key]: event.target.value,
                                          }))
                                    }
                                  />
                                ) : field.type === "select" ? (
                                  <select
                                    {...commonProps}
                                    value={String(value)}
                                    onChange={(event) =>
                                      setMusicToolValues((current) => ({
                                        ...current,
                                        [field.key]: event.target.value,
                                      }))
                                    }
                                  >
                                    {(field.options || []).map((option) => (
                                      <option key={option} value={option}>
                                        {option || "Select"}
                                      </option>
                                    ))}
                                  </select>
                                ) : (
                                  <input
                                    {...commonProps}
                                    type={field.type || "text"}
                                    value={String(value)}
                                    placeholder={field.placeholder}
                                    min={field.type === "number" ? 0 : undefined}
                                    step={field.type === "number" ? "any" : undefined}
                                    onChange={(event) =>
                                      setMusicToolValues((current) => ({
                                        ...current,
                                        [field.key]: event.target.value,
                                      }))
                                    }
                                  />
                                )}
                              </>
                            )}
                          </div>
                        );
                      })}
                    </div>
                  )}

                  {(musicModel === "bytedance/seed-audio-1-5-video-to-audio" ||
                    musicModel === "bytedance/seed-audio-1-5-video-dubbing" ||
                    musicModel === "bytedance/seed-audio-1-5-audio-separation") && (
                    <div className="flex gap-2">
                      <input
                        type="url"
                        value={audioSourceUrl}
                        onChange={(e) => setAudioSourceUrl(e.target.value)}
                        placeholder={
                          musicModel === "bytedance/seed-audio-1-5-audio-separation"
                            ? "Public HTTPS audio file URL"
                            : "Public HTTPS video file URL"
                        }
                        className={`flex-1 rounded-xl border p-3 text-sm ${ui.input}`}
                      />
                    </div>
                  )}
                  {musicModel.startsWith("bytedance/") && (
                    <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
                      <div>
                        <label className="mb-2 block text-sm font-medium">Duration (seconds)</label>
                        <input
                          type="number"
                          min={1}
                          max={600}
                          value={audioDurationSeconds}
                          onChange={(e) => setAudioDurationSeconds(e.target.value)}
                          className={`w-full rounded-xl border p-3 ${ui.input}`}
                        />
                      </div>
                      {musicModel === "bytedance/seed-audio-1-5-audio-separation" ? (
                        <div>
                          <label className="mb-2 block text-sm font-medium">Expected output tracks</label>
                          <input
                            type="number"
                            min={1}
                            max={8}
                            value={audioTrackCount}
                            onChange={(e) => setAudioTrackCount(e.target.value)}
                            className={`w-full rounded-xl border p-3 ${ui.input}`}
                          />
                        </div>
                      ) : musicModel === "bytedance/seed-audio-1-5-video-dubbing" ? (
                        <div>
                          <label className="mb-2 block text-sm font-medium">Target language code</label>
                          <input
                            value={audioTargetLanguage}
                            onChange={(e) => setAudioTargetLanguage(e.target.value)}
                            placeholder="e.g. en, ml, hi"
                            className={`w-full rounded-xl border p-3 ${ui.input}`}
                          />
                        </div>
                      ) : null}
                    </div>
                  )}

                  <div className={`rounded-xl border p-4 ${ui.surface}`}>
                    <h3 className="mb-3 text-sm font-bold">Music & Audio customer rates</h3>
                    <div className="grid max-h-64 grid-cols-1 gap-2 overflow-y-auto text-xs sm:grid-cols-2">
                      {modelRateCatalog
                        .filter((item) => item.category === "Music" || item.category === "Audio")
                        .map(({ modelId, name, rate }) => (
                          <div key={modelId} className="rounded-lg border border-white/10 p-3">
                            <span className="block font-semibold">{name}</span>
                            <span className={ui.muted}>{rate}</span>
                          </div>
                        ))}
                    </div>
                    <p className="mt-3 text-sm font-semibold">Estimated charge: ₹{estimatedAudioCharge}</p>
                    <p className={`mt-1 text-xs ${ui.muted}`}>
                      Failed tasks are not charged. Some voice and mashup tools remain disabled because KIE has not published a verifiable task schema.
                    </p>
                  </div>

                  <button
                    onClick={handleGenerateMusic}
                    disabled={
                      generatingMusic ||
                      musicToolOptions.find((option) => option.id === musicModel)?.available === false ||
                      (musicModel.startsWith("ai-music-api/") &&
                        (musicToolFields[musicModel] || []).some((field) => {
                          if (!field.required) return false;
                          const value = field.key === "prompt" ? musicPrompt : musicToolValues[field.key];
                          return value === undefined || value === "" || value === false ||
                            (typeof value === "string" && !value.trim());
                        })) ||
                      ((musicModel === "ai-music-api/generate" &&
                        musicToolValues.custom_mode !== true) &&
                        !musicPrompt.trim()) ||
                      (musicModel === "ai-music-api/generate" &&
                        musicToolValues.custom_mode === true &&
                        (!String(musicToolValues.title || "").trim() ||
                          !["style", "lyrics", "negative_tags"].some((key) =>
                            String(musicToolValues[key] || "").trim()
                          ))) ||
                      (musicModel.startsWith("bytedance/") &&
                        musicModel !== "bytedance/seed-audio-1-5-audio-separation" &&
                        musicModel !== "bytedance/seed-audio-1-5-video-dubbing" &&
                        !musicPrompt.trim()) ||
                      (musicModel !== "ai-music-api/generate" &&
                        musicModel.startsWith("bytedance/") &&
                        musicModel !== "bytedance/seed-audio-1-5-text-to-audio" &&
                        !audioSourceUrl.trim())
                    }
                    className={`w-full rounded-xl bg-gradient-to-r p-4 font-bold text-white disabled:opacity-50 ${ui.accentBtn}`}
                  >
                    {generatingMusic ? "Generating audio..." : "Generate"}
                  </button>

                  {generatedMusic && (
                    <div className="space-y-3 rounded-xl border border-white/10 p-4">
                      <h3 className="font-bold">Generated Music</h3>
                      {musicModel === "ai-music-api/create-music-video" ? (
                        <video src={generatedMusic} controls playsInline className="max-h-[70vh] w-full rounded-xl bg-black" />
                      ) : (
                        <audio src={generatedMusic} controls className="w-full" />
                      )}
                      <a
                        href={generatedMusic}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="inline-block rounded-xl bg-indigo-600 px-4 py-2 text-sm text-white"
                      >
                        Download Audio
                      </a>
                    </div>
                  )}
                  {musicResult && (
                    <div className={`space-y-3 rounded-xl border p-4 ${ui.surface}`}>
                      <h3 className="font-bold">Task result</h3>
                      {musicResult.task_id && (
                        <p className="break-all text-xs">
                          <span className="font-semibold">Task ID:</span> {musicResult.task_id}
                        </p>
                      )}
                      {!!musicResult.audio_ids?.length && (
                        <p className="break-all text-xs">
                          <span className="font-semibold">Audio IDs:</span> {musicResult.audio_ids.join(", ")}
                        </p>
                      )}
                      {!!musicResult.media_urls?.length && (
                        <div className="space-y-1 text-xs">
                          {musicResult.media_urls.map((url, index) => (
                            <a
                              key={url}
                              href={url}
                              target="_blank"
                              rel="noopener noreferrer"
                              className="block break-all text-indigo-300 underline"
                            >
                              Open output {index + 1}
                            </a>
                          ))}
                        </div>
                      )}
                      {musicResult.result !== undefined && (
                        <details>
                          <summary className="cursor-pointer text-sm">Show complete task data</summary>
                          <pre className="mt-2 max-h-64 overflow-auto whitespace-pre-wrap break-words text-xs">
                            {JSON.stringify(musicResult.result, null, 2)}
                          </pre>
                        </details>
                      )}
                    </div>
                  )}
                </div>
              )}

              {statusMessage && (
                <div className="mt-4 rounded-xl border border-emerald-500/25 bg-emerald-500/10 px-4 py-3 text-sm text-emerald-300">
                  {statusMessage}
                </div>
              )}
              {error && (
                <div className="mt-4 rounded-xl border border-red-500/25 bg-red-500/10 px-4 py-3 text-sm text-red-300">
                  {error}
                </div>
              )}
            </div>

            {/* CHAT INPUT */}
            {activeTool === "AI Chat" && (
              <div className="relative mx-auto w-full max-w-3xl pb-2 pt-4">
                {attachedFile && (
                  <div
                    className={`mb-2 flex items-center justify-between rounded-xl border px-3 py-2.5 ${ui.card}`}
                  >
                    <div className="flex min-w-0 items-center gap-2">
                      {attachedFile.type === "application/pdf" ? (
                        <FileText
                          size={18}
                          className="flex-shrink-0 text-red-400"
                        />
                      ) : (
                        <ImageIcon
                          size={18}
                          className="flex-shrink-0 text-cyan-400"
                        />
                      )}
                      <span className="truncate text-xs">
                        {attachedFile.name}
                      </span>
                    </div>
                    <button
                      onClick={() => setAttachedFile(null)}
                      className="ml-2 rounded-lg p-1.5 text-slate-400 hover:bg-red-500/10 hover:text-red-400"
                      title="Remove attachment"
                    >
                      <Trash2 size={15} />
                    </button>
                  </div>
                )}
                <input
                  ref={fileInputRef}
                  type="file"
                  accept="image/jpeg,image/png,image/webp,application/pdf"
                  className="hidden"
                  onChange={(e) => {
                    handleFileSelect(e.target.files?.[0]);
                    e.currentTarget.value = "";
                  }}
                />
                <input
                  ref={cameraInputRef}
                  type="file"
                  accept="image/*"
                  capture="environment"
                  className="hidden"
                  onChange={(e) => {
                    handleFileSelect(e.target.files?.[0]);
                    e.currentTarget.value = "";
                  }}
                />
                <div className="mb-2 flex flex-wrap items-center gap-2">
                  <span className={`text-xs font-medium ${ui.muted}`}>
                    Chat model
                  </span>
                  <select
                    value={geminiChatSelection}
                    onChange={(e) =>
                      setGeminiChatSelection(e.target.value as GeminiChatSelection)
                    }
                    disabled={chatLoading}
                    aria-label="Gemini chat model"
                    className={`min-w-0 flex-1 rounded-lg border px-3 py-2 text-xs outline-none sm:flex-none ${ui.surface}`}
                  >
                    {geminiChatOptions.map((model) => (
                      <option key={model.id} value={model.id}>
                        {model.label}
                      </option>
                    ))}
                  </select>
                  <span className={`text-[11px] ${ui.muted}`}>
                    {geminiChatSelection === "gemini-3.8-flash"
                      ? "Token billing • max 2,048 output"
                      : geminiChatSelection === "gemini-4-neon"
                      ? "Token billing • max 2,048 output"
                      : "Existing configured default"}
                  </span>
                </div>
                <div
                  className={`flex items-center gap-1.5 rounded-2xl border p-2 shadow-xl backdrop-blur-xl sm:gap-2 ${ui.dock}`}
                >
                  <button
                    type="button"
                    onClick={() =>
                      !user ? openLoginModal() : fileInputRef.current?.click()
                    }
                    disabled={chatLoading}
                    title={t.attach}
                    className={`flex-shrink-0 rounded-xl p-2.5 transition hover:bg-white/5 ${ui.muted}`}
                  >
                    <Paperclip size={19} />
                  </button>
                  <button
                    type="button"
                    onClick={() =>
                      !user ? openLoginModal() : cameraInputRef.current?.click()
                    }
                    disabled={chatLoading}
                    title={t.camera}
                    className={`flex-shrink-0 rounded-xl p-2.5 transition hover:bg-white/5 ${ui.muted}`}
                  >
                    <Camera size={19} />
                  </button>
                  <input
                    ref={chatInputRef}
                    type="text"
                    value={prompt}
                    onChange={(e) => setPrompt(e.target.value)}
                    onKeyDown={(e) => {
                      if (e.key === "Enter" && !e.shiftKey) {
                        e.preventDefault();
                        handleSendChat();
                      }
                    }}
                    placeholder={t.placeholder}
                    disabled={chatLoading}
                    className="min-w-0 flex-1 bg-transparent px-2 py-2 text-sm outline-none placeholder:text-slate-500"
                  />
                  <button
                    type="button"
                    onClick={startVoiceInput}
                    disabled={chatLoading}
                    title={t.voice}
                    className={`flex-shrink-0 rounded-xl p-2.5 transition ${
                      isListening
                        ? "animate-pulse bg-red-500/15 text-red-400"
                        : `${ui.muted} hover:bg-white/5`
                    }`}
                  >
                    <Mic size={19} />
                  </button>
                  <button
                    type="button"
                    onClick={handleSendChat}
                    disabled={chatLoading || (!prompt.trim() && !attachedFile)}
                    title={t.send}
                    className={`flex-shrink-0 rounded-xl bg-gradient-to-br p-2.5 text-white transition disabled:cursor-not-allowed disabled:opacity-40 ${ui.accentBtn}`}
                  >
                    {chatLoading ? (
                      <Loader2 size={18} className="animate-spin" />
                    ) : (
                      <Send size={18} />
                    )}
                  </button>
                </div>
              </div>
            )}
            <footer
              className={`mt-4 flex flex-shrink-0 flex-col items-center justify-center gap-1 border-t px-4 py-3 text-center text-xs sm:flex-row sm:gap-2 ${ui.muted}`}
            >
              <a
                href="/privacy-policy"
                className="transition hover:text-cyan-400"
              >
                Privacy Policy
              </a>
              <span className="hidden sm:inline" aria-hidden="true">
                ·
              </span>
              <span>
                Powered by{" "}
                <a
                  href="https://ai.kpspoint.com"
                  target="_blank"
                  rel="noopener noreferrer"
                  className="font-medium transition hover:text-cyan-400"
                >
                  ai.kpspoint.com
                </a>
              </span>
            </footer>
          </div>
        </div>
      </div>

      {/* LOGIN MODAL WITH FAKE EMAIL CHECK */}
      {showLoginModal && (
        <div className="fixed inset-0 z-[100] flex items-center justify-center bg-black/70 p-4 backdrop-blur-sm">
          <div className="w-full max-w-md rounded-2xl border border-white/10 bg-[#121824] p-6 text-white shadow-2xl">
            <h2 className="mb-4 text-xl font-bold">Login with Email OTP</h2>
            {!otpSent ? (
              <>
                <input
                  type="email"
                  value={loginEmail}
                  onChange={(e) => setLoginEmail(e.target.value)}
                  placeholder="Enter email address"
                  className="w-full rounded-xl border border-white/10 bg-[#080b12] px-4 py-3 text-sm text-white outline-none"
                />
                <button
                  onClick={sendLoginOtp}
                  disabled={loginLoading}
                  className={`mt-4 w-full rounded-xl bg-gradient-to-r py-3 text-sm font-semibold text-white ${ui.accentBtn}`}
                >
                  {loginLoading ? "Sending OTP..." : "Send OTP"}
                </button>
              </>
            ) : (
              <>
                <input
                  type="text"
                  value={loginOtp}
                  onChange={(e) => setLoginOtp(e.target.value)}
                  placeholder="Enter OTP"
                  className="w-full rounded-xl border border-white/10 bg-[#080b12] px-4 py-3 text-sm text-white outline-none"
                />
                <button
                  onClick={verifyLoginOtp}
                  disabled={loginLoading}
                  className={`mt-4 w-full rounded-xl bg-gradient-to-r py-3 text-sm font-semibold text-white ${ui.accentBtn}`}
                >
                  {loginLoading ? "Verifying..." : "Verify & Login"}
                </button>
              </>
            )}
            {loginError && <p className="mt-3 text-red-400">{loginError}</p>}
            <button
              onClick={() => setShowLoginModal(false)}
              className="mt-4 w-full py-2 text-slate-400"
            >
              Cancel
            </button>
          </div>
        </div>
      )}
    </main>
  );
}
