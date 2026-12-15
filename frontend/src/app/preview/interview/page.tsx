"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import {
  IconMic,
  IconMicOff,
  IconPhoneOff,
  IconRotateCcw,
  IconSkipForward,
  IconVideo,
  IconVideoOff,
} from "@/preview/components/Icons";
import { InterviewerAvatar } from "@/preview/components/InterviewerAvatar";
import { Chip, GlassCard, PreviewButton, SectionHeader } from "@/preview/components/ui";
import {
  buildInterviewFeedback,
  type RecordedInterviewTurn,
  VIDEO_INTERVIEW_BANK,
} from "@/preview/data/interview";
import { STUDENT_PROFILE } from "@/preview/data/navigation";

interface SpeechRecognitionInstance {
  lang: string;
  continuous: boolean;
  interimResults: boolean;
  onresult: ((event: { results: ArrayLike<{ isFinal?: boolean } & ArrayLike<{ transcript: string }>> }) => void) | null;
  onerror: ((event: { error: string }) => void) | null;
  onend: (() => void) | null;
  start: () => void;
  stop: () => void;
}

type CallPhase = "prejoin" | "call" | "summary";

const SILENCE_SUBMIT_MS = 2500;

export default function PreviewVideoInterviewPage() {
  const [phase, setPhase] = useState<CallPhase>("prejoin");
  const [cameraOn, setCameraOn] = useState(true);
  const [micOn, setMicOn] = useState(true);
  const [micLevel, setMicLevel] = useState(0);
  const [mediaNotice, setMediaNotice] = useState("Checking camera and microphone permissions...");
  const [speechSupported, setSpeechSupported] = useState(false);
  const [fallbackTypeMode, setFallbackTypeMode] = useState(false);

  const [questionIdx, setQuestionIdx] = useState(0);
  const [isFollowUpTurn, setIsFollowUpTurn] = useState(false);
  const [activePrompt, setActivePrompt] = useState(VIDEO_INTERVIEW_BANK[0].question);
  const [interviewerSpeaking, setInterviewerSpeaking] = useState(false);
  const [listening, setListening] = useState(false);
  const [liveCaption, setLiveCaption] = useState("");
  const [typedDraft, setTypedDraft] = useState("");
  const [elapsedSeconds, setElapsedSeconds] = useState(0);
  const [turns, setTurns] = useState<RecordedInterviewTurn[]>([]);
  const [transcriptOpen, setTranscriptOpen] = useState(false);

  const streamRef = useRef<MediaStream | null>(null);
  const prejoinVideoRef = useRef<HTMLVideoElement | null>(null);
  const pipVideoRef = useRef<HTMLVideoElement | null>(null);
  const audioCtxRef = useRef<AudioContext | null>(null);
  const meterFrameRef = useRef<number | null>(null);

  const recognitionRef = useRef<SpeechRecognitionInstance | null>(null);
  const silenceTimerRef = useRef<ReturnType<typeof setTimeout> | null>(null);
  const speakFallbackTimerRef = useRef<ReturnType<typeof setTimeout> | null>(null);
  const latestTranscriptRef = useRef("");
  const phaseRef = useRef<CallPhase>("prejoin");
  const isFinalizingRef = useRef(false);

  phaseRef.current = phase;

  const clearTimers = useCallback(() => {
    if (silenceTimerRef.current) {
      clearTimeout(silenceTimerRef.current);
      silenceTimerRef.current = null;
    }
    if (speakFallbackTimerRef.current) {
      clearTimeout(speakFallbackTimerRef.current);
      speakFallbackTimerRef.current = null;
    }
  }, []);

  const stopRecognition = useCallback(() => {
    try {
      recognitionRef.current?.stop();
    } catch {
      // ignore stop errors when already stopped
    }
    recognitionRef.current = null;
    setListening(false);
  }, []);

  const stopMediaDevices = useCallback(() => {
    if (meterFrameRef.current) {
      cancelAnimationFrame(meterFrameRef.current);
      meterFrameRef.current = null;
    }
    try {
      audioCtxRef.current?.close();
    } catch {
      // ignore
    }
    audioCtxRef.current = null;
    if (streamRef.current) {
      streamRef.current.getTracks().forEach((track) => track.stop());
      streamRef.current = null;
    }
  }, []);

  const pickEnglishVoice = useCallback((): SpeechSynthesisVoice | null => {
    if (typeof window === "undefined" || !("speechSynthesis" in window)) return null;
    const voices = window.speechSynthesis.getVoices();
    const enVoices = voices.filter((v) => v.lang.toLowerCase().startsWith("en"));
    const preferred = enVoices.find((v) =>
      /female|aria|zira|samantha|natural|google uk english female/i.test(v.name),
    );
    return preferred ?? enVoices[0] ?? voices[0] ?? null;
  }, []);

  // Pre-join hardware & speech capability setup
  useEffect(() => {
    if (typeof window === "undefined") return;
    let mounted = true;

    const win = window as unknown as {
      SpeechRecognition?: new () => SpeechRecognitionInstance;
      webkitSpeechRecognition?: new () => SpeechRecognitionInstance;
      AudioContext?: typeof AudioContext;
      webkitAudioContext?: typeof AudioContext;
    };
    const hasSpeech = Boolean(win.SpeechRecognition || win.webkitSpeechRecognition);
    setSpeechSupported(hasSpeech);
    if (!hasSpeech) {
      setFallbackTypeMode(true);
    }

    async function initDevices() {
      if (!navigator.mediaDevices?.getUserMedia) {
        if (mounted) {
          setCameraOn(false);
          setMediaNotice("Camera/microphone API unavailable in this browser — captions fallback ready.");
        }
        return;
      }

      let activeStream: MediaStream | null = null;
      try {
        activeStream = await navigator.mediaDevices.getUserMedia({ video: true, audio: true });
        if (mounted) setMediaNotice("Camera and microphone connected locally.");
      } catch {
        try {
          activeStream = await navigator.mediaDevices.getUserMedia({ video: false, audio: true });
          if (mounted) {
            setCameraOn(false);
            setMediaNotice("Microphone ready; camera unavailable or declined.");
          }
        } catch {
          if (mounted) {
            setCameraOn(false);
            setMicOn(false);
            setFallbackTypeMode(true);
            setMediaNotice("Camera/microphone blocked or absent — switch to Type instead at any time.");
          }
          return;
        }
      }

      if (!mounted) {
        activeStream.getTracks().forEach((t) => t.stop());
        return;
      }
      streamRef.current = activeStream;
      if (prejoinVideoRef.current && activeStream.getVideoTracks().length > 0) {
        prejoinVideoRef.current.srcObject = activeStream;
      }

      // Live Web Audio microphone level meter
      const AudioCtor = win.AudioContext || win.webkitAudioContext;
      if (AudioCtor && activeStream.getAudioTracks().length > 0) {
        try {
          const ctx = new AudioCtor();
          audioCtxRef.current = ctx;
          const source = ctx.createMediaStreamSource(activeStream);
          const analyser = ctx.createAnalyser();
          analyser.fftSize = 128;
          source.connect(analyser);
          const data = new Uint8Array(analyser.frequencyBinCount);

          const tickMeter = () => {
            if (!mounted) return;
            analyser.getByteTimeDomainData(data);
            let peak = 0;
            for (let i = 0; i < data.length; i += 1) {
              const v = Math.abs(data[i] - 128) / 128;
              if (v > peak) peak = v;
            }
            setMicLevel(Math.min(100, Math.round(peak * 220)));
            meterFrameRef.current = requestAnimationFrame(tickMeter);
          };
          tickMeter();
        } catch {
          // ignore WebAudio meter failure cleanly
        }
      }
    }

    void initDevices();

    return () => {
      mounted = false;
      clearTimers();
      stopRecognition();
      if ("speechSynthesis" in window) {
        try {
          window.speechSynthesis.cancel();
        } catch {
          // ignore
        }
      }
      stopMediaDevices();
    };
  }, [clearTimers, stopMediaDevices, stopRecognition]);

  // Attach self-view stream cleanly onto PiP tile when call view renders
  useEffect(() => {
    if (phase === "call" && pipVideoRef.current && streamRef.current && cameraOn) {
      pipVideoRef.current.srcObject = streamRef.current;
    }
  }, [phase, cameraOn]);

  // Call elapsed timer
  useEffect(() => {
    if (phase !== "call") return;
    const id = setInterval(() => {
      setElapsedSeconds((s) => s + 1);
    }, 1000);
    return () => clearInterval(id);
  }, [phase]);

  const speakUtterance = useCallback(
    (text: string, onDone: () => void) => {
      clearTimers();
      setInterviewerSpeaking(true);

      if (typeof window === "undefined" || !("speechSynthesis" in window)) {
        speakFallbackTimerRef.current = setTimeout(() => {
          setInterviewerSpeaking(false);
          onDone();
        }, 650);
        return;
      }

      try {
        window.speechSynthesis.cancel();
        const utter = new SpeechSynthesisUtterance(text);
        const chosen = pickEnglishVoice();
        if (chosen) utter.voice = chosen;
        utter.lang = "en-US";
        utter.rate = 0.94;
        utter.pitch = 1.02;

        let finished = false;
        const finish = () => {
          if (finished) return;
          finished = true;
          clearTimers();
          setInterviewerSpeaking(false);
          if (phaseRef.current === "call") onDone();
        };

        utter.onend = finish;
        utter.onerror = finish;
        window.speechSynthesis.speak(utter);

        // Safety timeout so Chrome SpeechSynthesis stalls never freeze the room
        const wordEstimateMs = Math.max(4200, text.split(/\s+/).length * 430);
        speakFallbackTimerRef.current = setTimeout(finish, wordEstimateMs);
      } catch {
        setInterviewerSpeaking(false);
        onDone();
      }
    },
    [clearTimers, pickEnglishVoice],
  );

  // Forward ref pattern so speech silence timer always calls latest answer finalizer
  const finalizeAnswerRef = useRef<(rawAnswer: string) => void>(() => {});

  const startContinuousListening = useCallback(() => {
    if (phaseRef.current !== "call" || !micOn || fallbackTypeMode) return;
    if (typeof window === "undefined") return;

    const win = window as unknown as {
      SpeechRecognition?: new () => SpeechRecognitionInstance;
      webkitSpeechRecognition?: new () => SpeechRecognitionInstance;
    };
    const Ctor = win.SpeechRecognition || win.webkitSpeechRecognition;
    if (!Ctor) {
      setSpeechSupported(false);
      setFallbackTypeMode(true);
      return;
    }

    stopRecognition();
    latestTranscriptRef.current = "";
    setLiveCaption("");
    isFinalizingRef.current = false;

    try {
      const rec = new Ctor();
      rec.continuous = true;
      rec.interimResults = true;
      rec.lang = "en-US";

      rec.onresult = (event) => {
        const chunks: string[] = [];
        for (let i = 0; i < event.results.length; i += 1) {
          const text = event.results[i][0]?.transcript ?? "";
          if (text.trim()) chunks.push(text.trim());
        }
        const combined = chunks.join(" ").trim();
        if (!combined) return;
        latestTranscriptRef.current = combined;
        setLiveCaption(combined);

        if (silenceTimerRef.current) clearTimeout(silenceTimerRef.current);
        silenceTimerRef.current = setTimeout(() => {
          if (!isFinalizingRef.current && latestTranscriptRef.current.trim()) {
            finalizeAnswerRef.current(latestTranscriptRef.current);
          }
        }, SILENCE_SUBMIT_MS);
      };

      rec.onerror = (evt) => {
        setListening(false);
        if (evt.error === "not-allowed" || evt.error === "service-not-allowed") {
          setFallbackTypeMode(true);
          setMediaNotice("Microphone speech permission denied — captions-only Type instead mode active.");
        } else if (evt.error !== "no-speech" && evt.error !== "aborted") {
          setFallbackTypeMode(true);
        }
      };

      rec.onend = () => {
        setListening(false);
      };

      recognitionRef.current = rec;
      rec.start();
      setListening(true);
    } catch {
      setListening(false);
      setFallbackTypeMode(true);
    }
  }, [fallbackTypeMode, micOn, stopRecognition]);

  const askAndListen = useCallback(
    (promptText: string) => {
      setActivePrompt(promptText);
      stopRecognition();
      speakUtterance(promptText, () => {
        startContinuousListening();
      });
    },
    [speakUtterance, startContinuousListening, stopRecognition],
  );

  const endCall = useCallback(() => {
    clearTimers();
    stopRecognition();
    if (typeof window !== "undefined" && "speechSynthesis" in window) {
      try {
        window.speechSynthesis.cancel();
      } catch {
        // ignore
      }
    }
    setInterviewerSpeaking(false);
    stopMediaDevices();
    setPhase("summary");
  }, [clearTimers, stopMediaDevices, stopRecognition]);

  const handleFinalizeAnswer = useCallback(
    (rawAnswer: string, skipped = false) => {
      if (isFinalizingRef.current) return;
      isFinalizingRef.current = true;
      clearTimers();
      stopRecognition();

      const clean = skipped ? "(Skipped)" : rawAnswer.trim();
      const q = VIDEO_INTERVIEW_BANK[questionIdx];
      if (!q) {
        endCall();
        return;
      }

      const lower = clean.toLowerCase();
      const matchedKeywords = skipped ? [] : q.keywords.filter((kw) => lower.includes(kw));

      setTurns((prev) => [
        ...prev,
        {
          id: `${q.id}-${isFollowUpTurn ? "fu" : "main"}-${prev.length}`,
          questionIndex: questionIdx,
          isFollowUp: isFollowUpTurn,
          topicLabel: q.topicLabel,
          prompt: activePrompt,
          answer: clean,
          matchedKeywords,
          dimensionKey: q.dimensionKey,
        },
      ]);

      setLiveCaption("");
      setTypedDraft("");
      latestTranscriptRef.current = "";

      if (skipped) {
        const nextIdx = questionIdx + 1;
        if (nextIdx >= VIDEO_INTERVIEW_BANK.length) {
          endCall();
          return;
        }
        setQuestionIdx(nextIdx);
        setIsFollowUpTurn(false);
        isFinalizingRef.current = false;
        askAndListen(VIDEO_INTERVIEW_BANK[nextIdx].question);
        return;
      }

      const ack = matchedKeywords.length > 0 ? q.acknowledgements.matched : q.acknowledgements.missed;

      // Trigger scripted keyword-based follow-up once for SQL/data questions when present
      if (!isFollowUpTurn && (q.followUpWhenMatched || q.followUpWhenMissed)) {
        const followUpPrompt =
          matchedKeywords.length > 0 ? q.followUpWhenMatched! : q.followUpWhenMissed!;
        setIsFollowUpTurn(true);
        speakUtterance(ack, () => {
          isFinalizingRef.current = false;
          askAndListen(followUpPrompt);
        });
        return;
      }

      // Advance to next main question or complete interview
      const nextIdx = questionIdx + 1;
      if (nextIdx >= VIDEO_INTERVIEW_BANK.length) {
        speakUtterance(ack, () => {
          isFinalizingRef.current = false;
          endCall();
        });
        return;
      }

      setQuestionIdx(nextIdx);
      setIsFollowUpTurn(false);
      speakUtterance(ack, () => {
        isFinalizingRef.current = false;
        askAndListen(VIDEO_INTERVIEW_BANK[nextIdx].question);
      });
    },
    [
      activePrompt,
      askAndListen,
      clearTimers,
      endCall,
      isFollowUpTurn,
      questionIdx,
      speakUtterance,
      stopRecognition,
    ],
  );

  finalizeAnswerRef.current = (raw: string) => handleFinalizeAnswer(raw, false);

  function handleJoinInterview() {
    try {
      audioCtxRef.current?.resume();
    } catch {
      // ignore
    }
    setTurns([]);
    setQuestionIdx(0);
    setIsFollowUpTurn(false);
    setElapsedSeconds(0);
    setPhase("call");
    phaseRef.current = "call";
    isFinalizingRef.current = false;
    askAndListen(VIDEO_INTERVIEW_BANK[0].question);
  }

  function handleToggleCamera() {
    const next = !cameraOn;
    setCameraOn(next);
    streamRef.current?.getVideoTracks().forEach((track) => {
      track.enabled = next;
    });
  }

  function handleToggleMic() {
    const next = !micOn;
    setMicOn(next);
    streamRef.current?.getAudioTracks().forEach((track) => {
      track.enabled = next;
    });
    if (!next) {
      stopRecognition();
    } else if (phase === "call" && !interviewerSpeaking && !fallbackTypeMode) {
      startContinuousListening();
    }
  }

  const mm = String(Math.floor(elapsedSeconds / 60)).padStart(2, "0");
  const ss = String(elapsedSeconds % 60).padStart(2, "0");
  const feedbackRows = buildInterviewFeedback(turns);

  return (
    <div>
      <SectionHeader
        title="Video interview"
        purpose="Speak naturally through six scripted Data Analyst questions using your browser's Web Speech API, with captions and fallback controls."
      />

      {/* 1. PRE-JOIN SCREEN */}
      {phase === "prejoin" && (
        <div className="grid gap-6 lg:grid-cols-5">
          <GlassCard title="Camera & microphone check" className="lg:col-span-3">
            <div className="relative flex aspect-video items-center justify-center overflow-hidden rounded-[var(--pv-radius-inner)] border border-[var(--pv-glass-outer-ring)] bg-slate-950">
              {cameraOn ? (
                <video
                  ref={prejoinVideoRef}
                  autoPlay
                  muted
                  playsInline
                  className="h-full w-full object-cover"
                />
              ) : (
                <div className="text-center text-white/80">
                  <div className="mx-auto flex h-14 w-14 items-center justify-center rounded-full bg-indigo-600/80 text-base font-bold">
                    NS
                  </div>
                  <p className="mt-2 text-xs">{STUDENT_PROFILE.name}</p>
                </div>
              )}
              <span className="absolute bottom-3 left-3 rounded-full bg-slate-950/75 px-3 py-1 text-[11px] font-medium text-white">
                Your camera stays on this device
              </span>
            </div>

            {/* Mic Level Meter */}
            <div className="mt-4">
              <div className="mb-1 flex items-center justify-between text-xs text-[var(--pv-text-muted)]">
                <span>Microphone level meter</span>
                <span className="pv-tabular">{micOn ? "Active" : "Muted / fallback"}</span>
              </div>
              <div className="h-2.5 w-full overflow-hidden rounded-full bg-[var(--pv-surface-subtle)]">
                <div
                  className="h-full rounded-full bg-[var(--pv-accent)] transition-all duration-100"
                  style={{ width: `${micLevel}%` }}
                />
              </div>
              <p className="mt-2 text-xs text-[var(--pv-text-muted)]">{mediaNotice}</p>
            </div>
          </GlassCard>

          <GlassCard title="Before you join" subtitle="Privacy & browser speech notice" className="lg:col-span-2">
            <p className="text-xs leading-relaxed text-[var(--pv-text)]">
              Your browser&apos;s speech recognition may process audio with its provider. Use no personal information.
              PrepAI stores nothing in this prototype.
            </p>

            <ul className="mt-4 space-y-2 text-xs text-[var(--pv-text-muted)]">
              <li>• Questions are read aloud at a calm pace; pause ~2.5 seconds when finished speaking.</li>
              <li>• If voice recognition is unavailable, a clean Type instead bar appears automatically.</li>
              <li>• Accent and speaking speed are never scored as ability.</li>
            </ul>

            <div className="mt-6 flex flex-wrap gap-2">
              <PreviewButton onClick={handleJoinInterview} className="w-full sm:w-auto">
                Join interview
              </PreviewButton>
            </div>
          </GlassCard>
        </div>
      )}

      {/* 2. ACTIVE VIDEO CALL SCREEN */}
      {phase === "call" && (
        <GlassCard className="p-4 sm:p-6">
          {/* Top Call Bar: Question Counter & Timer */}
          <div className="mb-4 flex flex-wrap items-center justify-between gap-2 border-b border-[var(--pv-glass-outer-ring)] pb-3">
            <div className="flex flex-wrap items-center gap-2">
              <Chip tone="accent">
                Question {questionIdx + 1} of {VIDEO_INTERVIEW_BANK.length}
                {isFollowUpTurn ? " · Follow-up" : ""}
              </Chip>
              <span className="text-xs font-medium text-[var(--pv-text-muted)]">
                {VIDEO_INTERVIEW_BANK[questionIdx]?.topicLabel}
              </span>
            </div>
            <div className="pv-tabular text-xs font-semibold text-[var(--pv-text)]">
              Elapsed {mm}:{ss}
            </div>
          </div>

          {/* Large Video Stage + Student Self-View PiP */}
          <div className="relative flex min-h-[320px] flex-col items-center justify-center overflow-hidden rounded-[20px] border border-[var(--pv-glass-outer-ring)] bg-[var(--pv-surface-subtle)] p-6 text-center sm:min-h-[380px]">
            <InterviewerAvatar speaking={interviewerSpeaking} />

            <p className="mt-3 text-xs font-semibold text-[var(--pv-accent)]">
              {interviewerSpeaking
                ? "Speaking question..."
                : listening
                  ? "Listening (pause ~2.5s when done)"
                  : fallbackTypeMode
                    ? "Captions-only / typed reply"
                    : "Ready"}
            </p>

            <h2 className="mt-2 max-w-2xl text-base font-semibold leading-snug text-[var(--pv-text)] sm:text-lg">
              {activePrompt}
            </h2>

            {/* Self-View Rounded PiP Tile */}
            <div className="mt-5 self-end overflow-hidden rounded-[18px] border border-[var(--pv-glass-border)] bg-slate-950 shadow-lg sm:absolute sm:right-4 sm:bottom-4 sm:mt-0 sm:w-44">
              <div className="relative aspect-video w-36 sm:w-full">
                {cameraOn ? (
                  <video ref={pipVideoRef} autoPlay muted playsInline className="h-full w-full object-cover" />
                ) : (
                  <div className="flex h-full w-full items-center justify-center text-xs font-bold text-white/80">
                    NS
                  </div>
                )}
              </div>
              <p className="bg-slate-950/90 px-2 py-1 text-center text-[10px] text-white/85">
                Your camera stays on this device
              </p>
            </div>
          </div>

          {/* Live Captions Strip */}
          <div
            aria-live="polite"
            className="mt-4 rounded-[var(--pv-radius-inner)] border border-[var(--pv-glass-outer-ring)] bg-[var(--pv-surface-subtle)] p-3.5 text-xs"
          >
            <div className="flex flex-wrap items-center justify-between gap-2">
              <span className="font-semibold text-[var(--pv-text-subtle)]">Live captions</span>
              <button
                type="button"
                onClick={() => {
                  const next = !fallbackTypeMode;
                  setFallbackTypeMode(next);
                  if (next) stopRecognition();
                }}
                className="font-semibold text-[var(--pv-accent)] hover:underline"
              >
                {fallbackTypeMode ? (speechSupported ? "Use microphone" : "Type mode active") : "Type instead"}
              </button>
            </div>
            <p className="mt-1.5 min-h-[1.25rem] text-[var(--pv-text)]">
              {liveCaption || (listening ? "Listening for your spoken answer..." : "Captions will appear here.")}
            </p>

            {liveCaption && listening && (
              <div className="mt-2">
                <PreviewButton size="sm" onClick={() => handleFinalizeAnswer(liveCaption, false)}>
                  Send answer now
                </PreviewButton>
              </div>
            )}

            {fallbackTypeMode && (
              <div className="mt-3 flex flex-col gap-2 sm:flex-row">
                <input
                  type="text"
                  aria-label="Typed interview answer"
                  value={typedDraft}
                  onChange={(e) => setTypedDraft(e.target.value)}
                  onKeyDown={(e) => {
                    if (e.key === "Enter" && typedDraft.trim()) {
                      handleFinalizeAnswer(typedDraft, false);
                    }
                  }}
                  placeholder="Type your response..."
                  className="min-w-0 flex-1 rounded-[10px] border border-[var(--pv-glass-outer-ring)] bg-[var(--pv-surface-solid)] px-3 py-2 text-xs text-[var(--pv-text)]"
                />
                <PreviewButton
                  size="sm"
                  onClick={() => handleFinalizeAnswer(typedDraft, false)}
                  disabled={!typedDraft.trim()}
                >
                  Submit answer
                </PreviewButton>
              </div>
            )}
          </div>

          {/* Call Control Bar */}
          <div className="mt-4 flex flex-wrap items-center justify-between gap-3">
            <div className="flex flex-wrap items-center gap-2">
              <PreviewButton size="sm" variant={micOn ? "secondary" : "danger"} onClick={handleToggleMic}>
                {micOn ? <IconMic className="h-4 w-4" /> : <IconMicOff className="h-4 w-4" />}
                <span>{micOn ? "Mute" : "Unmute"}</span>
              </PreviewButton>

              <PreviewButton size="sm" variant={cameraOn ? "secondary" : "danger"} onClick={handleToggleCamera}>
                {cameraOn ? <IconVideo className="h-4 w-4" /> : <IconVideoOff className="h-4 w-4" />}
                <span>{cameraOn ? "Camera on" : "Camera off"}</span>
              </PreviewButton>

              <PreviewButton
                size="sm"
                variant="secondary"
                onClick={() => askAndListen(activePrompt)}
              >
                <IconRotateCcw className="h-4 w-4" />
                <span>Repeat question</span>
              </PreviewButton>

              <PreviewButton
                size="sm"
                variant="secondary"
                onClick={() => handleFinalizeAnswer("", true)}
              >
                <IconSkipForward className="h-4 w-4" />
                <span>Skip question</span>
              </PreviewButton>
            </div>

            <PreviewButton size="sm" variant="danger" onClick={endCall}>
              <IconPhoneOff className="h-4 w-4" />
              <span>End interview</span>
            </PreviewButton>
          </div>
        </GlassCard>
      )}

      {/* 3. END SCREEN FEEDBACK REPORT */}
      {phase === "summary" && (
        <div className="space-y-6">
          <GlassCard
            title="Interview feedback"
            subtitle="Based on conceptual checkpoints covered during your responses"
            action={<Chip tone="neutral">Accent &amp; speed never scored</Chip>}
          >
            <div className="mb-5 rounded-[var(--pv-radius-inner)] border border-[var(--pv-accent-border)] bg-[var(--pv-accent-soft)] p-3.5 text-xs text-[var(--pv-text)]">
              Accent and speaking speed are never scored as ability. Notes reflect conceptual ideas detected in your
              answers plus practical review pointers.
            </div>

            <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
              {feedbackRows.map((row) => (
                <div
                  key={row.key}
                  className="rounded-[var(--pv-radius-inner)] border border-[var(--pv-glass-outer-ring)] bg-[var(--pv-surface-subtle)] p-4"
                >
                  <div className="flex items-center justify-between gap-2">
                    <h3 className="text-xs font-bold text-[var(--pv-text)]">{row.title}</h3>
                    <Chip tone={row.levelUnits >= 3 ? "success" : "neutral"}>{row.levelLabel}</Chip>
                  </div>
                  <div className="mt-2.5 flex gap-1.5" aria-hidden="true">
                    {[1, 2, 3, 4].map((bar) => (
                      <span
                        key={bar}
                        className={`h-1.5 flex-1 rounded-full ${
                          bar <= row.levelUnits
                            ? "bg-[var(--pv-accent)]"
                            : "bg-[var(--pv-glass-outer-ring)]"
                        }`}
                      />
                    ))}
                  </div>
                  <p className="mt-2.5 text-xs leading-relaxed text-[var(--pv-text-muted)]">{row.note}</p>
                </div>
              ))}
            </div>

            <div className="mt-6 flex flex-wrap items-center justify-between gap-3">
              <PreviewButton
                size="sm"
                variant="secondary"
                onClick={() => setTranscriptOpen((o) => !o)}
                aria-expanded={transcriptOpen}
              >
                {transcriptOpen ? "Hide transcript" : `View transcript (${turns.length} turns)`}
              </PreviewButton>

              <PreviewButton size="sm" onClick={() => setPhase("prejoin")}>
                Start another session
              </PreviewButton>
            </div>
          </GlassCard>

          {transcriptOpen && (
            <GlassCard title="Session transcript">
              {turns.length === 0 ? (
                <p className="text-xs text-[var(--pv-text-muted)]">No spoken or typed turns were recorded in this session.</p>
              ) : (
                <div className="space-y-3">
                  {turns.map((t) => (
                    <div
                      key={t.id}
                      className="rounded-[var(--pv-radius-inner)] border border-[var(--pv-glass-outer-ring)] bg-[var(--pv-surface-subtle)] p-3.5 text-xs"
                    >
                      <p className="font-semibold text-[var(--pv-accent)]">{t.topicLabel}</p>
                      <p className="mt-0.5 text-[var(--pv-text-muted)]">{t.prompt}</p>
                      <p className="mt-1.5 font-medium text-[var(--pv-text)]">Answer: {t.answer}</p>
                    </div>
                  ))}
                </div>
              )}
            </GlassCard>
          )}
        </div>
      )}
    </div>
  );
}
