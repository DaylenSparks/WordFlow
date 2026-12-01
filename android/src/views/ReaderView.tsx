import React, { useEffect, useMemo, useState } from "react";
import {
  ArrowLeft,
  CheckCircle2,
  Pause,
  Play,
  Repeat,
  Send,
  SkipBack,
  SkipForward,
  Volume2,
} from "lucide-react";
import { AbilityBadges, BottomSheet } from "../components/UiPrimitives";
import { playAudioOrSpeech, stopAllAudio } from "../lib/audio";
import { isSenseGloballyMastered, useWordFlow } from "../lib/store";
import type { LearningSense, UsageOccurrence } from "../types/wordflow";

interface ReaderViewProps {
  planId: string;
  embedded?: boolean;
  onBack?: () => void;
}

interface ClickedToken {
  surface: string;
  lemma: string;
  segmentId: string;
  occurrence?: UsageOccurrence;
  sense?: LearningSense;
}

export const ReaderView: React.FC<ReaderViewProps> = ({ planId, embedded = false, onBack }) => {
  const {
    state,
    editSenseInPlace,
    moveSenseBook,
    confirmOccurrence,
    addPassageNote,
    showToast,
  } = useWordFlow();

  const plan = state.plans.find((p) => p.id === planId);
  const [mode, setMode] = useState<"play" | "lookup">("play");
  const [bilingual, setBilingual] = useState(true);
  const [showMarks, setShowMarks] = useState(true);
  const [activeIndex, setActiveIndex] = useState(0);
  const [isPlaying, setIsPlaying] = useState(false);
  const [loopOne, setLoopOne] = useState(false);
  const [speed, setSpeed] = useState<number>(1.0);
  const [selectedToken, setSelectedToken] = useState<ClickedToken | null>(null);
  const [editGloss, setEditGloss] = useState("");
  const [editUsage, setEditUsage] = useState("");
  const [editPos, setEditPos] = useState("n");

  useEffect(() => {
    return () => stopAllAudio();
  }, []);

  const planOccurrences = useMemo(
    () => state.occurrences.filter((o) => o.plan_id === planId),
    [state.occurrences, planId]
  );

  const senseMap = useMemo(() => {
    const map = new Map<string, LearningSense>();
    for (const s of state.senses) {
      map.set(s.id, s);
    }
    return map;
  }, [state.senses]);

  if (!plan) {
    return (
      <div className="card">
        <p className="muted">未找到该学习计划。</p>
      </div>
    );
  }

  const playSegment = async (idx: number) => {
    const seg = plan.segments[idx];
    if (!seg) return;
    setActiveIndex(idx);
    setIsPlaying(true);
    const res = await playAudioOrSpeech({
      text: seg.text_en,
      settings: state.settings,
      audioUrl: seg.audio_url,
      speedMultiplier: speed,
    });
    if (!res.ok) {
      setIsPlaying(false);
      showToast(res.message || "播放失败。");
    } else {
      window.setTimeout(() => {
        setIsPlaying(false);
        if (loopOne) {
          void playSegment(idx);
        }
      }, Math.max(1200, Math.round((seg.duration_sec || 2.5) * (1000 / speed))));
    }
  };

  const openTokenDrawer = (segmentId: string, surface: string, charStart: number) => {
    const lemma = surface.toLowerCase();
    const occ =
      planOccurrences.find(
        (o) => o.segment_id === segmentId && o.char_start === charStart
      ) ||
      planOccurrences.find((o) => o.segment_id === segmentId && o.lemma === lemma);

    const sense =
      (occ?.sense_id ? senseMap.get(occ.sense_id) : undefined) ||
      state.senses.find((s) => !s.archived && s.lemma === lemma);

    setSelectedToken({ surface, lemma, segmentId, occurrence: occ, sense });
    setEditGloss(sense?.gloss_zh || occ?.candidate_gloss_zh || "");
    setEditUsage(sense?.usage_en || "");
    setEditPos(sense?.pos || occ?.candidate_pos || "n");
  };

  const renderSentenceTokens = (segmentId: string, text: string) => {
    const parts: React.ReactNode[] = [];
    const regex = /[A-Za-z][A-Za-z'-]*/g;
    let last = 0;
    let match: RegExpExecArray | null;

    while ((match = regex.exec(text)) !== null) {
      if (match.index > last) {
        parts.push(<React.Fragment key={`t-${last}`}>{text.slice(last, match.index)}</React.Fragment>);
      }
      const surface = match[0];
      const start = match.index;
      const lemma = surface.toLowerCase();
      const occ = planOccurrences.find(
        (o) => o.segment_id === segmentId && o.char_start === start
      );
      const sense = occ?.sense_id
        ? senseMap.get(occ.sense_id)
        : state.senses.find((s) => !s.archived && s.lemma === lemma);

      let markClass = "";
      if (showMarks) {
        if (occ?.status === "needs_confirmation") {
          markClass = "mark-pending";
        } else if (sense) {
          if (isSenseGloballyMastered(sense)) markClass = "mark-mastered";
          else if (sense.book === "studying") markClass = "mark-studying";
          else markClass = "mark-learning";
        }
      }

      parts.push(
        <button
          key={`w-${start}`}
          type="button"
          className={`token-chip ${markClass}`}
          onClick={(e) => {
            if (mode === "lookup") {
              e.stopPropagation();
              openTokenDrawer(segmentId, surface, start);
            }
          }}
        >
          {surface}
        </button>
      );
      last = start + surface.length;
    }
    if (last < text.length) {
      parts.push(<React.Fragment key="tail">{text.slice(last)}</React.Fragment>);
    }
    return parts;
  };

  const activeSeg = plan.segments[activeIndex] || plan.segments[0];

  return (
    <>
      <section className="card">
        {!embedded ? (
          <div className="card-header">
            <button type="button" className="btn btn-sm" onClick={onBack}>
              <ArrowLeft size={14} /> 返回计划
            </button>
            <span className="badge badge-neutral">
              {plan.has_original_audio ? "原声切片就绪" : "本机 TTS 朗读"}
            </span>
          </div>
        ) : null}

        <h2 style={{ margin: 0, fontSize: 16.5 }}>{plan.title}</h2>

        <div className="btn-row">
          <button
            type="button"
            className={`btn btn-sm ${mode === "play" ? "btn-primary" : ""}`}
            style={{ flex: 1 }}
            onClick={() => setMode("play")}
          >
            点句播放
          </button>
          <button
            type="button"
            className={`btn btn-sm ${mode === "lookup" ? "btn-primary" : ""}`}
            style={{ flex: 1 }}
            onClick={() => setMode("lookup")}
          >
            点词查义
          </button>
          <button
            type="button"
            className={`btn btn-sm ${bilingual ? "btn-soft" : ""}`}
            onClick={() => setBilingual((v) => !v)}
          >
            中英对照
          </button>
          <button
            type="button"
            className={`btn btn-sm ${showMarks ? "btn-soft" : ""}`}
            onClick={() => setShowMarks((v) => !v)}
          >
            状态标记
          </button>
        </div>

        <p className="hint">
          {mode === "play"
            ? "当前为「点句播放」模式：轻触任意句子即播原声/朗读。"
            : "当前为「点词查义」模式：点击任意英文词查看该出现位置对应的精确义项（支持同句多义区分）。"}
        </p>
      </section>

      <div style={{ display: "flex", flexDirection: "column", gap: 10 }}>
        {plan.segments.map((seg, idx) => (
          <article
            key={seg.id}
            className={`sentence-card ${activeIndex === idx ? "playing" : ""}`}
            onClick={() => {
              if (mode === "play") {
                void playSegment(idx);
              } else {
                setActiveIndex(idx);
              }
            }}
          >
            <div className="card-header">
              <span className="badge badge-neutral">#{idx + 1}</span>
              <div style={{ display: "flex", gap: 6 }}>
                <button
                  type="button"
                  className="btn btn-sm"
                  onClick={(e) => {
                    e.stopPropagation();
                    void playSegment(idx);
                  }}
                >
                  <Volume2 size={13} /> 播句
                </button>
                <button
                  type="button"
                  className="btn btn-sm"
                  onClick={(e) => {
                    e.stopPropagation();
                    addPassageNote(plan.title, seg.text_en);
                  }}
                >
                  <Send size={13} /> 发给助教
                </button>
              </div>
            </div>
            <div className="sentence-en">{renderSentenceTokens(seg.id, seg.text_en)}</div>
            {bilingual ? <div className="sentence-zh">{seg.text_zh}</div> : null}
          </article>
        ))}
      </div>

      <p className="hint" style={{ padding: "0 4px" }}>
        颜色图例：琥珀=生词学习中 · 蓝色=在学复习中 · 绿色=已掌握 · 紫色=待确认词义
      </p>

      {/* 底部浮动播放器 */}
      {activeSeg ? (
        <div className="audio-bar">
          <button
            type="button"
            className="icon-btn"
            aria-label="上一句"
            onClick={() => void playSegment(Math.max(0, activeIndex - 1))}
          >
            <SkipBack size={16} />
          </button>
          <button
            type="button"
            className="btn btn-primary btn-sm"
            style={{ minWidth: 88 }}
            onClick={() => {
              if (isPlaying) {
                stopAllAudio();
                setIsPlaying(false);
              } else {
                void playSegment(activeIndex);
              }
            }}
          >
            {isPlaying ? <Pause size={15} /> : <Play size={15} />}
            {isPlaying ? "暂停" : `播 #${activeIndex + 1}`}
          </button>
          <button
            type="button"
            className="icon-btn"
            aria-label="下一句"
            onClick={() =>
              void playSegment(Math.min(plan.segments.length - 1, activeIndex + 1))
            }
          >
            <SkipForward size={16} />
          </button>
          <button
            type="button"
            className={`btn btn-sm ${loopOne ? "btn-soft" : ""}`}
            onClick={() => setLoopOne((v) => !v)}
          >
            <Repeat size={13} /> 单句循环
          </button>
          <button
            type="button"
            className="btn btn-sm"
            onClick={() => setSpeed((s) => (s === 1 ? 1.25 : s === 1.25 ? 0.75 : 1))}
          >
            {speed}x
          </button>
        </div>
      ) : null}

      {/* 点词查义 / 词义确认 / 原地编辑抽屉 */}
      <BottomSheet
        open={Boolean(selectedToken)}
        title={selectedToken ? `${selectedToken.surface} · 词义详情` : ""}
        onClose={() => setSelectedToken(null)}
      >
        {selectedToken ? (
          <>
            <div className="card-header">
              <div>
                <span className="word-lemma">{selectedToken.lemma}</span>{" "}
                <span className="word-phonetic">
                  {selectedToken.sense?.phonetic || `/${selectedToken.lemma}/`}
                </span>
              </div>
              <button
                type="button"
                className="btn btn-sm btn-soft"
                onClick={() =>
                  void playAudioOrSpeech({
                    text: selectedToken.lemma,
                    settings: state.settings,
                  })
                }
              >
                <Volume2 size={14} /> 朗读
              </button>
            </div>

            {selectedToken.sense ? (
              <>
                <AbilityBadges sense={selectedToken.sense} />
                <div className="hint">
                  义项 ID：<code>{selectedToken.sense.id}</code>（编辑释义原地更新，不丢失能力记录）
                </div>
              </>
            ) : selectedToken.occurrence?.status === "needs_confirmation" ? (
              <div className="banner-warn">
                <span>该出现位置尚未绑定词义，请确认释义后入库（新义项三项能力均从待验证开始）。</span>
              </div>
            ) : (
              <div className="banner-info">
                <span>当前词尚未建档，可点击下方保存到学习词义库。</span>
              </div>
            )}

            <div className="field-group">
              <label className="field-label">词性</label>
              <input
                className="input"
                value={editPos}
                onChange={(e) => setEditPos(e.target.value)}
              />
            </div>

            <div className="field-group">
              <label className="field-label">中文释义</label>
              <input
                className="input"
                value={editGloss}
                onChange={(e) => setEditGloss(e.target.value)}
              />
            </div>

            <div className="field-group">
              <label className="field-label">英文用法说明</label>
              <input
                className="input"
                value={editUsage}
                onChange={(e) => setEditUsage(e.target.value)}
                placeholder="例如：land alongside a river"
              />
            </div>

            {selectedToken.occurrence?.status === "needs_confirmation" ? (
              <button
                type="button"
                className="btn btn-primary btn-full"
                onClick={() => {
                  confirmOccurrence(selectedToken.occurrence!.id, {
                    pos: editPos,
                    gloss_zh: editGloss || "待补充释义",
                    usage_en: editUsage,
                  });
                  setSelectedToken(null);
                }}
              >
                <CheckCircle2 size={15} /> 确认词义并绑定出现位置
              </button>
            ) : selectedToken.sense ? (
              <>
                <button
                  type="button"
                  className="btn btn-primary btn-full"
                  onClick={() => {
                    editSenseInPlace(selectedToken.sense!.id, {
                      pos: editPos,
                      gloss_zh: editGloss,
                      usage_en: editUsage,
                    });
                    setSelectedToken(null);
                  }}
                >
                  原地保存释义
                </button>
                <div className="btn-row">
                  <button
                    type="button"
                    className="btn btn-sm"
                    style={{ flex: 1 }}
                    onClick={() => {
                      moveSenseBook(selectedToken.sense!.id, "learning", false);
                      showToast("已归入生词本。");
                    }}
                  >
                    移入生词本
                  </button>
                  <button
                    type="button"
                    className="btn btn-sm"
                    style={{ flex: 1 }}
                    onClick={() => {
                      moveSenseBook(selectedToken.sense!.id, "studying", false);
                      showToast("已归入在学本。");
                    }}
                  >
                    移入在学本
                  </button>
                  <button
                    type="button"
                    className="btn btn-sm btn-soft"
                    style={{ flex: 1 }}
                    onClick={() => {
                      moveSenseBook(selectedToken.sense!.id, "mastered", true);
                      showToast("已标记为自认熟词。");
                    }}
                  >
                    加入熟词本
                  </button>
                </div>
              </>
            ) : null}
          </>
        ) : null}
      </BottomSheet>
    </>
  );
};
