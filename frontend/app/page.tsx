
"use client";

import { useState } from "react";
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
  Plus,
  Send,
  Paperclip,
  Mic,
  Zap,
  Coins,
  ChevronDown,
  History,
  HelpCircle,
  Crown,
  ArrowUpRight,
  WandSparkles,
} from "lucide-react";

const tools = [
  { name: "AI Chat", icon: MessageSquare, description: "Chat with powerful AI models" },
  { name: "Image Studio", icon: ImageIcon, description: "Create stunning AI images" },
  { name: "Video Studio", icon: Video, description: "Turn ideas into videos" },
  { name: "Music Studio", icon: Music, description: "Generate original music" },
];

export default function Home() {
  const [activeTool, setActiveTool] = useState("AI Chat");
  const [prompt, setPrompt] = useState("");
  const [sidebarOpen, setSidebarOpen] = useState(false);

  const active = tools.find((tool) => tool.name === activeTool);
  const ActiveIcon = active?.icon || Sparkles;

  function handleCreate() {
    if (!prompt.trim()) return;
    alert("AI service connection will be added in the next step.");
  }

  return (
    <main className="min-h-screen bg-[#080b14] text-white">
      <div className="flex min-h-screen">

        {/* Mobile overlay */}
        {sidebarOpen && (
          <div
            className="fixed inset-0 z-40 bg-black/70 lg:hidden"
            onClick={() => setSidebarOpen(false)}
          />
        )}

        {/* Sidebar */}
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
            <button
              onClick={() => setSidebarOpen(false)}
              className="lg:hidden"
              aria-label="Close menu"
            >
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
              <LayoutDashboard size={18} />
              Dashboard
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
                    {selected && (
                      <span className="ml-auto h-2 w-2 rounded-full bg-violet-400" />
                    )}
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

        {/* Main content */}
        <section className="min-w-0 flex-1">

          {/* Top bar */}
          <header className="flex h-[76px] items-center justify-between border-b border-white/10 px-5 md:px-8">
            <div className="flex items-center gap-4">
              <button
                onClick={() => setSidebarOpen(true)}
                className="text-slate-300 lg:hidden"
                aria-label="Open menu"
              >
                <Menu size={22} />
              </button>
              <div>
                <p className="text-sm font-semibold">{activeTool}</p>
                <p className="hidden text-xs text-slate-500 sm:block">
                  Your creative AI workspace
                </p>
              </div>
            </div>

            <div className="flex items-center gap-3">
              <div className="hidden items-center gap-2 rounded-full border border-white/10 bg-white/5 px-4 py-2 sm:flex">
                <Coins size={15} className="text-yellow-400" />
                <span className="text-xs font-semibold">Credits</span>
                <span className="text-xs text-violet-300">--</span>
              </div>
              <button className="flex h-9 w-9 items-center justify-center rounded-full bg-gradient-to-br from-violet-500 to-blue-600 text-sm font-bold">
                K
              </button>
            </div>
          </header>

          {/* Dashboard */}
          <div className="mx-auto max-w-6xl px-5 py-10 md:px-10">

            <div className="mb-10">
              <div className="mb-3 inline-flex items-center gap-2 rounded-full border border-violet-500/20 bg-violet-500/10 px-3 py-1.5 text-xs text-violet-300">
                <Sparkles size={13} />
                Welcome to KPS POINT AI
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

            {/* Tool cards */}
            <div className="mb-10 grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
              {tools.map((tool, index) => {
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
                      <ArrowUpRight
                        size={17}
                        className="text-slate-600 transition group-hover:text-violet-300"
                      />
                    </div>
                    <h3 className="mb-2 text-sm font-semibold">{tool.name}</h3>
                    <p className="text-xs text-slate-500">{tool.description}</p>
                  </button>
                );
              })}
            </div>

            {/* Creation area */}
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
                  placeholder={
                    activeTool === "AI Chat"
                      ? "Ask anything... Let AI help you."
                      : `Describe your ${activeTool.toLowerCase()} idea...`
                  }
                  className="min-h-[150px] w-full resize-y rounded-2xl border border-white/10 bg-black/20 p-5 text-sm text-white outline-none placeholder:text-slate-600 focus:border-violet-500/60"
                />

                <div className="mt-4 flex flex-wrap items-center justify-between gap-4">
                  <div className="flex items-center gap-2">
                    <button
                      className="flex items-center gap-2 rounded-lg border border-white/10 px-3 py-2 text-xs text-slate-400 hover:bg-white/5"
                    >
                      <Paperclip size={15} /> Attach
                    </button>
                    <button
                      className="flex items-center gap-2 rounded-lg border border-white/10 px-3 py-2 text-xs text-slate-400 hover:bg-white/5"
                    >
                      <Mic size={15} /> Voice
                    </button>
                  </div>

                  <button
                    onClick={handleCreate}
                    disabled={!prompt.trim()}
                    className="flex items-center gap-2 rounded-xl bg-gradient-to-r from-violet-600 to-blue-600 px-6 py-3 text-sm font-semibold shadow-lg shadow-violet-900/20 transition hover:opacity-90 disabled:cursor-not-allowed disabled:opacity-40"
                  >
                    <WandSparkles size={17} />
                    Create
                    <Send size={15} />
                  </button>
                </div>
              </div>
            </div>

            {/* Bottom information */}
            <div className="mt-8 grid grid-cols-1 gap-4 md:grid-cols-2">
              <div className="flex items-center gap-4 rounded-2xl border border-white/10 bg-white/[0.03] p-5">
                <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-blue-500/10 text-blue-400">
                  <History size={20} />
                </div>
                <div>
                  <h4 className="text-sm font-semibold">Recent Activity</h4>
                  <p className="mt-1 text-xs text-slate-500">
                    Your creation history will appear here.
                  </p>
                </div>
              </div>

              <div className="flex items-center gap-4 rounded-2xl border border-white/10 bg-white/[0.03] p-5">
                <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-yellow-500/10 text-yellow-400">
                  <Zap size={20} />
                </div>
                <div>
                  <h4 className="text-sm font-semibold">AI Power</h4>
                  <p className="mt-1 text-xs text-slate-500">
                    Multiple AI models in one workspace.
                  </p>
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
