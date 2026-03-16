import Link from "next/link";

export default function Home() {
  return (
    <div className="relative min-h-screen overflow-hidden">
      {/* Ambient background */}
      <div className="pointer-events-none absolute inset-0">
        <div className="absolute -top-40 -left-40 h-[500px] w-[500px] rounded-full bg-primary-600/10 blur-[120px]" />
        <div className="absolute -bottom-40 -right-40 h-[500px] w-[500px] rounded-full bg-accent-600/10 blur-[120px]" />
        <div className="absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 h-[300px] w-[300px] rounded-full bg-primary-500/5 blur-[100px]" />
      </div>

      <div className="relative z-10 flex flex-col items-center justify-center min-h-screen px-6 text-center">
        {/* Badge */}
        <div className="mb-8 animate-fade-in">
          <span className="inline-flex items-center gap-2 rounded-full border border-primary-500/30 bg-primary-500/10 px-4 py-1.5 text-sm font-medium text-primary-300">
            <span className="h-2 w-2 rounded-full bg-primary-400 animate-pulse-soft" />
            AI-Powered Municipal Issue Resolution
          </span>
        </div>

        {/* Heading */}
        <h1 className="mb-6 max-w-4xl text-5xl font-extrabold leading-tight tracking-tight sm:text-6xl lg:text-7xl animate-slide-up">
          Smart City Issue
          <br />
          <span className="gradient-text">Resolution System</span>
        </h1>

        {/* Subtitle */}
        <p className="mb-12 max-w-2xl text-lg text-surface-400 animate-slide-up" style={{ animationDelay: "0.1s" }}>
          Report urban issues instantly. Our 4-agent AI pipeline classifies, deduplicates, prioritizes, and routes
          your reports to the right department — in under 10 seconds.
        </p>

        {/* CTAs */}
        <div className="flex flex-wrap items-center justify-center gap-4 animate-slide-up" style={{ animationDelay: "0.2s" }}>
          <Link
            href="/report"
            className="group relative inline-flex items-center gap-2 rounded-xl bg-gradient-to-r from-primary-600 to-accent-600 px-8 py-3.5 text-base font-semibold text-white shadow-lg shadow-primary-500/25 transition-all hover:shadow-primary-500/40 hover:scale-[1.02]"
          >
            📝 Report an Issue
            <svg className="h-4 w-4 transition-transform group-hover:translate-x-1" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13 7l5 5m0 0l-5 5m5-5H6" /></svg>
          </Link>
          <Link
            href="/dashboard"
            className="inline-flex items-center gap-2 rounded-xl border border-surface-700 bg-surface-800/50 px-8 py-3.5 text-base font-semibold text-surface-200 transition-all hover:border-surface-600 hover:bg-surface-700/50"
          >
            📊 View Dashboard
          </Link>
        </div>

        {/* Feature cards */}
        <div className="mt-24 grid w-full max-w-5xl grid-cols-1 gap-6 sm:grid-cols-2 lg:grid-cols-4 animate-slide-up" style={{ animationDelay: "0.3s" }}>
          {[
            { icon: "🤖", title: "AI Classification", desc: "Nova 2 Lite analyzes text & images to categorize issues automatically" },
            { icon: "🔍", title: "Deduplication", desc: "Detects duplicate reports using vector embeddings & location proximity" },
            { icon: "⚡", title: "Smart Priority", desc: "Scores issues 1-10 based on safety, impact, and urgency factors" },
            { icon: "🎯", title: "Auto-Routing", desc: "Routes to the right department with SLA deadlines in under 1 second" },
          ].map((f) => (
            <div key={f.title} className="glass-card p-6 text-left">
              <div className="mb-3 text-3xl">{f.icon}</div>
              <h3 className="mb-2 text-base font-semibold text-white">{f.title}</h3>
              <p className="text-sm text-surface-400 leading-relaxed">{f.desc}</p>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
