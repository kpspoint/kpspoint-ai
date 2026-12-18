"use client";

import { useEffect, useRef, useState } from "react";
import type { FormEvent } from "react";
import Image from "next/image";

import {
  MessageSquare,
  Image as ImageIcon,
  Video,
  Music,
  LayoutDashboard,
  Settings,
  Menu,
  X,
  Sparkles,
  Coins,
  History,
  HelpCircle,
  Crown,
  ArrowUpRight,
  WandSparkles,
  LogOut,
  Zap,
  ShieldCheck,
  Mic,
  Volume2,
  Square,
  Camera,
  Bell,
  Send,
} from "lucide-react";

import { supabase } from "@/lib/supabase";

const API_URL = "https://api.kpspoint.com";

const tools = [
  {
    name: "AI Chat",
    icon: MessageSquare,
    description: "Chat with AI and explore ideas.",
  },
  {
    name: "Image Studio",
    icon: ImageIcon,
    description: "Create beautiful AI images.",
  },
  {
    name: "Video Studio",
    icon: Video,
    description: "Bring your ideas to life.",
  },
  {
    name: "Music Studio",
    icon: Music,
    description: "Explore AI music creation.",
  },
];

export default function Home() {
  const [user, setUser] = useState<any>(null);
  const [checkingSession, setCheckingSession] = useState(true);

  const [email, setEmail] = useState("");
  const [otp, setOtp] = useState("");
  const [otpSent, setOtpSent] = useState(false);

  const [loading, setLoading] = useState(false);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");

  const [activeTool, setActiveTool] = useState("AI Chat");
  const [prompt, setPrompt] = useState("");
  const [sidebarOpen, setSidebarOpen] = useState(false);

  // IMAGE GENERATION
  const [generatedImage, setGeneratedImage] = useState("");
  const [creating, setCreating] = useState(false);

  // AI CHAT
  const [chatReply, setChatReply] = useState("");
  const [chatLoading, setChatLoading] = useState(false);

  // LANGUAGE
  const [language, setLanguage] = useState("English");

  // TRANSLATIONS
  const translations: Record<string, Record<string, string>> = {
    Malayalam: {
      chat: "AI ചാറ്റ്",
      image: "ഇമേജ് സ്റ്റുഡിയോ",
      video: "വീഡിയോ സ്റ്റുഡിയോ",
      music: "മ്യൂസിക് സ്റ്റുഡിയോ",
      create: "സൃഷ്ടിക്കുക",
      placeholder: "നിങ്ങളുടെ ചോദ്യം ഇവിടെ എഴുതുക...",
      history: "ചാറ്റ് ചരിത്രം",
      newChat: "പുതിയ ചാറ്റ്",
      dashboard: "ഡാഷ്ബോർഡ്",
      workspace: "വർക്ക്സ്പേസ്",
      aiTools: "AI ടൂളുകൾ",
      settings: "ക്രമീകരണങ്ങൾ",
      help: "സഹായം",
      logout: "ലോഗ് ഔട്ട്",
      credits: "ക്രെഡിറ്റുകൾ",
      welcome: "KPS POINT AI-ലേക്ക് സ്വാഗതം",
      ask: "എന്താണ് ചോദിക്കേണ്ടത്?",
      send: "സന്ദേശം അയക്കുക",
      generating: "ചിത്രം തയ്യാറാക്കുന്നു...",
      thinking: "AI ചിന്തിക്കുന്നു...",
      noChats: "മുൻ ചാറ്റുകൾ ഒന്നുമില്ല.",
    },
    English: {
      chat: "AI Chat",
      image: "Image Studio",
      video: "Video Studio",
      music: "Music Studio",
      create: "Create",
      placeholder: "Type your question here...",
      history: "Chat History",
      newChat: "New Chat",
      dashboard: "Dashboard",
      workspace: "Workspace",
      aiTools: "AI Tools",
      settings: "Settings",
      help: "Help Center",
      logout: "Logout",
      credits: "Credits",
      welcome: "Welcome to KPS POINT AI",
      ask: "What would you like to ask?",
      send: "Send Message",
      generating: "Generating Image...",
      thinking: "AI is thinking...",
      noChats: "No previous chats yet.",
    },
    Hindi: {
      chat: "AI चैट",
      image: "इमेज स्टूडियो",
      video: "वीडियो स्टूडियो",
      music: "म्यूजिक स्टूडियो",
      create: "बनाएं",
      placeholder: "अपना सवाल यहां लिखें...",
      history: "चैट इतिहास",
      newChat: "नई चैट",
      dashboard: "डैशबोर्ड",
      workspace: "वर्कस्पेस",
      aiTools: "AI टूल्स",
      settings: "सेटिंग्स",
      help: "सहायता",
      logout: "लॉग आउट",
      credits: "क्रेडिट",
      welcome: "KPS POINT AI में आपका स्वागत है",
      ask: "आप क्या पूछना चाहते हैं?",
      send: "संदेश भेजें",
      generating: "इमेज बनाई जा रही है...",
      thinking: "AI सोच रहा है...",
      noChats: "अभी कोई पुरानी चैट नहीं है।",
    },
    Arabic: {
      chat: "دردشة الذكاء الاصطناعي",
      image: "استوديو الصور",
      video: "استوديو الفيديو",
      music: "استوديو الموسيقى",
      create: "إنشاء",
      placeholder: "اكتب سؤالك هنا...",
      history: "سجل المحادثات",
      newChat: "محادثة جديدة",
      dashboard: "لوحة التحكم",
      workspace: "مساحة العمل",
      aiTools: "أدوات الذكاء الاصطناعي",
      settings: "الإعدادات",
      help: "مركز المساعدة",
      logout: "تسجيل الخروج",
      credits: "الرصيد",
      welcome: "مرحباً بك في KPS POINT AI",
      ask: "ماذا تريد أن تسأل؟",
      send: "إرسال الرسالة",
      generating: "جارٍ إنشاء الصورة...",
      thinking: "الذكاء الاصطناعي يفكر...",
      noChats: "لا توجد محادثات سابقة.",
    },
    Urdu: {
      chat: "اے آئی چیٹ",
      image: "امیج اسٹوڈیو",
      video: "ویڈیو اسٹوڈیو",
      music: "میوزک اسٹوڈیو",
      create: "بنائیں",
      placeholder: "اپنا سوال یہاں لکھیں...",
      history: "چیٹ ہسٹری",
      newChat: "نئی چیٹ",
      dashboard: "ڈیش بورڈ",
      workspace: "ورک اسپیس",
      aiTools: "اے آئی ٹولز",
      settings: "ترتیبات",
      help: "مدد",
      logout: "لاگ آؤٹ",
      credits: "کریڈٹس",
      welcome: "KPS POINT AI میں خوش آمدید",
      ask: "آپ کیا پوچھنا چاہتے ہیں؟",
      send: "پیغام بھیجیں",
      generating: "تصویر بن رہی ہے...",
      thinking: "AI سوچ رہا ہے...",
      noChats: "ابھی کوئی پرانی چیٹ نہیں ہے۔",
    },
  };

  const t = translations[language] || translations.English;

  // TOOL TRANSLATION
  function getToolLabel(toolName: string) {
    switch (toolName) {
      case "AI Chat":
        return t.chat;
      case "Image Studio":
        return t.image;
      case "Video Studio":
        return t.video;
      case "Music Studio":
        return t.music;
      default:
        return toolName;
    }
  }

  // GEMINI MODEL
  const [selectedModel, setSelectedModel] = useState(
    "gemini-3.5-flash-lite"
  );

  // CHAT HISTORY
  const [conversationId, setConversationId] = useState<string | null>(null);
  const [conversations, setConversations] = useState<any[]>([]);
  const [chatMessages, setChatMessages] = useState<any[]>([]);
  const [historyLoading, setHistoryLoading] = useState(false);

  // FILE UPLOAD
  const [attachedFile, setAttachedFile] = useState<File | null>(null);
  const [isListening, setIsListening] = useState(false);
  const [speakingMessage, setSpeakingMessage] = useState(false);
  const chatEndRef = useRef<HTMLDivElement | null>(null);
  const recognitionRef = useRef<any>(null);

  // USER CREDITS
  const [credits, setCredits] = useState<number | null>(null);

  // ADMIN NOTIFICATIONS
  const ADMIN_EMAIL = "houseyardcontact@gmail.com";

  const isAdmin =
  user?.email?.toLowerCase() === ADMIN_EMAIL.toLowerCase();

  const [adminPanelOpen, setAdminPanelOpen] = useState(false);
  const [notificationEmail, setNotificationEmail] = useState("");
  const [notificationTitle, setNotificationTitle] = useState("");
  const [notificationMessage, setNotificationMessage] = useState("");
  const [notificationSendEmail, setNotificationSendEmail] = useState(true);
  const [notificationSending, setNotificationSending] = useState(false);

  // AUTH SESSION
  useEffect(() => {
    supabase.auth.getSession().then(({ data, error }) => {
      if (!error) {
        setUser(data.session?.user ?? null);
      }

      setCheckingSession(false);
    });

    const {
      data: { subscription },
    } = supabase.auth.onAuthStateChange((_event, session) => {
      setUser(session?.user ?? null);
    });

    return () => subscription.unsubscribe();
  }, []);

  // LOAD USER CREDITS

  // LOAD USER CREDITS
  useEffect(() => {
    if (!user?.email) {
      setCredits(null);
      return;
    }

    let cancelled = false;

    async function loadCredits() {
      try {
        const { data: sessionData, error: sessionError } =
          await supabase.auth.getSession();

        if (sessionError || !sessionData.session?.access_token) {
          throw new Error("Authentication required.");
        }

        const response = await fetch(`${API_URL}/credits`, {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
            Authorization: `Bearer ${sessionData.session.access_token}`,
          },
          body: JSON.stringify({
            email: user.email,
          }),
        });

        const data = await response.json();

        if (!response.ok) {
          throw new Error(data.detail || "Unable to load credits.");
        }

        if (!cancelled && typeof data.credits === "number") {
          setCredits(data.credits);
        }
      } catch {
        if (!cancelled) {
          setCredits(null);
        }
      }
    }

    loadCredits();

    return () => {
      cancelled = true;
    };
  }, [user]);


  

      

  // SEND OTP
  async function sendOtp(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();

    setError("");
    setMessage("");

    const cleanEmail = email.trim().toLowerCase();

    if (!cleanEmail || !cleanEmail.includes("@")) {
      setError("Please enter a valid email address.");
      return;
    }

    setLoading(true);

    try {
      const { error } = await supabase.auth.signInWithOtp({
        email: cleanEmail,
        options: {
          shouldCreateUser: true,
        },
      });

      if (error) {
        throw error;
      }

      setEmail(cleanEmail);
      setOtpSent(true);
      setMessage("OTP sent. Please check your email.");
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Unable to send OTP."
      );
    } finally {
      setLoading(false);
    }
  }

  // VERIFY OTP
  async function verifyOtp(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();

    setError("");
    setMessage("");

    if (otp.trim().length !== 8) {
      setError("Please enter the 8-digit OTP.");
      return;
    }

    setLoading(true);

    try {
      const { data, error } = await supabase.auth.verifyOtp({
        email: email.trim().toLowerCase(),
        token: otp.trim(),
        type: "email",
      });

      if (error) {
        throw error;
      }

      setUser(data.user);
      setMessage("Login successful!");
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "OTP verification failed."
      );
    } finally {
      setLoading(false);
    }
  }

  // LOGOUT
  async function logout() {
    setLoading(true);

    const { error } = await supabase.auth.signOut();

    setLoading(false);

    if (error) {
      setError(error.message);
    } else {
      setUser(null);
      setEmail("");
      setOtp("");
      setOtpSent(false);
      setPrompt("");
      setGeneratedImage("");
      setChatReply("");
      setChatMessages([]);
      setConversationId(null);
      setCredits(null);
      setMessage("");
      setError("");
    }
  }



  // SEND ADMIN NOTIFICATION
async function sendAdminNotification(e: FormEvent<HTMLFormElement>) {
  e.preventDefault();

  setError("");
  setMessage("");
  setNotificationSending(true);

  try {
    const { data: sessionData, error: sessionError } =
      await supabase.auth.getSession();

    const token = sessionData.session?.access_token;

    if (sessionError || !token) {
      throw new Error("Authentication required. Please login again.");
    }

    const response = await fetch(`${API_URL}/admin/notifications`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        Authorization: `Bearer ${token}`,
      },
      body: JSON.stringify({
        user_email: notificationEmail.trim() || null,
        title: notificationTitle.trim(),
        message: notificationMessage.trim(),
        type: "general",
        send_email: notificationSendEmail,
      }),
    });

    const data = await response.json();

    if (!response.ok) {
      throw new Error(data.detail || "Unable to send notification.");
    }

    setMessage(
      `Notification created successfully for ${data.recipient_count} user(s).`
    );

    setNotificationEmail("");
    setNotificationTitle("");
    setNotificationMessage("");
  } catch (err) {
    setError(
      err instanceof Error ? err.message : "Notification sending failed."
    );
  } finally {
    setNotificationSending(false);
  }
}

  // LOAD CHAT HISTORY
 async function loadConversations() {
  if (!user?.email) return;

  setHistoryLoading(true);

  try {
    const { data: sessionData, error: sessionError } =
      await supabase.auth.getSession();

    if (sessionError || !sessionData.session?.access_token) {
      throw new Error("Authentication required. Please login again.");
    }

    const response = await fetch(
      `${API_URL}/conversations?email=${encodeURIComponent(user.email)}`,
      {
        method: "GET",
        headers: {
          Authorization: `Bearer ${sessionData.session.access_token}`,
        },
      }
    );

    const data = await response.json();

    if (!response.ok) {
      throw new Error(data.detail || "Unable to load chat history.");
    }

    setConversations(data.conversations || []);
  } catch (err) {
    setError(
      err instanceof Error ? err.message : "History loading failed."
    );
  } finally {
    setHistoryLoading(false);
  }
}
  
  // START NEW CHAT
  async function startNewChat() {
    if (!user?.email) return;

    setError("");
    setMessage("");

    try {
      const { data: sessionData, error: sessionError } =
        await supabase.auth.getSession();

      if (sessionError || !sessionData.session?.access_token) {
        throw new Error("Authentication required. Please login again.");
      }

      const response = await fetch(`${API_URL}/conversations`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${sessionData.session.access_token}`,
        },
        body: JSON.stringify({
          email: user.email,
          title: "New Chat",
        }),
      });

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.detail || "Could not create new chat.");
      }

      setConversationId(data.conversation.id);
      setChatMessages([]);
      setChatReply("");
      setPrompt("");
      setGeneratedImage("");
      setActiveTool("AI Chat");
      setAttachedFile(null);
      setMessage("New chat started.");

      await loadConversations();
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Could not start chat."
      );
    }
  }

  // OPEN OLD CHAT
  async function openConversation(id: string) {
    if (!user?.email) return;

    setHistoryLoading(true);
    setError("");
    setMessage("");

    try {
      const { data: sessionData, error: sessionError } =
        await supabase.auth.getSession();

      if (sessionError || !sessionData.session?.access_token) {
        throw new Error("Authentication required. Please login again.");
      }

      const response = await fetch(
        `${API_URL}/conversations/${id}/messages?email=${encodeURIComponent(user.email)}`,
        {
          method: "GET",
          headers: {
            Authorization: `Bearer ${sessionData.session.access_token}`,
          },
        }
      );

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.detail || "Unable to open conversation.");
      }

      const messages = data.messages || [];

      setConversationId(id);
      setChatMessages(messages);

      const lastAssistantMessage = [...messages]
        .reverse()
        .find((item: any) => item.role === "assistant");

      setChatReply(lastAssistantMessage?.content || "");
      setPrompt("");
      setGeneratedImage("");
      setActiveTool("AI Chat");
      setSidebarOpen(false);
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Could not open conversation."
      );
    } finally {
      setHistoryLoading(false);
    }
  }

  // Keep the newest chat message visible.
  useEffect(() => {
    chatEndRef.current?.scrollIntoView({ behavior: "smooth", block: "end" });
  }, [chatMessages, chatLoading]);

  // BROWSER VOICE INPUT (no separate API key required)
  function startVoiceInput() {
    if (typeof window === "undefined") return;
    const SpeechRecognition = (window as any).SpeechRecognition || (window as any).webkitSpeechRecognition;
    if (!SpeechRecognition) {
      setError("Voice input is not supported in this browser. Please try Chrome.");
      return;
    }
    if (isListening) {
      recognitionRef.current?.stop();
      setIsListening(false);
      return;
    }
    const recognition = new SpeechRecognition();
    recognition.lang = ({ Malayalam: "ml-IN", English: "en-US", Hindi: "hi-IN", Arabic: "ar-SA", Urdu: "ur-PK" } as Record<string, string>)[language] || "en-US";
    recognition.interimResults = true;
    recognition.continuous = false;
    recognition.onresult = (event: any) => {
      let transcript = "";
      for (let i = event.resultIndex; i < event.results.length; i++) transcript += event.results[i][0].transcript;
      setPrompt(transcript);
    };
    recognition.onerror = () => { setIsListening(false); setError("Could not capture voice. Please check microphone permission and try again."); };
    recognition.onend = () => setIsListening(false);
    recognitionRef.current = recognition;
    setError("");
    setIsListening(true);
    recognition.start();
  }

  // AI reply read aloud using the device's speech engine.
  function speakReply(content: string) {
    if (typeof window === "undefined" || !("speechSynthesis" in window)) {
      setError("Voice playback is not supported in this browser.");
      return;
    }
    window.speechSynthesis.cancel();
    const utterance = new SpeechSynthesisUtterance(content);
    utterance.lang = ({ Malayalam: "ml-IN", English: "en-US", Hindi: "hi-IN", Arabic: "ar-SA", Urdu: "ur-PK" } as Record<string, string>)[language] || "en-US";
    utterance.onstart = () => setSpeakingMessage(true);
    utterance.onend = () => setSpeakingMessage(false);
    utterance.onerror = () => setSpeakingMessage(false);
    window.speechSynthesis.speak(utterance);
  }

  // LOAD HISTORY AFTER LOGIN
  useEffect(() => {
    if (user?.email) {
      loadConversations();
    } else {
      setConversations([]);
    }
  }, [user?.email]);

  // IMAGE GENERATION
  async function generateImage() {
    if (!prompt.trim() || !user?.email) return;

    setCreating(true);
    setError("");
    setMessage("");
    setGeneratedImage("");
    setChatReply("");

    try {
      const { data: sessionData, error: sessionError } =
        await supabase.auth.getSession();

      if (sessionError || !sessionData.session?.access_token) {
        throw new Error("Authentication required. Please login again.");
      }

      const response = await fetch(`${API_URL}/generate-image-kie`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${sessionData.session.access_token}`,
        },
        body: JSON.stringify({
          email: user.email,
          prompt: prompt.trim(),
          resolution: "1K",
          aspect_ratio: "1:1",
          background: "auto",
        }),
      });

      const data = await response.json();

      if (!response.ok || data.success !== true) {
        throw new Error(
          data.detail || `Image generation failed (${response.status})`
        );
      }

      if (!data.image_url) {
        throw new Error("No image URL received from the API.");
      }

      setGeneratedImage(data.image_url);

      if (typeof data.remaining_credits === "number") {
        setCredits(data.remaining_credits);
      }

      setMessage("Image generated successfully!");
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Image generation failed."
      );
    } finally {
      setCreating(false);
    }
  }

  // AI CHAT
  async function sendChat() {
    if ((!prompt.trim() && !attachedFile) || !user?.email) return;

    setChatLoading(true);
    setError("");
    setMessage("");
    setChatReply("");

    try {
      const formData = new FormData();

      formData.append("prompt", prompt.trim() || "Please analyze the attached file and explain its contents.");
      formData.append("email", user.email);
      formData.append("language", language);
      formData.append("model", selectedModel);

      if (conversationId) {
        formData.append("conversation_id", conversationId);
      }

      if (attachedFile) {
        formData.append("file", attachedFile);
      }

          const { data: sessionData, error: sessionError } =
        await supabase.auth.getSession();

      if (sessionError || !sessionData.session?.access_token) {
        throw new Error("Authentication required. Please login again.");
      }

      const response = await fetch(`${API_URL}/chat`, {
        method: "POST",
        headers: {
          Authorization: `Bearer ${sessionData.session.access_token}`,
        },
        body: formData,
      });

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.detail || "AI Chat failed.");
      }

      setChatReply(data.reply || "No response received.");

      if (data.conversation_id) {
        setConversationId(data.conversation_id);
      }

      setChatMessages((previous) => [
        ...previous,
        { role: "user", content: prompt.trim() || `Please analyze: ${attachedFile?.name || "attached file"}` },
        { role: "assistant", content: data.reply || "" },
      ]);

      if (typeof data.remaining_credits === "number") {
        setCredits(data.remaining_credits);
      }

      setAttachedFile(null);
      setMessage("Message saved successfully!");

      await loadConversations();
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Chat failed."
      );
    } finally {
      setChatLoading(false);
    }
  }

  // ACTIVE TOOL
  const active = tools.find((tool) => tool.name === activeTool);
  const ActiveIcon = active?.icon || Sparkles;

  // LOADING SCREEN
  if (checkingSession) {
    return (
      <main className="flex min-h-screen items-center justify-center bg-[#080b12] text-white">
        <div className="text-center">
          <div className="mx-auto mb-5 h-10 w-10 animate-spin rounded-full border-2 border-white/10 border-t-blue-400" />
          <p className="text-sm text-slate-400">
            Loading KPS POINT AI Studio...
          </p>
        </div>
      </main>
    );
  }

  // LOGIN SCREEN
  if (!user) {
    return (
      <main className="relative flex min-h-screen items-center justify-center overflow-hidden bg-[#080b12] px-4 py-10 text-white">
        <div className="pointer-events-none absolute -left-32 top-10 h-80 w-80 rounded-full bg-blue-500/10 blur-[110px]" />

        <div className="pointer-events-none absolute -right-32 bottom-0 h-80 w-80 rounded-full bg-violet-500/10 blur-[110px]" />

        <section className="relative w-full max-w-md rounded-3xl border border-white/[0.09] bg-[#101722]/90 p-7 shadow-2xl shadow-black/40 backdrop-blur-xl sm:p-10">
          <div className="mb-8 flex justify-center">
            <Image
              src="/kpspoint-logo.png"
              alt="KPS POINT"
              width={190}
              height={110}
              priority
              className="h-auto max-h-24 w-auto object-contain"
            />
          </div>

          <div className="mb-8 text-center">
            <p className="text-xs font-semibold tracking-[4px] text-blue-400">
              AI STUDIO
            </p>

            <h1 className="mt-5 text-2xl font-bold">
              Welcome back
            </h1>

            <p className="mt-2 text-sm text-slate-400">
              Sign in securely with your email verification code.
            </p>
          </div>

          {!otpSent ? (
            <form onSubmit={sendOtp} className="space-y-4">
              <label className="block text-sm text-slate-300">
                Email address
              </label>

              <input
                type="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="Enter your email"
                required
                className="w-full rounded-xl border border-white/10 bg-[#080e18] px-4 py-3.5 text-sm outline-none transition focus:border-blue-400/60 focus:ring-2 focus:ring-blue-400/10"
              />

              <button
                type="submit"
                disabled={loading}
                className="w-full rounded-xl bg-blue-600 py-3.5 text-sm font-semibold transition duration-300 hover:bg-blue-500 hover:shadow-lg hover:shadow-blue-500/20 disabled:opacity-50"
              >
                {loading ? "Sending OTP..." : "Send verification code"}
              </button>
            </form>
          ) : (
            <form onSubmit={verifyOtp} className="space-y-4">
              <p className="text-sm text-slate-400">
                Enter the 8-digit code sent to{" "}
                <span className="text-blue-300">{email}</span>
              </p>

              <input
                type="text"
                inputMode="numeric"
                autoComplete="one-time-code"
                maxLength={8}
                value={otp}
                onChange={(e) =>
                  setOtp(e.target.value.replace(/\D/g, ""))
                }
                placeholder="00000000"
                required
                className="w-full rounded-xl border border-white/10 bg-[#080e18] px-4 py-4 text-center text-2xl tracking-[9px] outline-none focus:border-blue-400/60"
              />

              <button
                type="submit"
                disabled={loading || otp.length !== 8}
                className="w-full rounded-xl bg-blue-600 py-3.5 text-sm font-semibold transition hover:bg-blue-500 disabled:opacity-50"
              >
                {loading ? "Verifying..." : "Verify OTP & Login"}
              </button>

              <button
                type="button"
                onClick={() => {
                  setOtpSent(false);
                  setOtp("");
                  setError("");
                  setMessage("");
                }}
                className="w-full text-sm text-slate-400 hover:text-white"
              >
                Change email address
              </button>
            </form>
          )}

          {message && (
            <p className="mt-5 rounded-xl bg-emerald-500/10 p-3 text-center text-sm text-emerald-400">
              {message}
            </p>
          )}

          {error && (
            <p className="mt-5 rounded-xl bg-red-500/10 p-3 text-center text-sm text-red-400">
              {error}
            </p>
          )}

          <div className="mt-8 flex items-center justify-center gap-2 text-xs text-slate-500">
            <ShieldCheck size={14} />
            Secure email authentication
          </div>

          <p className="mt-5 text-center text-xs text-slate-600">
            © 2026 KPS POINT AI Studio
          </p>
        </section>
      </main>
    );
  }

  // MAIN DASHBOARD
  return (
    <main className="min-h-screen bg-[#080b12] text-white">
      <div className="flex min-h-screen">
        {/* MOBILE MENU OVERLAY */}
        {sidebarOpen && (
          <button
            aria-label="Close menu overlay"
            onClick={() => setSidebarOpen(false)}
            className="fixed inset-0 z-40 bg-black/70 backdrop-blur-sm lg:hidden"
          />
        )}

        {/* SIDEBAR */}
        <aside
          className={`fixed inset-y-0 left-0 z-50 flex w-[270px] flex-col border-r border-white/[0.07] bg-[#0d131d] transition-transform duration-300 lg:static lg:translate-x-0 ${
            sidebarOpen ? "translate-x-0" : "-translate-x-full"
          }`}
        >
          <div className="flex h-20 items-center justify-between border-b border-white/[0.07] px-5">
            <Image
              src="/kpspoint-logo.png"
              alt="KPS POINT"
              width={150}
              height={80}
              className="h-auto max-h-14 w-auto object-contain"
            />

            <button
              onClick={() => setSidebarOpen(false)}
              className="rounded-lg p-2 text-slate-400 hover:bg-white/5 lg:hidden"
              aria-label="Close menu"
            >
              <X size={20} />
            </button>
          </div>

          <div className="px-4 pt-7">
            <p className="mb-3 px-3 text-[10px] font-semibold uppercase tracking-[2px] text-slate-500">
              {t.workspace}
            </p>

            <button
              onClick={() => {
                setActiveTool("AI Chat");
                setSidebarOpen(false);
                setGeneratedImage("");
                setChatReply("");
                setMessage("");
                setError("");
              }}
              className="mb-2 flex w-full items-center gap-3 rounded-xl bg-blue-500/10 px-3 py-3 text-sm text-blue-300 transition hover:bg-blue-500/15"
            >
              <LayoutDashboard size={18} />
              {t.dashboard}
            </button>

            <p className="mb-3 mt-7 px-3 text-[10px] font-semibold uppercase tracking-[2px] text-slate-500">
              {t.aiTools}
            </p>

            <nav className="space-y-1">
              {tools.map((tool) => {
                const Icon = tool.icon;
                const selected = activeTool === tool.name;

                return (
                  <button
                    key={tool.name}
                    onClick={() => {
                      setActiveTool(tool.name);
                      setSidebarOpen(false);
                      setGeneratedImage("");
                      setChatReply("");
                      setMessage("");
                      setError("");
                    }}
                    className={`group flex w-full items-center gap-3 rounded-xl px-3 py-3 text-sm transition duration-200 ${
                      selected
                        ? "bg-white/[0.07] text-white"
                        : "text-slate-400 hover:bg-white/[0.04] hover:text-white"
                    }`}
                  >
                    <Icon
                      size={18}
                      className={
                        selected
                          ? "text-blue-400"
                          : "text-slate-500 group-hover:text-blue-300"
                      }
                    />

                    {getToolLabel(tool.name)}

                    {selected && (
                      <span className="ml-auto h-1.5 w-1.5 rounded-full bg-blue-400" />
                    )}
                  </button>
                );
              })}
            </nav>

            {isAdmin && (
              <button
                type="button"
                onClick={() => {
                  setAdminPanelOpen(!adminPanelOpen);
                  setSidebarOpen(false);
                }}
                className={`mt-4 flex w-full items-center gap-3 rounded-xl px-3 py-3 text-sm transition ${
                  adminPanelOpen
                    ? "bg-blue-500/10 text-blue-300"
                    : "text-slate-400 hover:bg-white/[0.05] hover:text-white"
                }`}
              >
                <Bell size={18} />
                Admin Notifications
              </button>
            )}
          </div>

          {/* CHAT HISTORY */}
          <div className="px-4 pt-6">
            <div className="mb-3 flex items-center justify-between">
              <p className="px-3 text-[10px] font-semibold uppercase tracking-[2px] text-slate-500">
                {t.history}
              </p>

              <button
                type="button"
                onClick={startNewChat}
                className="rounded-lg bg-blue-500/10 px-3 py-1.5 text-xs text-blue-300 hover:bg-blue-500/20"
              >
                + {t.newChat}
              </button>
            </div>

            {historyLoading && (
              <p className="px-3 py-3 text-xs text-slate-500">
                Loading conversations...
              </p>
            )}

            {!historyLoading && conversations.length === 0 && (
              <p className="px-3 py-3 text-xs text-slate-500">
                {t.noChats}
              </p>
            )}

            <div className="max-h-64 space-y-1 overflow-y-auto">
              {conversations.map((conversation) => (
                <button
                  key={conversation.id}
                  type="button"
                  onClick={() => openConversation(conversation.id)}
                  className={`flex w-full items-center gap-2 rounded-lg px-3 py-2.5 text-left text-xs transition ${
                    conversationId === conversation.id
                      ? "bg-blue-500/10 text-blue-300"
                      : "text-slate-400 hover:bg-white/[0.05] hover:text-white"
                  }`}
                >
                  <MessageSquare size={15} className="shrink-0" />

                  <span className="truncate">
                    {conversation.title || "New Chat"}
                  </span>
                </button>
              ))}
            </div>
          </div>

          {/* SIDEBAR BOTTOM */}
          <div className="mt-auto p-4">
            <div className="rounded-2xl border border-white/[0.08] bg-white/[0.025] p-4">
              <div className="mb-3 flex items-center gap-2 text-slate-200">
                <Crown size={17} className="text-blue-400" />
                <span className="text-sm font-semibold">
                  Your AI workspace
                </span>
              </div>

              <p className="mb-4 text-xs leading-5 text-slate-500">
                Create, explore and bring your ideas to life.
              </p>

              <div className="flex items-center gap-2 text-xs text-blue-300">
                <Sparkles size={14} />
                KPS POINT AI Studio
              </div>
            </div>

            <button
              type="button"
              onClick={() =>
                setMessage("Settings will be available in a future update.")
              }
              className="mt-4 flex w-full items-center gap-3 rounded-lg px-3 py-2 text-sm text-slate-400 transition hover:bg-white/5 hover:text-white"
            >
              <Settings size={17} />
              {t.settings}
            </button>

            <button
              type="button"
              onClick={() =>
                setMessage("Help Center will be available soon.")
              }
              className="flex w-full items-center gap-3 rounded-lg px-3 py-2 text-sm text-slate-400 transition hover:bg-white/5 hover:text-white"
            >
              <HelpCircle size={17} />
              {t.help}
            </button>
          </div>
        </aside>

        {/* MAIN CONTENT */}
        <section className="min-w-0 flex-1">
          {/* HEADER */}
          <header className="sticky top-0 z-30 flex min-h-[76px] items-center justify-between gap-3 border-b border-white/[0.07] bg-[#080b12]/90 px-4 backdrop-blur-xl sm:px-6 lg:px-9">
            <div className="flex items-center gap-3">
              <button
                onClick={() => setSidebarOpen(true)}
                className="rounded-lg p-2 text-slate-300 transition hover:bg-white/5 lg:hidden"
                aria-label="Open menu"
              >
                <Menu size={22} />
              </button>

              <div>
                <p className="text-sm font-semibold">
                  {getToolLabel(activeTool)}
                </p>

                <p className="hidden text-xs text-slate-500 sm:block">
                  Your creative AI workspace
                </p>
              </div>
            </div>

            <div className="flex items-center gap-2 sm:gap-4">
              {/* LANGUAGE SELECTOR */}
              <select
                value={language}
                onChange={(e) => setLanguage(e.target.value)}
                aria-label="Select language"
                className="max-w-[115px] rounded-lg border border-white/10 bg-[#101722] px-2 py-2 text-xs text-white outline-none focus:border-blue-400"
              >
                <option value="Malayalam">🇮🇳 മലയാളം</option>
                <option value="English">🇬🇧 English</option>
                <option value="Hindi">🇮🇳 हिन्दी</option>
                <option value="Arabic">🇸🇦 العربية</option>
                <option value="Urdu">🇵🇰 اردو</option>
              </select>

              {/* GEMINI MODEL SELECTOR */}
              {activeTool === "AI Chat" && (
                <select
                  value={selectedModel}
                  onChange={(e) => setSelectedModel(e.target.value)}
                  aria-label="Select AI model"
                  className="max-w-[125px] rounded-lg border border-white/10 bg-[#101722] px-2 py-2 text-xs text-white outline-none focus:border-blue-400"
                >
                  <option value="gemini-3.5-flash-lite">
                    Flash Lite
                  </option>
                  <option value="gemini-3.8-flash">
                    Flash
                  </option>
                </select>
              )}

              {/* CREDITS */}
              <div className="flex items-center gap-2 rounded-full border border-white/[0.08] bg-white/[0.03] px-3 py-2">
                <Coins size={15} className="text-blue-400" />

                <span className="text-xs text-slate-300">
                  {t.credits}
                </span>

                <span className="text-xs font-semibold text-white">
                  {credits === null ? "--" : credits}
                </span>
              </div>

              <span className="hidden max-w-[160px] truncate text-xs text-slate-400 md:block">
                {user.email}
              </span>

              <button
                onClick={logout}
                disabled={loading}
                className="flex items-center gap-2 rounded-full border border-white/10 px-3 py-2 text-xs text-slate-300 transition hover:bg-white/10 disabled:opacity-50"
              >
                <LogOut size={15} />
                <span className="hidden sm:inline">
                  {t.logout}
                </span>
              </button>
            </div>
          </header>

          {/* PAGE CONTENT */}
          <div className="mx-auto max-w-6xl px-4 py-8 sm:px-6 sm:py-10 lg:px-10">
            {/* ADMIN NOTIFICATION PANEL */}
{isAdmin && adminPanelOpen && (
  <section className="mb-8 rounded-2xl border border-white/[0.08] bg-[#0e1520] p-5 sm:p-7">
    <div className="mb-6 flex items-center gap-3">
      <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-blue-400/10 text-blue-300">
        <Bell size={20} />
      </div>
      <div>
        <h2 className="text-lg font-semibold">Admin Notifications</h2>
        <p className="text-xs text-slate-500">
          Send in-app notifications and optional email.
        </p>
      </div>
    </div>

    <form onSubmit={sendAdminNotification} className="space-y-4">
      <div>
        <label className="mb-2 block text-sm text-slate-300">
          Recipient email (blank means all users)
        </label>
        <input
          type="email"
          value={notificationEmail}
          onChange={(e) => setNotificationEmail(e.target.value)}
          placeholder="Enter user email"
          className="w-full rounded-xl border border-white/10 bg-[#080e17] px-4 py-3 text-sm text-white outline-none focus:border-blue-400/50"
        />
      </div>

      <div>
        <label className="mb-2 block text-sm text-slate-300">
          Title
        </label>
        <input
          type="text"
          value={notificationTitle}
          onChange={(e) => setNotificationTitle(e.target.value)}
          required
          maxLength={150}
          placeholder="Notification title"
          className="w-full rounded-xl border border-white/10 bg-[#080e17] px-4 py-3 text-sm text-white outline-none focus:border-blue-400/50"
        />
      </div>

      <div>
        <label className="mb-2 block text-sm text-slate-300">
          Message
        </label>
        <textarea
          value={notificationMessage}
          onChange={(e) => setNotificationMessage(e.target.value)}
          required
          maxLength={5000}
          rows={4}
          placeholder="Write your notification..."
          className="w-full rounded-xl border border-white/10 bg-[#080e17] px-4 py-3 text-sm text-white outline-none focus:border-blue-400/50"
        />
      </div>

      <label className="flex items-center gap-3 text-sm text-slate-300">
        <input
          type="checkbox"
          checked={notificationSendEmail}
          onChange={(e) => setNotificationSendEmail(e.target.checked)}
          className="h-4 w-4 accent-blue-500"
        />
        Also send email
      </label>

      {message && (
        <p className="rounded-xl bg-emerald-500/10 p-3 text-sm text-emerald-400">
          {message}
        </p>
      )}

      {error && (
        <p className="rounded-xl bg-red-500/10 p-3 text-sm text-red-400">
          {error}
        </p>
      )}

      <button
        type="submit"
        disabled={notificationSending}
        className="inline-flex items-center gap-2 rounded-xl bg-blue-600 px-6 py-3 text-sm font-semibold text-white transition hover:bg-blue-500 disabled:opacity-50"
      >
        <Send size={16} />
        {notificationSending ? "Sending..." : "Send Notification"}
      </button>
    </form>
  </section>
)}
            
            {/* WELCOME */}
            <section className="mb-9 sm:mb-12">
              <div className="mb-4 inline-flex items-center gap-2 rounded-full border border-blue-400/15 bg-blue-400/[0.06] px-3 py-1.5 text-xs text-blue-300">
                <Sparkles size={13} />
                {t.welcome}
              </div>

              <h1 className="text-3xl font-bold leading-tight tracking-tight sm:text-4xl lg:text-5xl">
                Your ideas.
                <br />
                <span className="text-blue-400">
                  Powered by AI.
                </span>
              </h1>

              <p className="mt-4 max-w-xl text-sm leading-7 text-slate-400 sm:text-base">
                One creative workspace for chatting, images, videos and music.
                Make something amazing with KPS POINT AI Studio.
              </p>
            </section>

            {/* AI TOOL CARDS */}
            <section className="mb-9 grid grid-cols-1 gap-3 sm:grid-cols-2 xl:grid-cols-4">
              {tools.map((tool, index) => {
                const Icon = tool.icon;
                const selected = activeTool === tool.name;

                return (
                  <button
                    key={tool.name}
                    onClick={() => {
                      setActiveTool(tool.name);
                      setGeneratedImage("");
                      setChatReply("");
                      setMessage("");
                      setError("");
                    }}
                    style={{
                      animationDelay: `${index * 70}ms`,
                    }}
                    className={`group rounded-2xl border p-5 text-left transition duration-300 hover:-translate-y-1 ${
                      selected
                        ? "border-blue-400/30 bg-blue-400/[0.07] shadow-lg shadow-blue-950/20"
                        : "border-white/[0.08] bg-white/[0.025] hover:border-white/20 hover:bg-white/[0.045]"
                    }`}
                  >
                    <div className="mb-5 flex items-center justify-between">
                      <div
                        className={`flex h-11 w-11 items-center justify-center rounded-xl transition ${
                          selected
                            ? "bg-blue-400/15 text-blue-300"
                            : "bg-white/[0.06] text-slate-400 group-hover:text-blue-300"
                        }`}
                      >
                        <Icon size={21} />
                      </div>

                      <ArrowUpRight
                        size={17}
                        className="text-slate-600 transition group-hover:-translate-y-0.5 group-hover:translate-x-0.5 group-hover:text-blue-300"
                      />
                    </div>

                    <h3 className="mb-2 text-sm font-semibold">
                      {getToolLabel(tool.name)}
                    </h3>

                    <p className="text-xs leading-5 text-slate-500">
                      {tool.description}
                    </p>
                  </button>
                );
              })}
            </section>

            {/* AI WORKSPACE */}
            <section className="overflow-hidden rounded-2xl border border-white/[0.08] bg-[#0e1520] shadow-2xl shadow-black/10">
              <div className="flex items-center gap-3 border-b border-white/[0.07] px-5 py-5 sm:px-7">
                <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-blue-400/10 text-blue-300">
                  <ActiveIcon size={20} />
                </div>

                <div>
                  <h2 className="text-sm font-semibold">
                    {getToolLabel(activeTool)}
                  </h2>

                  <p className="text-xs text-slate-500">
                    {active?.description}
                  </p>
                </div>
              </div>

              <div className="p-4 sm:p-7">
                <label className="mb-3 block text-sm font-medium text-slate-300">
                  {activeTool === "AI Chat"
                    ? t.ask
                    : "What would you like to create?"}
                </label>

                <textarea
                  value={prompt}
                  onChange={(e) => setPrompt(e.target.value)}
                  placeholder={
                    activeTool === "AI Chat"
                      ? t.placeholder
                      : `Describe your ${activeTool.toLowerCase()} idea...`
                  }
                  className="min-h-[150px] w-full resize-y rounded-xl border border-white/[0.08] bg-[#080e17] p-4 text-sm leading-6 text-white outline-none transition placeholder:text-slate-600 focus:border-blue-400/40 focus:ring-2 focus:ring-blue-400/[0.06] sm:p-5"
                />

                {/* FILE UPLOAD */}
                {activeTool === "AI Chat" && (
                  <div className="mt-3">
                    <label className="inline-flex cursor-pointer items-center gap-2 rounded-lg border border-white/10 px-3 py-2 text-xs text-slate-300 transition hover:bg-white/5">
                      <ImageIcon size={15} />
                      {attachedFile ? attachedFile.name : "Attach file"}

                      <input
                        type="file"
                        className="hidden"
                        accept="image/*,.pdf,.txt"
                        onChange={(e) => setAttachedFile(e.target.files?.[0] || null)}
                      />
                    </label>
                    <label className="ml-2 inline-flex cursor-pointer items-center gap-2 rounded-lg border border-white/10 px-3 py-2 text-xs text-slate-300 hover:bg-white/5">
                      <Camera size={15} /> Camera
                      <input type="file" accept="image/*" capture="environment" className="hidden" onChange={(e) => setAttachedFile(e.target.files?.[0] || null)} />
                    </label>
                    {attachedFile && (
                      <button
                        type="button"
                        onClick={() => setAttachedFile(null)}
                        className="ml-3 text-xs text-red-400 hover:text-red-300"
                      >
                        Remove
                      </button>
                    )}
                  </div>
                )}

                {/* CREATE BUTTON */}
                <div className="mt-4 flex flex-col-reverse items-stretch justify-between gap-3 sm:flex-row sm:items-center">
                  <p className="text-xs text-slate-500">
                    {activeTool === "Image Studio"
                      ? "Powered by Nano Banana 3"
                      : activeTool === "AI Chat"
                        ? "Powered by Google Gemini"
                        : "Your creative space starts here."}
                  </p>

                  <div className="flex items-center justify-end gap-2">
                  {activeTool === "AI Chat" && (
                    <button type="button" onClick={startVoiceInput} className={`inline-flex items-center gap-2 rounded-xl border px-4 py-3 text-sm font-medium transition ${isListening ? "border-red-400/40 bg-red-500/10 text-red-300" : "border-white/10 text-slate-300 hover:bg-white/5"}`} title={isListening ? "Stop voice input" : "Speak your message"}>
                      {isListening ? <Square size={16} /> : <Mic size={16} />}
                      {isListening ? "Listening…" : "Speak"}
                    </button>
                  )}
                  <button
                    type="button"
                    onClick={() => {
                      if (activeTool === "Image Studio") {
                        generateImage();
                      } else if (activeTool === "AI Chat") {
                        sendChat();
                      } else {
                        setMessage(
                          `${activeTool} connection will be added in the next step.`
                        );
                        setError("");
                      }
                    }}
                    disabled={
                      (activeTool === "AI Chat" ? (!prompt.trim() && !attachedFile) : !prompt.trim()) ||
                      creating ||
                      chatLoading
                    }
                    className="flex items-center justify-center gap-2 rounded-xl bg-blue-600 px-6 py-3 text-sm font-semibold transition duration-300 hover:bg-blue-500 hover:shadow-lg hover:shadow-blue-500/15 disabled:cursor-not-allowed disabled:opacity-40"
                  >
                    <WandSparkles size={17} />

                    {creating
                      ? t.generating
                      : chatLoading
                        ? t.thinking
                        : activeTool === "AI Chat"
                          ? t.send
                          : t.create}
                  </button>
                  </div>
                </div>

                {/* SUCCESS MESSAGE */}
                {message && (
                  <p className="mt-4 rounded-xl bg-emerald-500/10 p-3 text-sm text-emerald-400">
                    {message}
                  </p>
                )}

                {/* ERROR MESSAGE */}
                {error && (
                  <p className="mt-4 rounded-xl bg-red-500/10 p-3 text-sm text-red-400">
                    {error}
                  </p>
                )}

                {/* CHAT LOADING */}
                {chatLoading && (
                  <div className="mt-6 flex items-center gap-3 rounded-xl border border-blue-400/10 bg-blue-400/[0.04] p-4">
                    <div className="h-5 w-5 animate-spin rounded-full border-2 border-blue-400/20 border-t-blue-400" />

                    <p className="text-sm text-blue-300">
                      {t.thinking}
                    </p>
                  </div>
                )}

                {/* CHAT CONVERSATION WINDOW */}
                {activeTool === "AI Chat" && (
                  <div className="mt-6 space-y-4">
                    {chatMessages.map((chat: any, index: number) => (
                      <div
                        key={chat.id || index}
                        className={`flex ${
                          chat.role === "user"
                            ? "justify-end"
                            : "justify-start"
                        }`}
                      >
                        <div
                          className={`max-w-[90%] rounded-2xl p-4 sm:max-w-[80%] ${
                            chat.role === "user"
                              ? "bg-blue-600 text-white"
                              : "border border-white/10 bg-[#080e17] text-slate-200"
                          }`}
                        >
                          <p className="mb-2 text-xs font-semibold opacity-70">
                            {chat.role === "user" ? "You" : "KPS POINT AI"}
                          </p>

                          <div className="whitespace-pre-wrap text-sm leading-7">
                            {chat.content}
                          </div>
                          {chat.role === "assistant" && (
                            <button type="button" onClick={() => speakReply(chat.content)} className="mt-3 inline-flex items-center gap-2 rounded-lg border border-white/10 px-3 py-1.5 text-xs text-slate-300 hover:bg-white/5" aria-label="Listen to AI response">
                              <Volume2 size={14} /> Listen
                            </button>
                          )}
                        </div>
                      </div>
                    ))}

                    {chatMessages.length === 0 && !chatLoading && (
                      <p className="rounded-xl border border-white/10 bg-[#080e17] p-5 text-center text-sm text-slate-500">
                        Start a conversation with KPS POINT AI.
                      </p>
                    )}
                    <div ref={chatEndRef} />
                  </div>
                )}

                {/* IMAGE LOADING */}
                {creating && (
                  <div className="mt-6 flex items-center gap-3 rounded-xl border border-blue-400/10 bg-blue-400/[0.04] p-4">
                    <div className="h-5 w-5 animate-spin rounded-full border-2 border-blue-400/20 border-t-blue-400" />

                    <p className="text-sm text-blue-300">
                      Nano Banana 3 is creating your image...
                    </p>
                  </div>
                )}

                {/* GENERATED IMAGE */}
                {activeTool === "Image Studio" && generatedImage && (
                  <div className="mt-6">
                    <h3 className="mb-3 text-sm font-semibold text-white">
                      Generated Image
                    </h3>

                    <img
                      src={generatedImage}
                      alt="KPS POINT AI Generated Image"
                      className="h-auto w-full max-w-2xl rounded-xl border border-white/10"
                    />

                    <a
                      href={generatedImage}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="mt-3 inline-block text-sm text-blue-400 hover:text-blue-300"
                    >
                      Open Full Image ↗
                    </a>
                  </div>
                )}
              </div>
            </section>

            {/* BOTTOM INFORMATION */}
            <section className="mt-5 grid grid-cols-1 gap-3 sm:grid-cols-2">
              <div className="flex items-center gap-4 rounded-2xl border border-white/[0.08] bg-white/[0.025] p-5">
                <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-blue-400/10 text-blue-300">
                  <History size={20} />
                </div>

                <div>
                  <h3 className="text-sm font-semibold">
                    Recent Activity
                  </h3>

                  <p className="mt-1 text-xs text-slate-500">
                    Your creation history will appear here.
                  </p>
                </div>
              </div>

              <div className="flex items-center gap-4 rounded-2xl border border-white/[0.08] bg-white/[0.025] p-5">
                <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-white/[0.06] text-slate-300">
                  <Zap size={20} />
                </div>

                <div>
                  <h3 className="text-sm font-semibold">
                    AI Workspace
                  </h3>

                  <p className="mt-1 text-xs text-slate-500">
                    Your tools, all in one place.
                  </p>
                </div>
              </div>
            </section>

            {/* FOOTER */}
            <footer className="mt-10 border-t border-white/[0.07] pt-6 text-center text-xs text-slate-600">
              © 2026 KPS POINT AI Studio. All rights reserved.
            </footer>
          </div>
        </section>
      </div>
    </main>
  );
}
