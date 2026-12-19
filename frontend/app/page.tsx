type ThemeMode = "dark" | "aurora" | "light";

const [theme, setTheme] = useState<ThemeMode>("aurora");

const themeStyles = {
  dark: {
    shell: "bg-[#080b12] text-white",
    sidebar: "border-white/[0.07] bg-[#0d131d]",
    header: "border-white/[0.07] bg-[#080b12]/90",
    surface: "border-white/[0.08] bg-[#121824]",
    muted: "text-slate-400",
    inputWrap: "border-white/[0.09] bg-[#121824]/95",
  },
  aurora: {
    shell: "bg-[#070a14] text-slate-100",
    sidebar: "border-cyan-400/10 bg-[#0b1120]/95",
    header: "border-cyan-400/10 bg-[#070a14]/85",
    surface: "border-white/10 bg-[#10192d]/85",
    muted: "text-slate-300/75",
    inputWrap: "border-cyan-400/20 bg-[#0e1629]/90 shadow-cyan-950/30",
  },
  light: {
    shell: "bg-[#f4f7fb] text-slate-900",
    sidebar: "border-slate-200 bg-white",
    header: "border-slate-200 bg-white/90",
    surface: "border-slate-200 bg-white",
    muted: "text-slate-600",
    inputWrap: "border-slate-300 bg-white shadow-slate-200/70",
  },
}[theme];
