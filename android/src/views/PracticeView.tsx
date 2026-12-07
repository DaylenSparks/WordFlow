import React, { useEffect, useMemo, useRef, useState } from "react";
import {
  BookCheck,
  Check,
  Compass,
  Ear,
  Eye,
  FileAudio,
  Headphones,
  Keyboard,
  Play,
  Repeat,
  RotateCcw,
  Sparkles,
  Undo2,
  Volume2,
  X,
} from "lucide-react";
import { AbilityBadges } from "../components/UiPrimitives";
import { playAudioOrSpeech, stopAllAudio } from "../lib/audio";
import { isSenseGloballyMastered, useWordFlow } from "../lib/store";
import { ReaderView } from "./ReaderView";
import type {
  AbilityKind,
  AudioSource,
  LearningSense,
  PracticeKind,
  PracticeMode,
  PracticeSubTab,
} from "../types/wordflow";

interface PracticeViewProps {
  subTab: PracticeSubTab;
  onSubTabChange: (tab: PracticeSubTab) => void;
  onGoImport: () => void;
}

const MODE_SPECS: Array<{
  mode: PracticeMode;
  title: string;
  desc: string;
  tone: string;
  bg: string;
  icon: React.ReactNode;
}> = [
  {
    mode: "card",
    title: "单词卡片",
    desc: "看词回想，按掌握度自评",
    tone: "var(--blue)",
    bg: "var(--blue-soft)",
    icon: <Sparkles size={15} />,
  },
  {
    mode: "quiz",
    title: "四选一",
    desc: "快速匹配最贴合的中文释义",
    tone: "var(--emerald)",
    bg: "var(--emerald-soft)",
    icon: <BookCheck size={15} />,
  },
  {
    mode: "spell",
    title: "拼写默写",
    desc: "看释义与音标拼出英文",
    tone: "var(--amber)",
    bg: "var(--amber-soft)",
    icon: <Keyboard size={15} />,
  },
  {
    mode: "cloze",
    title: "语境填空",
    desc: "在真实原句里还原目标词",
    tone: "var(--violet)",
    bg: "var(--violet-soft)",
    icon: <Compass size={15} />,
  },
  {
    mode: "verify_read",
    title: "看拼写验证",
    desc: "词义级：写入拼写能力账本",
    tone: "var(--emerald)",
    bg: "var(--emerald-soft)",
    icon: <Check size={15} />,
  },
  {
    mode: "verify_listen",
    title: "盲听验证",
    desc: "先播原声或朗读，不看原文",
    tone: "var(--blue)",
    bg: "var(--blue-soft)",
    icon: <Ear size={15} />,
  },
  {
    mode: "listen",
    title: "听音选义",
    desc: "听发音快速辨义",
    tone: "var(--blue)",
    bg: "var(--blue-soft)",
    icon: <Headphones size={15} />,
  },
];

function buildFourOptions(target: LearningSense, pool: LearningSense[]): string[] {
  const distractors = pool
    .filter((s) => s.id !== target.id && s.gloss_zh !== target.gloss_zh)
    .map((s) => s.gloss_zh);
  const fallbacks = [
    "短暂的；瞬息即逝的",
    "模糊的；模棱两可的",
    "草率的；未经思考的",
    "琐碎的；微不足道的",
    "固执的；难以改变的",
  ];
  const unique = Array.from(new Set([...distractors, ...fallbacks]))
    .filter((g) => g !== target.gloss_zh)
    .slice(0, 3);
  const combined = [target.gloss_zh, ...unique];
  // Deterministic shuffle per sense id so choices don't flicker mid-question
  return combined.sort((a, b) => {
    const ha = (a.charCodeAt(0) + target.id.charCodeAt(target.id.length - 1)) % 17;
    const hb = (b.charCodeAt(0) + target.id.charCodeAt(target.id.length - 1)) % 17;
    return ha - hb;
  });
}

export const PracticeView: React.FC<PracticeViewProps> = ({
  subTab,
  onSubTabChange,
  onGoImport,
}) => {
  const {
    state,
    setActivePlan,
    recordAttempt,
    undoLastAttempt,
    moveSenseBook,
    recordPlacementResult,
    saveIncompleteSession,
    clearIncompleteSession,
    showToast,
  } = useWordFlow();

  const [selectedMode, setSelectedMode] = useState<PracticeMode>("verify_read");
  const [sessionSize, setSessionSize] = useState<number>(8);
  const [activeQueue, setActiveQueue] = useState<LearningSense[] | null>(null);
  const [currentIdx, setCurrentIdx] = useState(0);
  const [correctCount, setCorrectCount] = useState(0);
  const [finishedReport, setFinishedReport] = useState<{ total: number; correct: number } | null>(
    null
  );

  // Per-question state
  const [cardRevealed, setCardRevealed] = useState(false);
  const [pickedOption, setPickedOption] = useState<string | null>(null);
  const [spellInput, setSpellInput] = useState("");
  const [spellSubmitted, setSpellSubmitted] = useState<boolean | null>(null);
  const [listenSource, setListenSource] = useState<AudioSource | null>(null);
  const [listenPlayError, setListenPlayError] = useState<string | null>(null);
  const [sentenceRevealed, setSentenceRevealed] = useState(false);
  const [loopPlacementSpeech, setLoopPlacementSpeech] = useState(false);
  const [lastRecorded, setLastRecorded] = useState<{ senseId: string; ability: AbilityKind } | null>(
    null
  );

  // Shadowing local folder/audio state
  const [shadowPlanId, setShadowPlanId] = useState<string>("");
  const [localAudioUrl, setLocalAudioUrl] = useState<string | null>(null);
  const [localAudioName, setLocalAudioName] = useState<string>("");

  useEffect(() => {
    return () => stopAllAudio();
  }, []);

  const kind: PracticeKind =
    subTab === "shadowing" ? "review" : subTab;

  const scopedSenses = useMemo(() => {
    const active = state.senses.filter((s) => !s.archived);
    if (!state.active_plan_id) return active;
    return active.filter((s) => s.plan_ids.includes(state.active_plan_id!));
  }, [state.senses, state.active_plan_id]);

  const candidateQueue = useMemo(() => {
    if (kind === "review") {
      const due = scopedSenses.filter(
        (s) =>
          s.book === "studying" ||
          s.abilities.read.needs_review ||
          s.abilities.listen.needs_review ||
          !s.abilities.listen.verified
      );
      return due.length > 0 ? due : scopedSenses;
    }
    if (kind === "learn") {
      const fresh = scopedSenses.filter((s) => s.book === "learning" || !isSenseGloballyMastered(s));
      return fresh.length > 0 ? fresh : scopedSenses;
    }
    return scopedSenses;
  }, [scopedSenses, kind]);

  const playablePlans = useMemo(
    () => state.plans.filter((p) => p.has_original_audio && p.segments.length > 0),
    [state.plans]
  );

  useEffect(() => {
    if (!shadowPlanId && playablePlans[0]) {
      setShadowPlanId(playablePlans[0].id);
    }
  }, [playablePlans, shadowPlanId]);

  const currentSense = activeQueue ? activeQueue[currentIdx] : null;
  const currentOptions = useMemo(() => {
    if (!currentSense) return [];
    return buildFourOptions(currentSense, state.senses.filter((s) => !s.archived));
  }, [currentSense, state.senses]);

  const resetQuestionState = () => {
    playRequest.current += 1;
    stopAllAudio();
    setCardRevealed(false);
    setPickedOption(null);
    setSpellInput("");
    setSpellSubmitted(null);
    setListenSource(null);
    setListenPlayError(null);
    setSentenceRevealed(false);
  };

  const playRequest = useRef(0);
  const triggerAudioForSense = async (sense: LearningSense) => {
    const request = ++playRequest.current;
    const res = await playAudioOrSpeech({
      text: sense.example_en || sense.lemma,
      settings: state.settings,
    });
    if (request !== playRequest.current) return;
    if (res.ok) {
      setListenSource(res.source);
      setListenPlayError(null);
    } else {
      setListenSource(null);
      setListenPlayError(res.message || "播放失败，无法提交盲听验证。");
    }
  };

  useEffect(() => {
    if (!currentSense) return;
    if (
      selectedMode === "verify_listen" ||
      selectedMode === "listen" ||
      (state.settings.auto_speak && kind !== "review")
    ) {
      void triggerAudioForSense(currentSense);
    }
  }, [currentIdx, activeQueue, selectedMode]);

  const startNewSession = (resumeFrom?: { senseIds: string[]; index: number; correct: number; mode: PracticeMode }) => {
    let queue: LearningSense[];
    let modeToUse = kind === "placement" ? "quiz" : selectedMode;
    if (resumeFrom) {
      modeToUse = resumeFrom.mode;
      setSelectedMode(modeToUse);
      queue = resumeFrom.senseIds
        .map((id) => state.senses.find((s) => s.id === id))
        .filter((s): s is LearningSense => Boolean(s));
    } else {
      queue = candidateQueue.slice(0, Math.max(1, sessionSize));
    }
    if (queue.length === 0) {
      showToast("当前范围暂无可练习的词义，请先切换计划或导入素材。");
      return;
    }
    resetQuestionState();
    setFinishedReport(null);
    setLastRecorded(null);
    setActiveQueue(queue);
    setCurrentIdx(resumeFrom ? Math.min(resumeFrom.index, queue.length - 1) : 0);
    setCorrectCount(resumeFrom ? resumeFrom.correct : 0);
    saveIncompleteSession({
      kind,
      mode: modeToUse,
      plan_id: state.active_plan_id,
      sense_ids: queue.map((s) => s.id),
      current_index: resumeFrom ? resumeFrom.index : 0,
      correct_count: resumeFrom ? resumeFrom.correct : 0,
      updated_at: new Date().toISOString(),
    });
  };

  const completeOrAdvance = (wasCorrect: boolean) => {
    if (!activeQueue) return;
    if (kind === "placement" && !wasCorrect && currentSense &&
        scopedSenses.some(s => s.id === currentSense.id && s.book === "learning")) {
      moveSenseBook(currentSense.id, "studying", false);
    }
    const nextCorrect = correctCount + (wasCorrect ? 1 : 0);
    setCorrectCount(nextCorrect);
    if (currentIdx + 1 >= activeQueue.length) {
      const planTitle =
        state.plans.find((p) => p.id === state.active_plan_id)?.title || "全部计划";
      if (kind === "placement") {
        recordPlacementResult(planTitle, activeQueue.length, nextCorrect);
      }
      clearIncompleteSession(kind);
      setActiveQueue(null);
      setFinishedReport({ total: activeQueue.length, correct: nextCorrect });
      stopAllAudio();
    } else {
      const nextIdx = currentIdx + 1;
      setCurrentIdx(nextIdx);
      resetQuestionState();
      saveIncompleteSession({
        kind,
        mode: kind === "placement" ? "quiz" : selectedMode,
        plan_id: state.active_plan_id,
        sense_ids: activeQueue.map((s) => s.id),
        current_index: nextIdx,
        correct_count: nextCorrect,
        updated_at: new Date().toISOString(),
      });
    }
  };

  const submitOptionAnswer = (choice: string) => {
    if (!currentSense || pickedOption !== null) return;
    if (kind === "placement") {
      setPickedOption(choice);
      return;
    }
    const isListenMode = selectedMode === "verify_listen" || selectedMode === "listen";
    if (isListenMode && !listenSource) {
      showToast("盲听验证必须先成功播音，请先点击上方播放按钮。");
      return;
    }

    setPickedOption(choice);
    const isRight = choice === currentSense.gloss_zh;
    const ability: AbilityKind = isListenMode ? "listen" : "read";
    // 红线：盲听揭句后答对记 assisted，而非 pass！
    const outcome = isRight
      ? selectedMode === "verify_listen" && sentenceRevealed
        ? "assisted"
        : "pass"
      : "fail";

    const res = recordAttempt({
      sense_id: currentSense.id,
      ability,
      outcome,
      audio_source: isListenMode ? listenSource : null,
      revealed_text: isListenMode && sentenceRevealed,
    });
    if (res.ok) {
      setLastRecorded({ senseId: currentSense.id, ability });
    }
  };

  const submitSpellAnswer = () => {
    if (!currentSense || spellSubmitted !== null) return;
    const normalized = spellInput.trim().toLowerCase();
    const isRight = normalized === currentSense.lemma.toLowerCase();
    setSpellSubmitted(isRight);
    const res = recordAttempt({
      sense_id: currentSense.id,
      ability: "read",
      outcome: isRight ? "pass" : "fail",
    });
    if (res.ok) {
      setLastRecorded({ senseId: currentSense.id, ability: "read" });
    }
  };

  const submitCardRating = (outcome: "fail" | "assisted" | "pass") => {
    if (!currentSense) return;
    const res = recordAttempt({
      sense_id: currentSense.id,
      ability: "read",
      outcome,
    });
    if (res.ok) {
      setLastRecorded({ senseId: currentSense.id, ability: "read" });
    }
    completeOrAdvance(outcome === "pass");
  };

  const handleUndo = () => {
    if (kind === "placement") {
      setPickedOption(null);
      return;
    }
    if (!lastRecorded) return;
    const res = undoLastAttempt(lastRecorded.senseId, lastRecorded.ability);
    showToast(res.message);
    if (res.ok) {
      setLastRecorded(null);
      setPickedOption(null);
      setSpellSubmitted(null);
    }
  };

  const incomplete = state.incomplete_sessions[kind];

  return (
    <>
      <div className="subtabs" role="tablist">
        {[
          { id: "review" as PracticeSubTab, label: "今日复习" },
          { id: "learn" as PracticeSubTab, label: "学习新词" },
          { id: "placement" as PracticeSubTab, label: "摸底测试" },
          { id: "shadowing" as PracticeSubTab, label: "跟读训练" },
        ].map((tab) => (
          <button
            key={tab.id}
            type="button"
            className={`subtab ${subTab === tab.id ? "active" : ""}`}
            onClick={() => {
              stopAllAudio();
              setActiveQueue(null);
              setFinishedReport(null);
              onSubTabChange(tab.id);
            }}
          >
            {tab.label}
          </button>
        ))}
      </div>

      {subTab === "shadowing" ? (
        <>
          <section className="card">
            <div>
              <h2 className="section-title">逐句原声跟读</h2>
              <p className="muted" style={{ marginTop: 4 }}>
                支持逐句播放、单句循环与倍速跟读。跟读专注口腔与听觉熟悉，不自动计入盲听或独立说出验证。
              </p>
            </div>

            <div className="field-group">
              <label className="field-label">选择跟读材料</label>
              <select
                className="select"
                value={shadowPlanId}
                onChange={(e) => setShadowPlanId(e.target.value)}
              >
                {playablePlans.map((p) => (
                  <option key={p.id} value={p.id}>
                    {p.title}
                  </option>
                ))}
              </select>
            </div>

            <div className="field-group">
              <label className="field-label">或打开本地 MP3 / 音频文件直接跟读</label>
              <input
                type="file"
                className="input"
                accept="audio/*"
                onChange={(e) => {
                  const file = e.target.files?.[0];
                  if (!file) return;
                  setLocalAudioUrl(URL.createObjectURL(file));
                  setLocalAudioName(file.name);
                }}
              />
              {localAudioUrl ? (
                <div className="card-subtle" style={{ marginTop: 6 }}>
                  <div style={{ fontWeight: 600, marginBottom: 6 }}>
                    <FileAudio size={14} style={{ verticalAlign: "-2px" }} /> {localAudioName}
                  </div>
                  <audio controls src={localAudioUrl} style={{ width: "100%" }} />
                </div>
              ) : null}
            </div>
          </section>

          {shadowPlanId ? (
            <ReaderView planId={shadowPlanId} embedded />
          ) : (
            <section className="card">
              <h3 className="section-title">当前还没有可跟读的原声材料</h3>
              <p className="muted">导入 MP4 演讲或 MP3 对话后，这里会自动加载逐句原声与中英对照。</p>
              <button type="button" className="btn btn-primary" onClick={onGoImport}>
                去导入 MP4 / MP3
              </button>
            </section>
          )}
        </>
      ) : activeQueue && currentSense ? (
        /* 正在答题的专注练习视图 */
        <section className="card">
          <div className="card-header">
            <span className="badge badge-primary">
              第 {currentIdx + 1} / {activeQueue.length} 题
            </span>
            <div style={{ display: "flex", gap: 6 }}>
              {(kind === "placement" ? pickedOption !== null : lastRecorded !== null) ? (
                <button type="button" className="btn btn-sm" onClick={handleUndo}>
                  <Undo2 size={13} /> {kind === "placement" ? "撤销本题" : "撤销上题"}
                </button>
              ) : null}
              <button
                type="button"
                className="btn btn-sm"
                onClick={() => {
                  stopAllAudio();
                  setActiveQueue(null);
                }}
              >
                <X size={13} /> 暂退
              </button>
            </div>
          </div>

          <div className="progress-bar-track">
            <div
              className="progress-bar-fill"
              style={{ width: `${Math.round(((currentIdx + 1) / activeQueue.length) * 100)}%` }}
            />
          </div>

          {/* 盲听验证专项视图（严格遵守红线） */}
          {selectedMode === "verify_listen" && kind !== "placement" ? (
            <>
              <div className="card-subtle" style={{ textAlign: "center", padding: "20px 14px" }}>
                <div style={{ marginBottom: 8 }}>
                  <span className="badge badge-blue">
                    {listenSource
                      ? `实际音源：${listenSource === "original" ? "原声" : "合成音 (TTS)"}`
                      : "等待播音"}
                  </span>
                </div>
                <button
                  type="button"
                  className="btn btn-primary"
                  onClick={() => void triggerAudioForSense(currentSense)}
                >
                  <Volume2 size={16} /> 播放原句声音
                </button>
                {listenPlayError ? (
                  <p style={{ color: "var(--rose)", fontSize: 12.5, marginTop: 8 }}>
                    {listenPlayError}
                  </p>
                ) : null}

                {sentenceRevealed ? (
                  <div style={{ marginTop: 12, textAlign: "left" }}>
                    <div style={{ fontWeight: 700, fontSize: 16 }}>
                      {currentSense.lemma}{" "}
                      <span className="word-phonetic">{currentSense.phonetic}</span>
                    </div>
                    <p style={{ margin: "4px 0 0", fontSize: 13.5 }}>{currentSense.example_en}</p>
                    <span className="badge badge-amber" style={{ marginTop: 6 }}>
                      已揭句 · 本题答对将记为 assisted（需提示）
                    </span>
                  </div>
                ) : (
                  <div style={{ marginTop: 10 }}>
                    <button
                      type="button"
                      className="btn btn-sm"
                      onClick={() => setSentenceRevealed(true)}
                    >
                      <Eye size={13} /> 听不清？显示原句
                    </button>
                  </div>
                )}
              </div>

              <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
                {currentOptions.map((opt, i) => {
                  const isPicked = pickedOption === opt;
                  const isCorrect = opt === currentSense.gloss_zh;
                  const cls =
                    pickedOption !== null
                      ? isCorrect
                        ? "correct"
                        : isPicked
                        ? "wrong"
                        : ""
                      : "";
                  return (
                    <button
                      key={opt}
                      type="button"
                      className={`option-btn ${cls}`}
                      disabled={pickedOption !== null || !listenSource}
                      onClick={() => submitOptionAnswer(opt)}
                    >
                      <span className="option-key">{i + 1}</span>
                      <span>{opt}</span>
                    </button>
                  );
                })}
              </div>
            </>
          ) : selectedMode === "card" && kind !== "placement" ? (
            /* 单词卡片自评 */
            <>
              <div className="card-subtle" style={{ textAlign: "center", padding: "24px 16px" }}>
                <div style={{ fontSize: 26, fontWeight: 800, letterSpacing: "-0.02em" }}>
                  {currentSense.lemma}
                </div>
                <div className="word-phonetic" style={{ marginTop: 4 }}>
                  {currentSense.phonetic} · {currentSense.pos}.
                </div>
                <div style={{ marginTop: 12 }}>
                  <button
                    type="button"
                    className="btn btn-sm btn-soft"
                    onClick={() => void triggerAudioForSense(currentSense)}
                  >
                    <Volume2 size={14} /> 朗读例句
                  </button>
                </div>
                {cardRevealed ? (
                  <div style={{ marginTop: 14, textAlign: "left" }}>
                    <div className="divider" style={{ marginBottom: 12 }} />
                    <div style={{ fontSize: 16, fontWeight: 700, color: "var(--primary)" }}>
                      {currentSense.gloss_zh}
                    </div>
                    <p style={{ margin: "6px 0 2px", fontSize: 13.5 }}>{currentSense.example_en}</p>
                    <p className="muted">{currentSense.example_zh}</p>
                    <div style={{ marginTop: 8 }}>
                      <AbilityBadges sense={currentSense} />
                    </div>
                  </div>
                ) : null}
              </div>

              {!cardRevealed ? (
                <button
                  type="button"
                  className="btn btn-primary btn-full"
                  onClick={() => setCardRevealed(true)}
                >
                  显示释义与例句
                </button>
              ) : (
                <div className="btn-row">
                  <button
                    type="button"
                    className="btn btn-danger"
                    style={{ flex: 1 }}
                    onClick={() => submitCardRating("fail")}
                  >
                    重来
                  </button>
                  <button
                    type="button"
                    className="btn"
                    style={{ flex: 1 }}
                    onClick={() => submitCardRating("assisted")}
                  >
                    模糊
                  </button>
                  <button
                    type="button"
                    className="btn btn-primary"
                    style={{ flex: 1 }}
                    onClick={() => submitCardRating("pass")}
                  >
                    熟练通过
                  </button>
                </div>
              )}
            </>
          ) : (selectedMode === "spell" || selectedMode === "cloze") && kind !== "placement" ? (
            /* 拼写默写 / 语境填空 */
            <>
              <div className="card-subtle">
                <div className="badge badge-primary" style={{ marginBottom: 8 }}>
                  {selectedMode === "cloze" ? "语境填空" : "拼写默写"}
                </div>
                <div style={{ fontSize: 16, fontWeight: 700, marginBottom: 6 }}>
                  {currentSense.pos}. {currentSense.gloss_zh}
                </div>
                <div className="word-phonetic" style={{ marginBottom: 8 }}>
                  {currentSense.phonetic}
                </div>
                {selectedMode === "cloze" ? (
                  <p style={{ margin: 0, fontSize: 14.5 }}>
                    {currentSense.example_en.replace(
                      new RegExp(currentSense.lemma, "ig"),
                      "______"
                    )}
                  </p>
                ) : (
                  <p className="muted">{currentSense.usage_en}</p>
                )}
              </div>

              <input
                className="input"
                placeholder="输入英文拼写..."
                value={spellInput}
                disabled={spellSubmitted !== null}
                onChange={(e) => setSpellInput(e.target.value)}
                onKeyDown={(e) => {
                  if (e.key === "Enter" && spellSubmitted === null) submitSpellAnswer();
                }}
              />

              {spellSubmitted === null ? (
                <button
                  type="button"
                  className="btn btn-primary btn-full"
                  onClick={submitSpellAnswer}
                >
                  提交检查
                </button>
              ) : (
                <div
                  className={spellSubmitted ? "banner-info" : "banner-warn"}
                  style={{ justifyContent: "space-between", alignItems: "center" }}
                >
                  <span>
                    {spellSubmitted
                      ? `拼写正确：${currentSense.lemma}`
                      : `正确答案：${currentSense.lemma}（你输入的是「${spellInput || "空"}」）`}
                  </span>
                </div>
              )}
            </>
          ) : (
            /* 四选一 / 看拼写验证 / 听音选义 / 摸底测试 */
            <>
              <div className="card-subtle">
                <div className="card-header" style={{ marginBottom: 6 }}>
                  <div>
                    <span style={{ fontSize: 22, fontWeight: 800 }}>
                      {selectedMode === "listen" && pickedOption === null
                        ? "听发音选释义"
                        : currentSense.lemma}
                    </span>{" "}
                    <span className="word-phonetic">
                      {selectedMode === "listen" && pickedOption === null
                        ? ""
                        : currentSense.phonetic}
                    </span>
                  </div>
                  <div style={{ display: "flex", gap: 6 }}>
                    <button
                      type="button"
                      className="btn btn-sm btn-soft"
                      onClick={() => void triggerAudioForSense(currentSense)}
                    >
                      <Volume2 size={14} /> 朗读
                    </button>
                    {kind === "placement" ? (
                      <button
                        type="button"
                        className={`btn btn-sm ${loopPlacementSpeech ? "btn-primary" : ""}`}
                        onClick={() => {
                          setLoopPlacementSpeech((v) => !v);
                          void triggerAudioForSense(currentSense);
                        }}
                      >
                        <Repeat size={13} /> 循环
                      </button>
                    ) : null}
                  </div>
                </div>
                {selectedMode !== "listen" ? (
                  <p style={{ margin: "4px 0 0", fontSize: 14, lineHeight: 1.55 }}>
                    {currentSense.example_en}
                  </p>
                ) : null}
              </div>

              <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
                {currentOptions.map((opt, i) => {
                  const isPicked = pickedOption === opt;
                  const isCorrect = opt === currentSense.gloss_zh;
                  const cls =
                    pickedOption !== null
                      ? isCorrect
                        ? "correct"
                        : isPicked
                        ? "wrong"
                        : ""
                      : "";
                  return (
                    <button
                      key={opt}
                      type="button"
                      className={`option-btn ${cls}`}
                      disabled={pickedOption !== null || (selectedMode === "listen" && !listenSource)}
                      onClick={() => submitOptionAnswer(opt)}
                    >
                      <span className="option-key">{i + 1}</span>
                      <span>{opt}</span>
                    </button>
                  );
                })}
              </div>
            </>
          )}

          {/* 作答后的统一操作栏（含摸底/作答后手动归入在学本或熟词本） */}
          {pickedOption !== null || spellSubmitted !== null ? (
            <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
              <div className="btn-row">
                <button
                  type="button"
                  className="btn btn-sm"
                  style={{ flex: 1 }}
                  onClick={() => {
                    moveSenseBook(currentSense.id, "studying", false);
                    showToast("已归入在学本。");
                  }}
                >
                  归入在学本
                </button>
                <button
                  type="button"
                  className="btn btn-sm"
                  style={{ flex: 1 }}
                  onClick={() => {
                    moveSenseBook(currentSense.id, "mastered", true);
                    showToast("已归入总熟词本（自认）。");
                  }}
                >
                  归入熟词本
                </button>
              </div>
              <button
                type="button"
                className="btn btn-primary btn-full"
                onClick={() =>
                  completeOrAdvance(
                    pickedOption !== null
                      ? pickedOption === currentSense.gloss_zh
                      : Boolean(spellSubmitted)
                  )
                }
              >
                {currentIdx + 1 >= activeQueue.length ? "查看本次总结" : "下一题"}
              </button>
            </div>
          ) : null}
        </section>
      ) : finishedReport ? (
        /* 本轮完成总结 */
        <section className="card" style={{ textAlign: "center", padding: "24px 18px" }}>
          <h2 style={{ margin: 0, fontSize: 19 }}>本轮练习完成</h2>
          <p className="muted">{kind === "placement" ? "已保存本轮摸底结果。" : "能力账本与 FSRS 下次复习时间已更新。"}</p>
          <div className="metrics-grid-3" style={{ marginTop: 8 }}>
            <div className="metric-box">
              <span className="metric-val">{finishedReport.total}</span>
              <span className="metric-lbl">总题数</span>
            </div>
            <div className="metric-box">
              <span className="metric-val" style={{ color: "var(--emerald)" }}>
                {finishedReport.correct}
              </span>
              <span className="metric-lbl">{kind === "placement" ? "答对" : "无提示通过"}</span>
            </div>
            <div className="metric-box">
              <span className="metric-val" style={{ color: "var(--primary)" }}>
                {finishedReport.total > 0
                  ? `${Math.round((finishedReport.correct / finishedReport.total) * 100)}%`
                  : "0%"}
              </span>
              <span className="metric-lbl">正确率</span>
            </div>
          </div>
          <div className="btn-row" style={{ marginTop: 8 }}>
            <button
              type="button"
              className="btn btn-primary"
              style={{ flex: 1 }}
              onClick={() => startNewSession()}
            >
              <RotateCcw size={15} /> 再练一组
            </button>
            <button
              type="button"
              className="btn"
              style={{ flex: 1 }}
              onClick={() => setFinishedReport(null)}
            >
              返回配置
            </button>
          </div>
        </section>
      ) : (
        /* 练习准备页 */
        <>
          {incomplete ? (
            <div className="banner-info" style={{ justifyContent: "space-between", alignItems: "center" }}>
              <span>
                有未完成会话（进度 {incomplete.current_index + 1}/{incomplete.sense_ids.length}）
              </span>
              <div style={{ display: "flex", gap: 6 }}>
                <button
                  type="button"
                  className="btn btn-primary btn-sm"
                  onClick={() =>
                    startNewSession({
                      senseIds: incomplete.sense_ids,
                      index: incomplete.current_index,
                      correct: incomplete.correct_count,
                      mode: incomplete.mode,
                    })
                  }
                >
                  继续
                </button>
                <button
                  type="button"
                  className="btn btn-sm"
                  onClick={() => clearIncompleteSession(kind)}
                >
                  放弃
                </button>
              </div>
            </div>
          ) : null}

          <section className="card">
            <div className="field-group">
              <label className="field-label">当前练习范围（与生词本、在学本联动）</label>
              <select
                className="select"
                value={state.active_plan_id ?? ""}
                onChange={(e) => setActivePlan(e.target.value || null)}
              >
                <option value="">全部学习计划（全局范围）</option>
                {state.plans.map((p) => (
                  <option key={p.id} value={p.id}>
                    {p.title}
                  </option>
                ))}
              </select>
            </div>

            <div className="card-header">
              <span className="muted">
                当前可用词义：<strong>{candidateQueue.length}</strong> 条
              </span>
              <div style={{ display: "flex", alignItems: "center", gap: 6 }}>
                <span className="hint">每轮题量</span>
                <select
                  className="select"
                  style={{ width: 76, padding: "5px 8px" }}
                  value={sessionSize}
                  onChange={(e) => setSessionSize(Number(e.target.value))}
                >
                  {[5, 8, 12, 20].map((n) => (
                    <option key={n} value={n}>
                      {n} 题
                    </option>
                  ))}
                </select>
              </div>
            </div>

            {kind === "placement" ? (
              <div className="banner-info">
                <span>
                  摸底测试会结合原句展示用法，支持循环朗读；作答后可随时把词归入在学本或熟词本。
                </span>
              </div>
            ) : (
              <>
                <div className="field-label">选择练习方式（与 Windows 7 种模式一致）</div>
                <div className="tile-grid">
                  {MODE_SPECS.map((spec) => (
                    <button
                      key={spec.mode}
                      type="button"
                      className={`mode-tile ${selectedMode === spec.mode ? "selected" : ""}`}
                      onClick={() => setSelectedMode(spec.mode)}
                    >
                      <div
                        className="mode-tile-icon"
                        style={{ background: spec.bg, color: spec.tone }}
                      >
                        {spec.icon}
                      </div>
                      <div className="mode-tile-title">{spec.title}</div>
                      <div className="mode-tile-desc">{spec.desc}</div>
                    </button>
                  ))}
                </div>
              </>
            )}

            <button
              type="button"
              className="btn btn-primary btn-full"
              onClick={() => startNewSession()}
            >
              <Play size={16} /> 开始{kind === "review" ? "今日复习" : kind === "learn" ? "学习新词" : "摸底测试"}
            </button>
          </section>
        </>
      )}
    </>
  );
};
