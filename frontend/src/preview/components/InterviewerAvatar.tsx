"use client";

export function InterviewerAvatar({ speaking }: { speaking: boolean }) {
  return (
    <div className="relative flex items-center justify-center">
      {speaking && (
        <span
          aria-hidden="true"
          className="pv-speak-ring absolute h-40 w-40 rounded-full border-2 border-[var(--pv-accent)]/60 sm:h-44 sm:w-44"
        />
      )}

      <div className="relative flex h-36 w-36 items-center justify-center rounded-full border border-[var(--pv-glass-border)] bg-[var(--pv-glass-bg-strong)] shadow-lg sm:h-40 sm:w-40">
        <svg viewBox="0 0 120 120" className="h-28 w-28" role="img" aria-label="PrepAI scripted interviewer avatar">
          {/* Backdrop Aura */}
          <circle cx="60" cy="60" r="54" fill="var(--pv-accent-soft)" />
          {/* Shoulders / Collar */}
          <path
            d="M24 106 C26 84, 42 78, 60 78 C78 78, 94 84, 96 106 Z"
            fill="var(--pv-accent)"
            opacity="0.9"
          />
          {/* Neck */}
          <rect x="52" y="66" width="16" height="16" rx="6" fill="#e2b49a" />
          {/* Hair Back */}
          <ellipse cx="60" cy="46" rx="26" ry="28" fill="#1e293b" />
          {/* Face */}
          <ellipse cx="60" cy="49" rx="20" ry="23" fill="#f1c7ae" />
          {/* Hair Sweep */}
          <path d="M38 44 C40 24, 80 22, 82 44 C73 34, 48 33, 38 44 Z" fill="#1e293b" />
          {/* Eyes */}
          <circle cx="52" cy="48" r="2.2" fill="#0f172a" />
          <circle cx="68" cy="48" r="2.2" fill="#0f172a" />
          {/* Gentle speaking mouth */}
          {speaking ? (
            <ellipse cx="60" cy="61" rx="5.5" ry="3.4" fill="#7c2d12" />
          ) : (
            <path d="M54 60 Q60 64 66 60" stroke="#7c2d12" strokeWidth="2" strokeLinecap="round" fill="none" />
          )}
        </svg>
      </div>

      {/* Speaking Waveform Indicator */}
      <div
        className={`mt-2 flex h-5 items-center gap-1 transition-opacity duration-200 ${
          speaking ? "opacity-100" : "opacity-25"
        }`}
        aria-hidden="true"
      >
        {[0, 0.14, 0.28, 0.1, 0.22].map((delay, idx) => (
          <span
            key={idx}
            className={`${speaking ? "pv-speak-bar" : ""} h-4 w-1 rounded-full bg-[var(--pv-accent)]`}
            style={{ animationDelay: `${delay}s` }}
          />
        ))}
      </div>
    </div>
  );
}
