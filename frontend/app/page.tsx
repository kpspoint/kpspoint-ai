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
} from "lucide-react";
import { supabase } from "@/lib/supabase";

const API_URL = "https://api.kpspoint.com";

// Blocked fake / disposable email domains to prevent multi-account abuse
const BLOCKED_EMAIL_DOMAINS = [
  "mailinator.com",
  "tempmail.com",
  "guerrillamail.com",
  "10minutemail.com",
  "trashmail.com",
  "dispostable.com",
  "yopmail.com",
  "getnada.com",
];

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
  { category: "Video", name: "WAN 2.1 Image-to-Video 480p", modelId: "wavespeedai/wan-2.1-i2v-480p", rate: "5-second generator: ₹64.13 • 4s ₹51.30 • 10s ₹128.25 • 15s ₹192.38 • 20s ₹256.50 • 30s ₹384.75" },
  { category: "Video", name: "Kling 4.5 Image-to-Video (fal.ai)", modelId: "kling/v4.5-preview/image-to-video", rate: "480p Draft ₹9/sec • 1080p ₹35/sec • optional end frame" },
  { category: "Audio", name: "Seed Audio Text-to-Audio", modelId: "bytedance/seed-audio-1-5-text-to-audio", rate: "₹19.80/min • 30 sec ₹9.90" },
  { category: "Audio", name: "Seed Audio Video-to-Audio", modelId: "bytedance/seed-audio-1-5-video-to-audio", rate: "₹115.80/min • 30 sec ₹57.90" },
  { category: "Audio", name: "Seed Audio Video Dubbing", modelId: "bytedance/seed-audio-1-5-video-dubbing", rate: "₹77.40/min • 30 sec ₹38.70" },
  { category: "Audio", name: "Seed Audio Separation", modelId: "bytedance/seed-audio-1-5-audio-separation", rate: "₹6.42 per total output-track minute" },
  { category: "Audio", name: "Gemini 3.8 Flash TTS", modelId: "google/gemini-3-8-flash-tts", rate: "Approx ₹1.80/min audio" },
  { category: "Audio", name: "Gemini 3.8 Flash-Lite TTS", modelId: "google/gemini-3-8-flash-lite-tts", rate: "Approx ₹1.20/min audio" },
  { category: "Audio", name: "Gemini Live Voice", modelId: "gemini-live-1", rate: "Audio ₹5/min • live audio + video ₹8/min" },
  { category: "Music", name: "KIE Music API", modelId: "ai-music-api/generate", rate: "Normal ₹8.55 • Max mode ₹17.10 / request" },
  { category: "Music", name: "KIE Generate Voice", modelId: "ai-music-api/generate-voice", rate: "₹8.55 / ₹17.10" },
  { category: "Music", name: "KIE Create Voice", modelId: "ai-music-api/create-voice", rate: "Free / ₹0 per request" },
  { category: "Music", name: "KIE Remove FX", modelId: "ai-music-api/remove-fx", rate: "₹8.55 normal • ₹17.10 max" },
  { category: "Music", name: "KIE Speech", modelId: "ai-music-api/speech", rate: "₹8.55 / request" },
  { category: "Music", name: "KIE Extend Music", modelId: "ai-music-api/extend", rate: "Normal ₹8.55 • Max ₹17.10 / request" },
  { category: "Music", name: "KIE Sound Effects", modelId: "ai-music-api/sounds", rate: "₹1.78 / request" },
  { category: "Music", name: "KIE Generate Persona", modelId: "ai-music-api/generate-persona", rate: "Free / ₹0" },
  { category: "Music", name: "KIE Timestamped Lyrics", modelId: "ai-music-api/timeStamped-lyrics", rate: "₹0.36 / request" },
  { category: "Music", name: "KIE Check Voice", modelId: "ai-music-api/check-voice", rate: "Free / ₹0" },
  { category: "Music", name: "KIE Replace Section", modelId: "ai-music-api/replace-section", rate: "Normal ₹3.56 • Max ₹7.13 / request" },
  { category: "Music", name: "KIE Cover Generate", modelId: "ai-music-api/cover-generate", rate: "Free / ₹0" },
  { category: "Music", name: "KIE Generate Lyrics", modelId: "ai-music-api/generate-lyrics", rate: "₹1 / request" },
  { category: "Music", name: "KIE Boost Music Style", modelId: "ai-music-api/boost-music-style", rate: "₹1 / request" },
  { category: "Music", name: "KIE Add Vocals", modelId: "ai-music-api/add-vocals", rate: "Normal ₹8.55 • Max ₹17.10 / request" },
  { category: "Music", name: "KIE Separate Vocals", modelId: "ai-music-api/separate-vocals", rate: "Vocal ₹7.13 • Advanced split ₹14.25 • Multi-stem ₹35.63" },
  { category: "Music", name: "KIE Generate MIDI", modelId: "ai-music-api/generate-midi-from-audio", rate: "Free / ₹0" },
  { category: "Music", name: "KIE Mashup", modelId: "ai-music-api/mashup", rate: "₹8.55 / ₹17.10" },
  { category: "Music", name: "KIE Create Music Video", modelId: "ai-music-api/create-music-video", rate: "₹1.43 / request" },
  { category: "Music", name: "KIE Upload & Extend Audio", modelId: "ai-music-api/upload-and-extend-audio", rate: "Normal ₹8.55 • Max ₹17.10 / request" },
  { category: "Music", name: "KIE Upload & Cover Audio", modelId: "ai-music-api/upload-and-cover-audio", rate: "Normal ₹8.55 • Max ₹17.10 / request" },
  { category: "Music", name: "KIE Add Instrumental", modelId: "ai-music-api/add-instrumental", rate: "Normal ₹8.55 • Max ₹17.10 / request" },
  { category: "Music", name: "KIE Convert to WAV", modelId: "ai-music-api/convert-to-wav-format", rate: "₹1 / request" },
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
  { id: "ai-music-api/create-music-video", label: "KIE — Create Music Video", available: true },
  { id: "ai-music-api/upload-and-extend-audio", label: "KIE — Upload & Extend Audio", available: true },
  { id: "ai-music-api/upload-and-cover-audio", label: "KIE — Upload & Cover Audio", available: true },
  { id: "ai-music-api/add-instrumental", label: "KIE — Add Instrumental", available: true },
  { id: "ai-music-api/convert-to-wav-format", label: "KIE — Convert to WAV", available: true },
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
    { key: "prompt", label: "Song description", type: "textarea", placeholder: "Describe the song" },
    { key: "title", label: "Title", type: "text", placeholder: "Custom Mode: Title" },
    { key: "style", label: "Style", type: "textarea", placeholder: "Music style" },
    { key: "lyrics", label: "Lyrics", type: "textarea", placeholder: "Lyrics" },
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
  { id: "nano-banana-3-layer-decomposition", label: "Nano Banana 3 Layer Decomposition" },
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
  "nano-banana-3-layer-decomposition": { "1K": 3.8, "2K": 5.7, "4K": 8.55, "8K": 17.1 },
  "nano-banana-3-upscale": { "1K": 3.8, "2K": 5.7, "4K": 8.55, "8K": 17.1 },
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
  { id: "bytedance/seedance-2.6/reference-to-video", label: "Seedance 2.6 Reference-to-Video (fal.ai)" },
  { id: "pixverse-v7", label: "PixVerse V7" },
  { id: "kling-4-5-preview", label: "Kling 4.5 Preview" },
  { id: "muse-video-2", label: "Meta Muse Video 2" },
  { id: "h3-max", label: "MiniMax H3 Max" },
  { id: "ltx/2-5-fast-image-to-video", label: "LTX 2.5 Fast Image-to-Video" },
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

const supportedLanguages = [
  "English", "Malayalam", "Tamil", "Hindi", "Arabic", "Urdu", "Kannada", "Telugu",
];

export default function Home() {
  const [user, setUser] = useState<any>(null);
  const [accountOpen, setAccountOpen] = useState(false);
  const [activeTool, setActiveTool] = useState("AI Chat");
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [theme, setTheme] = useState<ThemeMode>("aurora");
  const [language, setLanguage] = useState("English");
  const [geminiChatSelection, setGeminiChatSelection] = useState<GeminiChatSelection>("default");
  const [credits, setCredits] = useState<number | null>(null);

  const [prompt, setPrompt] = useState("");
  const [chatMessages, setChatMessages] = useState<ChatMessage[]>([]);
  const [chatLoading, setChatLoading] = useState(false);
  const [attachedFile, setAttachedFile] = useState<File | null>(null);
  const [conversations, setConversations] = useState<Conversation[]>([]);
  const [currentConversationId, setCurrentConversationId] = useState<string | null>(null);
  const [historyLoading, setHistoryLoading] = useState(false);

  // Secure Login with Anti-Fake & Device Binding
  const [showLoginModal, setShowLoginModal] = useState(false);
  const [loginEmail, setLoginEmail] = useState("");
  const [loginOtp, setLoginOtp] = useState("");
  const [otpSent, setOtpSent] = useState(false);
  const [loginLoading, setLoginLoading] = useState(false);
  const [loginError, setLoginError] = useState("");

  const fileInputRef = useRef<HTMLInputElement>(null);
  const chatInputRef = useRef<HTMLInputElement>(null);
  const chatEndRef = useRef<HTMLDivElement>(null);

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
      welcome: "KPS POINT AI-ലേക്ക് സ്വാഗതം",
      ask: "എന്താണ് ചോദിക്കേണ്ടത്?",
      placeholder: "നിങ്ങളുടെ ചോദ്യം ഇവിടെ എഴുതുക...",
      thinking: "AI ചിന്തിക്കുന്നു...",
      send: "സന്ദേശം അയക്കുക",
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
      welcome: "Welcome to KPS POINT AI",
      ask: "What would you like to ask?",
      placeholder: "Type your question here...",
      thinking: "AI is thinking...",
      send: "Send message",
    },
  };

  const t = translations[language] || translations.English;

  const ui = {
    aurora: {
      shell: "bg-[#04060d] text-slate-100",
      sidebar: "border-cyan-500/20 bg-[#070b18]/98 shadow-2xl",
      header: "border-cyan-500/20 bg-[#060a16]/95 backdrop-blur-xl",
      surface: "border-white/15 bg-[#0f172a]/90",
      card: "border-white/15 bg-[#0d1527]/95 shadow-2xl",
      muted: "text-slate-400",
      input: "border-white/15 bg-[#0f172a] text-white",
      dock: "border-cyan-400/30 bg-[#0a1020]/95",
      accentBtn: "from-cyan-500 to-indigo-600 text-white shadow-lg",
      activeNav: "border-cyan-400/40 bg-cyan-500/20 text-cyan-200",
      userBubble: "bg-cyan-600 text-white",
    },
  }[theme] || {
    shell: "bg-[#04060d] text-slate-100",
    sidebar: "border-cyan-500/20 bg-[#070b18]/98",
    header: "border-cyan-500/20 bg-[#060a16]/95",
    surface: "border-white/15 bg-[#0f172a]/90",
    card: "border-white/15 bg-[#0d1527]/95",
    muted: "text-slate-400",
    input: "border-white/15 bg-[#0f172a] text-white",
    dock: "border-cyan-400/30 bg-[#0a1020]/95",
    accentBtn: "from-cyan-500 to-indigo-600 text-white",
    activeNav: "border-cyan-400/40 bg-cyan-500/20 text-cyan-200",
    userBubble: "bg-cyan-600 text-white",
  };

  useEffect(() => {
    supabase.auth.getSession().then(({ data: { session } }) => {
      setUser(session?.user ?? null);
    });
  }, []);

  const sendLoginOtp = async () => {
    const cleanEmail = loginEmail.trim().toLowerCase();
    const domain = cleanEmail.split("@")[1];

    if (!cleanEmail || !domain) {
      setLoginError("ദയവായി ശരിയായ ഇമെയിൽ നൽകുക.");
      return;
    }

    if (BLOCKED_EMAIL_DOMAINS.includes(domain)) {
      setLoginError("താൽക്കാലികമായോ വ്യാജമായോ ഉള്ള ഇമെയിലുകൾ അനുവദനീയമല്ല.");
      return;
    }

    const deviceKey = "kpspoint_device_registered_email";
    const registeredEmailOnDevice = localStorage.getItem(deviceKey);
    if (registeredEmailOnDevice && registeredEmailOnDevice !== cleanEmail) {
      setLoginError("ഈ ഡിവൈസിൽ മറ്റൊരു അക്കൗണ്ട് രജിസ്റ്റർ ചെയ്തിട്ടുണ്ട്. ഒരു ഡിവൈസിൽ ഒരു അക്കൗണ്ട് മാത്രം.");
      return;
    }

    setLoginLoading(true);
    setLoginError("");

    try {
      const { error: otpError } = await supabase.auth.signInWithOtp({
        email: cleanEmail,
        options: { shouldCreateUser: true },
      });
      if (otpError) throw otpError;

      localStorage.setItem(deviceKey, cleanEmail);
      setLoginEmail(cleanEmail);
      setOtpSent(true);
    } catch (err: any) {
      setLoginError(err?.message || "OTP അയക്കാൻ കഴിഞ്ഞില്ല.");
    } finally {
      setLoginLoading(false);
    }
  };

  const verifyLoginOtp = async () => {
    const token = loginOtp.trim();
    if (!token) {
      setLoginError("OTP നൽകുക.");
      return;
    }

    setLoginLoading(true);
    setLoginError("");

    try {
      const { error: verifyError } = await supabase.auth.verifyOtp({
        email: loginEmail.trim().toLowerCase(),
        token,
        type: "email",
      });
      if (verifyError) throw verifyError;
      setShowLoginModal(false);
      setOtpSent(false);
    } catch (err: any) {
      setLoginError(err?.message || "OTP പരിശോധന പരാജയപ്പെട്ടു.");
    } finally {
      setLoginLoading(false);
    }
  };

  const openLoginModal = () => {
    setLoginError("");
    setShowLoginModal(true);
  };

  const startNewChat = () => {
    setCurrentConversationId(null);
    setChatMessages([]);
    setPrompt("");
    setActiveTool("AI Chat");
    setSidebarOpen(false);
  };

  const handleSendChat = async () => {
    if (!prompt.trim() || chatLoading) return;
    if (!user?.email) {
      openLoginModal();
      return;
    }

    const currentPrompt = prompt.trim();
    setChatLoading(true);
    setChatMessages((prev) => [...prev, { role: "user", content: currentPrompt }]);
    setPrompt("");

    try {
      const { data: { session } } = await supabase.auth.getSession();
      if (!session?.access_token) {
        openLoginModal();
        return;
      }

      const formData = new FormData();
      formData.append("prompt", currentPrompt);
      formData.append("email", user.email);
      formData.append("language", language);

      const response = await fetch(`${API_URL}/chat`, {
        method: "POST",
        headers: { Authorization: `Bearer ${session.access_token}` },
        body: formData,
      });

      const data = await response.json().catch(() => ({}));
      if (!response.ok) throw new Error(data.detail || "AI request failed.");

      setChatMessages((prev) => [...prev, { role: "assistant", content: data.reply }]);
      if (typeof data.remaining_credits === "number") setCredits(data.remaining_credits);
    } catch (err: any) {
      setChatMessages((prev) => [...prev, { role: "assistant", content: "ക്ഷമിക്കൂ, അഭ്യർത്ഥന പൂർത്തിയാക്കാൻ കഴിഞ്ഞില്ല." }]);
    } finally {
      setChatLoading(false);
    }
  };

  return (
    <main className={`h-[100dvh] w-screen overflow-hidden font-sans antialiased ${ui.shell}`}>
      <div className="flex h-full w-full overflow-hidden">
        {sidebarOpen && (
          <button
            onClick={() => setSidebarOpen(false)}
            className="fixed inset-0 z-40 bg-black/70 backdrop-blur-sm lg:hidden"
          />
        )}

        {/* SIDEBAR - Larger Logo & Premium Look */}
        <aside className={`fixed inset-y-0 left-0 z-50 flex w-[285px] flex-col border-r transition-transform duration-300 lg:static lg:translate-x-0 ${ui.sidebar} ${sidebarOpen ? "translate-x-0" : "-translate-x-full"}`}>
          <div className="flex h-36 flex-shrink-0 items-center justify-between border-b border-white/15 px-6">
            <Image
              src="/kpspoint-logo.png"
              alt="KPS POINT AI"
              width={290}
              height={130}
              priority
              className="h-auto max-h-32 w-auto object-contain scale-110 transition-transform hover:scale-115"
            />
            <button onClick={() => setSidebarOpen(false)} className={`rounded-xl p-2.5 lg:hidden ${ui.muted}`}>
              <X size={22} />
            </button>
          </div>

          <div className="flex-shrink-0 px-5 pt-6">
            <button
              onClick={() => { setActiveTool("AI Chat"); setSidebarOpen(false); }}
              className={`mb-3 flex w-full items-center gap-3.5 rounded-2xl border px-4 py-3.5 text-base font-semibold transition ${ui.activeNav}`}
            >
              <LayoutDashboard size={20} />
              {t.dashboard}
            </button>

            <nav className="space-y-1.5">
              {tools.map((tool) => {
                const Icon = tool.icon;
                const selected = activeTool === tool.name;
                return (
                  <button
                    key={tool.name}
                    onClick={() => { setActiveTool(tool.name); setSidebarOpen(false); }}
                    className={`flex w-full items-center gap-3.5 rounded-2xl border px-4 py-3.5 text-sm font-medium transition ${
                      selected ? ui.activeNav : `border-transparent ${ui.muted} hover:bg-white/5 hover:text-white`
                    }`}
                  >
                    <Icon size={20} />
                    {tool.name}
                  </button>
                );
              })}
            </nav>
          </div>

          <div className="flex-shrink-0 border-t border-white/15 p-5">
            {user ? (
              <div className="flex items-center justify-between">
                <span className="max-w-[180px] truncate text-xs font-medium" title={user.email}>{user.email}</span>
                <button onClick={() => supabase.auth.signOut()} className="rounded-xl p-2 text-slate-400 hover:text-red-400" title="Logout">
                  <LogOut size={18} />
                </button>
              </div>
            ) : (
              <button onClick={openLoginModal} className={`w-full rounded-2xl border py-3 text-xs font-bold ${ui.surface}`}>
                Login with Email OTP
              </button>
            )}
          </div>
        </aside>

        {/* MAIN AREA */}
        <div className="flex h-full flex-1 flex-col overflow-hidden">
          <header className={`flex h-20 flex-shrink-0 items-center justify-between border-b px-6 backdrop-blur-2xl shadow-xl ${ui.header}`}>
            <h1 className="text-xl font-extrabold tracking-tight sm:text-2xl">{activeTool}</h1>
            {user && credits !== null && (
              <div className={`flex items-center gap-2 rounded-full border px-4 py-2 text-xs font-bold ${ui.surface}`}>
                <Coins size={16} className="text-amber-400" />
                <span>{credits} Credits</span>
              </div>
            )}
          </header>

          <div className="relative flex flex-1 flex-col justify-between overflow-y-auto p-6">
            <div className="relative mx-auto w-full max-w-4xl space-y-6">
              {activeTool === "AI Chat" && (
                <div className="space-y-6">
                  {chatMessages.length === 0 && (
                    <div className="py-16 text-center">
                      <div className={`mx-auto mb-6 flex h-32 w-32 items-center justify-center rounded-3xl border shadow-2xl ${ui.card}`}>
                        <Image src="/kpspoint-logo.png" alt="Logo" width={100} height={100} className="h-28 w-28 object-contain" />
                      </div>
                      <h2 className="text-3xl font-extrabold tracking-tight sm:text-4xl">{t.welcome}</h2>
                      <p className={`mt-2 text-base ${ui.muted}`}>{t.ask}</p>
                      {!user && (
                        <button onClick={openLoginModal} className={`mt-6 rounded-2xl bg-gradient-to-r px-6 py-3.5 text-sm font-bold text-white ${ui.accentBtn}`}>
                          Login to Start Chatting
                        </button>
                      )}
                    </div>
                  )}

                  {chatMessages.map((msg, index) => (
                    <div key={index} className={`flex ${msg.role === "user" ? "justify-end" : "justify-start"}`}>
                      <div className={`max-w-[85%] rounded-3xl border p-5 text-base leading-relaxed shadow-xl ${msg.role === "user" ? ui.userBubble : ui.card}`}>
                        <p className="whitespace-pre-wrap break-words">{msg.content}</p>
                      </div>
                    </div>
                  ))}

                  {chatLoading && (
                    <div className={`flex items-center gap-3 rounded-2xl border px-5 py-4 text-sm ${ui.card} ${ui.muted}`}>
                      <Loader2 size={20} className="animate-spin text-cyan-400" />
                      {t.thinking}
                    </div>
                  )}
                  <div ref={chatEndRef} />
                </div>
              )}

              {activeTool === "Models & Rates" && (
                <div className={`rounded-3xl border p-8 shadow-2xl ${ui.card}`}>
                  <h2 className="text-2xl font-extrabold mb-4">AI Models & Rates Catalog</h2>
                  <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
                    {modelRateCatalog.map((item, idx) => (
                      <div key={idx} className={`rounded-2xl border p-5 ${ui.surface}`}>
                        <span className="text-xs font-bold text-cyan-400 uppercase">{item.category}</span>
                        <h3 className="text-lg font-bold mt-1">{item.name}</h3>
                        <p className={`text-sm mt-2 ${ui.muted}`}>{item.rate}</p>
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </div>

            {activeTool === "AI Chat" && (
              <div className="relative mx-auto w-full max-w-4xl pt-4">
                <div className={`flex items-center gap-3 rounded-3xl border p-3 shadow-2xl backdrop-blur-2xl ${ui.dock}`}>
                  <input
                    ref={chatInputRef}
                    type="text"
                    value={prompt}
                    onChange={(e) => setPrompt(e.target.value)}
                    onKeyDown={(e) => e.key === "Enter" && handleSendChat()}
                    placeholder={t.placeholder}
                    disabled={chatLoading}
                    className="min-w-0 flex-1 bg-transparent px-4 py-3 text-base outline-none placeholder:text-slate-400"
                  />
                  <button
                    onClick={handleSendChat}
                    disabled={chatLoading || !prompt.trim()}
                    className={`rounded-2xl bg-gradient-to-r p-3.5 text-white transition disabled:opacity-40 ${ui.accentBtn}`}
                  >
                    {chatLoading ? <Loader2 size={20} className="animate-spin" /> : <Send size={20} />}
                  </button>
                </div>
              </div>
            )}
          </div>
        </div>
      </div>

      {/* LOGIN MODAL */}
      {showLoginModal && (
        <div className="fixed inset-0 z-[100] flex items-center justify-center bg-black/80 p-4 backdrop-blur-md">
          <div className="w-full max-w-md rounded-3xl border border-white/20 bg-[#0c1220] p-8 text-white shadow-2xl">
            <h2 className="mb-2 text-2xl font-extrabold">Secure Email Login</h2>
            <p className={`mb-6 text-xs ${ui.muted}`}>Temporary/fake emails and multiple accounts per device are restricted.</p>

            {!otpSent ? (
              <>
                <input
                  type="email"
                  value={loginEmail}
                  onChange={(e) => setLoginEmail(e.target.value)}
                  placeholder="Enter your email address"
                  className="w-full rounded-2xl border border-white/15 bg-[#060a16] px-4 py-3.5 text-sm outline-none focus:border-cyan-400"
                />
                <button
                  onClick={sendLoginOtp}
                  disabled={loginLoading}
                  className={`mt-5 w-full rounded-2xl bg-gradient-to-r py-3.5 text-sm font-bold text-white ${ui.accentBtn}`}
                >
                  {loginLoading ? "Sending OTP..." : "Send Verification OTP"}
                </button>
              </>
            ) : (
              <>
                <input
                  type="text"
                  value={loginOtp}
                  onChange={(e) => setLoginOtp(e.target.value)}
                  placeholder="Enter 6-digit OTP"
                  className="w-full rounded-2xl border border-white/15 bg-[#060a16] px-4 py-3.5 text-sm tracking-widest outline-none focus:border-cyan-400"
                />
                <button
                  onClick={verifyLoginOtp}
                  disabled={loginLoading}
                  className={`mt-5 w-full rounded-2xl bg-gradient-to-r py-3.5 text-sm font-bold text-white ${ui.accentBtn}`}
                >
                  {loginLoading ? "Verifying..." : "Verify & Login"}
                </button>
              </>
            )}

            {loginError && <p className="mt-4 text-xs font-semibold text-red-400">{loginError}</p>}

            <button onClick={() => setShowLoginModal(false)} className="mt-5 w-full py-2 text-xs font-medium text-slate-400 hover:text-white">
              Cancel
            </button>
          </div>
        </div>
      )}
    </main>
  );
}
