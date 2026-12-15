
"use client";

import { useState } from "react";
import {
  MessageSquare,
  Image as ImageIcon,
  Video,
  Music,
  LayoutDashboard,
  Settings,
  Zap,
  Menu,
  X,
  Sparkles,
  ArrowRight,
  Send,
  Plus,
} from "lucide-react";

const tools = [
  {
    name: "AI Chat",
    description: "Chat with powerful AI models",
    icon: MessageSquare,
    color: "text-blue-400",
    bg: "bg-blue-500/10",
  },
  {
    name: "Image Studio",
    description: "Create stunning AI images",
    icon: ImageIcon,
    color: "text-purple-400",
    bg: "bg-purple-500/10",
  },
  {
    name: "Video Studio",
    description: "Turn your ideas into videos",
    icon: Video,
    color: "text-pink-400",
    bg: "bg-pink-500/10",
  },
  {
    name: "Music Studio",
    description: "Generate music with AI",
    icon: Music,
    color: "text-amber-400",
    bg: "bg-amber-500/10",
  },
];

export default function Home() {
  const [menuOpen, setMenuOpen] = useState(false);
  const [selectedTool, setSelectedTool] = useState("AI Chat");
  const [prompt, setPrompt] = useState("");

  return (
    <main className="min-h-screen bg-[#080b14] text-white">
      <div className="flex min-h-screen">

        {/* Sidebar */}
        <aside className={`fixed inset-y-0 left-0 z-50 w-64 border-r border-white/10 bg-[#0d1120] p-5 transition-transform lg:static lg:translate-x-0 ${menuOpen ? "translate-x-0" : "-translate-x-full"}`}>
          <div className="mb-10 flex items-center justify-between">
            <div>
              <h1 className="text-2xl font-black tracking-tight">
                KPS <span className="text-purple-400">POINT</span>
              </h1>
              <p className="mt-1 text-xs text-gray-500">AI STUDIO</p>
            </div>
            <button onClick={() => setMenuOpen(false)} className="lg:hidden">
              <X />
            </button>
          </div>

          <p className="mb-3 text-xs font-semibold uppercase tracking-widest text-gray-500">
            Workspace
          </p>

          <button className="mb-2 flex w-full items-center gap-3 rounded-xl bg-purple-600/20 px-4 py-3 text-left text-purple-300">
            <LayoutDashboard size={19} />
            Dashboard
          </button>

          <div className="space-y-2">
            {tools.map((tool) => {
              const Icon = tool.icon;
              return (
                <button
                  key={tool.name}
                  onClick={() => {
                    setSelectedTool(tool.name);
                    setMenuOpen(false);
                  }}
                  className={`flex w-full items-center gap-3 rounded-xl px-4 py-3 text-left transition hover:bg-white/5 ${selectedTool === tool.name ? "bg-white/10 text-white" : "text-gray-400"}`}
                >
                  <Icon size={19} />
                  {tool.name}
                </button>
              );
            })}
          </div>

          <div className="mt-10 border-t border-white/10 pt-5">
            <button className="flex w-full items-center gap-3 rounded-xl px-4 py-3 text-gray-400 hover:bg-white/5">
              <Settings size={19} />
              Settings
            </button>
          </div>

          <div className="mt-10 rounded-2xl border border-purple-500/20 bg-purple-500/10 p-4">
            <Zap className="mb-2 text-purple-400" />
            <p className="font-semibold">AI Credits</p>
            <p className="mt-1 text-sm text-gray-400">
              Your credit balance
            </p>
            <p className="mt-3 text-2xl font-bold">--</p>
            <p className="mt-1 text-xs text-gray-500">
              Connect your account to view credits
            </p>
          </div>
        </aside>

        {/* Main area */}
        <section className="min-w-0 flex-1">
          <header className="flex h-20 items-center justify-between border-b border-white/10 px-5 md:px-8">
            <div className="flex items-center gap-3">
              <button onClick={() => setMenuOpen(true)} className="lg:hidden">
                <Menu />
              </button>
              <span className="text-sm text-gray-400">Workspace / Dashboard</span>
            </div>

            <div className="flex items-center gap-3">
              <span className="hidden text-sm text-gray-400 sm:block">
                Welcome to KPS POINT
              </span>
              <div className="flex h-10 w-10 items-center justify-center rounded-full bg-gradient-to-br from-purple-500 to-blue-500 font-bold">
                K
              </div>
            </div>
          </header>

          <div className="mx-auto max-w-7xl p-5 md:p-8">
            <div className="mb-10">
              <div className="mb-3 inline-flex items-center gap-2 rounded-full border border-purple-500/30 bg-purple-500/10 px-3 py-1 text-xs text-purple-300">
                <Sparkles size={14} />
                YOUR ALL-IN-ONE AI PLATFORM
              </div>

              <h2 className="text-3xl font-bold md:text-5xl">
                Create without <span className="gradient-text">limits.</span>
              </h2>

              <p className="mt-4 max-w-2xl text-gray-400">
                Chat, create images, generate videos and make music with
                powerful AI tools — all in one place.
              </p>
            </div>

            <div className="mb-10 grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
              {tools.map((tool) => {
                const Icon = tool.icon;
                return (
                  <button
                    key={tool.name}
                    onClick={() => setSelectedTool(tool.name)}
                    className={`rounded-2xl border p-5 text-left transition hover:-translate-y-1 hover:border-purple-500/50 ${selectedTool === tool.name ? "border-purple-500/50 bg-purple-500/10" : "border-white/10 bg-white/[0.03]"}`}
                  >
                    <div className={`mb-5 flex h-12 w-12 items-center justify-center rounded-xl ${tool.bg} ${tool.color}`}>
                      <Icon size={24} />
                    </div>
                    <h3 className="font-bold">{tool.name}</h3>
                    <p className="mt-2 text-sm text-gray-400">
                      {tool.description}
                    </p>
                    <div className="mt-5 flex items-center gap-2 text-sm text-purple-300">
                      Open Studio <ArrowRight size={15} />
                    </div>
                  </button>
                );
              })}
            </div>

            <div className="rounded-3xl border border-white/10 bg-gradient-to-br from-[#17132b] to-[#101827] p-6 md:p-9">
              <div className="mb-6 flex items-center gap-3">
                <div className="rounded-xl bg-purple-500/20 p-3 text-purple-300">
                  <Sparkles size={23} />
                </div>
                <div>
                  <h3 className="text-xl font-bold">{selectedTool}</h3>
                  <p className="text-sm text-gray-400">
                    Describe what you want to create
                  </p>
                </div>
              </div>

              <textarea
                value={prompt}
                onChange={(e) => setPrompt(e.target.value)}
                placeholder={`Describe your idea for ${selectedTool}...`}
                className="min-h-36 w-full resize-y rounded-2xl border border-white/10 bg-black/30 p-5 text-white outline-none placeholder:text-gray-600 focus:border-purple-500"
              />

              <div className="mt-4 flex flex-wrap items-center justify-between gap-3">
                <p className="text-xs text-gray-500">
                  AI generation will be connected in the next setup stage.
                </p>
                <button
                  disabled={!prompt.trim()}
                  onClick={() => alert("AI tools will be connected in the next setup stage.")}
                  className="gradient-button flex items-center gap-2 rounded-xl px-6 py-3 font-semibold disabled:cursor-not-allowed disabled:opacity-40"
                >
                  <Send size={17} />
                  Create
                </button>
              </div>
            </div>

            <div className="mt-8 flex flex-wrap items-center justify-between gap-3 text-xs text-gray-500">
              <span>© 2026 KPS POINT AI Studio</span>
              <span>Built for creators, powered by AI</span>
            </div>
          </div>
        </section>
      </div>
    </main>
  );
}
