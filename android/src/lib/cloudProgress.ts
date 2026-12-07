import type {
  AbilityEvent, CloudLibrary, DailyStat, LearningSense, StudyPlan, UsageOccurrence, WordFlowState,
} from "../types/wordflow";

export const MOBILE_ACCEPT = "application/vnd.wordflow.android-progress+json";

interface CloudView {
  library_id: string;
  plans: StudyPlan[];
  senses: LearningSense[];
  occurrences: UsageOccurrence[];
  events: AbilityEvent[];
  daily_stats: DailyStat[];
}

const isRecord = (v: unknown): v is Record<string, unknown> =>
  typeof v === "object" && v !== null && !Array.isArray(v);
const hasStrings = (v: Record<string, unknown>, names: string[]) =>
  names.every(name => typeof v[name] === "string");
const stringList = (v: unknown): v is string[] =>
  Array.isArray(v) && v.every(item => typeof item === "string");

function validRows(v: unknown, check: (row: Record<string, unknown>) => boolean) {
  if (!Array.isArray(v)) return false;
  const ids = new Set<string>();
  return v.every(row => {
    if (!isRecord(row) || typeof row.id !== "string" || !row.id || ids.has(row.id) || !check(row)) return false;
    ids.add(row.id);
    return true;
  });
}

export function decodeCloud(body: string, etag: string): { view: CloudView; revision: string } {
  const value = JSON.parse(body);
  if (value?.format !== "wordflow-android-progress-1") {
    throw new Error("已连接服务器，请更新并重启云端 WordFlow 同步服务，以启用安卓学习进度接口。");
  }
  const revision = etag.replace(/^"(empty|[a-f0-9]{64})"$/, "$1");
  const valid = typeof value.library_id === "string" && /^[a-f0-9]{32}$/.test(value.library_id) &&
    /^(empty|[a-f0-9]{64})$/.test(revision) &&
    validRows(value.plans, p => hasStrings(p, ["title", "entry_kind", "created_at"]) &&
      validRows(p.segments, s => hasStrings(s, ["text_en", "text_zh"]))) &&
    validRows(value.senses, s => hasStrings(s, ["lemma", "gloss_zh", "usage_en", "phonetic", "pos", "example_en", "example_zh"]) &&
      stringList(s.plan_ids) && isRecord(s.abilities) &&
      ["read", "listen", "speak"].every(k => isRecord((s.abilities as Record<string, unknown>)[k]))) &&
    validRows(value.occurrences, o => hasStrings(o, ["plan_id", "segment_id", "lemma", "surface"])) &&
    validRows(value.events, e => hasStrings(e, ["sense_id", "idempotency_key", "created_at", "ability", "outcome"]) &&
      typeof e.undone === "boolean") &&
    Array.isArray(value.daily_stats) && value.daily_stats.every((d: unknown) =>
      isRecord(d) && typeof d.day === "string" && typeof d.attempts === "number" && typeof d.correct === "number");
  if (!valid) throw new Error("云端学习数据或版本号无效，已保留手机上的进度。");
  return { view: value, revision };
}

export function adjustDay(stats: DailyStat[], day: string, attempts: number, correct: number): DailyStat[] {
  const old = stats.find(d => d.day === day);
  const updated = { day, attempts: Math.max(0, (old?.attempts ?? 0) + attempts), correct: Math.max(0, (old?.correct ?? 0) + correct) };
  return old ? stats.map(d => d.day === day ? updated : d) : [...stats, updated];
}

export function pendingAttempts(state: WordFlowState, view: CloudView) {
  const pending = new Set(state.cloud?.pending_event_ids);
  const activeSenses = new Set(view.senses.filter(s => !s.archived).map(s => s.id));
  const remoteEvents = new Map(view.events.map(e => [e.id, e]));
  const byId = new Map(state.events.map(e => [e.id, e]));
  const ownedEvents = new Set(state.cloud?.device_event_ids);
  const events = [...pending].map(id => {
    const event = byId.get(id);
    if (!event) throw new Error("本机待同步记录不完整，请导出备份。");
    return event;
  });
  if (events.length && view.library_id !== state.cloud?.library_id) {
    throw new Error("云端学习库已更换，手机作答已保留。请切回原学习库后同步。");
  }
  const unavailable: string[] = [];
  const upload = events.filter(e => {
    const remote = remoteEvents.get(e.id);
    if (remote) {
      if (e.sense_id !== remote.sense_id || e.ability !== remote.ability || e.idempotency_key !== remote.idempotency_key ||
          e.outcome !== remote.outcome || e.audio_source !== remote.audio_source ||
          e.created_at !== remote.created_at || e.occurrence_id !== remote.occurrence_id ||
          (e.ability === "listen" && (e.revealed_text ?? e.outcome === "assisted") !== (remote.revealed_text ?? remote.outcome === "assisted"))) {
        throw new Error("两端有标识相同、内容不同的作答，请先备份并核对。");
      }
      if (remote.undone === e.undone || remote.undone || !ownedEvents.has(e.id)) return false;
    } else if (e.undone) {
      return false;
    }
    if (!["read", "listen"].includes(e.ability)) throw new Error("待同步记录包含不支持的作答类型。");
    if (!remote && !activeSenses.has(e.sense_id)) {
      unavailable.push(e.id);
      return false;
    }
    return true;
  });
  return { upload, unavailable };
}

export function restoreCloudQueue(backup: WordFlowState, current?: CloudLibrary) {
  const cloud = backup.cloud;
  if (!cloud) return { cloud, skippedUndos: 0 };
  const sameLibrary = current?.target === cloud.target && current.library_id === cloud.library_id;
  const trusted = new Set(sameLibrary ? current.device_event_ids : []);
  const confirmed = new Set(cloud.event_ids);
  const events = new Map(backup.events.map(event => [event.id, event]));
  let skippedUndos = 0;
  const pending = [...new Set(cloud.pending_event_ids)].filter(id => {
    const event = events.get(id);
    if (!event || !["read", "listen"].includes(event.ability)) {
      throw new Error("备份中的待同步作答不完整，无法导入。");
    }
    if (trusted.has(id) || (!confirmed.has(id) && !event.undone)) return true;
    if (event.undone) skippedUndos += 1;
    return false;
  });
  return {
    cloud: { ...cloud, pending_event_ids: pending, device_event_ids: cloud.device_event_ids.filter(id => trusted.has(id)) },
    skippedUndos,
  };
}

/** The payload is deliberately restricted to evidence, regardless of device settings or imported fields. */
export function attemptsBody(libraryId: string, events: AbilityEvent[]): string {
  return JSON.stringify({
    format: "wordflow-android-attempts-1",
    library_id: libraryId,
    events: events.map(e => ({
      id: e.id, idempotency_key: e.idempotency_key, sense_id: e.sense_id, occurrence_id: e.occurrence_id,
      ability: e.ability, outcome: e.outcome, audio_source: e.audio_source, created_at: e.created_at,
      ...(e.ability === "listen" ? { revealed_text: e.revealed_text ?? e.outcome === "assisted" } : {}),
      undone: e.undone, speak_evidence: null, learner_utterance: null, prompt_given: null, lesson_id: null,
    })),
  });
}

function mergeRows<T extends { id: string }>(local: T[], remote: T[], replaced: Set<string>): T[] {
  const kept = local.filter(row => !replaced.has(row.id));
  const incomingIds = new Set(remote.map(row => row.id));
  if (kept.some(row => incomingIds.has(row.id))) throw new Error("云端标识与手机已有数据冲突，未替换本机记录。");
  return [...remote, ...kept];
}

export function mergeCloud(
  state: WordFlowState, target: string, view: CloudView, revision: string, unavailable: string[] = [],
): WordFlowState {
  const previous = state.cloud;
  const oldPlans = new Set(previous?.plan_ids);
  const oldSenses = new Set(previous?.sense_ids);
  const oldEvents = new Set(previous?.event_ids);
  // Keep local attempts that the cloud cannot currently accept.
  const retained = new Set(unavailable);
  previous?.pending_event_ids.forEach(id => { if (!retained.has(id)) oldEvents.add(id); });
  const sameTarget = previous?.target === target && previous.library_id === view.library_id;
  const cloud: CloudLibrary = {
    target, library_id: view.library_id,
    plan_ids: view.plans.map(p => p.id), sense_ids: view.senses.map(s => s.id), event_ids: view.events.map(e => e.id),
    pending_event_ids: unavailable, device_event_ids: sameTarget ? previous.device_event_ids : [],
    local_daily_stats: previous?.local_daily_stats ?? state.daily_stats, sense_edits: sameTarget ? previous.sense_edits : {},
  };
  const plans = mergeRows(state.plans, view.plans, oldPlans);
  const localOccurrences = state.occurrences.filter(o => !oldPlans.has(o.plan_id));
  const occurrences = mergeRows(localOccurrences, view.occurrences, new Set());
  const events = mergeRows(state.events, view.events, oldEvents);
  const localLinks = new Map<string, Set<string>>();
  for (const o of localOccurrences) {
    if (!o.sense_id) continue;
    const links = localLinks.get(o.sense_id) ?? new Set<string>();
    links.add(o.plan_id);
    localLinks.set(o.sense_id, links);
  }
  const remoteEventIds = new Set(cloud.event_ids);
  const localSpeaks = new Set(events.filter(e => e.ability === "speak" && !remoteEventIds.has(e.id)).map(e => e.sense_id));
  const priorSenses = new Map(state.senses.map(s => [s.id, s]));
  const senses = mergeRows(state.senses, view.senses.map(s => {
    const locallySpoken = localSpeaks.has(s.id) && priorSenses.get(s.id);
    return {
      ...s, ...cloud.sense_edits[s.id], plan_ids: [...new Set([...s.plan_ids, ...(localLinks.get(s.id) ?? [])])],
      abilities: locallySpoken ? { ...s.abilities, speak: locallySpoken.abilities.speak } : s.abilities,
    };
  }), oldSenses);
  // A local plan may still refer to a cloud sense that was subsequently deleted on the desktop.
  const retainedSenseIds = new Set(senses.map(s => s.id));
  for (const s of state.senses) {
    if (!retainedSenseIds.has(s.id) && (localLinks.has(s.id) || localSpeaks.has(s.id))) {
      senses.push({ ...s, plan_ids: [...(localLinks.get(s.id) ?? [])] });
    }
  }
  const totals = new Map(view.daily_stats.map(d => [d.day, { ...d }]));
  for (const d of cloud.local_daily_stats) {
    const remote = totals.get(d.day);
    totals.set(d.day, { day: d.day, attempts: (remote?.attempts ?? 0) + d.attempts, correct: (remote?.correct ?? 0) + d.correct });
  }
  const activePlanId = !previous && view.plans.length ? view.plans[0].id :
    plans.some(p => p.id === state.active_plan_id) ? state.active_plan_id : plans[0]?.id ?? null;
  return {
    ...state, cloud, plans, senses, occurrences, events, active_plan_id: activePlanId,
    daily_stats: [...totals.values()].sort((a, b) => a.day.localeCompare(b.day)),
    settings: { ...state.settings, last_sync_at: new Date().toISOString(), last_sync_revision: revision },
  };
}
