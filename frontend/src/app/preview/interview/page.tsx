"use client";

import { useEffect, useRef, useState } from "react";
import { IconMic } from "@/preview/components/Icons";
import { PageHeader, PreviewBadge, PreviewButton, PreviewCard, ProgressBar } from "@/preview/components/ui";
import { EXAMPLE_INTERVIEW_DIMENSIONS, SCRIPTED_INTERVIEW_BANK } from "@/preview/data/interview";

interface SpeechRecLike {
  lang: string;
  interimResults: boolean;
  continuous: boolean;
  onresult: ((event: { results: ArrayLike<ArrayLike<{ transcript: string }>> }) => void) | null;
  onerror: ((event: { error: string }) => void) | null;
  onend: (() => void) | null;
  start: () => void;
  stop: () => void;
}

interface CompletedTurn {
  questionId: string;
  topic: string;
  prompt: string;
  answer: string;
  followUpNote: string;
}

export default function PreviewInterviewPage() {
  const [consented, setConsented] = useState(false);
  const [questionIdx, setQuestionIdx] = useState(0);
  const [draftTranscript, setDraftTranscript] = useState("");
  const [liveStatus, setLiveStatus] = useState("Ready (push-to-talk or type directly below).");
  const [isRecording, setIsRecording] = useState(false);
  const [speechSupported, setSpeechSupported] = useState(false);
  const [ttsSupported, setTtsSupported] = useState(false);
  const [turns, setTurns] = useState<CompletedTurn[]>([]);
  const [followUpBanner, setFollowUpBanner] = useState("");
  const [completed, setCompleted] = useState(false);

  const recognitionRef = useRef<SpeechRecLike | null>(null);

  useEffect(() => {
    if (typeof window === "undefined") return;
    const win = window as unknown as {
      SpeechRecognition?: new () => SpeechRecLike;
      webkitSpeechRecognition?: new () => SpeechRecLike;
      speechSynthesis?: SpeechSynthesis;
    };
    setSpeechSupported(Boolean(win.SpeechRecognition || win.webkitSpeechRecognition));
    setTtsSupported(Boolean(win.speechSynthesis));

    return () => {
      try {
        recognitionRef.current?.stop();
      } catch {
        // ignore stop errors on unmount
      }
      try {
        win.speechSynthesis?.cancel();
      } catch {
        // ignore
      }
    };
  }, []);

  const currentQ = SCRIPTED_INTERVIEW_BANK[questionIdx];

  function speakCurrentQuestion() {
    if (typeof window === "undefined" || !("speechSynthesis" in window) || !currentQ) {
      setLiveStatus("Browser speech synthesis unavailable — please read the prompt card cleanly.");
      return;
    }
    try {
      window.speechSynthesis.cancel();
      const utter = new SpeechSynthesisUtterance(currentQ.prompt);
      utter.lang = "en-IN";
      utter.rate = 0.98;
      window.speechSynthesis.speak(utter);
      setLiveStatus("Reading current question aloud via browser speechSynthesis...");
    } catch {
      setLiveStatus("Speech playback unsupported here — read the prompt text above.");
    }
  }

  function startPushToTalk() {
    if (!consented) {
      setLiveStatus("Please review and accept microphone & browser speech consent first.");
      return;
    }
    if (typeof window === "undefined") return;
    const win = window as unknown as {
      SpeechRecognition?: new () => SpeechRecLike;
      webkitSpeechRecognition?: new () => SpeechRecLike;
    };
    const Ctor = win.SpeechRecognition || win.webkitSpeechRecognition;
    if (!Ctor) {
      setSpeechSupported(false);
      setLiveStatus("Browser SpeechRecognition unsupported here — use the typed answer fallback below.");
      return;
    }

    try {
      const rec = new Ctor();
      rec.lang = "en-US";
      rec.interimResults = true;
      rec.continuous = true;
      rec.onresult = (evt) => {
        const parts: string[] = [];
        for (let i = 0; i < evt.results.length; i += 1) {
          parts.push(evt.results[i][0]?.transcript ?? "");
        }
        setDraftTranscript(parts.join(" ").trim());
      };
      rec.onerror = (evt) => {
        setIsRecording(false);
        if (evt.error === "not-allowed" || evt.error === "service-not-allowed") {
          setLiveStatus("Microphone permission was denied — falling back cleanly to typed answer mode.");
        } else {
          setLiveStatus(`Speech recognition notice (${evt.error}) — edit or type your answer below.`);
        }
      };
      rec.onend = () => {
        setIsRecording(false);
      };
      recognitionRef.current = rec;
      rec.start();
      setIsRecording(true);
      setLiveStatus("Listening... speak naturally, then click Stop & Review Transcript.");
    } catch {
      setIsRecording(false);
      setLiveStatus("Could not start SpeechRecognition — please type your answer directly below.");
    }
  }

  function stopPushToTalk() {
    try {
      recognitionRef.current?.stop();
    } catch {
      // ignore
    }
    setIsRecording(false);
    setLiveStatus("Recording stopped. Edit the transcript below before submitting.");
  }

  function handleSubmitAnswer() {
    const clean = draftTranscript.trim();
    if (!clean || !currentQ) {
      setLiveStatus("Please speak or type an answer before submitting.");
      return;
    }
    if (isRecording) {
      stopPushToTalk();
    }

    const lower = clean.toLowerCase();
    const matched = currentQ.expectedKeywords.some((kw) => lower.includes(kw));
    const followUp = matched ? currentQ.followUpWhenMatched : currentQ.followUpWhenMissed;

    const nextTurns: CompletedTurn[] = [
      ...turns,
      {
        questionId: currentQ.id,
        topic: currentQ.topic,
        prompt: currentQ.prompt,
        answer: clean,
        followUpNote: followUp,
      },
    ];
    setTurns(nextTurns);
    setFollowUpBanner(followUp);
    setDraftTranscript("");

    if (questionIdx + 1 >= SCRIPTED_INTERVIEW_BANK.length) {
      setCompleted(true);
      setLiveStatus("All 5 scripted interview turns submitted. Review your example report below.");
    } else {
      setQuestionIdx((idx) => idx + 1);
      setLiveStatus("Recorded turn & generated keyword-matched follow-up note. Next question ready.");
    }
  }

  function resetInterview() {
    setQuestionIdx(0);
    setTurns([]);
    setFollowUpBanner("");
    setDraftTranscript("");
    setCompleted(false);
    setIsRecording(false);
    setLiveStatus("Reset scripted demo interview.");
  }

  return (
    <div>
      <PageHeader
        eyebrow="Concept Screen 7 · Agent 6 (Voice Interview)"
        title="Data Analyst Interview Practice Room"
        purpose="Turn-based scripted demo interview using only browser Web Speech APIs with editable transcripts, typed-answer fallback, and a fair non-accent-scoring feedback rubric."
        actions={<PreviewBadge tone="warning">Concept: scripted demo interview</PreviewBadge>}
      />

      {/* Consent Panel Before Microphone Starts */}
      <PreviewCard
        title="Microphone & Browser Speech Consent"
        subtitle="Required before activating Web Speech API voice capture"
        action={<PreviewBadge tone={consented ? "success" : "warning"}>{consented ? "Consent Granted" : "Consent Needed"}</PreviewBadge>}
        className="mb-6"
      >
        <p className="text-xs leading-relaxed text-[var(--pv-text)]">
          Browser speech recognition (<code className="preview-mono">SpeechRecognition</code> /{" "}
          <code className="preview-mono">webkitSpeechRecognition</code>) may route microphone audio through your browser
          vendor&apos;s speech service. Do <strong>not</strong> speak personal information.{" "}
          <strong>Nothing is stored or sent to any server by PrepAI in this preview.</strong>
        </p>
        <div className="mt-3 flex flex-wrap items-center gap-3">
          <label className="inline-flex cursor-pointer items-center gap-2 text-xs font-semibold text-[var(--pv-text)]">
            <input
              type="checkbox"
              checked={consented}
              onChange={(e) => setConsented(e.target.checked)}
              className="h-4 w-4 accent-[var(--pv-accent)]"
            />
            <span>I understand and consent to local Web Speech preview (typed fallback always works too).</span>
          </label>
          {!speechSupported && (
            <PreviewBadge tone="info">SpeechRecognition not available here — typed fallback active</PreviewBadge>
          )}
        </div>
      </PreviewCard>

      {!completed ? (
        <div className="grid gap-6 lg:grid-cols-3">
          {/* Active Question + Recording Controls (2 cols) */}
          <PreviewCard
            title={`Question ${questionIdx + 1} of ${SCRIPTED_INTERVIEW_BANK.length} · ${currentQ.topic}`}
            subtitle="Scripted Data Analyst question bank — answer one question at a time"
            action={
              <PreviewButton size="sm" variant="secondary" onClick={speakCurrentQuestion} disabled={!ttsSupported}>
                Speak Question (Web Speech)
              </PreviewButton>
            }
            className="lg:col-span-2"
          >
            <div className="mb-4">
              <ProgressBar value={questionIdx} max={SCRIPTED_INTERVIEW_BANK.length} label="Interview turns completed" />
            </div>

            <div className="rounded-[var(--pv-radius-md)] border border-[var(--pv-border)] bg-[var(--pv-surface-2)]/60 p-4">
              <p className="text-sm font-bold leading-relaxed text-[var(--pv-text)]">{currentQ.prompt}</p>
            </div>

            {followUpBanner && (
              <div
                aria-live="polite"
                className="mt-3 rounded-[var(--pv-radius-md)] border border-[var(--pv-info-border)] bg-[var(--pv-info-soft)]/60 p-3 text-xs text-[var(--pv-text)]"
              >
                <span className="font-bold text-[var(--pv-info)]">Keyword-Based Follow-Up Prompt:</span>{" "}
                {followUpBanner}
              </div>
            )}

            {/* Push-to-Talk & Animated Mic Waveform */}
            <div className="mt-4 flex flex-wrap items-center gap-3">
              {!isRecording ? (
                <div className="relative inline-flex">
                  {consented && speechSupported && (
                    <span className="pointer-events-none absolute inset-0 rounded-[var(--pv-radius-md)] border-2 border-[var(--pv-accent)] opacity-35" />
                  )}
                  <PreviewButton
                    onClick={startPushToTalk}
                    disabled={!consented || !speechSupported}
                    aria-label="Start push-to-talk microphone"
                  >
                    <IconMic className="h-4 w-4" />
                    <span>{speechSupported ? "Push to Talk" : "Mic Unsupported (Use Typed Input)"}</span>
                  </PreviewButton>
                </div>
              ) : (
                <PreviewButton variant="danger" onClick={stopPushToTalk}>
                  <span className="relative flex h-2.5 w-2.5">
                    <span className="pv-mic-pulse absolute inline-flex h-full w-full rounded-full bg-red-500" />
                    <span className="relative inline-flex h-2.5 w-2.5 rounded-full bg-red-600" />
                  </span>
                  <span>Stop Recording &amp; Review</span>
                </PreviewButton>
              )}

              {isRecording && (
                <div className="flex h-6 items-end gap-1" aria-hidden="true">
                  {[0, 0.15, 0.3, 0.1, 0.25].map((delay, idx) => (
                    <span
                      key={idx}
                      className="pv-wave-bar h-5 w-1 rounded-full bg-[var(--pv-accent)]"
                      style={{ animationDelay: `${delay}s` }}
                    />
                  ))}
                </div>
              )}

              <span aria-live="polite" className="text-xs text-[var(--pv-text-muted)]">
                {liveStatus}
              </span>
            </div>

            {/* Live Editable Transcript / Typed Fallback */}
            <div className="mt-4">
              <label htmlFor="interview-transcript" className="block text-xs font-bold text-[var(--pv-text)]">
                Live Editable Transcript / Typed Fallback Answer
              </label>
              <textarea
                id="interview-transcript"
                rows={4}
                value={draftTranscript}
                onChange={(e) => setDraftTranscript(e.target.value)}
                placeholder="Speak using Push to Talk or type your explanation here (you can edit any transcription errors before submitting)..."
                className="mt-1.5 w-full rounded-[var(--pv-radius-md)] border border-[var(--pv-border)] bg-[var(--pv-surface)] p-3 text-xs text-[var(--pv-text)]"
              />
            </div>

            <div className="mt-3 flex flex-wrap items-center justify-between gap-2">
              <PreviewButton onClick={handleSubmitAnswer}>Submit Answer &amp; Continue</PreviewButton>
              <button
                type="button"
                onClick={() => setCompleted(true)}
                className="text-xs font-semibold text-[var(--pv-accent)] hover:underline"
              >
                Skip to example 6-dimension report →
              </button>
            </div>
          </PreviewCard>

          {/* Transcript History Panel */}
          <PreviewCard title="Session Transcript Log" subtitle="Zero storage — stays in page memory only">
            {turns.length === 0 ? (
              <p className="text-xs text-[var(--pv-text-muted)]">
                Submitted answers and keyword-triggered follow-ups appear here turn by turn.
              </p>
            ) : (
              <div aria-live="polite" className="space-y-3">
                {turns.map((t) => (
                  <div
                    key={t.questionId}
                    className="rounded-[var(--pv-radius-md)] border border-[var(--pv-border)] bg-[var(--pv-surface-2)]/40 p-2.5 text-xs"
                  >
                    <PreviewBadge tone="neutral">{t.topic}</PreviewBadge>
                    <p className="mt-1 font-medium text-[var(--pv-text)]">{t.answer}</p>
                    <p className="mt-1 text-[11px] text-[var(--pv-info)]">{t.followUpNote}</p>
                  </div>
                ))}
              </div>
            )}
          </PreviewCard>
        </div>
      ) : (
        /* Six-Dimension Example Report */
        <PreviewCard
          title="Post-Interview Six-Dimension Feedback"
          subtitle="Structured summary highlighting conceptual clarity across Data Analyst competencies"
          action={<PreviewBadge tone="warning">example report</PreviewBadge>}
        >
          <div className="mb-4 rounded-[var(--pv-radius-md)] border border-[var(--pv-info-border)] bg-[var(--pv-info-soft)] p-3 text-xs text-[var(--pv-info)]">
            <strong>Fairness Guarantee:</strong> Accent, speaking speed, hesitation pauses, and fluency are{" "}
            <strong>never scored as ability</strong>. Evaluation focuses strictly on technical clarity and problem
            reasoning.
          </div>

          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
            {EXAMPLE_INTERVIEW_DIMENSIONS.map((dim) => (
              <div
                key={dim.dimension}
                className="rounded-[var(--pv-radius-md)] border border-[var(--pv-border)] bg-[var(--pv-surface-2)]/40 p-3.5 text-xs"
              >
                <div className="flex items-center justify-between gap-2">
                  <h3 className="font-bold text-[var(--pv-text)]">{dim.dimension}</h3>
                  <PreviewBadge tone="accent">{dim.bandExample}</PreviewBadge>
                </div>
                <p className="mt-1.5 leading-relaxed text-[var(--pv-text-muted)]">{dim.observation}</p>
              </div>
            ))}
          </div>

          <div className="mt-5 flex justify-end">
            <PreviewButton variant="secondary" onClick={resetInterview}>
              Restart Scripted Demo Interview
            </PreviewButton>
          </div>
        </PreviewCard>
      )}
    </div>
  );
}
