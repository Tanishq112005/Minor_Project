"use client";

import { useEffect, useRef, useState } from "react";
import { Mic, MicOff, Send, Square, Volume2, VolumeX, Sparkles } from "lucide-react";
import { Button } from "@/components/ui/button";
import { ChatProse } from "@/components/chat/chat-prose";

type Message = {
  id: string;
  role: "user" | "assistant";
  text: string;
};

type AssistantStatus = "idle" | "listening" | "transcribing" | "thinking" | "speaking";

const BACKEND_URL =
  process.env.NEXT_PUBLIC_BACKEND_URL || "http://127.0.0.1:8000";

const QUICK_PROMPTS = [
  "What B.Tech branches are offered at IIIT Bhagalpur?",
  "Tell me about placement highlights.",
  "Where is the permanent campus located?",
];

export default function Home() {
  const [messages, setMessages] = useState<Message[]>([]);
  const [input, setInput] = useState("");
  const [status, setStatus] = useState<AssistantStatus>("idle");
  const [voiceEnabled, setVoiceEnabled] = useState(true);
  const [transcript, setTranscript] = useState<{ text: string; language?: string } | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [sessionId] = useState(() => `voice_${Date.now()}`);

  const mediaRecorderRef = useRef<MediaRecorder | null>(null);
  const chunksRef = useRef<Blob[]>([]);
  const audioRef = useRef<HTMLAudioElement | null>(null);
  const bottomRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, status]);

  const stopAudio = () => {
    if (audioRef.current) {
      audioRef.current.pause();
      audioRef.current.currentTime = 0;
      audioRef.current = null;
    }
    if (status === "speaking") setStatus("idle");
  };

  const speakText = async (text: string) => {
    if (!voiceEnabled || !text.trim()) {
      setStatus("idle");
      return;
    }
    try {
      setStatus("speaking");
      const res = await fetch(`${BACKEND_URL}/ai/tts`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ text: text.slice(0, 4500) }),
      });
      if (!res.ok) throw new Error(`TTS failed (${res.status})`);
      const blob = await res.blob();
      const url = URL.createObjectURL(blob);
      const audio = new Audio(url);
      audioRef.current = audio;
      audio.onended = () => {
        URL.revokeObjectURL(url);
        audioRef.current = null;
        setStatus("idle");
      };
      audio.onerror = () => {
        URL.revokeObjectURL(url);
        audioRef.current = null;
        setStatus("idle");
      };
      await audio.play();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to play voice");
      setStatus("idle");
    }
  };

  const sendMessage = async (text: string) => {
    const trimmed = text.trim();
    if (!trimmed) return;
    setError(null);
    stopAudio();

    const userMsg: Message = { id: `u_${Date.now()}`, role: "user", text: trimmed };
    setMessages((prev) => [...prev, userMsg]);
    setInput("");
    setStatus("thinking");

    try {
      const res = await fetch(`${BACKEND_URL}/ai/chat`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          message: trimmed,
          session_id: sessionId,
        }),
      });
      if (!res.ok) {
        const detail = await res.text();
        throw new Error(`Chat failed (${res.status}): ${detail}`);
      }
      const data = await res.json();
      const reply = data.response || "No response received.";
      setMessages((prev) => [
        ...prev,
        { id: `a_${Date.now()}`, role: "assistant", text: reply },
      ]);
      await speakText(reply);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Request failed");
      setStatus("idle");
    }
  };

  const toggleRecording = async () => {
    setError(null);
    if (status === "listening" && mediaRecorderRef.current) {
      mediaRecorderRef.current.stop();
      return;
    }

    stopAudio();
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      const recorder = new MediaRecorder(stream);
      chunksRef.current = [];

      recorder.ondataavailable = (e) => {
        if (e.data.size > 0) chunksRef.current.push(e.data);
      };

      recorder.onstop = async () => {
        stream.getTracks().forEach((t) => t.stop());
        const audioBlob = new Blob(chunksRef.current, { type: "audio/webm" });
        if (audioBlob.size === 0) {
          setStatus("idle");
          return;
        }

        setStatus("transcribing");
        try {
          const formData = new FormData();
          formData.append("file", audioBlob, "recording.webm");
          const res = await fetch(`${BACKEND_URL}/ai/stt`, {
            method: "POST",
            body: formData,
          });
          if (!res.ok) throw new Error(`STT failed (${res.status})`);
          const data = await res.json();
          if (data.text?.trim()) {
            setTranscript({
              text: data.text.trim(),
              language: data.language_code || undefined,
            });
            await sendMessage(data.text);
          } else {
            setError("Could not hear anything clearly. Please try again.");
            setStatus("idle");
          }
        } catch (err) {
          setError(err instanceof Error ? err.message : "Transcription failed");
          setStatus("idle");
        }
      };

      mediaRecorderRef.current = recorder;
      recorder.start();
      setStatus("listening");
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Microphone access denied or unavailable."
      );
      setStatus("idle");
    }
  };

  const statusLabel: Record<AssistantStatus, string> = {
    idle: "Ready",
    listening: "Listening... click mic to send",
    transcribing: "Transcribing speech...",
    thinking: "Mitra is thinking...",
    speaking: "Mitra is speaking...",
  };

  return (
    <div className="flex min-h-screen flex-col bg-background text-foreground">
      <header className="border-b px-6 py-4 flex items-center justify-between">
        <div className="flex items-center gap-2">
          <Sparkles className="h-5 w-5 text-primary" />
          <div>
            <h1 className="text-base font-semibold tracking-[-0.015em] leading-none">Mitra Voice Assistant</h1>
            <p className="text-xs text-muted-foreground mt-1">
              IIIT Bhagalpur AI • {statusLabel[status]}
            </p>
          </div>
        </div>
        <div className="flex items-center gap-2">
          {status === "speaking" && (
            <Button variant="outline" size="sm" onClick={stopAudio}>
              <Square className="h-4 w-4 mr-1" /> Stop
            </Button>
          )}
          <Button
            variant="outline"
            size="sm"
            onClick={() => setVoiceEnabled((v) => !v)}
          >
            {voiceEnabled ? (
              <>
                <Volume2 className="h-4 w-4 mr-1" /> Voice On
              </>
            ) : (
              <>
                <VolumeX className="h-4 w-4 mr-1" /> Voice Off
              </>
            )}
          </Button>
        </div>
      </header>

      <main className="flex-1 overflow-y-auto px-4 py-6 max-w-3xl w-full mx-auto space-y-4">
        {messages.length === 0 && (
          <div className="text-center py-12 space-y-6">
            <div className="space-y-2">
              <h2 className="text-2xl font-semibold tracking-[-0.02em]">Ask Mitra anything</h2>
              <p className="text-sm text-muted-foreground leading-relaxed">
                Tap the microphone to speak or type a question below.
              </p>
            </div>
            <div className="flex flex-wrap justify-center gap-2">
              {QUICK_PROMPTS.map((prompt) => (
                <Button
                  key={prompt}
                  variant="secondary"
                  size="sm"
                  onClick={() => sendMessage(prompt)}
                  disabled={status !== "idle"}
                >
                  {prompt}
                </Button>
              ))}
            </div>
          </div>
        )}

        {messages.map((m) => (
          <div
            key={m.id}
            className={`flex ${m.role === "user" ? "justify-end" : "justify-start"}`}
          >
            <div
              className={`max-w-[80%] rounded-2xl px-4 py-3 ${
                m.role === "user"
                  ? "bg-primary text-primary-foreground text-[15px] leading-[1.65] tracking-[-0.003em] whitespace-pre-wrap"
                  : "bg-muted text-foreground"
              }`}
            >
              {m.role === "assistant" ? <ChatProse text={m.text} /> : m.text}
            </div>
          </div>
        ))}

        {transcript && (
          <div className="rounded-lg border bg-card px-4 py-3 text-sm">
            <div className="flex items-center justify-between text-xs text-muted-foreground mb-1">
              <span>ElevenLabs STT Transcript</span>
              {transcript.language && (
                <span className="uppercase font-mono">{transcript.language}</span>
              )}
            </div>
            <p className="text-foreground">{transcript.text}</p>
          </div>
        )}

        {error && (
          <div className="rounded-lg border border-destructive/50 bg-destructive/10 px-4 py-2 text-xs text-destructive">
            {error}
          </div>
        )}
        <div ref={bottomRef} />
      </main>

      <footer className="border-t p-4">
        <form
          onSubmit={(e) => {
            e.preventDefault();
            sendMessage(input);
          }}
          className="max-w-3xl mx-auto flex items-center gap-2"
        >
          <Button
            type="button"
            variant={status === "listening" ? "destructive" : "outline"}
            size="icon"
            onClick={toggleRecording}
            disabled={status === "transcribing" || status === "thinking"}
            title={status === "listening" ? "Stop recording" : "Start speaking"}
          >
            {status === "listening" ? (
              <MicOff className="h-4 w-4" />
            ) : (
              <Mic className="h-4 w-4" />
            )}
          </Button>
          <input
            type="text"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder="Type or use the mic to ask Mitra..."
            disabled={status !== "idle" && status !== "speaking"}
            className="flex-1 rounded-md border bg-background px-3 py-2 text-[15px] leading-6 outline-none focus:ring-2 focus:ring-ring"
          />
          <Button
            type="submit"
            disabled={!input.trim() || (status !== "idle" && status !== "speaking")}
          >
            <Send className="h-4 w-4" />
          </Button>
        </form>
      </footer>
    </div>
  );
}
