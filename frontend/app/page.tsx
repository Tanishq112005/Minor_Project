import Link from "next/link";
import {
  ArrowRight,
  BookOpen,
  Lock,
  MessageSquare,
  Mic,
  Sparkles,
  Zap,
} from "lucide-react";
import { Button } from "@/components/ui/button";
import { NavbarAuthActions } from "@/components/auth/navbar-auth-actions";

const FEATURES = [
  {
    icon: MessageSquare,
    title: "Smart Campus Chat",
    description:
      "Ask anything about academics, placements, or campus life and get clear, structured answers in seconds.",
  },
  {
    icon: Mic,
    title: "Voice-First Interaction",
    description:
      "Speak naturally with built-in speech-to-text and listen to responses with natural text-to-speech.",
  },
  {
    icon: BookOpen,
    title: "Grounded in Documents",
    description:
      "Responses are backed by institutional knowledge and vector search so information stays accurate.",
  },
  {
    icon: Zap,
    title: "Fast & Reliable",
    description:
      "Low-latency streaming responses with clean formatting, code blocks, and quick-follow-up support.",
  },
  {
    icon: Lock,
    title: "Secure Accounts",
    description:
      "Protected with OTP-verified signup, password recovery, and session-based authentication.",
  },
  {
    icon: Sparkles,
    title: "Workflow Ready",
    description:
      "Designed to assist students, faculty, and teams with everyday questions and productivity tasks.",
  },
];

const STEPS = [
  {
    step: "01",
    title: "Create your account",
    description: "Sign up in seconds with your email and verify with a quick OTP.",
  },
  {
    step: "02",
    title: "Ask by text or voice",
    description: "Type a question or use your microphone to talk naturally.",
  },
  {
    step: "03",
    title: "Get grounded answers",
    description: "Receive accurate, formatted responses tailored to your query.",
  },
];

export default function Home() {
  return (
    <div className="min-h-screen flex flex-col bg-background text-foreground font-sans">
      {/* Navbar */}
      <header className="sticky top-0 z-50 border-b border-border/80 bg-background/85 backdrop-blur-md">
        <div className="mx-auto flex h-16 max-w-6xl items-center justify-between px-4 sm:px-6">
          <Link href="/" className="flex items-center gap-2.5">
            <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-primary text-primary-foreground shadow-xs">
              <Sparkles className="h-4 w-4" />
            </span>
            <span className="text-lg font-semibold tracking-tight">
              Mitra AI
            </span>
          </Link>

          <nav className="hidden items-center gap-6 text-sm text-muted-foreground md:flex">
            <a
              href="#features"
              className="transition-colors hover:text-foreground"
            >
              Features
            </a>
            <a
              href="#how-it-works"
              className="transition-colors hover:text-foreground"
            >
              How it works
            </a>
            <Link
              href="/chat"
              className="transition-colors hover:text-foreground"
            >
              Chat
            </Link>
          </nav>

          <NavbarAuthActions />
        </div>
      </header>

      <main className="flex-1">
        {/* Hero Section */}
        <section className="relative overflow-hidden border-b border-border/60">
          <div className="mx-auto grid max-w-6xl gap-12 px-4 py-20 sm:px-6 md:py-28 lg:grid-cols-12 lg:items-center">
            <div className="lg:col-span-7">
              <div className="mb-6 inline-flex items-center gap-2 rounded-full border border-border bg-muted/60 px-3.5 py-1 text-xs font-medium text-muted-foreground">
                <Sparkles className="h-3.5 w-3.5 text-primary" />
                <span>Smart Assistant for Campus, Docs & Workflows</span>
              </div>

              <h1 className="font-serif text-4xl font-semibold tracking-tight text-foreground sm:text-5xl lg:text-6xl leading-[1.1]">
                Your intelligent companion for{" "}
                <span className="text-primary">instant answers</span>.
              </h1>

              <p className="mt-6 max-w-xl text-base text-muted-foreground sm:text-lg leading-relaxed">
                Mitra AI brings together conversational AI, voice interaction,
                and institutional knowledge so you can find what you need
                faster—whether you are on campus or working through documents.
              </p>

              <div className="mt-8 flex flex-wrap items-center gap-3">
                <Button
                  size="lg"
                  nativeButton={false}
                  render={<Link href="/signup" className="gap-2" />}
                >
                  Get Started
                  <ArrowRight className="h-4 w-4" />
                </Button>
                <Button
                  size="lg"
                  variant="outline"
                  nativeButton={false}
                  render={<Link href="/login" />}
                >
                  Login to Account
                </Button>
              </div>

              <div className="mt-8 flex items-center gap-6 text-xs text-muted-foreground">
                <div className="flex items-center gap-2">
                  <span className="h-2 w-2 rounded-full bg-primary" />
                  <span>Voice & Text</span>
                </div>
                <div className="flex items-center gap-2">
                  <span className="h-2 w-2 rounded-full bg-primary" />
                  <span>OTP Verified</span>
                </div>
                <div className="flex items-center gap-2">
                  <span className="h-2 w-2 rounded-full bg-primary" />
                  <span>Fast Responses</span>
                </div>
              </div>
            </div>

            {/* Hero Preview Card */}
            <div className="lg:col-span-5">
              <div className="rounded-2xl border border-border bg-card p-5 shadow-lg">
                <div className="flex items-center justify-between border-b border-border pb-3">
                  <div className="flex items-center gap-2">
                    <span className="h-2.5 w-2.5 rounded-full bg-primary" />
                    <span className="text-xs font-medium text-muted-foreground font-mono">
                      mitra-assistant
                    </span>
                  </div>
                  <span className="rounded-md bg-accent px-2 py-0.5 text-[11px] font-medium text-accent-foreground">
                    Online
                  </span>
                </div>

                <div className="mt-4 space-y-4 text-sm">
                  <div className="ml-auto max-w-[85%] rounded-xl bg-primary px-4 py-2.5 text-primary-foreground">
                    What B.Tech branches are offered at IIIT Bhagalpur?
                  </div>

                  <div className="max-w-[90%] rounded-xl border border-border bg-muted/50 px-4 py-3 text-foreground">
                    <p className="font-medium text-xs text-muted-foreground mb-1.5">
                      Mitra AI
                    </p>
                    <p className="leading-relaxed text-sm">
                      IIIT Bhagalpur offers B.Tech programs in Computer Science
                      &amp; Engineering (CSE), Electronics &amp; Communication
                      Engineering (ECE), Mechatronics &amp; Automation
                      Engineering (MEA), and Mathematics &amp; Computing (MNC).
                    </p>
                  </div>
                </div>

                <div className="mt-5 flex items-center justify-between rounded-lg border border-border bg-background px-3 py-2 text-xs text-muted-foreground">
                  <span>Ask a question or use voice...</span>
                  <div className="flex items-center gap-1.5">
                    <Mic className="h-3.5 w-3.5" />
                    <ArrowRight className="h-3.5 w-3.5 text-primary" />
                  </div>
                </div>
              </div>
            </div>
          </div>
        </section>

        {/* Features Section */}
        <section id="features" className="py-20 sm:py-24">
          <div className="mx-auto max-w-6xl px-4 sm:px-6">
            <div className="max-w-2xl">
              <p className="text-xs font-semibold uppercase tracking-widest text-primary font-mono">
                Features
              </p>
              <h2 className="mt-2 font-serif text-3xl font-semibold tracking-tight sm:text-4xl">
                Everything you need in one assistant
              </h2>
              <p className="mt-3 text-muted-foreground">
                Built to handle everyday campus queries, voice conversations,
                and document-backed workflows effortlessly.
              </p>
            </div>

            <div className="mt-12 grid gap-6 sm:grid-cols-2 lg:grid-cols-3">
              {FEATURES.map((feature) => {
                const Icon = feature.icon;
                return (
                  <div
                    key={feature.title}
                    className="group rounded-xl border border-border bg-card p-6 transition-all hover:border-primary/50 hover:shadow-md"
                  >
                    <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-accent text-accent-foreground">
                      <Icon className="h-5 w-5" />
                    </div>
                    <h3 className="mt-4 text-base font-semibold tracking-tight">
                      {feature.title}
                    </h3>
                    <p className="mt-2 text-sm text-muted-foreground leading-relaxed">
                      {feature.description}
                    </p>
                  </div>
                );
              })}
            </div>
          </div>
        </section>

        {/* How It Works Section */}
        <section
          id="how-it-works"
          className="border-t border-border/60 bg-muted/30 py-20 sm:py-24"
        >
          <div className="mx-auto max-w-6xl px-4 sm:px-6">
            <div className="text-center max-w-2xl mx-auto">
              <p className="text-xs font-semibold uppercase tracking-widest text-primary font-mono">
                How it works
              </p>
              <h2 className="mt-2 font-serif text-3xl font-semibold tracking-tight sm:text-4xl">
                Start in three simple steps
              </h2>
            </div>

            <div className="mt-12 grid gap-6 md:grid-cols-3">
              {STEPS.map((item) => (
                <div
                  key={item.step}
                  className="rounded-xl border border-border bg-card p-6"
                >
                  <span className="font-mono text-xs font-semibold text-primary">
                    {item.step}
                  </span>
                  <h3 className="mt-3 text-base font-semibold">{item.title}</h3>
                  <p className="mt-2 text-sm text-muted-foreground leading-relaxed">
                    {item.description}
                  </p>
                </div>
              ))}
            </div>

            {/* Bottom CTA */}
            <div className="mt-16 rounded-2xl border border-border bg-card p-8 text-center sm:p-12">
              <h3 className="font-serif text-2xl font-semibold tracking-tight sm:text-3xl">
                Ready to try Mitra AI?
              </h3>
              <p className="mx-auto mt-3 max-w-lg text-sm text-muted-foreground sm:text-base">
                Sign in to your account or create a new one to start chatting
                with Mitra AI.
              </p>
              <div className="mt-6 flex flex-wrap items-center justify-center gap-3">
                <Button
                  size="lg"
                  nativeButton={false}
                  render={<Link href="/signup" />}
                >
                  Create Account
                </Button>
                <Button
                  size="lg"
                  variant="outline"
                  nativeButton={false}
                  render={<Link href="/login" />}
                >
                  Login
                </Button>
              </div>
            </div>
          </div>
        </section>
      </main>

      {/* Footer */}
      <footer className="border-t border-border bg-background py-8">
        <div className="mx-auto flex max-w-6xl flex-col items-center justify-between gap-4 px-4 text-xs text-muted-foreground sm:flex-row sm:px-6">
          <div className="flex items-center gap-2">
            <Sparkles className="h-3.5 w-3.5 text-primary" />
            <span className="font-medium text-foreground">Mitra AI</span>
            <span>&middot; Smart Assistant</span>
          </div>
          <div className="flex items-center gap-5">
            <Link href="/login" className="hover:text-foreground">
              Login
            </Link>
            <Link href="/signup" className="hover:text-foreground">
              Sign Up
            </Link>
            <Link href="/account" className="hover:text-foreground">
              Account
            </Link>
            <Link href="/chat" className="hover:text-foreground">
              Chat
            </Link>
          </div>
        </div>
      </footer>
    </div>
  );
}
