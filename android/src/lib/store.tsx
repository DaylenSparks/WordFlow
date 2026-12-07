import React, { createContext, useContext, useEffect, useMemo, useRef, useState } from "react";
import { createInitialState } from "../data/seedData";
import { adjustDay, attemptsBody, decodeCloud, mergeCloud, MOBILE_ACCEPT, pendingAttempts, restoreCloudQueue } from "./cloudProgress";
import { syncRequest, syncTargetId, usesDeviceCredentials } from "./syncTransport";
import type {
  AbilityEvent,
  AbilityKind,
  AbilityOutcome,
  AbilityState,
  AppSettings,
  AudioSource,
  CoachLessonRecord,
  CoachPreviewItem,
  CoachPreviewResult,
  CoachResultPayload,
  CloudLibrary,
  EntryKind,
  IncompleteSession,
  LearningSense,
  MaterialSegment,
  Mp3Granularity,
  PracticeKind,
  SpeakEvidence,
  StudyPlan,
  UsageOccurrence,
  VocabBook,
  WordFlowState,
} from "../types/wordflow";

const STORAGE_KEY = "wordflow.android.state.v7";

const STOPWORDS = new Set([
  "a", "an", "the", "and", "or", "but", "in", "on", "at", "to", "for", "of", "with",
  "by", "from", "as", "is", "are", "was", "were", "be", "been", "being", "it", "its",
  "this", "that", "these", "those", "we", "us", "our", "you", "your", "they", "them",
  "he", "she", "his", "her", "i", "my", "me", "not", "no", "so", "if", "can", "will",
  "would", "should", "could", "have", "has", "had", "do", "does", "did", "when", "while",
]);

function uid(prefix: string): string {
  return `${prefix}-${Date.now().toString(36)}-${Math.random().toString(36).slice(2, 8)}`;
}

function todayKey(): string {
  return new Date().toISOString().slice(0, 10);
}

function backupPayload(state: WordFlowState): WordFlowState {
  return { ...state, backups: [], settings: {
    ...state.settings, sync_token: "", ai_api_key: "", last_sync_at: null, last_sync_revision: null,
  } };
}

function emptyAbility(): AbilityState {
  return {
    verified: false,
    needs_review: false,
    due_at: null,
    stability: 1.0,
    difficulty: 5.0,
    reps: 0,
    last_outcome: null,
    last_audio_source: null,
    independent_count: 0,
    prompted_count: 0,
    imitated_count: 0,
  };
}

function loadState(): WordFlowState {
  if (typeof window === "undefined") return createInitialState();
  try {
    const raw = window.localStorage.getItem(STORAGE_KEY);
    if (!raw) return createInitialState();
    const parsed = JSON.parse(raw) as WordFlowState;
    if (!parsed || parsed.version !== 7 || !Array.isArray(parsed.plans)) {
      return createInitialState();
    }
    return parsed;
  } catch {
    return createInitialState();
  }
}

function recomputeAbility(
  events: AbilityEvent[],
  senseId: string,
  ability: AbilityKind,
  retention: number
): AbilityState {
  const active = events.filter(
    (e) => !e.undone && e.sense_id === senseId && e.ability === ability
  );
  if (active.length === 0) return emptyAbility();

  let stability = 1.0;
  let difficulty = 5.0;
  let reps = 0;
  let verified = false;
  let needsReview = false;
  let lastOutcome: AbilityOutcome | null = null;
  let lastAudioSource: AudioSource | null = null;
  let independentCount = 0;
  let promptedCount = 0;
  let imitatedCount = 0;
  let dueAt: string | null = null;

  for (const ev of active) {
    reps += 1;
    lastOutcome = ev.outcome;
    if (ability === "listen" && ev.audio_source) {
      lastAudioSource = ev.audio_source;
    }
    if (ability === "speak") {
      if (ev.speak_evidence === "independent") independentCount += 1;
      if (ev.speak_evidence === "prompted") promptedCount += 1;
      if (ev.speak_evidence === "imitated") imitatedCount += 1;
    }

    if (ev.outcome === "pass") {
      verified = true;
      needsReview = false;
      stability = Math.min(180, stability * (1.8 + (1 - retention) * 3));
      difficulty = Math.max(1.5, difficulty - 0.35);
      const days = Math.max(1, Math.round(stability));
      dueAt = new Date(Date.parse(ev.created_at) + days * 86400 * 1000).toISOString();
    } else if (ev.outcome === "assisted") {
      needsReview = true;
      stability = Math.max(1.0, stability * 0.9);
      dueAt = new Date(Date.parse(ev.created_at) + 12 * 3600 * 1000).toISOString();
    } else {
      needsReview = true;
      stability = Math.max(0.5, stability * 0.45);
      difficulty = Math.min(9.5, difficulty + 0.65);
      dueAt = new Date(Date.parse(ev.created_at) + 4 * 3600 * 1000).toISOString();
    }
  }

  return {
    verified,
    needs_review: needsReview,
    due_at: dueAt,
    stability: Number(stability.toFixed(2)),
    difficulty: Number(difficulty.toFixed(2)),
    reps,
    last_outcome: lastOutcome,
    last_audio_source: lastAudioSource,
    independent_count: independentCount,
    prompted_count: promptedCount,
    imitated_count: imitatedCount,
  };
}

export function isSenseGloballyMastered(sense: LearningSense): boolean {
  if (sense.archived) return false;
  return (
    sense.manual_known ||
    sense.abilities.read.verified ||
    sense.abilities.listen.verified ||
    sense.abilities.speak.verified
  );
}

export interface RecordAttemptInput {
  sense_id: string;
  occurrence_id?: string | null;
  ability: AbilityKind;
  outcome: AbilityOutcome;
  audio_source?: AudioSource | null;
  revealed_text?: boolean;
  speak_evidence?: SpeakEvidence | null;
  learner_utterance?: string | null;
  prompt_given?: string | null;
  lesson_id?: string | null;
  idempotency_key?: string;
}

export interface WordFlowContextValue {
  state: WordFlowState;
  toast: string | null;
  showToast: (msg: string) => void;
  setActivePlan: (planId: string | null) => void;
  updateSettings: (patch: Partial<AppSettings>) => void;
  recordAttempt: (input: RecordAttemptInput) => { ok: boolean; eventId?: string; duplicate?: boolean; error?: string };
  undoLastAttempt: (senseId: string, ability: AbilityKind) => { ok: boolean; message: string };
  editSenseInPlace: (senseId: string, patch: { gloss_zh?: string; usage_en?: string; pos?: string; phonetic?: string }) => void;
  moveSenseBook: (senseId: string, book: VocabBook, manualKnown?: boolean) => void;
  archiveSenseOnly: (senseId: string) => void;
  confirmOccurrence: (
    occurrenceId: string,
    payload: { gloss_zh: string; pos: string; usage_en: string; existingSenseId?: string }
  ) => void;
  importPlan: (input: {
    title: string;
    entry_kind: EntryKind;
    raw_text: string;
    mp3_granularity: Mp3Granularity;
    audio_url?: string;
  }) => StudyPlan;
  deletePlan: (planId: string) => void;
  resegmentPlanAudio: (planId: string, granularity: Mp3Granularity) => void;
  togglePlanAudioSynced: (planId: string, action: "upload" | "download") => void;
  addPassageNote: (planTitle: string, text: string) => void;
  recordPlacementResult: (planTitle: string, total: number, correct: number) => void;
  saveIncompleteSession: (session: IncompleteSession) => void;
  clearIncompleteSession: (kind: PracticeKind) => void;
  buildCoachLesson: (planId: string | null) => CoachLessonRecord;
  previewCoachResult: (rawJson: string) => CoachPreviewResult;
  commitCoachResult: (rawJson: string) => { ok: boolean; message: string; committedCount: number };
  createLocalBackup: (label?: string) => void;
  restoreLocalBackup: (backupId: string) => boolean;
  exportStudyJson: () => string;
  importStudyJson: (raw: string) => { ok: boolean; message: string };
  syncNow: (direction?: "auto" | "pull") => Promise<{
    status: "synced" | "error";
    message: string;
  }>;
  resetDemoData: () => void;
}

const WordFlowContext = createContext<WordFlowContextValue | null>(null);

export const WordFlowProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [state, renderState] = useState<WordFlowState>(() => loadState());
  const current = useRef(state);
  const syncing = useRef(false);
  const [toast, setToast] = useState<string | null>(null);
  const setState = (action: React.SetStateAction<WordFlowState>) => {
    const next = typeof action === "function" ? action(current.current) : action;
    current.current = next;
    renderState(next);
  };

  useEffect(() => {
    if (current.current !== state) return;
    try {
      window.localStorage.setItem(STORAGE_KEY, JSON.stringify(state));
    } catch {
      setToast("手机存储空间不足或不可用，请导出备份后再关闭应用。");
    }
  }, [state]);

  useEffect(() => {
    document.documentElement.setAttribute("data-theme", state.settings.theme);
  }, [state.settings.theme]);

  const showToast = (msg: string) => {
    setToast(msg);
    window.setTimeout(() => {
      setToast((prev) => (prev === msg ? null : prev));
    }, 2800);
  };

  const setActivePlan = (planId: string | null) => {
    setState((prev) => ({ ...prev, active_plan_id: planId }));
  };

  const updateSettings = (patch: Partial<AppSettings>) => {
    setState((prev) => ({
      ...prev,
      settings: { ...prev.settings, ...patch },
    }));
  };

  const recordAttempt: WordFlowContextValue["recordAttempt"] = (input) => {
    const eventId = crypto.randomUUID ? `evt-${crypto.randomUUID()}` : uid("evt");
    const key = input.idempotency_key || `android:${eventId}`;
    const existing = state.events.find((e) => !e.undone && e.idempotency_key === key);
    if (existing) {
      if (existing.sense_id === input.sense_id && existing.ability === input.ability) {
        return { ok: true, eventId: existing.id, duplicate: true };
      }
      return { ok: false, error: "检测到幂等键冲突（同键对应不同词义或能力），已拦截。" };
    }

    if (input.ability === "listen" && !input.audio_source) {
      return { ok: false, error: "盲听验证必须先成功播放原声或朗读，未获取到有效音源禁止提交。" };
    }

    const now = new Date().toISOString();
    const newEvent: AbilityEvent = {
      id: eventId,
      idempotency_key: key,
      sense_id: input.sense_id,
      occurrence_id: input.occurrence_id ?? null,
      ability: input.ability,
      outcome: input.outcome,
      audio_source: input.audio_source ?? null,
      ...(input.ability === "listen" ? { revealed_text: input.revealed_text ?? false } : {}),
      speak_evidence: input.speak_evidence ?? null,
      learner_utterance: input.learner_utterance ?? null,
      prompt_given: input.prompt_given ?? null,
      lesson_id: input.lesson_id ?? null,
      created_at: now,
      undone: false,
    };

    setState((prev) => {
      const nextEvents = [...prev.events, newEvent];
      const nextSenses = prev.senses.map((sense) => {
        if (sense.id !== input.sense_id) return sense;
        const nextAbility = recomputeAbility(
          nextEvents,
          sense.id,
          input.ability,
          prev.settings.desired_retention
        );
        const abilities = { ...sense.abilities, [input.ability]: nextAbility };
        const nextBook: VocabBook =
          input.outcome === "pass" &&
          (abilities.read.verified || abilities.listen.verified || abilities.speak.verified)
            ? "mastered"
            : input.outcome === "fail" && sense.book === "learning"
            ? "studying"
            : sense.book;
        return {
          ...sense,
          book: nextBook,
          study_count: sense.study_count + 1,
          wrong_count: input.outcome === "fail" ? sense.wrong_count + 1 : sense.wrong_count,
          abilities,
        };
      });

      const day = todayKey();
      const correct = input.outcome === "pass" ? 1 : 0;
      const shared = prev.cloud?.sense_ids.includes(input.sense_id) && input.ability !== "speak";
      const cloud = prev.cloud && (shared ? {
        ...prev.cloud,
        pending_event_ids: [...prev.cloud.pending_event_ids, eventId],
        device_event_ids: [...prev.cloud.device_event_ids, eventId],
      } : { ...prev.cloud, local_daily_stats: adjustDay(prev.cloud.local_daily_stats, day, 1, correct) });
      return {
        ...prev, cloud, events: nextEvents, senses: nextSenses,
        daily_stats: adjustDay(prev.daily_stats, day, 1, correct),
      };
    });

    return { ok: true, eventId };
  };

  const undoLastAttempt: WordFlowContextValue["undoLastAttempt"] = (senseId, ability) => {
    const active = state.events.filter(
      (e) => !e.undone && e.sense_id === senseId && e.ability === ability
    );
    if (active.length === 0) {
      return { ok: false, message: "没有可撤销的最近记录。" };
    }
    const target = active[active.length - 1];
    if (state.cloud?.event_ids.includes(target.id) && !state.cloud.device_event_ids.includes(target.id)) {
      return { ok: false, message: "只能在本机撤销本机提交的云端作答。" };
    }
    setState((prev) => {
      const nextEvents = prev.events.map((e) =>
        e.id === target.id ? { ...e, undone: true } : e
      );
      const nextSenses = prev.senses.map((sense) => {
        if (sense.id !== senseId) return sense;
        const nextAbility = recomputeAbility(
          nextEvents,
          senseId,
          ability,
          prev.settings.desired_retention
        );
        const abilities = { ...sense.abilities, [ability]: nextAbility };
        const stillMastered =
          sense.manual_known ||
          abilities.read.verified ||
          abilities.listen.verified ||
          abilities.speak.verified;
        return {
          ...sense,
          book: (stillMastered ? "mastered" : "studying") as VocabBook,
          study_count: Math.max(0, sense.study_count - 1),
          wrong_count:
            target.outcome === "fail" ? Math.max(0, sense.wrong_count - 1) : sense.wrong_count,
          abilities,
        };
      });
      const day = target.created_at.slice(0, 10);
      const correct = target.outcome === "pass" ? -1 : 0;
      const pending = prev.cloud?.pending_event_ids.includes(target.id);
      const cloud = prev.cloud && (pending || prev.cloud.device_event_ids.includes(target.id) ? {
        ...prev.cloud, pending_event_ids: [...prev.cloud.pending_event_ids.filter(id => id !== target.id), target.id],
      } : { ...prev.cloud, local_daily_stats: adjustDay(prev.cloud.local_daily_stats, day, -1, correct) });
      return {
        ...prev, cloud, events: nextEvents, senses: nextSenses,
        daily_stats: adjustDay(prev.daily_stats, day, -1, correct),
      };
    });
    return { ok: true, message: "已回滚该能力的最后一条作答，并重算掌握状态与日统计。" };
  };

  const patchSense = (senseId: string, patch: CloudLibrary["sense_edits"][string]) => {
    setState(prev => ({
      ...prev,
      cloud: prev.cloud?.sense_ids.includes(senseId) ? {
        ...prev.cloud, sense_edits: { ...prev.cloud.sense_edits, [senseId]: { ...prev.cloud.sense_edits[senseId], ...patch } },
      } : prev.cloud,
      senses: prev.senses.map(s => s.id === senseId ? { ...s, ...patch } : s),
    }));
  };

  const editSenseInPlace: WordFlowContextValue["editSenseInPlace"] = (senseId, patch) => {
    patchSense(senseId, patch);
    showToast("已原地更新词义释义，历史能力进度完整保留。");
  };

  const moveSenseBook: WordFlowContextValue["moveSenseBook"] = (senseId, book, manualKnown) => {
    const known = manualKnown ?? (book === "mastered" ? true : state.senses.find(s => s.id === senseId)?.manual_known);
    patchSense(senseId, { book, archived: false, manual_known: known });
  };

  const archiveSenseOnly: WordFlowContextValue["archiveSenseOnly"] = (senseId) => {
    // 红线：仅归档/移除当前 learning_senses.id，绝不连带删除同词头其他义项！
    patchSense(senseId, { archived: true, manual_known: false });
    showToast("已归档该词义，同词头的其他义项未受影响。");
  };

  const confirmOccurrence: WordFlowContextValue["confirmOccurrence"] = (occurrenceId, payload) => {
    const planId = state.occurrences.find(o => o.id === occurrenceId)?.plan_id;
    if (planId && state.cloud?.plan_ids.includes(planId)) {
      showToast("请在 Windows 端确认云端原句的词义，再同步到手机。");
      return;
    }
    // 红线：确认词义仅建立绑定，新建义项的三项能力均从待验证开始！
    setState((prev) => {
      const occ = prev.occurrences.find((o) => o.id === occurrenceId);
      if (!occ) return prev;
      let targetSenseId = payload.existingSenseId;
      let nextSenses = prev.senses;

      if (!targetSenseId) {
        targetSenseId = uid("sense");
        const plan = prev.plans.find((p) => p.id === occ.plan_id);
        const seg = plan?.segments.find((s) => s.id === occ.segment_id);
        const newSense: LearningSense = {
          id: targetSenseId,
          lemma: occ.lemma,
          phonetic: `/${occ.lemma}/`,
          pos: payload.pos.trim() || "n",
          usage_en: payload.usage_en.trim() || payload.gloss_zh.trim(),
          gloss_zh: payload.gloss_zh.trim(),
          example_en: seg?.text_en || occ.surface,
          example_zh: seg?.text_zh || "（已人工确认词义）",
          book: "learning",
          manual_known: false,
          archived: false,
          freq: 1,
          wrong_count: 0,
          study_count: 0,
          plan_ids: [occ.plan_id],
          abilities: {
            read: emptyAbility(),
            listen: emptyAbility(),
            speak: emptyAbility(),
          },
        };
        nextSenses = [newSense, ...prev.senses];
      } else {
        nextSenses = prev.senses.map((s) =>
          s.id === targetSenseId && !s.plan_ids.includes(occ.plan_id)
            ? { ...s, plan_ids: [...s.plan_ids, occ.plan_id] }
            : s
        );
      }

      const nextOccurrences = prev.occurrences.map((o) =>
        o.id === occurrenceId
          ? { ...o, sense_id: targetSenseId!, status: "confirmed" as const }
          : o
      );

      return {
        ...prev,
        senses: nextSenses,
        occurrences: nextOccurrences,
      };
    });
    showToast("词义已确认绑定（三项能力从待验证开始）。");
  };

  const importPlan: WordFlowContextValue["importPlan"] = (input) => {
    const planId = uid("plan");
    const cleaned = input.raw_text.trim();
    const isScreenshot = input.entry_kind === "screenshot_vocab";

    let rawSentences: string[];
    if (isScreenshot) {
      rawSentences = [cleaned || "resilient pragmatic nuance catalyst"];
    } else {
      const split = cleaned
        .split(/(?<=[.!?])\s+|\n+/)
        .map((s) => s.trim())
        .filter(Boolean);
      rawSentences = split.length > 0 ? split : ["Sample sentence imported into WordFlow."];
    }

    const segments: MaterialSegment[] = rawSentences.map((line, idx) => ({
      id: `${planId}-seg-${idx + 1}`,
      index: idx,
      text_en: line,
      text_zh: isScreenshot
        ? "（截图提词 · 无完整语境，词汇已标为待确认）"
        : state.settings.ai_enabled && state.settings.ai_material_consent
        ? "（已启用在线参考译文占位，可在阅读器内点词查义）"
        : "（离线导入 · 保留原句与词义位置）",
      duration_sec: input.entry_kind === "video_talk" || input.entry_kind === "audio_dialogue" ? 4.0 : 0,
      has_clip: input.entry_kind === "video_talk" || input.entry_kind === "audio_dialogue",
      audio_url: idx === 0 ? input.audio_url : undefined,
    }));

    const newPlan: StudyPlan = {
      id: planId,
      title: input.title.trim() || "新建学习计划",
      entry_kind: input.entry_kind,
      created_at: new Date().toISOString(),
      description:
        input.entry_kind === "video_talk"
          ? "MP4 演讲计划 · 全文与完整句原声"
          : input.entry_kind === "audio_dialogue"
          ? `MP3 对话计划 · 当前切句粒度：${input.mp3_granularity}`
          : isScreenshot
          ? "截图提词计划 · 无语境词汇已自动进入待确认队列"
          : "文本学习计划 · 已自动提取词位",
      mp3_granularity: input.mp3_granularity,
      active_clip_version: `v1-${input.mp3_granularity}`,
      has_original_audio: input.entry_kind === "video_talk" || input.entry_kind === "audio_dialogue",
      audio_synced: false,
      segments,
    };

    const newOccurrences: UsageOccurrence[] = [];
    const newSenses: LearningSense[] = [];
    const seenLemmasInNew = new Map<string, string>();

    for (const seg of segments) {
      const regex = /[A-Za-z][A-Za-z'-]{2,}/g;
      let match: RegExpExecArray | null;
      while ((match = regex.exec(seg.text_en)) !== null) {
        const surface = match[0];
        const lemma = surface.toLowerCase();
        if (state.settings.filter_stopwords && STOPWORDS.has(lemma)) continue;
        if (state.settings.filter_acronyms && surface === surface.toUpperCase() && surface.length >= 2) continue;

        if (isScreenshot) {
          // 红线：无语境截图（含横排裸词表）一律进入 needs_confirmation
          newOccurrences.push({
            id: uid("occ"),
            plan_id: planId,
            segment_id: seg.id,
            lemma,
            surface,
            char_start: match.index,
            char_end: match.index + surface.length,
            sense_id: null,
            status: "needs_confirmation",
            candidate_pos: "n",
            candidate_gloss_zh: "待补充中文释义",
          });
          continue;
        }

        const existing = state.senses.find((s) => !s.archived && s.lemma === lemma);
        if (existing) {
          newOccurrences.push({
            id: uid("occ"),
            plan_id: planId,
            segment_id: seg.id,
            lemma,
            surface,
            char_start: match.index,
            char_end: match.index + surface.length,
            sense_id: existing.id,
            status: "confirmed",
          });
        } else {
          let sid = seenLemmasInNew.get(lemma);
          if (!sid) {
            sid = uid("sense");
            seenLemmasInNew.set(lemma, sid);
            newSenses.push({
              id: sid,
              lemma,
              phonetic: `/${lemma}/`,
              pos: "v/n",
              usage_en: `context usage in "${newPlan.title}"`,
              gloss_zh: "待补充释义（点词可原地编辑）",
              example_en: seg.text_en,
              example_zh: seg.text_zh,
              book: "learning",
              manual_known: false,
              archived: false,
              freq: 1,
              wrong_count: 0,
              study_count: 0,
              plan_ids: [planId],
              abilities: {
                read: emptyAbility(),
                listen: emptyAbility(),
                speak: emptyAbility(),
              },
            });
          }
          newOccurrences.push({
            id: uid("occ"),
            plan_id: planId,
            segment_id: seg.id,
            lemma,
            surface,
            char_start: match.index,
            char_end: match.index + surface.length,
            sense_id: sid,
            status: "confirmed",
          });
        }
      }
    }

    setState((prev) => {
      const updatedExistingSenses = prev.senses.map((s) => {
        const hit = newOccurrences.some((o) => o.sense_id === s.id);
        if (hit && !s.plan_ids.includes(planId)) {
          return { ...s, plan_ids: [...s.plan_ids, planId] };
        }
        return s;
      });
      return {
        ...prev,
        active_plan_id: planId,
        plans: [newPlan, ...prev.plans],
        senses: [...newSenses, ...updatedExistingSenses],
        occurrences: [...newOccurrences, ...prev.occurrences],
      };
    });

    showToast(`已创建计划「${newPlan.title}」，提取 ${newOccurrences.length} 处词汇位置。`);
    return newPlan;
  };

  const deletePlan: WordFlowContextValue["deletePlan"] = (planId) => {
    if (state.cloud?.plan_ids.includes(planId)) {
      showToast("请在 Windows 端管理云端计划，再同步到手机。");
      return;
    }
    setState((prev) => {
      const nextPlans = prev.plans.filter((p) => p.id !== planId);
      return {
        ...prev,
        plans: nextPlans,
        active_plan_id: prev.active_plan_id === planId ? nextPlans[0]?.id ?? null : prev.active_plan_id,
        occurrences: prev.occurrences.filter((o) => o.plan_id !== planId),
        senses: prev.senses.map((s) => ({
          ...s,
          plan_ids: s.plan_ids.filter((id) => id !== planId),
        })),
      };
    });
    showToast("已删除该计划，全局词义进度仍保留在总熟词本。");
  };

  const resegmentPlanAudio: WordFlowContextValue["resegmentPlanAudio"] = (planId, granularity) => {
    if (state.cloud?.plan_ids.includes(planId)) {
      showToast("请在 Windows 端调整云端材料的切句方式。");
      return;
    }
    const version = `v${Date.now().toString().slice(-3)}-${granularity}`;
    setState((prev) => ({
      ...prev,
      plans: prev.plans.map((p) =>
        p.id === planId
          ? {
              ...p,
              mp3_granularity: granularity,
              active_clip_version: version,
              audio_synced: false,
            }
          : p
      ),
    }));
    const labels: Record<Mp3Granularity, string> = {
      short: "短句",
      sentence: "完整句",
      pair: "相邻句组",
    };
    showToast(`已原子切换切句版本至 ${version}（${labels[granularity]}）。`);
  };

  const togglePlanAudioSynced: WordFlowContextValue["togglePlanAudioSynced"] = (planId, action) => {
    if (state.cloud?.plan_ids.includes(planId)) {
      showToast("手机同步学习资料和作答，原声包请在 Windows 端管理。");
      return;
    }
    setState((prev) => ({
      ...prev,
      plans: prev.plans.map((p) => (p.id === planId ? { ...p, audio_synced: true } : p)),
    }));
    showToast(action === "upload" ? "当前切句版本逐句原声包已上传至同步服务。" : "已拉取并校验当前切句版本的逐句原声包。");
  };

  const addPassageNote: WordFlowContextValue["addPassageNote"] = (planTitle, text) => {
    setState((prev) => ({
      ...prev,
      passage_notes: [
        { id: uid("note"), plan_title: planTitle, text, created_at: new Date().toISOString() },
        ...prev.passage_notes,
      ],
    }));
    showToast("已发送该段落至口语助教记录。");
  };

  const recordPlacementResult: WordFlowContextValue["recordPlacementResult"] = (
    planTitle,
    total,
    correct
  ) => {
    const accuracy = total > 0 ? Math.round((correct / total) * 100) : 0;
    const day = todayKey();
    setState((prev) => ({
      ...prev,
      daily_stats: adjustDay(prev.daily_stats, day, total, correct),
      cloud: prev.cloud && {
        ...prev.cloud, local_daily_stats: adjustDay(prev.cloud.local_daily_stats, day, total, correct),
      },
      placement_history: [
        ...prev.placement_history.slice(-11),
        { id: uid("pl"), date: day.slice(5), plan_title: planTitle, total, correct, accuracy },
      ],
    }));
  };

  const saveIncompleteSession: WordFlowContextValue["saveIncompleteSession"] = (session) => {
    setState((prev) => ({
      ...prev,
      incomplete_sessions: {
        ...prev.incomplete_sessions,
        [session.kind]: session,
      },
    }));
  };

  const clearIncompleteSession: WordFlowContextValue["clearIncompleteSession"] = (kind) => {
    setState((prev) => {
      const next = { ...prev.incomplete_sessions };
      delete next[kind];
      return { ...prev, incomplete_sessions: next };
    });
  };

  const buildCoachLesson: WordFlowContextValue["buildCoachLesson"] = (planId) => {
    const plan = state.plans.find((p) => p.id === planId) || null;
    const activeSenses = state.senses.filter((s) => !s.archived);
    const scoped = planId ? activeSenses.filter((s) => s.plan_ids.includes(planId)) : activeSenses;

    const targets = scoped
      .filter((s) => !s.abilities.speak.verified)
      .slice(0, 6);

    // 红线：听懂背景池严格排除 read-only，优先原声已验证词义
    const listenPool = activeSenses
      .filter((s) => s.abilities.listen.verified)
      .sort((a, b) => {
        const ao = a.abilities.listen.last_audio_source === "original" ? 0 : 1;
        const bo = b.abilities.listen.last_audio_source === "original" ? 0 : 1;
        return ao - bo;
      });
    const speakPool = activeSenses.filter((s) => s.abilities.speak.verified);

    const lessonId = `lesson-${Date.now().toString(36)}`;
    const promptText = [
      `【WordFlow 口语陪练课包 | ${lessonId}】`,
      `计划：${plan ? plan.title : "全局复习"}`,
      `规则：仅使用“听懂背景池（原声优先）”和“可说背景池”组织自然日常对话，绝不混入只看懂拼写的词。每轮带入 1-2 个目标词，先示范，再换情境让我独立说出。不要念 ID 或 JSON。`,
      ``,
      `目标词义（${targets.length}）：`,
      ...targets.map((t) => `- ${t.lemma} [${t.id}] (${t.pos}. ${t.gloss_zh}) 例句: ${t.example_en}`),
      ``,
      `听懂背景池（${listenPool.length}）：${listenPool.map((s) => `${s.lemma}(${s.abilities.listen.last_audio_source === "original" ? "原声" : "合成音"})`).join(", ") || "基础日常英语"}`,
      `可说背景池（${speakPool.length}）：${speakPool.map((s) => s.lemma).join(", ") || "基础日常英语"}`,
      ``,
      `下课时请严格返回 JSON 总结：`,
      `{"lesson_id":"${lessonId}","notes":"本次表现小结","observations":[{"sense_id":"${targets[0]?.id ?? "sense-thrive"}","evidence":"independent","learner_utterance":"学习者实际说出的完整英文原话","prompt_given":""}]}`,
    ].join("\n");

    const record: CoachLessonRecord = {
      lesson_id: lessonId,
      plan_id: planId,
      plan_title: plan ? plan.title : "全局复习",
      created_at: new Date().toISOString(),
      target_sense_ids: targets.map((t) => t.id),
      listen_pool_count: listenPool.length,
      speak_pool_count: speakPool.length,
      prompt_text: promptText,
      committed_at: null,
    };

    setState((prev) => ({
      ...prev,
      coach_lessons: [record, ...prev.coach_lessons.slice(0, 19)],
    }));

    return record;
  };

  const previewCoachResult: WordFlowContextValue["previewCoachResult"] = (rawJson) => {
    const errors: string[] = [];
    const items: CoachPreviewItem[] = [];
    let parsed: CoachResultPayload;
    try {
      parsed = JSON.parse(rawJson) as CoachResultPayload;
    } catch {
      return { valid: false, lesson_id: "", notes: "", items: [], errors: ["JSON 格式解析失败，请检查括号与引号。"] };
    }

    if (!parsed.lesson_id || !Array.isArray(parsed.observations)) {
      return { valid: false, lesson_id: parsed.lesson_id || "", notes: "", items: [], errors: ["缺少 lesson_id 或 observations 数组。"] };
    }

    const lesson = state.coach_lessons.find((l) => l.lesson_id === parsed.lesson_id);
    if (!lesson) {
      errors.push(`未找到课次 ${parsed.lesson_id}，请先点击「生成并复制陪练包」开课。`);
    }

    parsed.observations.forEach((obs, idx) => {
      const sense =
        state.senses.find((s) => s.id === obs.sense_id) ||
        state.senses.find((s) => obs.lemma && s.lemma.toLowerCase() === obs.lemma.toLowerCase());
      const key = obs.idempotency_key || `coach:${parsed.lesson_id}:${sense?.id ?? idx}:${obs.turn ?? idx + 1}`;
      const dup = state.events.some((e) => !e.undone && e.idempotency_key === key);
      const utterance = (obs.learner_utterance ?? "").trim();
      const promptGiven = obs.prompt_given ?? "";

      if (!sense) {
        items.push({
          key,
          sense_id: obs.sense_id || "",
          lemma: obs.lemma || "未知词义",
          gloss_zh: "—",
          evidence: obs.evidence,
          learner_utterance: utterance,
          prompt_given: promptGiven,
          status: "invalid",
          reason: "未匹配到已有 learning_senses.id",
        });
        return;
      }

      if (lesson && lesson.target_sense_ids.length > 0 && !lesson.target_sense_ids.includes(sense.id)) {
        items.push({
          key,
          sense_id: sense.id,
          lemma: sense.lemma,
          gloss_zh: sense.gloss_zh,
          evidence: obs.evidence,
          learner_utterance: utterance,
          prompt_given: promptGiven,
          status: "invalid",
          reason: "该词义不在本课目标清单内",
        });
        return;
      }

      if (obs.evidence === "independent") {
        // 红线：课后 independent 必须带非空学习者原话且显式提供为空的 prompt_given
        if (!utterance || obs.prompt_given === undefined || promptGiven.trim() !== "") {
          items.push({
            key,
            sense_id: sense.id,
            lemma: sense.lemma,
            gloss_zh: sense.gloss_zh,
            evidence: obs.evidence,
            learner_utterance: utterance,
            prompt_given: promptGiven,
            status: "invalid",
            reason: "independent 必须包含非空 learner_utterance 且显式提供为空的 prompt_given",
          });
          return;
        }
      }

      items.push({
        key,
        sense_id: sense.id,
        lemma: sense.lemma,
        gloss_zh: sense.gloss_zh,
        evidence: obs.evidence,
        learner_utterance: utterance,
        prompt_given: promptGiven,
        status: dup ? "duplicate" : "ready",
        reason: dup ? "已入账（自动幂等跳过）" : undefined,
      });
    });

    const hasInvalid = items.some((i) => i.status === "invalid");
    return {
      valid: errors.length === 0 && !hasInvalid && items.length > 0,
      lesson_id: parsed.lesson_id,
      notes: parsed.notes || "",
      items,
      errors,
    };
  };

  const commitCoachResult: WordFlowContextValue["commitCoachResult"] = (rawJson) => {
    const preview = previewCoachResult(rawJson);
    if (!preview.valid) {
      const msg = preview.errors[0] || "存在未通过核对的观察项，已拒绝写入。";
      return { ok: false, message: msg, committedCount: 0 };
    }
    let committedCount = 0;
    for (const item of preview.items) {
      if (item.status !== "ready") continue;
      if (item.evidence === "unobserved") continue;
      const outcome: AbilityOutcome =
        item.evidence === "independent"
          ? "pass"
          : item.evidence === "prompted" || item.evidence === "imitated"
          ? "assisted"
          : "fail";
      const res = recordAttempt({
        sense_id: item.sense_id,
        ability: "speak",
        outcome,
        speak_evidence: item.evidence,
        learner_utterance: item.learner_utterance,
        prompt_given: item.prompt_given,
        lesson_id: preview.lesson_id,
        idempotency_key: item.key,
      });
      if (res.ok && !res.duplicate) committedCount += 1;
    }

    setState((prev) => ({
      ...prev,
      coach_lessons: prev.coach_lessons.map((l) =>
        l.lesson_id === preview.lesson_id
          ? {
              ...l,
              committed_at: new Date().toISOString(),
              committed_summary: `入账 ${committedCount} 条口语观察${preview.notes ? ` · ${preview.notes}` : ""}`,
            }
          : l
      ),
    }));

    return {
      ok: true,
      message: `已核对并回写 ${committedCount} 条口语能力记录（重复项已自动幂等去重）。`,
      committedCount,
    };
  };

  const createLocalBackup: WordFlowContextValue["createLocalBackup"] = (label) => {
    const snapshot = {
      id: uid("bak"),
      created_at: new Date().toISOString(),
      label: label || "手动快照备份",
      sense_count: state.senses.filter((s) => !s.archived).length,
      plan_count: state.plans.length,
      payload: JSON.stringify(backupPayload(state)),
    };
    setState((prev) => ({
      ...prev,
      backups: [snapshot, ...prev.backups.slice(0, 9)],
    }));
    showToast("已创建本机学习快照备份。");
  };

  const restoreLocalBackup: WordFlowContextValue["restoreLocalBackup"] = (backupId) => {
    if (state.cloud?.pending_event_ids.length) {
      showToast("手机仍有作答待上传，请先同步再恢复快照。");
      return false;
    }
    const target = state.backups.find((b) => b.id === backupId);
    if (!target) return false;
    try {
      const parsed = JSON.parse(target.payload) as WordFlowState;
      setState((prev) => ({ ...parsed, settings: prev.settings, backups: prev.backups }));
      showToast(`已恢复至备份「${target.label}」。`);
      return true;
    } catch {
      return false;
    }
  };

  const exportStudyJson: WordFlowContextValue["exportStudyJson"] = () => {
    return JSON.stringify(
      {
        format: "wordflow-study-1",
        schema_version: 7,
        exported_at: new Date().toISOString(),
        state: backupPayload(state),
      },
      null,
      2
    );
  };

  const importStudyJson: WordFlowContextValue["importStudyJson"] = (raw) => {
    try {
      const parsed = JSON.parse(raw);
      const nextState: WordFlowState = parsed.state || parsed;
      if (!nextState || nextState.version !== 7 ||
          !["plans", "senses", "occurrences", "events", "daily_stats", "placement_history", "coach_lessons", "passage_notes"]
            .every(key => Array.isArray(nextState[key as keyof WordFlowState])) || !nextState.incomplete_sessions) {
        return { ok: false, message: "文件缺少有效的 WordFlow 学习计划与词义数据。" };
      }
      if (state.cloud?.pending_event_ids.length) return { ok: false, message: "手机仍有作答待上传，请先同步再导入。" };
      const { cloud, skippedUndos } = restoreCloudQueue(nextState, state.cloud);
      createLocalBackup("导入前自动保护快照");
      setState((prev) => ({
        ...nextState,
        cloud,
        settings: prev.settings,
        backups: prev.backups,
      }));
      const pending = cloud?.pending_event_ids.length ?? 0;
      const queued = pending ? `已保留 ${pending} 条待同步作答，连接原学习库后可继续上传。` : "";
      const undos = skippedUndos ? `${skippedUndos} 条撤销需要在原设备同步。` : "";
      return { ok: true, message: `已成功导入 ${nextState.plans.length} 个计划与 ${nextState.senses.length} 条词义。${queued}${undos}` };
    } catch {
      return { ok: false, message: "JSON 文件格式错误，无法导入。" };
    }
  };

  const syncNow: WordFlowContextValue["syncNow"] = async (direction = "auto") => {
    if (syncing.current) return { status: "error", message: "上次同步仍在进行中。" };
    const local = current.current;
    const endpoint = local.settings.sync_endpoint.trim();
    const token = local.settings.sync_token.trim();
    syncing.current = true;
    const persist = (next: WordFlowState) => {
      try {
        window.localStorage.setItem(STORAGE_KEY, JSON.stringify(next));
      } catch {
        throw new Error("本机存储空间不足或不可用，请导出备份后重试。");
      }
    };
    try {
      if (!endpoint) throw new Error("请填写同步接口地址。");
      const headers: Record<string, string> = { Accept: MOBILE_ACCEPT };
      if (!usesDeviceCredentials(endpoint)) {
        if (token.length < 32) throw new Error("请填写至少 32 位的同步密钥。");
        headers.Authorization = `Bearer ${token}`;
      }
      const target = await syncTargetId(endpoint);
      const checkCurrent = async () => {
        if (await syncTargetId(endpoint) !== target || current.current !== local) {
          throw new Error("同步期间手机数据或连接设置发生变化，请重新同步。");
        }
      };
      if (local.cloud?.pending_event_ids.length && local.cloud.target !== target) {
        throw new Error("尚有上一个服务器的作答待上传，请切回原服务器并同步。");
      }
      const readRemote = async () => {
        const response = await syncRequest(endpoint, "GET", headers);
        if (response.status === 204) throw new Error("请更新云端同步服务，并先在 Windows 端上传学习数据。");
        if (response.status !== 200) throw new Error(`拉取失败（HTTP ${response.status}）。`);
        return decodeCloud(response.body, response.etag);
      };
      let remote = await readRemote();
      if (remote.revision === "empty") throw new Error("连接成功，云端学习库为空。请先在 Windows 端同步学习资料。");
      const { upload: changes, unavailable: initiallyUnavailable } = pendingAttempts(local, remote.view);
      let unavailable = initiallyUnavailable;
      if (changes.length) {
        if (direction === "pull") throw new Error("手机有作答待上传，请点击「同步学习进度」提交并拉取最新进度。");
        await checkCurrent();
        persist(local);
        const response = await syncRequest(endpoint, "PUT", {
          ...headers, "Content-Type": "application/json", "If-Match": `"${remote.revision}"`,
        }, attemptsBody(remote.view.library_id, changes));
        if (response.status === 412) throw new Error("云端刚有更新，本机作答已保留，请重新同步。");
        if (response.status !== 204) throw new Error(`作答未获确认（HTTP ${response.status}），已保留待同步记录。`);
        remote = await readRemote();
        const remaining = pendingAttempts(local, remote.view);
        const unavailableAfterUpload = new Set(remaining.unavailable);
        if (remote.revision === "empty" || remaining.upload.length ||
            changes.some(event => unavailableAfterUpload.has(event.id))) {
          throw new Error("未在云端核实全部作答，本机记录已保留，请重新同步。");
        }
        unavailable = remaining.unavailable;
      }
      await checkCurrent();
      const next = mergeCloud(local, target, remote.view, remote.revision, unavailable);
      if (next.cloud && changes.length) {
        next.cloud.device_event_ids = [...new Set([
          ...next.cloud.device_event_ids, ...changes.filter(e => !e.undone).map(e => e.id),
        ])];
      }
      persist(next);
      setState(next);
      const progress = changes.length ? `已提交 ${changes.length} 条作答。` : "";
      const conflicts = unavailable.length
        ? `${unavailable.length} 条作答因云端词义已归档或移除，保留在手机待同步。` : "";
      return { status: "synced", message: `${progress}已同步 ${remote.view.plans.length} 个云端计划、${remote.view.senses.length} 条词义。${conflicts}` };
    } catch (error) {
      return { status: "error", message: error instanceof Error ? error.message : "云同步连接失败，请检查服务器和手机网络。" };
    } finally {
      syncing.current = false;
    }
  };

  const resetDemoData = () => {
    if (state.cloud?.pending_event_ids.length) {
      showToast("手机仍有作答待上传，请先同步再重置。");
      return;
    }
    const fresh = createInitialState();
    setState(prev => ({ ...fresh, settings: { ...prev.settings, last_sync_at: null, last_sync_revision: null }, backups: prev.backups }));
    showToast("已恢复内置示例学习数据。");
  };

  const value = useMemo<WordFlowContextValue>(
    () => ({
      state,
      toast,
      showToast,
      setActivePlan,
      updateSettings,
      recordAttempt,
      undoLastAttempt,
      editSenseInPlace,
      moveSenseBook,
      archiveSenseOnly,
      confirmOccurrence,
      importPlan,
      deletePlan,
      resegmentPlanAudio,
      togglePlanAudioSynced,
      addPassageNote,
      recordPlacementResult,
      saveIncompleteSession,
      clearIncompleteSession,
      buildCoachLesson,
      previewCoachResult,
      commitCoachResult,
      createLocalBackup,
      restoreLocalBackup,
      exportStudyJson,
      importStudyJson,
      syncNow,
      resetDemoData,
    }),
    [state, toast]
  );

  return <WordFlowContext.Provider value={value}>{children}</WordFlowContext.Provider>;
};

export function useWordFlow(): WordFlowContextValue {
  const ctx = useContext(WordFlowContext);
  if (!ctx) throw new Error("useWordFlow must be used inside WordFlowProvider");
  return ctx;
}
