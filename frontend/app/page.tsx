import Image from "next/image";
import Link from "next/link";
import {
  ArrowRight,
  BookOpen,
  Building2,
  ExternalLink,
  GraduationCap,
  Lock,
  MapPin,
  MessageSquare,
  Mic,
  Sunset,
  Zap,
} from "lucide-react";
import { Button } from "@/components/ui/button";
import { NavbarAuthActions } from "@/components/auth/navbar-auth-actions";
import { ProtectedChatLink } from "@/components/auth/protected-chat-link";
import { McpConnectCard } from "@/components/home/mcp-connect-card";

const FEATURES = [
  {
    icon: MessageSquare,
    title: "Smart Campus Chat",
    description:
      "Ask about IIIT Bhagalpur academics, placements, hostels, clubs, or exam schedules and get structured answers in seconds.",
  },
  {
    icon: Mic,
    title: "Voice-First Interaction",
    description:
      "Speak naturally with built-in speech-to-text and listen to spoken responses with natural text-to-speech.",
  },
  {
    icon: BookOpen,
    title: "Grounded in IIITBH Docs",
    description:
      "Responses are backed by institutional knowledge, circulars, and vector search so campus info stays accurate.",
  },
  {
    icon: Zap,
    title: "Fast & Reliable",
    description:
      "Low-latency streaming responses with clean formatting, code blocks, and instant follow-up support.",
  },
  {
    icon: Lock,
    title: "Secure Accounts",
    description:
      "Protected with OTP-verified signup, password recovery, and session-based authentication.",
  },
  {
    icon: GraduationCap,
    title: "Built for Campus Life",
    description:
      "Designed to assist IIIT Bhagalpur students, faculty, and teams with everyday questions and workflows.",
  },
];

const STEPS = [
  {
    step: "01",
    title: "Create your account",
    description:
      "Sign up in seconds with your email and verify with a quick OTP.",
  },
  {
    step: "02",
    title: "Ask by text or voice",
    description:
      "Type a question about IIIT Bhagalpur or use your microphone to talk naturally.",
  },
  {
    step: "03",
    title: "Get grounded answers",
    description:
      "Receive accurate, formatted responses tailored to campus documents and your query.",
  },
];

export default function Home() {
  return (
    <div className="min-h-screen flex flex-col bg-background text-foreground font-sans">
      {/* Main Navbar with Official IIIT Bhagalpur Logo */}
      <header className="sticky top-0 z-50 border-b border-border/80 bg-background/90 backdrop-blur-md">
        <div className="mx-auto flex h-18 max-w-6xl items-center justify-between px-4 sm:px-6">
          <Link href="/" className="flex items-center gap-3">
            <div className="relative flex h-11 w-11 shrink-0 items-center justify-center rounded-full bg-white p-0.5 shadow-sm ring-1 ring-[#011844]/15">
              <Image
                src="/images/iiitbh-logo.png"
                alt="IIIT Bhagalpur Official Logo"
                width={42}
                height={42}
                className="h-10 w-10 rounded-full object-contain"
                priority
              />
            </div>
            <div className="flex flex-col">
              <span className="text-base font-bold tracking-tight text-[#011844] dark:text-foreground sm:text-lg leading-tight">
                IIIT Bhagalpur
              </span>
              <span className="text-[11px] text-muted-foreground hidden sm:block">
                Campus AI Portal · Sabour, Bhagalpur
              </span>
            </div>
          </Link>

          <nav className="hidden items-center gap-6 text-sm font-medium text-muted-foreground md:flex">
            <a
              href="#campus"
              className="transition-colors hover:text-[#011844] dark:hover:text-foreground"
            >
              Campus
            </a>
            <a
              href="#features"
              className="transition-colors hover:text-[#011844] dark:hover:text-foreground"
            >
              Features
            </a>
            <a
              href="#mcp-server"
              className="transition-colors hover:text-[#011844] dark:hover:text-foreground"
            >
              MCP Server
            </a>
            <a
              href="#how-it-works"
              className="transition-colors hover:text-[#011844] dark:hover:text-foreground"
            >
              How it works
            </a>
            <ProtectedChatLink className="transition-colors hover:text-[#011844] dark:hover:text-foreground">
              Chat
            </ProtectedChatLink>
          </nav>

          <NavbarAuthActions />
        </div>
      </header>

      <main className="flex-1">
        {/* Hero Section with Clear IIIT Bhagalpur Library Background */}
        <section className="relative overflow-hidden border-b border-border/60 bg-[#011844]">
          <div className="pointer-events-none absolute inset-0 overflow-hidden">
            <Image
              src="/images/iiitbh-pyramid-campus.jpg"
              alt="IIIT Bhagalpur Library Pyramid"
              fill
              priority
              sizes="100vw"
              className="object-cover object-center contrast-[1.04] saturate-110"
            />
            <div className="absolute inset-0 bg-gradient-to-r from-[#011844]/80 via-[#011844]/35 to-transparent" />
            <div className="absolute inset-0 bg-gradient-to-t from-[#011844]/45 via-transparent to-transparent" />
          </div>

          <div className="relative z-10 mx-auto grid max-w-6xl gap-10 px-4 py-16 sm:px-6 md:py-24 lg:grid-cols-12 lg:items-center">
            <div className="lg:col-span-7 text-white">
              <div className="mb-6 inline-flex items-center gap-2.5 rounded-full border border-white/20 bg-white/10 px-3.5 py-1.5 text-xs font-medium text-slate-100 backdrop-blur-md">
                <span className="flex h-5 w-5 items-center justify-center rounded-full bg-white p-0.5">
                  <Image
                    src="/images/iiitbh-logo.png"
                    alt="IIITBH Crest"
                    width={18}
                    height={18}
                    className="h-4 w-4 object-contain"
                  />
                </span>
                <span>
                  IIIT Bhagalpur · Official Campus AI &amp; Knowledge Desk
                </span>
              </div>

              <h1 className="font-serif text-4xl font-semibold tracking-tight text-white sm:text-5xl lg:text-6xl leading-[1.1] drop-shadow-sm">
                Your intelligent companion for{" "}
                <span className="text-amber-300">IIIT Bhagalpur</span>.
              </h1>

              <p className="mt-6 max-w-xl text-base text-slate-200/95 sm:text-lg leading-relaxed">
                Bringing together conversational AI, voice interaction, and IIIT
                Bhagalpur&apos;s institutional knowledge so students, faculty,
                and visitors find accurate campus answers faster.
              </p>

              <div className="mt-8 flex flex-wrap items-center gap-3">
                <Button
                  size="lg"
                  nativeButton={false}
                  render={
                    <Link
                      href="/signup"
                      className="gap-2 shadow-lg shadow-amber-500/20"
                    />
                  }
                >
                  Get Started
                  <ArrowRight className="h-4 w-4" />
                </Button>
                <Button
                  size="lg"
                  variant="outline"
                  nativeButton={false}
                  render={
                    <Link
                      href="/login"
                      className="border-white/30 bg-white/10 text-white backdrop-blur-md hover:bg-white/20 hover:text-white"
                    />
                  }
                >
                  Login to Account
                </Button>
                <Button
                  size="lg"
                  variant="ghost"
                  nativeButton={false}
                  render={
                    <ProtectedChatLink className="text-amber-200 hover:bg-white/10 hover:text-amber-100" />
                  }
                >
                  Open Assistant
                  <MessageSquare className="h-4 w-4" />
                </Button>
              </div>

              <div className="mt-8 flex flex-wrap items-center gap-6 text-xs text-slate-200/90">
                <div className="flex items-center gap-2">
                  <span className="h-2 w-2 rounded-full bg-amber-400" />
                  <span>Voice &amp; Text</span>
                </div>
                <div className="flex items-center gap-2">
                  <span className="h-2 w-2 rounded-full bg-amber-400" />
                  <span>OTP Verified</span>
                </div>
                <div className="flex items-center gap-2">
                  <span className="h-2 w-2 rounded-full bg-amber-400" />
                  <span>IIITBH Grounded Knowledge</span>
                </div>
                <a
                  href="#mcp-server"
                  className="flex items-center gap-2 text-amber-200 hover:text-amber-100 transition-colors"
                >
                  <span className="h-2 w-2 rounded-full bg-emerald-400 animate-pulse" />
                  <span>MCP Server Live</span>
                </a>
              </div>
            </div>

            {/* Frosted Glass Hero Preview Card */}
            <div className="lg:col-span-5">
              <div className="rounded-2xl border border-white/20 bg-card/95 p-5 text-card-foreground shadow-2xl backdrop-blur-xl">
                <div className="flex items-center justify-between border-b border-border pb-3">
                  <div className="flex items-center gap-2.5">
                    <div className="flex h-8 w-8 items-center justify-center rounded-full bg-white ring-1 ring-border">
                      <Image
                        src="/images/iiitbh-logo.png"
                        alt="IIIT Bhagalpur"
                        width={28}
                        height={28}
                        className="h-7 w-7 rounded-full object-contain"
                      />
                    </div>
                    <div className="flex flex-col">
                      <span className="text-xs font-semibold text-foreground">
                        IIIT Bhagalpur Assistant
                      </span>
                      <span className="text-[10px] font-mono text-muted-foreground">
                        iiitbh-campus-desk
                      </span>
                    </div>
                  </div>
                  <span className="inline-flex items-center gap-1.5 rounded-full bg-emerald-500/15 px-2.5 py-0.5 text-[11px] font-medium text-emerald-700 dark:text-emerald-300">
                    <span className="h-1.5 w-1.5 rounded-full bg-emerald-500 animate-pulse" />
                    Online
                  </span>
                </div>

                <div className="mt-4 space-y-4 text-sm">
                  <div className="ml-auto max-w-[85%] rounded-xl bg-[#011844] px-4 py-2.5 text-white shadow-xs">
                    What B.Tech branches are offered at IIIT Bhagalpur?
                  </div>

                  <div className="max-w-[92%] rounded-xl border border-border bg-muted/60 px-4 py-3 text-foreground">
                    <p className="font-medium text-xs text-[#011844] dark:text-amber-300 mb-1.5 flex items-center gap-1.5">
                      <Image
                        src="/images/iiitbh-logo.png"
                        alt="IIITBH"
                        width={14}
                        height={14}
                        className="h-3.5 w-3.5 rounded-full object-contain bg-white"
                      />
                      IIIT Bhagalpur AI
                    </p>
                    <p className="leading-relaxed text-sm">
                      IIIT Bhagalpur offers B.Tech programs in Computer Science
                      &amp; Engineering (CSE), Electronics &amp; Communication
                      Engineering (ECE), Mechatronics &amp; Automation
                      Engineering (MEA), and Mathematics &amp; Computing (MNC).
                    </p>
                  </div>
                </div>

                <ProtectedChatLink className="mt-5 flex items-center justify-between rounded-lg border border-border bg-background px-3 py-2.5 text-xs text-muted-foreground transition-colors hover:border-primary/50 hover:text-foreground">
                  <span>Ask about IIIT Bhagalpur or use voice...</span>
                  <div className="flex items-center gap-1.5">
                    <Mic className="h-3.5 w-3.5" />
                    <ArrowRight className="h-3.5 w-3.5 text-primary" />
                  </div>
                </ProtectedChatLink>
              </div>
            </div>
          </div>
        </section>

        {/* Campus & Landmarks Showcase */}
        <section
          id="campus"
          className="border-b border-border/60 bg-muted/25 py-16 sm:py-20"
        >
          <div className="mx-auto max-w-6xl px-4 sm:px-6">
            <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-end">
              <div className="max-w-2xl">
                <p className="text-xs font-semibold uppercase tracking-widest text-[#011844] dark:text-primary font-mono">
                  Sabour Campus · Bhagalpur
                </p>
                <h2 className="mt-2 font-serif text-3xl font-semibold tracking-tight sm:text-4xl">
                  Life &amp; Landmarks at IIIT Bhagalpur
                </h2>
                <p className="mt-2 text-muted-foreground">
                  From the iconic glass pyramid and evening campus avenues to
                  the scenic riverside grounds along the Ganga.
                </p>
              </div>
              <div className="inline-flex items-center gap-1.5 text-xs font-medium text-muted-foreground">
                <MapPin className="h-3.5 w-3.5 text-primary" />
                <span>Sabour, Bhagalpur, Bihar 813210</span>
              </div>
            </div>

            <div className="mt-10 grid gap-6 md:grid-cols-2 lg:grid-cols-3">
              {/* Card 1: Pyramid at Sunset */}
              <div className="group relative overflow-hidden rounded-2xl border border-border bg-card shadow-sm">
                <div className="relative aspect-[4/3] w-full overflow-hidden">
                  <Image
                    src="/images/iiitbh-pyramid-campus.jpg"
                    alt="IIIT Bhagalpur Iconic Pyramid Building at Sunset"
                    fill
                    sizes="(max-width: 768px) 100vw, (max-width: 1024px) 50vw, 33vw"
                    className="object-cover transition-transform duration-500 group-hover:scale-105"
                  />
                  <div className="absolute inset-0 bg-gradient-to-t from-[#011844]/90 via-[#011844]/20 to-transparent" />
                  <div className="absolute bottom-0 left-0 right-0 p-5 text-white">
                    <span className="inline-flex items-center gap-1.5 rounded-full bg-amber-400/20 px-2.5 py-0.5 text-[11px] font-medium text-amber-200 backdrop-blur-sm border border-amber-300/30">
                      <Building2 className="h-3 w-3" />
                      Academic Landmark
                    </span>
                    <h3 className="mt-2 font-serif text-lg font-semibold sm:text-xl">
                      The Iconic Glass Pyramid
                    </h3>
                    <p className="mt-1 text-xs text-slate-200 leading-relaxed">
                      The centerpiece of IIIT Bhagalpur&apos;s permanent campus
                      for lectures, research, and innovation.
                    </p>
                  </div>
                </div>
              </div>

              {/* Card 2: Twilight Campus Walkway (newly uploaded) */}
              <div className="group relative overflow-hidden rounded-2xl border border-border bg-card shadow-sm">
                <div className="relative aspect-[4/3] w-full overflow-hidden">
                  <Image
                    src="/images/iiitbh-twilight-campus.jpg"
                    alt="IIIT Bhagalpur Evening Campus Walkway and Illuminated Pyramid"
                    fill
                    sizes="(max-width: 768px) 100vw, (max-width: 1024px) 50vw, 33vw"
                    className="object-cover transition-transform duration-500 group-hover:scale-105"
                  />
                  <div className="absolute inset-0 bg-gradient-to-t from-[#011844]/90 via-[#011844]/20 to-transparent" />
                  <div className="absolute bottom-0 left-0 right-0 p-5 text-white">
                    <span className="inline-flex items-center gap-1.5 rounded-full bg-indigo-400/20 px-2.5 py-0.5 text-[11px] font-medium text-indigo-100 backdrop-blur-sm border border-indigo-300/30">
                      <Sunset className="h-3 w-3 text-amber-300" />
                      Evening Campus
                    </span>
                    <h3 className="mt-2 font-serif text-lg font-semibold sm:text-xl">
                      Twilight Campus Avenue
                    </h3>
                    <p className="mt-1 text-xs text-slate-200 leading-relaxed">
                      Tree-lined walkways leading toward the illuminated
                      academic complex and pyramid under Bhagalpur skies.
                    </p>
                  </div>
                </div>
              </div>

              {/* Card 3: Aerial View on Ganga */}
              <div className="group relative overflow-hidden rounded-2xl border border-border bg-card shadow-sm md:col-span-2 lg:col-span-1">
                <div className="relative aspect-[4/3] w-full overflow-hidden">
                  <Image
                    src="/images/iiitbh-aerial-campus.jpg"
                    alt="Aerial view of IIIT Bhagalpur Campus beside the Ganga River"
                    fill
                    sizes="(max-width: 768px) 100vw, (max-width: 1024px) 100vw, 33vw"
                    className="object-cover transition-transform duration-500 group-hover:scale-105"
                  />
                  <div className="absolute inset-0 bg-gradient-to-t from-[#011844]/90 via-[#011844]/20 to-transparent" />
                  <div className="absolute bottom-0 left-0 right-0 p-5 text-white">
                    <span className="inline-flex items-center gap-1.5 rounded-full bg-white/15 px-2.5 py-0.5 text-[11px] font-medium text-slate-100 backdrop-blur-sm border border-white/20">
                      <MapPin className="h-3 w-3 text-amber-300" />
                      Aerial View
                    </span>
                    <h3 className="mt-2 font-serif text-lg font-semibold sm:text-xl">
                      Campus on the Ganga Banks
                    </h3>
                    <p className="mt-1 text-xs text-slate-200 leading-relaxed">
                      Academic blocks, central pyramid, and residential hostels
                      along the serene banks of the river Ganga.
                    </p>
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
              <p className="text-xs font-semibold uppercase tracking-widest text-[#011844] dark:text-primary font-mono">
                Features
              </p>
              <h2 className="mt-2 font-serif text-3xl font-semibold tracking-tight sm:text-4xl">
                Everything you need in one campus assistant
              </h2>
              <p className="mt-3 text-muted-foreground">
                Built to handle everyday IIIT Bhagalpur queries, voice
                conversations, and document-backed workflows effortlessly.
              </p>
            </div>

            <div className="mt-12 grid gap-6 sm:grid-cols-2 lg:grid-cols-3">
              {FEATURES.map((feature) => {
                const Icon = feature.icon;
                return (
                  <div
                    key={feature.title}
                    className="group rounded-xl border border-border bg-card p-6 transition-all hover:border-[#011844]/40 dark:hover:border-primary/50 hover:shadow-md"
                  >
                    <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-[#011844]/8 text-[#011844] dark:bg-accent dark:text-accent-foreground transition-colors group-hover:bg-[#011844] group-hover:text-white dark:group-hover:bg-primary dark:group-hover:text-primary-foreground">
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

        {/* MCP Server Integration Section (Full-Width End-to-End Blue Band) */}
        <section
          id="mcp-server"
          className="relative w-full overflow-hidden border-y border-blue-400/20 bg-gradient-to-br from-[#011844] via-[#062256] to-[#0a2d6e] py-20 text-white sm:py-24"
        >
          {/* Subtle ambient glow */}
          <div className="pointer-events-none absolute -top-24 -right-24 h-80 w-80 rounded-full bg-amber-400/10 blur-3xl" />
          <div className="pointer-events-none absolute -bottom-24 -left-24 h-80 w-80 rounded-full bg-blue-400/15 blur-3xl" />

          <div className="relative z-10 mx-auto max-w-6xl px-4 sm:px-6">
            <div className="grid gap-8 lg:grid-cols-12 lg:items-center lg:gap-10">
              <div className="lg:col-span-5">
                <p className="text-xs font-semibold uppercase tracking-widest text-amber-300 font-mono">
                  MCP Server Available
                </p>
                <h2 className="mt-2 font-serif text-3xl font-semibold tracking-tight text-white sm:text-4xl">
                  Connect directly via Model Context Protocol
                </h2>
                <p className="mt-3 text-slate-200/90 leading-relaxed">
                  Use our hosted IIIT Bhagalpur MCP server inside Claude,
                  ChatGPT, Cursor, VS Code, or your own AI workflow to query
                  verified campus knowledge in real time.
                </p>
                <div className="mt-6 flex flex-wrap items-center gap-2.5 text-xs text-slate-100">
                  <span className="rounded-full border border-white/20 bg-white/10 px-3 py-1 backdrop-blur-xs">
                    Stateless RAG Search
                  </span>
                  <span className="rounded-full border border-white/20 bg-white/10 px-3 py-1 backdrop-blur-xs">
                    Streamable HTTP
                  </span>
                  <span className="rounded-full border border-white/20 bg-white/10 px-3 py-1 backdrop-blur-xs">
                    No Setup Required
                  </span>
                </div>
              </div>

              <div className="lg:col-span-7">
                <McpConnectCard />
              </div>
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
              <p className="text-xs font-semibold uppercase tracking-widest text-[#011844] dark:text-primary font-mono">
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
                  className="rounded-xl border border-border bg-card p-6 shadow-2xs"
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

            {/* Bottom CTA with Blurred Twilight Campus Image */}
            <div className="relative mt-16 overflow-hidden rounded-2xl border border-[#011844]/20 bg-[#011844] p-8 text-center text-white shadow-xl sm:p-14">
              <div className="pointer-events-none absolute inset-0 overflow-hidden">
                <Image
                  src="/images/iiitbh-twilight-campus.jpg"
                  alt="IIIT Bhagalpur Twilight Campus Backdrop"
                  fill
                  sizes="100vw"
                  className="object-cover object-center blur-[1.5px] brightness-[0.85]"
                />
                <div className="absolute inset-0 bg-[#011844]/35" />
              </div>

              <div className="relative z-10 mx-auto max-w-xl">
                <div className="mx-auto mb-5 flex h-16 w-16 items-center justify-center rounded-full bg-white p-1 shadow-lg ring-2 ring-amber-300/60">
                  <Image
                    src="/images/iiitbh-logo.png"
                    alt="IIIT Bhagalpur Crest"
                    width={56}
                    height={56}
                    className="h-14 w-14 rounded-full object-contain"
                  />
                </div>

                <h3 className="font-serif text-2xl font-semibold tracking-tight sm:text-3xl">
                  Ready to explore IIIT Bhagalpur?
                </h3>
                <p className="mx-auto mt-3 max-w-lg text-sm text-slate-200 sm:text-base">
                  Sign in to your account or create a new one to start chatting
                  with the IIIT Bhagalpur campus assistant.
                </p>
                <div className="mt-7 flex flex-wrap items-center justify-center gap-3">
                  <Button
                    size="lg"
                    nativeButton={false}
                    render={<Link href="/signup" className="gap-2" />}
                  >
                    Create Account
                    <ArrowRight className="h-4 w-4" />
                  </Button>
                  <Button
                    size="lg"
                    variant="outline"
                    nativeButton={false}
                    render={
                      <Link
                        href="/login"
                        className="border-white/30 bg-white/10 text-white backdrop-blur-md hover:bg-white/20 hover:text-white"
                      />
                    }
                  >
                    Login
                  </Button>
                </div>
              </div>
            </div>
          </div>
        </section>
      </main>

      {/* Institutional Footer */}
      <footer className="border-t border-amber-400/25 bg-[#011844] py-10 text-slate-200">
        <div className="mx-auto flex max-w-6xl flex-col items-center justify-between gap-6 px-4 text-xs sm:flex-row sm:px-6">
          <div className="flex items-center gap-3">
            <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-full bg-white p-0.5">
              <Image
                src="/images/iiitbh-logo.png"
                alt="IIIT Bhagalpur Logo"
                width={36}
                height={36}
                className="h-9 w-9 rounded-full object-contain"
              />
            </div>
            <div>
              <p className="font-semibold text-white text-sm">
                Indian Institute of Information Technology Bhagalpur
              </p>
              <p className="text-slate-300">
                भारतीय सूचना प्रौद्योगिकी संस्थान भागलपुर · चारित्र्यम् मम जीवनम्
              </p>
            </div>
          </div>

          <div className="flex flex-wrap items-center justify-center gap-5 text-slate-300">
            <Link href="/login" className="hover:text-amber-300 transition-colors">
              Login
            </Link>
            <Link
              href="/signup"
              className="hover:text-amber-300 transition-colors"
            >
              Sign Up
            </Link>
            <Link
              href="/account"
              className="hover:text-amber-300 transition-colors"
            >
              Account
            </Link>
            <ProtectedChatLink className="hover:text-amber-300 transition-colors">
              Chat
            </ProtectedChatLink>
            <a
              href="#mcp-server"
              className="hover:text-amber-300 transition-colors"
            >
              MCP Server
            </a>
            <a
              href="https://www.iiitbh.ac.in"
              target="_blank"
              rel="noreferrer"
              className="inline-flex items-center gap-1 text-amber-300 hover:text-amber-200 transition-colors"
            >
              Official Portal
              <ExternalLink className="h-3 w-3" />
            </a>
          </div>
        </div>
      </footer>
    </div>
  );
}
