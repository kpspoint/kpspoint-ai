"use client";
import { useEffect, useState } from "react";
import {
  MessageSquare, Image as ImageIcon, Video, Music,
  LayoutDashboard, Settings, Menu, X, Sparkles,
  Paperclip, Mic, Zap, Coins, History, HelpCircle,
  Crown, ArrowUpRight, WandSparkles, LogOut,
} from "lucide-react";
import { supabase } from "@/lib/supabase";

const tools = [
  { name: "AI Chat", icon: MessageSquare, description: "Chat with powerful AI models" },
  { name: "Image Studio", icon: ImageIcon, description: "Create stunning AI images" },
  { name: "Video Studio", icon: Video, description: "Turn ideas into videos" },
  { name: "Music Studio", icon: Music, description: "Generate original music" },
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

  useEffect(() => {
    supabase.auth.getSession().then(({ data, error }) => {
      if (!error) setUser(data.session?.user ?? null);
      setCheckingSession(false);
    });

    const {
      data: { subscription },
    } = supabase.auth.onAuthStateChange((_event, session) => {
      setUser(session?.user ?? null);
    });

    return () => subscription.unsubscribe();
  }, []);

  async function sendOtp(e: React.FormEvent) {
    e.preventDefault();
    setError("");
    setMessage("");

    const cleanEmail = email.trim().toLowerCase();

    if (!cleanEmail || !cleanEmail.includes("@")) {
      setError("Please enter a valid email address.");
      return;
    }

    setLoading(true);

    const { error } = await supabase.auth.signInWithOtp({
      email: cleanEmail,
      options: {
        shouldCreateUser: true,
      },
    });

    setLoading(false);

    if (error) {
      setError(error.message);
      return;
    }

    setEmail(cleanEmail);
    setOtpSent(true);
    setMessage("OTP sent successfully. Please check your email inbox.");
  }

  async function verifyOtp(e: React.FormEvent) {
    e.preventDefault();
    setError("");
    setMessage("");

    if (otp.trim().length !== 8) {
      setError("Please enter the 8-digit OTP.");
      return;
    }

    setLoading(true);

    const { data, error } = await supabase.auth.verifyOtp({
      email: email.trim().toLowerCase(),
      token: otp.trim(),
      type: "email",
    });

    setLoading(false);

    if (error) {
      setError(error.message);
      return;
    }

    setUser(data.user);
    setMessage("Login successful!");
  }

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
      setMessage("");
      setError("");
    }
  }

  const active = tools.find((tool) => tool.name === activeTool);
  const ActiveIcon = active?.icon || Sparkles;

  function handleCreate() {
    if (!prompt.trim()) return;
    alert("AI service connection will be added in the next step.");
  }

  if (checkingSession) {
    return (
      <main className="flex min-h-screen items-center justify-center bg-[#080b14] text-white">
        <div className="text-center">
          <Sparkles className="mx-auto mb-4 animate-pulse text-violet-400" size={36} />
          <p className="text-sm text-slate-400">Loading KPS POINT AI Studio...</p>
        </div>
      </main>
    );
  }

  // EMAIL OTP LOGIN
  if (!user) {
    return (
      <main className="flex min-h-screen items-center justify-center bg-[#080b14] px-5 text-white">
        <div className="w-full max-w-md rounded-3xl border border-white/10 bg-[#0c1020] p-7 shadow-2xl md:p-9">
          <div className="mb-8 text-center">
            <div className="mx-auto mb-4 flex h-14 w-14 items-center justify-center rounded-2xl bg-gradient-to-br from-violet-500 to-blue-600">
              <Sparkles size={28} />
            </div>
            <h1 className="text-2xl font-bold">KPS POINT</h1>
            <p className="mt-1 text-xs tracking-[4px] text-violet-400">AI STUDIO</p>
            <h2 className="mt-8 text-xl font-semibold">Welcome back</h2>
            <p className="mt-2 text-sm text-slate-400">
              Sign in securely using your email OTP.
            </p>
          </div>

          {!otpSent ? (
            <form onSubmit={sendOtp}>
              <label className="mb-2 block text-sm text-slate-300">
                Email address
              </label>
              <input
                type="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="Enter your email address"
                required
                className="mb-5 w-full rounded-xl border border-white/10 bg-black/30 px-4 py-3.5 text-sm text-white outline-none placeholder:text-slate-600 focus:border-violet-500"
              />

              <button
                type="submit"
                disabled={loading}
                className="w-full rounded-xl bg-gradient-to-r from-violet-600 to-blue-600 py-3.5 text-sm font-semibold transition hover:opacity-90 disabled:opacity-50"
              >
                {loading ? "Sending OTP..." : "Send OTP"}
              </button>
            </form>
          ) : (
            <form onSubmit={verifyOtp}>
              <p className="mb-4 text-sm text-slate-300">
                Enter the 8-digit code sent to:
                <br />
                <span className="font-semibold text-violet-300">{email}</span>
              </p>

              <label className="mb-2 block text-sm text-slate-300">
                8-digit OTP
              </label>
              <input
                type="text"
                inputMode="numeric"
                autoComplete="one-time-code"
                maxLength={8}
                value={otp}
                onChange={(e) => setOtp(e.target.value.replace(/\D/g, ""))}
                placeholder="Enter OTP"
                required
                className="mb-5 w-full rounded-xl border border-white/10 bg-black/30 px-4 py-4 text-center text-2xl tracking-[10px] text-white outline-none placeholder:text-slate-600 focus:border-violet-500"
              />

              <button
                type="submit"
                disabled={loading || otp.length !== 8}
                className="w-full rounded-xl bg-gradient-to-r from-violet-600 to-blue-600 py-3.5 text-sm font-semibold transition hover:opacity-90 disabled:opacity-50"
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
                className="mt-4 w-full text-sm text-slate-400 hover:text-white"
              >
                Change email address
              </button>
            </form>
          )}

          {message && (
            <p className="mt-5 rounded-xl border border-green-500/20 bg-green-500/10 p-3 text-center text-sm text-green-400">
              {message}
            </p>
          )}

          {error && (
            <p className="mt-5 rounded-xl border border-red-500/20 bg-red-500/10 p-3 text-center text-sm text-red-400">
              {error}
            </p>
          )}

          <p className="mt-8 text-center text-xs text-slate-600">
            © 2026 KPS POINT AI Studio. All rights reserved.
          </p>
        </div>
      </main>
    );
  }

  // LOGGED-IN DASHBOARD
  return (
    <main className="min-h-screen bg-[#080b14] text-white">
      <div className="flex min-h-screen">

        {sidebarOpen && (
          <div
            className="fixed inset-0 z-40 bg-black/70 lg:hidden"
            onClick={() => setSidebarOpen(false)}
          />
        )}

        <aside
          className={`fixed inset-y-0 left-0 z-50 flex w-[260px] flex-col border-r border-white/10 bg-[#0c1020] transition-transform lg:static lg:translate-x-0 ${
            sidebarOpen ? "translate-x-0" : "-translate-x-full"
          }`}
        >
          <div className="flex h-[76px] items-center justify-between border-b border-white/10 px-6">
            <div className="flex items-center gap-3">
              <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-gradient-to-br from-violet-500 to-blue-600">
                <Sparkles size={22} />
              </div>
              <div>
                <h1 className="text-lg font-bold tracking-wide">KPS POINT</h1>
                <p className="text-[10px] tracking-[3px] text-violet-400">AI STUDIO</p>
              </div>
            </div>
            <button onClick={() => setSidebarOpen(false)} className="lg:hidden" aria-label="Close menu">
              <X size={20} />
            </button>
          </div>

          <div className="px-4 pt-7">
            <p className="mb-3 px-3 text-[10px] font-semibold uppercase tracking-[2px] text-slate-500">
              Workspace
            </p>
            <button
              onClick={() => setActiveTool("AI Chat")}
              className="mb-2 flex w-full items-center gap-3 rounded-xl bg-violet-500/15 px-3 py-3 text-sm text-violet-300"
            >
              <LayoutDashboard size={18} /> Dashboard
            </button>

            <p className="mb-3 mt-7 px-3 text-[10px] font-semibold uppercase tracking-[2px] text-slate-500">
              AI Tools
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
                    }}
                    className={`flex w-full items-center gap-3 rounded-xl px-3 py-3 text-sm transition ${
                      selected
                        ? "bg-gradient-to-r from-violet-600/20 to-blue-600/10 text-white"
                        : "text-slate-400 hover:bg-white/5 hover:text-white"
                    }`}
                  >
                    <Icon size={18} className={selected ? "text-violet-400" : ""} />
                    {tool.name}
                    {selected && <span className="ml-auto h-2 w-2 rounded-full bg-violet-400" />}
                  </button>
                );
              })}
            </nav>
          </div>

          <div className="mt-auto p-4">
            <div className="rounded-2xl border border-violet-500/20 bg-gradient-to-br from-violet-600/15 to-blue-600/10 p-4">
              <div className="mb-3 flex items-center gap-2 text-violet-300">
                <Crown size={18} />
                <span className="text-sm font-semibold">Upgrade Plan</span>
              </div>
              <p className="mb-4 text-xs leading-5 text-slate-400">
                Unlock more AI tools and create without limits.
              </p>
              <button className="w-full rounded-lg bg-violet-600 py-2.5 text-xs font-semibold hover:bg-violet-500">
                Explore Plans
              </button>
            </div>

            <button className="mt-4 flex w-full items-center gap-3 px-3 py-2 text-sm text-slate-400 hover:text-white">
              <Settings size={17} /> Settings
            </button>
            <button className="flex w-full items-center gap-3 px-3 py-2 text-sm text-slate-400 hover:text-white">
              <HelpCircle size={17} /> Help Center
            </button>
          </div>
        </aside>

        <section className="min-w-0 flex-1">
          <header className="flex min-h-[76px] items-center justify-between gap-3 border-b border-white/10 px-5 md:px-8">
            <div className="flex items-center gap-4">
              <button onClick={() => setSidebarOpen(true)} className="text-slate-300 lg:hidden" aria-label="Open menu">
                <Menu size={22} />
              </button>
              <div>
                <p className="text-sm font-semibold">{activeTool}</p>
                <p className="hidden text-xs text-slate-500 sm:block">Your creative AI workspace</p>
              </div>
            </div>

            <div className="flex items-center gap-3">
              <div className="hidden items-center gap-2 rounded-full border border-white/10 bg-white/5 px-4 py-2 sm:flex">
                <Coins size={15} className="text-yellow-400" />
                <span className="text-xs font-semibold">Credits</span>
                <span className="text-xs text-violet-300">--</span>
              </div>
              <span className="hidden max-w-[170px] truncate text-xs text-slate-400 md:block">
                {user.email}
              </span>
              <button
                onClick={logout}
                disabled={loading}
                title="Logout"
                className="flex h-9 items-center gap-2 rounded-full bg-white/10 px-3 text-xs hover:bg-white/20 disabled:opacity-50"
              >
                <LogOut size={15} /> Logout
              </button>
            </div>
          </header>

          <div className="mx-auto max-w-6xl px-5 py-10 md:px-10">
            <div className="mb-10">
              <div className="mb-3 inline-flex items-center gap-2 rounded-full border border-violet-500/20 bg-violet-500/10 px-3 py-1.5 text-xs text-violet-300">
                <Sparkles size={13} /> Welcome to KPS POINT AI
              </div>

              <h2 className="text-3xl font-bold leading-tight md:text-5xl">
                Create something
                <br />
                <span className="bg-gradient-to-r from-violet-400 to-cyan-400 bg-clip-text text-transparent">
                  extraordinary.
                </span>
              </h2>

              <p className="mt-4 max-w-xl text-sm leading-7 text-slate-400">
                Your all-in-one AI Studio. Chat, generate images, create videos
                and discover the power of artificial intelligence.
              </p>
            </div>

            <div className="mb-10 grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
              {tools.map((tool) => {
                const Icon = tool.icon;
                const selected = activeTool === tool.name;
                return (
                  <button
                    key={tool.name}
                    onClick={() => setActiveTool(tool.name)}
                    className={`group rounded-2xl border p-5 text-left transition hover:-translate-y-1 ${
                      selected
                        ? "border-violet-500/50 bg-violet-500/10"
                        : "border-white/10 bg-white/[0.03] hover:border-violet-500/30 hover:bg-white/[0.06]"
                    }`}
                  >
                    <div className="mb-5 flex items-center justify-between">
                      <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-gradient-to-br from-violet-600/30 to-blue-600/30 text-violet-300">
                        <Icon size={21} />
                      </div>
                      <ArrowUpRight size={17} className="text-slate-600 transition group-hover:text-violet-300" />
                    </div>
                    <h3 className="mb-2 text-sm font-semibold">{tool.name}</h3>
                    <p className="text-xs text-slate-500">{tool.description}</p>
                  </button>
                );
              })}
            </div>

            <div className="overflow-hidden rounded-3xl border border-white/10 bg-gradient-to-br from-[#11172b] to-[#0d1220]">
              <div className="border-b border-white/10 p-5 md:p-7">
                <div className="flex items-center gap-3">
                  <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-violet-500/15 text-violet-300">
                    <ActiveIcon size={20} />
                  </div>
                  <div>
                    <h3 className="font-semibold">{activeTool}</h3>
                    <p className="text-xs text-slate-500">{active?.description}</p>
                  </div>
                </div>
              </div>

              <div className="p-5 md:p-7">
                <label className="mb-3 block text-sm font-medium text-slate-300">
                  What would you like to create?
                </label>

                <textarea
                  value={prompt}
                  onChange={(e) => setPrompt(e.target.value)}
                  placeholder={activeTool === "AI Chat" ? "Ask anything... Let AI help you." : `Describe your ${activeTool.toLowerCase()} idea...`}
                  className="min-h-[150px] w-full resize-y rounded-2xl border border-white/10 bg-black/20 p-5 text-sm text-white outline-none placeholder:text-slate-600 focus:border-violet-500/60"
                />

                <div className="mt-4 flex flex-wrap items-center justify-between gap-4">
                  <div className="flex items-center gap-2">
                    <button className="flex items-center gap-2 rounded-lg border border-white/10 px-3 py-2 text-xs text-slate-400 hover:bg-white/5">
                      <Paperclip size={15} /> Attach
                    </button>
                    <button className="flex items-center gap-2 rounded-lg border border-white/10 px-3 py-2 text-xs text-slate-400 hover:bg-white/5">
                      <Mic size={15} /> Voice
                    </button>
                  </div>

                  <button
                    onClick={handleCreate}
                    disabled={!prompt.trim()}
                    className="flex items-center gap-2 rounded-xl bg-gradient-to-r from-violet-600 to-blue-600 px-6 py-3 text-sm font-semibold shadow-lg shadow-violet-900/20 transition hover:opacity-90 disabled:cursor-not-allowed disabled:opacity-40"
                  >
                    <WandSparkles size={17} /> Create
                  </button>
                </div>
              </div>
            </div>

            <div className="mt-8 grid grid-cols-1 gap-4 md:grid-cols-2">
              <div className="flex items-center gap-4 rounded-2xl border border-white/10 bg-white/[0.03] p-5">
                <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-blue-500/10 text-blue-400">
                  <History size={20} />
                </div>
                <div>
                  <h4 className="text-sm font-semibold">Recent Activity</h4>
                  <p className="mt-1 text-xs text-slate-500">Your creation history will appear here.</p>
                </div>
              </div>

              <div className="flex items-center gap-4 rounded-2xl border border-white/10 bg-white/[0.03] p-5">
                <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-yellow-500/10 text-yellow-400">
                  <Zap size={20} />
                </div>
                <div>
                  <h4 className="text-sm font-semibold">AI Power</h4>
                  <p className="mt-1 text-xs text-slate-500">Multiple AI models in one workspace.</p>
                </div>
              </div>
            </div>

            <footer className="mt-12 border-t border-white/10 pt-6 text-center text-xs text-slate-600">
              © 2026 KPS POINT AI Studio. All rights reserved.
            </footer>
          </div>
        </section>
      </div>
    </main>
  );
}
 
