import React, { useMemo, useState } from "react";
import {
  Archive,
  BarChart3,
  CheckCircle2,
  Download,
  Globe,
  Search,
  Volume2,
} from "lucide-react";
import { AbilityBadges, BottomSheet } from "../components/UiPrimitives";
import { playAudioOrSpeech } from "../lib/audio";
import { isSenseGloballyMastered, useWordFlow } from "../lib/store";
import type { LearningSense, UsageOccurrence, VocabSubTab } from "../types/wordflow";

interface VocabViewProps {
  subTab: VocabSubTab;
  onSubTabChange: (tab: VocabSubTab) => void;
}

export const VocabView: React.FC<VocabViewProps> = ({ subTab, onSubTabChange }) => {
  const {
    state,
    setActivePlan,
    editSenseInPlace,
    moveSenseBook,
    archiveSenseOnly,
    confirmOccurrence,
    showToast,
  } = useWordFlow();

  const [query, setQuery] = useState("");
  const [planWordFilter, setPlanWordFilter] = useState<"all" | "pending" | "verified" | "learning">("all");
  const [editingSense, setEditingSense] = useState<LearningSense | null>(null);
  const [confirmingOcc, setConfirmingOcc] = useState<UsageOccurrence | null>(null);
  const [draftGloss, setDraftGloss] = useState("");
  const [draftUsage, setDraftUsage] = useState("");
  const [draftPos, setDraftPos] = useState("n");

  const activeSenses = useMemo(
    () => state.senses.filter((s) => !s.archived),
    [state.senses]
  );

  // 总熟词本固定全局范围（严守红线，不接入活动计划筛选）
  const globalMastered = useMemo(
    () => activeSenses.filter((s) => isSenseGloballyMastered(s)),
    [activeSenses]
  );

  const scopedSenses = useMemo(() => {
    if (!state.active_plan_id) return activeSenses;
    return activeSenses.filter((s) => s.plan_ids.includes(state.active_plan_id!));
  }, [activeSenses, state.active_plan_id]);

  const currentList = useMemo(() => {
    const q = query.trim().toLowerCase();
    let base: LearningSense[];
    if (subTab === "mastered") {
      base = globalMastered;
    } else if (subTab === "learning") {
      base = scopedSenses.filter((s) => s.book === "learning" && !isSenseGloballyMastered(s));
    } else if (subTab === "studying") {
      base = scopedSenses.filter((s) => s.book === "studying" && !isSenseGloballyMastered(s));
    } else {
      base = scopedSenses;
    }
    if (!q) return base;
    return base.filter(
      (s) =>
        s.lemma.toLowerCase().includes(q) ||
        s.gloss_zh.toLowerCase().includes(q) ||
        s.usage_en.toLowerCase().includes(q)
    );
  }, [subTab, globalMastered, scopedSenses, query]);

  const planPendingOccurrences = useMemo(() => {
    const pid = state.active_plan_id || state.plans[0]?.id;
    return state.occurrences.filter(
      (o) => (!pid || o.plan_id === pid) && o.status === "needs_confirmation"
    );
  }, [state.occurrences, state.active_plan_id, state.plans]);

  const statsData = useMemo(() => {
    const totalAttempts = state.daily_stats.reduce((sum, d) => sum + d.attempts, 0);
    const totalCorrect = state.daily_stats.reduce((sum, d) => sum + d.correct, 0);
    const acc = totalAttempts > 0 ? Math.round((totalCorrect / totalAttempts) * 100) : 0;
    const maxDay = Math.max(1, ...state.daily_stats.map((d) => d.attempts));
    const wrongTop = [...scopedSenses]
      .filter((s) => s.wrong_count > 0)
      .sort((a, b) => b.wrong_count - a.wrong_count)
      .slice(0, 10);
    const readCount = scopedSenses.filter((s) => s.abilities.read.verified).length;
    const listenOrigCount = scopedSenses.filter(
      (s) => s.abilities.listen.verified && s.abilities.listen.last_audio_source === "original"
    ).length;
    const listenTtsCount = scopedSenses.filter(
      (s) => s.abilities.listen.verified && s.abilities.listen.last_audio_source === "tts"
    ).length;
    const speakCount = scopedSenses.filter((s) => s.abilities.speak.verified).length;
    return {
      totalAttempts,
      acc,
      maxDay,
      wrongTop,
      readCount,
      listenOrigCount,
      listenTtsCount,
      speakCount,
    };
  }, [state.daily_stats, scopedSenses]);

  const openEdit = (sense: LearningSense) => {
    setEditingSense(sense);
    setDraftGloss(sense.gloss_zh);
    setDraftUsage(sense.usage_en);
    setDraftPos(sense.pos);
  };

  const openConfirm = (occ: UsageOccurrence) => {
    setConfirmingOcc(occ);
    setDraftGloss(occ.candidate_gloss_zh || "");
    setDraftUsage("");
    setDraftPos(occ.candidate_pos || "n");
  };

  const exportCsv = () => {
    const rows = [
      ["lemma", "pos", "gloss_zh", "read_verified", "listen_source", "speak_independent"],
      ...currentList.map((s) => [
        s.lemma,
        s.pos,
        `"${s.gloss_zh.replace(/"/g, '""')}"`,
        s.abilities.read.verified ? "yes" : "no",
        s.abilities.listen.verified ? s.abilities.listen.last_audio_source || "yes" : "no",
        String(s.abilities.speak.independent_count),
      ]),
    ];
    const blob = new Blob([rows.map((r) => r.join(",")).join("\n")], {
      type: "text/csv;charset=utf-8",
    });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `wordflow-${subTab}.csv`;
    a.click();
    URL.revokeObjectURL(url);
    showToast(`已导出 ${currentList.length} 条词义为 CSV。`);
  };

  return (
    <>
      <div className="subtabs" role="tablist">
        {[
          { id: "learning" as VocabSubTab, label: "生词本" },
          { id: "studying" as VocabSubTab, label: "在学本" },
          { id: "mastered" as VocabSubTab, label: "熟词本", count: globalMastered.length },
          {
            id: "plan_words" as VocabSubTab,
            label: "计划词",
            count: planPendingOccurrences.length > 0 ? planPendingOccurrences.length : undefined,
          },
          { id: "stats" as VocabSubTab, label: "统计" },
        ].map((tab) => (
          <button
            key={tab.id}
            type="button"
            className={`subtab ${subTab === tab.id ? "active" : ""}`}
            onClick={() => onSubTabChange(tab.id)}
          >
            {tab.label}
            {tab.count !== undefined ? <span className="count-dot">{tab.count}</span> : null}
          </button>
        ))}
      </div>

      {subTab === "stats" ? (
        /* 学习统计页面 */
        <>
          <section className="card">
            <div className="field-group">
              <label className="field-label">统计范围</label>
              <select
                className="select"
                value={state.active_plan_id ?? ""}
                onChange={(e) => setActivePlan(e.target.value || null)}
              >
                <option value="">全部计划（全局统计）</option>
                {state.plans.map((p) => (
                  <option key={p.id} value={p.id}>
                    {p.title}
                  </option>
                ))}
              </select>
            </div>

            <div className="metrics-grid-3">
              <div className="metric-box">
                <span className="metric-val" style={{ color: "var(--primary)" }}>
                  {statsData.totalAttempts}
                </span>
                <span className="metric-lbl">近 30 天练习</span>
              </div>
              <div className="metric-box">
                <span className="metric-val" style={{ color: "var(--emerald)" }}>
                  {statsData.acc}%
                </span>
                <span className="metric-lbl">近 30 天正确率</span>
              </div>
              <div className="metric-box">
                <span className="metric-val">{globalMastered.length}</span>
                <span className="metric-lbl">全局熟词义</span>
              </div>
            </div>
          </section>

          <section className="card">
            <h3 className="section-title">
              <BarChart3 size={15} /> 最近 30 天学习量
            </h3>
            <div className="bar-chart" aria-label="最近 30 天学习量">
              {state.daily_stats.map((d, idx) => (
                <div key={d.day} className="bar-col" title={`${d.day}: ${d.attempts} 次`}>
                  <div
                    className="bar-fill"
                    style={{
                      height: `${Math.max(4, Math.round((d.attempts / statsData.maxDay) * 86))}px`,
                      opacity: d.attempts === 0 ? 0.16 : 0.85,
                    }}
                  />
                  {idx === 0 ||
                  idx === 7 ||
                  idx === 14 ||
                  idx === 21 ||
                  idx === state.daily_stats.length - 1 ? (
                    <span className="bar-label">{d.day.slice(5)}</span>
                  ) : (
                    <span className="bar-label">&nbsp;</span>
                  )}
                </div>
              ))}
            </div>
          </section>

          <section className="card">
            <h3 className="section-title">三项能力分布（当前范围）</h3>
            <div className="btn-row">
              <span className="badge badge-emerald">看拼写已验证 {statsData.readCount}</span>
              <span className="badge badge-blue">盲听原声 {statsData.listenOrigCount}</span>
              <span className="badge badge-primary">盲听合成音 {statsData.listenTtsCount}</span>
              <span className="badge badge-violet">独立说出 {statsData.speakCount}</span>
            </div>
          </section>

          <section className="card">
            <h3 className="section-title">摸底正确率趋势</h3>
            {state.placement_history.length === 0 ? (
              <p className="muted">完成一次有评分的摸底后，这里会显示正确率。</p>
            ) : (
              <div className="bar-chart" style={{ height: 96 }}>
                {state.placement_history.map((item) => (
                  <div key={item.id} className="bar-col">
                    <span className="bar-label">{item.accuracy}%</span>
                    <div
                      className="bar-fill"
                      style={{
                        height: `${Math.max(8, Math.round(item.accuracy * 0.65))}px`,
                        background: "var(--emerald)",
                      }}
                    />
                    <span className="bar-label">{item.date}</span>
                  </div>
                ))}
              </div>
            )}
          </section>

          <section className="card">
            <h3 className="section-title">常错词 Top 10</h3>
            {statsData.wrongTop.length === 0 ? (
              <p className="muted">当前范围还没有错题记录。</p>
            ) : (
              <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
                {statsData.wrongTop.map((s) => (
                  <div key={s.id} className="card-header">
                    <div>
                      <strong>{s.lemma}</strong>{" "}
                      <span className="muted">{s.gloss_zh}</span>
                    </div>
                    <span className="badge badge-rose">错 {s.wrong_count} 次</span>
                  </div>
                ))}
              </div>
            )}
          </section>
        </>
      ) : subTab === "plan_words" ? (
        /* 计划单词 + 待确认词义队列 */
        <>
          <section className="card">
            <div className="field-group">
              <label className="field-label">查看计划</label>
              <select
                className="select"
                value={state.active_plan_id ?? ""}
                onChange={(e) => setActivePlan(e.target.value || null)}
              >
                {state.plans.map((p) => (
                  <option key={p.id} value={p.id}>
                    {p.title}
                  </option>
                ))}
              </select>
            </div>

            <div className="btn-row">
              {[
                { id: "all" as const, label: "全部" },
                { id: "pending" as const, label: `待确认 (${planPendingOccurrences.length})` },
                { id: "learning" as const, label: "待学/在学" },
                { id: "verified" as const, label: "已验证" },
              ].map((f) => (
                <button
                  key={f.id}
                  type="button"
                  className={`btn btn-sm ${planWordFilter === f.id ? "btn-primary" : ""}`}
                  onClick={() => setPlanWordFilter(f.id)}
                >
                  {f.label}
                </button>
              ))}
            </div>
          </section>

          {(planWordFilter === "all" || planWordFilter === "pending") &&
          planPendingOccurrences.length > 0 ? (
            <section className="card">
              <div className="card-header">
                <h3 className="section-title">待确认词义队列</h3>
                <span className="badge badge-amber">{planPendingOccurrences.length} 处</span>
              </div>
              <p className="muted">
                确认用法只建立出现位置到词义的绑定，新建词义的三项能力均从待验证开始。
              </p>
              <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
                {planPendingOccurrences.map((occ) => (
                  <div key={occ.id} className="word-row" onClick={() => openConfirm(occ)}>
                    <div className="word-head">
                      <div>
                        <span className="word-lemma">{occ.surface}</span>{" "}
                        <span className="badge badge-amber">待确认</span>
                      </div>
                      <button type="button" className="btn btn-sm btn-primary">
                        <CheckCircle2 size={13} /> 确认词义
                      </button>
                    </div>
                    <div className="muted">
                      候选释义：{occ.candidate_pos ? `${occ.candidate_pos}. ` : ""}
                      {occ.candidate_gloss_zh || "待人工补充"}
                    </div>
                  </div>
                ))}
              </div>
            </section>
          ) : null}

          {planWordFilter !== "pending" ? (
            <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
              {scopedSenses
                .filter((s) => {
                  if (planWordFilter === "verified") return isSenseGloballyMastered(s);
                  if (planWordFilter === "learning") return !isSenseGloballyMastered(s);
                  return true;
                })
                .map((sense) => (
                  <div key={sense.id} className="word-row" onClick={() => openEdit(sense)}>
                    <div className="word-head">
                      <div>
                        <span className="word-lemma">{sense.lemma}</span>{" "}
                        <span className="word-phonetic">{sense.phonetic}</span>
                      </div>
                      <span className="hint">{sense.pos}.</span>
                    </div>
                    <div style={{ fontSize: 13.5 }}>{sense.gloss_zh}</div>
                    <AbilityBadges sense={sense} />
                  </div>
                ))}
            </div>
          ) : null}
        </>
      ) : (
        /* 生词本 / 在学本 / 总熟词本 */
        <>
          <section className="card">
            {subTab === "mastered" ? (
              <div className="banner-info">
                <Globe size={16} style={{ flexShrink: 0, marginTop: 1 }} />
                <span>
                  <strong>总熟词本固定全局范围</strong>，不随当前学习计划筛选变化；归档单个义项不会连带删除同词头的其他义项。
                </span>
              </div>
            ) : (
              <div className="field-group">
                <label className="field-label">按学习计划筛选</label>
                <select
                  className="select"
                  value={state.active_plan_id ?? ""}
                  onChange={(e) => setActivePlan(e.target.value || null)}
                >
                  <option value="">全部计划</option>
                  {state.plans.map((p) => (
                    <option key={p.id} value={p.id}>
                      {p.title}
                    </option>
                  ))}
                </select>
              </div>
            )}

            <div style={{ display: "flex", gap: 8 }}>
              <div style={{ position: "relative", flex: 1 }}>
                <Search
                  size={15}
                  style={{
                    position: "absolute",
                    left: 11,
                    top: "50%",
                    transform: "translateY(-50%)",
                    color: "var(--text-muted)",
                  }}
                />
                <input
                  className="input"
                  style={{ paddingLeft: 34 }}
                  placeholder="搜索英文词头、中文释义或用法..."
                  value={query}
                  onChange={(e) => setQuery(e.target.value)}
                />
              </div>
              <button type="button" className="btn btn-sm" onClick={exportCsv}>
                <Download size={14} /> CSV
              </button>
            </div>
          </section>

          {currentList.length === 0 ? (
            <section className="card">
              <p className="muted">当前列表没有匹配的词义。</p>
            </section>
          ) : (
            <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
              {currentList.map((sense) => (
                <div key={sense.id} className="word-row" onClick={() => openEdit(sense)}>
                  <div className="word-head">
                    <div>
                      <span className="word-lemma">{sense.lemma}</span>{" "}
                      <span className="word-phonetic">{sense.phonetic}</span>
                    </div>
                    <button
                      type="button"
                      className="btn btn-sm"
                      onClick={(e) => {
                        e.stopPropagation();
                        void playAudioOrSpeech({ text: sense.lemma, settings: state.settings });
                      }}
                    >
                      <Volume2 size={13} />
                    </button>
                  </div>
                  <div style={{ fontSize: 13.5 }}>
                    <strong>{sense.pos}.</strong> {sense.gloss_zh}
                  </div>
                  <div className="hint">{sense.usage_en}</div>
                  <div className="card-header" style={{ marginTop: 2 }}>
                    <AbilityBadges sense={sense} />
                    <span className="hint">跨 {sense.plan_ids.length} 个计划</span>
                  </div>
                </div>
              ))}
            </div>
          )}
        </>
      )}

      {/* 原地编辑词义抽屉 */}
      <BottomSheet
        open={Boolean(editingSense)}
        title={editingSense ? `编辑词义 · ${editingSense.lemma}` : ""}
        onClose={() => setEditingSense(null)}
      >
        {editingSense ? (
          <>
            <AbilityBadges sense={editingSense} />
            <p className="hint">
              原地更新释义与用法说明（ID: <code>{editingSense.id}</code>），不会影响同词头其他义项或历史进度。
            </p>
            <div className="field-group">
              <label className="field-label">词性</label>
              <input
                className="input"
                value={draftPos}
                onChange={(e) => setDraftPos(e.target.value)}
              />
            </div>
            <div className="field-group">
              <label className="field-label">中文释义</label>
              <input
                className="input"
                value={draftGloss}
                onChange={(e) => setDraftGloss(e.target.value)}
              />
            </div>
            <div className="field-group">
              <label className="field-label">英文用法说明</label>
              <input
                className="input"
                value={draftUsage}
                onChange={(e) => setDraftUsage(e.target.value)}
              />
            </div>

            <button
              type="button"
              className="btn btn-primary btn-full"
              onClick={() => {
                editSenseInPlace(editingSense.id, {
                  pos: draftPos,
                  gloss_zh: draftGloss,
                  usage_en: draftUsage,
                });
                setEditingSense(null);
              }}
            >
              保存释义修改
            </button>

            <div className="btn-row">
              <button
                type="button"
                className="btn btn-sm"
                style={{ flex: 1 }}
                onClick={() => {
                  moveSenseBook(editingSense.id, "learning", false);
                  showToast("已移入生词本。");
                  setEditingSense(null);
                }}
              >
                生词本
              </button>
              <button
                type="button"
                className="btn btn-sm"
                style={{ flex: 1 }}
                onClick={() => {
                  moveSenseBook(editingSense.id, "studying", false);
                  showToast("已移入在学本。");
                  setEditingSense(null);
                }}
              >
                在学本
              </button>
              <button
                type="button"
                className="btn btn-sm btn-danger"
                style={{ flex: 1 }}
                onClick={() => {
                  archiveSenseOnly(editingSense.id);
                  setEditingSense(null);
                }}
              >
                <Archive size={13} /> 仅归档此义项
              </button>
            </div>
          </>
        ) : null}
      </BottomSheet>

      {/* 待确认词义确认抽屉 */}
      <BottomSheet
        open={Boolean(confirmingOcc)}
        title={confirmingOcc ? `确认词义 · ${confirmingOcc.surface}` : ""}
        onClose={() => setConfirmingOcc(null)}
      >
        {confirmingOcc ? (
          <>
            <div className="banner-warn">
              <span>确认后仅建立出现位置与词义绑定，新建义项的拼/听/说能力均从待验证开始。</span>
            </div>
            <div className="field-group">
              <label className="field-label">词性</label>
              <input
                className="input"
                value={draftPos}
                onChange={(e) => setDraftPos(e.target.value)}
              />
            </div>
            <div className="field-group">
              <label className="field-label">中文释义</label>
              <input
                className="input"
                value={draftGloss}
                onChange={(e) => setDraftGloss(e.target.value)}
              />
            </div>
            <div className="field-group">
              <label className="field-label">用法备注（可选）</label>
              <input
                className="input"
                value={draftUsage}
                onChange={(e) => setDraftUsage(e.target.value)}
                placeholder="英文释义或语境说明"
              />
            </div>
            <button
              type="button"
              className="btn btn-primary btn-full"
              onClick={() => {
                confirmOccurrence(confirmingOcc.id, {
                  pos: draftPos,
                  gloss_zh: draftGloss || "待补充释义",
                  usage_en: draftUsage,
                });
                setConfirmingOcc(null);
              }}
            >
              <CheckCircle2 size={15} /> 确认绑定词义
            </button>
          </>
        ) : null}
      </BottomSheet>
    </>
  );
};
