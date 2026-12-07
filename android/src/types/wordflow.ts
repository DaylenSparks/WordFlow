export type AbilityKind = "read" | "listen" | "speak";
export type AbilityOutcome = "pass" | "assisted" | "fail";
export type AudioSource = "original" | "tts";
export type SpeakEvidence = "independent" | "prompted" | "imitated" | "unobserved";
export type VocabBook = "learning" | "studying" | "mastered";

export type EntryKind =
  | "video_talk"
  | "audio_dialogue"
  | "screenshot_vocab"
  | "text_plan"
  | "builtin_plan";

export type Mp3Granularity = "short" | "sentence" | "pair";

export type PracticeKind = "review" | "learn" | "placement";
export type PracticeMode =
  | "card"
  | "quiz"
  | "spell"
  | "cloze"
  | "verify_read"
  | "verify_listen"
  | "listen";

export type MainTab = "plans" | "practice" | "vocab" | "coach";
export type PlansSubTab = "list" | "import";
export type PracticeSubTab = "review" | "learn" | "placement" | "shadowing";
export type VocabSubTab = "learning" | "studying" | "mastered" | "plan_words" | "stats";
export type CoachSubTab = "coach" | "assistant";

export interface AbilityState {
  verified: boolean;
  needs_review: boolean;
  due_at: string | null;
  stability: number;
  difficulty: number;
  reps: number;
  last_outcome: AbilityOutcome | null;
  last_audio_source: AudioSource | null;
  independent_count: number;
  prompted_count: number;
  imitated_count: number;
}

export interface LearningSense {
  id: string;
  lemma: string;
  phonetic: string;
  pos: string;
  usage_en: string;
  gloss_zh: string;
  example_en: string;
  example_zh: string;
  book: VocabBook;
  manual_known: boolean;
  archived: boolean;
  freq: number;
  wrong_count: number;
  study_count: number;
  plan_ids: string[];
  abilities: Record<AbilityKind, AbilityState>;
}

export interface MaterialSegment {
  id: string;
  index: number;
  text_en: string;
  text_zh: string;
  duration_sec: number;
  has_clip: boolean;
  audio_url?: string;
}

export interface UsageOccurrence {
  id: string;
  plan_id: string;
  segment_id: string;
  lemma: string;
  surface: string;
  char_start: number;
  char_end: number;
  sense_id: string | null;
  status: "confirmed" | "needs_confirmation";
  candidate_gloss_zh?: string;
  candidate_pos?: string;
}

export interface StudyPlan {
  id: string;
  title: string;
  entry_kind: EntryKind;
  created_at: string;
  description: string;
  mp3_granularity: Mp3Granularity;
  active_clip_version: string;
  has_original_audio: boolean;
  audio_synced: boolean;
  segments: MaterialSegment[];
}

export interface AbilityEvent {
  id: string;
  idempotency_key: string;
  sense_id: string;
  occurrence_id: string | null;
  ability: AbilityKind;
  outcome: AbilityOutcome;
  audio_source: AudioSource | null;
  revealed_text?: boolean;
  speak_evidence: SpeakEvidence | null;
  learner_utterance: string | null;
  prompt_given: string | null;
  lesson_id: string | null;
  created_at: string;
  undone: boolean;
}

export interface DailyStat {
  day: string; // YYYY-MM-DD
  attempts: number;
  correct: number;
}

export interface PlacementRecord {
  id: string;
  date: string;
  plan_title: string;
  total: number;
  correct: number;
  accuracy: number;
}

export interface CoachLessonRecord {
  lesson_id: string;
  plan_id: string | null;
  plan_title: string;
  created_at: string;
  target_sense_ids: string[];
  listen_pool_count: number;
  speak_pool_count: number;
  prompt_text: string;
  committed_at: string | null;
  committed_summary?: string;
}

export interface CoachObservationInput {
  sense_id?: string;
  lemma?: string;
  evidence: SpeakEvidence;
  learner_utterance?: string;
  prompt_given?: string;
  turn?: number;
  idempotency_key?: string;
}

export interface CoachResultPayload {
  lesson_id: string;
  notes?: string;
  observations: CoachObservationInput[];
}

export interface CoachPreviewItem {
  key: string;
  sense_id: string;
  lemma: string;
  gloss_zh: string;
  evidence: SpeakEvidence;
  learner_utterance: string;
  prompt_given: string;
  status: "ready" | "duplicate" | "invalid";
  reason?: string;
}

export interface CoachPreviewResult {
  valid: boolean;
  lesson_id: string;
  notes: string;
  items: CoachPreviewItem[];
  errors: string[];
}

export interface BackupSnapshot {
  id: string;
  created_at: string;
  label: string;
  sense_count: number;
  plan_count: number;
  payload: string;
}

export interface AppSettings {
  theme: "light" | "dark";
  daily_new_limit: number;
  desired_retention: number;
  leech_threshold: number;
  reminder: boolean;
  filter_stopwords: boolean;
  filter_proper: boolean;
  filter_acronyms: boolean;
  auto_speak: boolean;
  voice_name: string;
  speech_rate: number; // -5 to 5
  speech_volume: number; // 0 to 100
  // AI Model Connection & Privacy
  ai_provider: "deepseek" | "openai" | "custom";
  ai_base_url: string;
  ai_api_key: string;
  ai_model: string;
  ai_enabled: boolean;
  ai_consent: boolean;
  ai_material_consent: boolean;
  ai_sense_disambiguate: boolean; // 默认 false，遵守红线
  // Cloud Sync
  sync_endpoint: string;
  sync_token: string;
  last_sync_at: string | null;
  last_sync_revision: string | null;
}

export interface IncompleteSession {
  kind: PracticeKind;
  mode: PracticeMode;
  plan_id: string | null;
  sense_ids: string[];
  current_index: number;
  correct_count: number;
  updated_at: string;
}

export interface PassageNote {
  id: string;
  plan_title: string;
  text: string;
  created_at: string;
}

export interface WordFlowState {
  version: number;
  active_plan_id: string | null;
  plans: StudyPlan[];
  senses: LearningSense[];
  occurrences: UsageOccurrence[];
  events: AbilityEvent[];
  daily_stats: DailyStat[];
  placement_history: PlacementRecord[];
  coach_lessons: CoachLessonRecord[];
  passage_notes: PassageNote[];
  backups: BackupSnapshot[];
  incomplete_sessions: Partial<Record<PracticeKind, IncompleteSession>>;
  settings: AppSettings;
  cloud?: CloudLibrary;
}

/** Sync only the downloaded library and attempts made against its senses. */
export interface CloudLibrary {
  target: string;
  library_id: string;
  plan_ids: string[];
  sense_ids: string[];
  event_ids: string[];
  pending_event_ids: string[];
  device_event_ids: string[];
  local_daily_stats: DailyStat[];
  sense_edits: Record<string, Partial<Pick<LearningSense,
    "gloss_zh" | "usage_en" | "pos" | "phonetic" | "archived" | "book" | "manual_known">>>;
}
