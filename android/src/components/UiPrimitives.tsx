import React from "react";
import { X } from "lucide-react";
import type { EntryKind, LearningSense } from "../types/wordflow";

export const ENTRY_KIND_META: Record<EntryKind, { label: string; badgeClass: string }> = {
  video_talk: { label: "MP4 演讲", badgeClass: "badge-blue" },
  audio_dialogue: { label: "MP3 对话", badgeClass: "badge-emerald" },
  screenshot_vocab: { label: "截图提词", badgeClass: "badge-violet" },
  text_plan: { label: "文本计划", badgeClass: "badge-amber" },
  builtin_plan: { label: "内置 850 词", badgeClass: "badge-neutral" },
};

export const ProgressRing: React.FC<{
  percent: number;
  size?: number;
  stroke?: number;
  label?: string;
}> = ({ percent, size = 66, stroke = 6, label }) => {
  const clamped = Math.max(0, Math.min(100, Math.round(percent)));
  const r = (size - stroke) / 2;
  const c = 2 * Math.PI * r;
  const offset = c - (clamped / 100) * c;
  return (
    <div style={{ position: "relative", width: size, height: size, flexShrink: 0 }}>
      <svg width={size} height={size} style={{ transform: "rotate(-90deg)" }}>
        <circle
          cx={size / 2}
          cy={size / 2}
          r={r}
          fill="none"
          stroke="var(--surface-subtle)"
          strokeWidth={stroke}
        />
        <circle
          cx={size / 2}
          cy={size / 2}
          r={r}
          fill="none"
          stroke="var(--primary)"
          strokeWidth={stroke}
          strokeDasharray={c}
          strokeDashoffset={offset}
          strokeLinecap="round"
        />
      </svg>
      <div
        style={{
          position: "absolute",
          inset: 0,
          display: "flex",
          flexDirection: "column",
          alignItems: "center",
          justifyContent: "center",
        }}
      >
        <span style={{ fontSize: 14, fontWeight: 700, fontVariantNumeric: "tabular-nums" }}>
          {clamped}%
        </span>
        {label ? <span style={{ fontSize: 9.5, color: "var(--text-muted)" }}>{label}</span> : null}
      </div>
    </div>
  );
};

export const AbilityBadges: React.FC<{ sense: LearningSense }> = ({ sense }) => {
  const { read, listen, speak } = sense.abilities;
  const listenSrc =
    listen.last_audio_source === "original"
      ? "原声"
      : listen.last_audio_source === "tts"
      ? "合成音"
      : "";

  return (
    <div style={{ display: "flex", flexWrap: "wrap", gap: 5 }}>
      <span className={`badge ${read.verified ? "badge-emerald" : "badge-neutral"}`}>
        拼 {read.verified ? "✓" : "·"}
        {read.verified && read.needs_review ? " 复" : ""}
      </span>
      <span className={`badge ${listen.verified ? "badge-blue" : "badge-neutral"}`}>
        听 {listen.verified ? `✓${listenSrc ? `(${listenSrc})` : ""}` : "·"}
      </span>
      <span
        className={`badge ${
          speak.verified ? "badge-violet" : speak.prompted_count > 0 ? "badge-amber" : "badge-neutral"
        }`}
      >
        说{" "}
        {speak.verified
          ? `✓×${Math.max(1, speak.independent_count)}`
          : speak.prompted_count > 0
          ? `提×${speak.prompted_count}`
          : "·"}
      </span>
      {sense.manual_known ? <span className="badge badge-primary">自认</span> : null}
    </div>
  );
};

export const BottomSheet: React.FC<{
  open: boolean;
  title: string;
  onClose: () => void;
  children: React.ReactNode;
}> = ({ open, title, onClose, children }) => {
  if (!open) return null;
  return (
    <div
      className="sheet-backdrop"
      onClick={(e) => {
        if (e.target === e.currentTarget) onClose();
      }}
    >
      <div className="sheet-panel" role="dialog" aria-label={title}>
        <div className="sheet-handle" />
        <div className="card-header">
          <h3 className="section-title">{title}</h3>
          <button type="button" className="icon-btn" onClick={onClose} aria-label="关闭">
            <X size={18} />
          </button>
        </div>
        {children}
      </div>
    </div>
  );
};

export const SwitchControl: React.FC<{
  checked: boolean;
  onChange: (next: boolean) => void;
  label: string;
  hint?: string;
}> = ({ checked, onChange, label, hint }) => (
  <div className="toggle-row">
    <div style={{ minWidth: 0 }}>
      <div style={{ fontSize: 13.5, fontWeight: 500 }}>{label}</div>
      {hint ? <div className="hint">{hint}</div> : null}
    </div>
    <button
      type="button"
      role="switch"
      aria-checked={checked}
      className={`switch ${checked ? "on" : ""}`}
      onClick={() => onChange(!checked)}
    />
  </div>
);
