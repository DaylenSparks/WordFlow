import React, { useMemo, useState } from "react";
import {
  BookOpen,
  CloudDownload,
  CloudUpload,
  FileAudio,
  FileText,
  Film,
  Image as ImageIcon,
  Layers,
  ListChecks,
  Play,
  Plus,
  Scissors,
  Sparkles,
  Trash2,
} from "lucide-react";
import { BottomSheet, ENTRY_KIND_META, ProgressRing } from "../components/UiPrimitives";
import { isSenseGloballyMastered, useWordFlow } from "../lib/store";
import type { EntryKind, Mp3Granularity, PlansSubTab, PracticeSubTab, StudyPlan } from "../types/wordflow";

interface PlansViewProps {
  subTab: PlansSubTab;
  onSubTabChange: (tab: PlansSubTab) => void;
  onOpenReader: (planId: string) => void;
  onOpenPlanWords: (planId: string) => void;
  onStartPractice: (kind: PracticeSubTab) => void;
}

const GRANULARITY_LABELS: Record<Mp3Granularity, string> = {
  short: "短句",
  sentence: "完整句",
  pair: "相邻句组",
};

export const PlansView: React.FC<PlansViewProps> = ({
  subTab,
  onSubTabChange,
  onOpenReader,
  onOpenPlanWords,
  onStartPractice,
}) => {
  const {
    state,
    setActivePlan,
    importPlan,
    deletePlan,
    resegmentPlanAudio,
    togglePlanAudioSynced,
    showToast,
  } = useWordFlow();

  const [audioToolsPlanId, setAudioToolsPlanId] = useState<string | null>(null);
  const [importKind, setImportKind] = useState<EntryKind>("text_plan");
  const [importTitle, setImportTitle] = useState("");
  const [importText, setImportText] = useState("");
  const [importGranularity, setImportGranularity] = useState<Mp3Granularity>("sentence");
  const [importAudioUrl, setImportAudioUrl] = useState<string | undefined>(undefined);
  const [pickedFileName, setPickedFileName] = useState("");

  const activePlan: StudyPlan | null = useMemo(() => {
    return state.plans.find((p) => p.id === state.active_plan_id) || state.plans[0] || null;
  }, [state.plans, state.active_plan_id]);

  const planMetrics = useMemo(() => {
    const map = new Map<
      string,
      { total: number; verified: number; pending: number; learning: number; percent: number }
    >();
    for (const plan of state.plans) {
      const senses = state.senses.filter((s) => !s.archived && s.plan_ids.includes(plan.id));
      const pending = state.occurrences.filter(
        (o) => o.plan_id === plan.id && o.status === "needs_confirmation"
      ).length;
      const verified = senses.filter((s) => isSenseGloballyMastered(s)).length;
      const learning = Math.max(0, senses.length - verified);
      const total = senses.length + pending;
      const percent = total > 0 ? Math.round((verified / total) * 100) : 0;
      map.set(plan.id, { total, verified, pending, learning, percent });
    }
    return map;
  }, [state.plans, state.senses, state.occurrences]);

  const audioToolsPlan = state.plans.find((p) => p.id === audioToolsPlanId) || null;

  const handleFilePick = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setPickedFileName(file.name);
    if (!importTitle.trim()) {
      setImportTitle(file.name.replace(/\.[^.]+$/, ""));
    }
    const lower = file.name.toLowerCase();
    if (lower.endsWith(".txt") || lower.endsWith(".md")) {
      const content = await file.text();
      setImportText(content);
      setImportKind("text_plan");
    } else if (lower.endsWith(".mp3") || lower.endsWith(".wav") || lower.endsWith(".m4a")) {
      setImportAudioUrl(URL.createObjectURL(file));
      setImportKind("audio_dialogue");
      if (!importText.trim()) {
        setImportText(
          "Good morning! Ready to review our dialogue lines sentence by sentence?\nYes, let's adjust the clip granularity if any phrase feels too fast."
        );
      }
    } else if (lower.endsWith(".mp4") || lower.endsWith(".mkv")) {
      setImportAudioUrl(URL.createObjectURL(file));
      setImportKind("video_talk");
      if (!importText.trim()) {
        setImportText(
          "Every meaningful skill grows through deliberate daily practice and calm reflection."
        );
      }
    } else if (/\.(png|jpe?g|webp)$/i.test(lower)) {
      setImportKind("screenshot_vocab");
      if (!importText.trim()) {
        setImportText("coherent   eloquent   leverage   compelling");
      }
    }
  };

  const handleCreatePlan = () => {
    if (!importTitle.trim() && !importText.trim()) {
      showToast("请先输入计划标题或素材文本。");
      return;
    }
    const created = importPlan({
      title: importTitle.trim() || "新建英语学习计划",
      entry_kind: importKind,
      raw_text: importText,
      mp3_granularity: importGranularity,
      audio_url: importAudioUrl,
    });
    setImportTitle("");
    setImportText("");
    setPickedFileName("");
    setImportAudioUrl(undefined);
    onSubTabChange("list");
    onOpenReader(created.id);
  };

  return (
    <>
      <div className="subtabs" role="tablist">
        <button
          type="button"
          className={`subtab ${subTab === "list" ? "active" : ""}`}
          onClick={() => onSubTabChange("list")}
        >
          <Layers size={14} /> 我的计划
          <span className="count-dot">{state.plans.length}</span>
        </button>
        <button
          type="button"
          className={`subtab ${subTab === "import" ? "active" : ""}`}
          onClick={() => onSubTabChange("import")}
        >
          <Plus size={14} /> 导入新计划
        </button>
      </div>

      {subTab === "list" ? (
        <>
          {activePlan ? (
            <section className="card">
              <div className="card-header">
                <div style={{ minWidth: 0 }}>
                  <div style={{ display: "flex", alignItems: "center", gap: 6, marginBottom: 4 }}>
                    <span className="badge badge-primary">当前学习计划</span>
                    <span className={`badge ${ENTRY_KIND_META[activePlan.entry_kind].badgeClass}`}>
                      {ENTRY_KIND_META[activePlan.entry_kind].label}
                    </span>
                  </div>
                  <h2 style={{ margin: 0, fontSize: 16.5, lineHeight: 1.3 }}>{activePlan.title}</h2>
                </div>
                <ProgressRing
                  percent={planMetrics.get(activePlan.id)?.percent ?? 0}
                  label="已掌握"
                />
              </div>

              <p className="muted">{activePlan.description}</p>

              <div className="metrics-grid-3">
                <div className="metric-box">
                  <span className="metric-val" style={{ color: "var(--emerald)" }}>
                    {planMetrics.get(activePlan.id)?.verified ?? 0}
                  </span>
                  <span className="metric-lbl">已验证词义</span>
                </div>
                <div className="metric-box">
                  <span className="metric-val" style={{ color: "var(--blue)" }}>
                    {planMetrics.get(activePlan.id)?.learning ?? 0}
                  </span>
                  <span className="metric-lbl">待学 / 在学</span>
                </div>
                <div className="metric-box">
                  <span className="metric-val" style={{ color: "var(--amber)" }}>
                    {planMetrics.get(activePlan.id)?.pending ?? 0}
                  </span>
                  <span className="metric-lbl">待确认用法</span>
                </div>
              </div>

              <div className="btn-row">
                <button
                  type="button"
                  className="btn btn-primary"
                  style={{ flex: 1 }}
                  onClick={() => onOpenReader(activePlan.id)}
                >
                  <BookOpen size={15} /> 打开材料阅读
                </button>
                <button
                  type="button"
                  className="btn btn-soft"
                  style={{ flex: 1 }}
                  onClick={() => onStartPractice("review")}
                >
                  <Play size={15} /> 进入复习
                </button>
              </div>

              <div className="btn-row">
                <button
                  type="button"
                  className="btn btn-sm"
                  style={{ flex: 1, whiteSpace: "nowrap" }}
                  onClick={() => onOpenPlanWords(activePlan.id)}
                >
                  <ListChecks size={14} /> 计划词表
                  {(planMetrics.get(activePlan.id)?.pending ?? 0) > 0 ? (
                    <span className="badge badge-amber" style={{ padding: "1px 6px" }}>
                      {planMetrics.get(activePlan.id)?.pending}
                    </span>
                  ) : null}
                </button>
                <button
                  type="button"
                  className="btn btn-sm"
                  style={{ whiteSpace: "nowrap" }}
                  onClick={() => setAudioToolsPlanId(activePlan.id)}
                >
                  <Scissors size={14} /> 原声工具
                </button>
                <button
                  type="button"
                  className="btn btn-sm"
                  style={{ whiteSpace: "nowrap" }}
                  onClick={() =>
                    showToast(
                      state.settings.ai_enabled && state.settings.ai_api_key
                        ? "已按词频与语境优先级重排当前计划待学词表。"
                        : "基础词表已按词频排序；在「助教 → 模型接入」配置密钥后可启用 AI 词表优化。"
                    )
                  }
                >
                  <Sparkles size={14} /> 优化
                </button>
              </div>
            </section>
          ) : null}

          <div className="card-header" style={{ padding: "0 2px" }}>
            <h3 className="section-title">全部学习计划</h3>
            <span className="hint">点击切换当前计划</span>
          </div>

          <div style={{ display: "flex", flexDirection: "column", gap: 10 }}>
            {state.plans.map((plan) => {
              const m = planMetrics.get(plan.id) || {
                total: 0,
                verified: 0,
                pending: 0,
                learning: 0,
                percent: 0,
              };
              const isCurrent = plan.id === activePlan?.id;
              return (
                <div
                  key={plan.id}
                  className={`plan-card ${isCurrent ? "active" : ""}`}
                  onClick={() => setActivePlan(plan.id)}
                >
                  <div className="card-header">
                    <div style={{ minWidth: 0 }}>
                      <div style={{ display: "flex", flexWrap: "wrap", gap: 5, marginBottom: 4 }}>
                        <span className={`badge ${ENTRY_KIND_META[plan.entry_kind].badgeClass}`}>
                          {ENTRY_KIND_META[plan.entry_kind].label}
                        </span>
                        {plan.has_original_audio ? (
                          <span className="badge badge-neutral">
                            原声 · {GRANULARITY_LABELS[plan.mp3_granularity]}
                          </span>
                        ) : null}
                        {m.pending > 0 ? (
                          <span className="badge badge-amber">{m.pending} 待确认</span>
                        ) : null}
                      </div>
                      <div style={{ fontWeight: 700, fontSize: 15 }}>{plan.title}</div>
                    </div>
                    <span
                      style={{
                        fontSize: 13,
                        fontWeight: 700,
                        color: "var(--primary)",
                        fontVariantNumeric: "tabular-nums",
                      }}
                    >
                      {m.percent}%
                    </span>
                  </div>

                  <div className="progress-bar-track">
                    <div className="progress-bar-fill" style={{ width: `${m.percent}%` }} />
                  </div>

                  <div className="card-header">
                    <span className="hint">
                      {plan.segments.length} 句 · 已掌握 {m.verified}/{m.total}
                    </span>
                    <div
                      style={{ display: "flex", gap: 6 }}
                      onClick={(e) => e.stopPropagation()}
                    >
                      <button
                        type="button"
                        className="btn btn-sm"
                        onClick={() => {
                          setActivePlan(plan.id);
                          onOpenReader(plan.id);
                        }}
                      >
                        阅读
                      </button>
                      {plan.entry_kind !== "builtin_plan" ? (
                        <button
                          type="button"
                          className="btn btn-sm btn-danger"
                          aria-label={`删除 ${plan.title}`}
                          onClick={() => deletePlan(plan.id)}
                        >
                          <Trash2 size={13} />
                        </button>
                      ) : null}
                    </div>
                  </div>
                </div>
              );
            })}
          </div>
        </>
      ) : (
        /* 导入新计划页面：与 Windows 4 大入口 1:1 对齐 */
        <section className="card">
          <div>
            <h2 className="section-title">选择素材入口</h2>
            <p className="muted" style={{ marginTop: 4 }}>
              支持 MP4 演讲、MP3 对话（可控切句粒度）、截图提词与直接粘贴英文文章。
            </p>
          </div>

          <div className="tile-grid">
            {[
              {
                kind: "video_talk" as EntryKind,
                title: "MP4 演讲",
                desc: "全文转写 + 完整句原声跟读",
                icon: <Film size={16} color="var(--blue)" />,
                bg: "var(--blue-soft)",
              },
              {
                kind: "audio_dialogue" as EntryKind,
                title: "MP3 对话",
                desc: "短句 / 完整句 / 相邻句组切分",
                icon: <FileAudio size={16} color="var(--emerald)" />,
                bg: "var(--emerald-soft)",
              },
              {
                kind: "screenshot_vocab" as EntryKind,
                title: "截图提词",
                desc: "OCR 提词，无语境标待确认",
                icon: <ImageIcon size={16} color="var(--violet)" />,
                bg: "var(--violet-soft)",
              },
              {
                kind: "text_plan" as EntryKind,
                title: "粘贴英文文本",
                desc: "直接粘贴段落生成学习计划",
                icon: <FileText size={16} color="var(--amber)" />,
                bg: "var(--amber-soft)",
              },
            ].map((item) => (
              <button
                key={item.kind}
                type="button"
                className={`mode-tile ${importKind === item.kind ? "selected" : ""}`}
                onClick={() => setImportKind(item.kind)}
              >
                <div className="mode-tile-icon" style={{ background: item.bg }}>
                  {item.icon}
                </div>
                <div className="mode-tile-title">{item.title}</div>
                <div className="mode-tile-desc">{item.desc}</div>
              </button>
            ))}
          </div>

          {importKind === "audio_dialogue" ? (
            <div className="card-subtle">
              <div className="field-label" style={{ marginBottom: 8 }}>
                MP3 对话切句粒度
              </div>
              <div className="btn-row">
                {(["short", "sentence", "pair"] as Mp3Granularity[]).map((g) => (
                  <button
                    key={g}
                    type="button"
                    className={`btn btn-sm ${importGranularity === g ? "btn-primary" : ""}`}
                    style={{ flex: 1 }}
                    onClick={() => setImportGranularity(g)}
                  >
                    {GRANULARITY_LABELS[g]}
                  </button>
                ))}
              </div>
            </div>
          ) : null}

          {importKind === "screenshot_vocab" ? (
            <div className="banner-warn">
              <span>
                无语境截图与裸词表提取出的词汇会统一进入「计划词表 → 待确认队列」，不会自动跳过确认或伪造通过。
              </span>
            </div>
          ) : null}

          <div className="field-group">
            <label className="field-label">选择本地文件（可选：MP4 / MP3 / 图片 / TXT / MD）</label>
            <input
              type="file"
              className="input"
              accept=".txt,.md,.mp3,.wav,.m4a,.mp4,.png,.jpg,.jpeg,.webp"
              onChange={handleFilePick}
            />
            {pickedFileName ? <span className="hint">已选择：{pickedFileName}</span> : null}
          </div>

          <div className="field-group">
            <label className="field-label">计划名称</label>
            <input
              className="input"
              placeholder="例如：TED 演讲 / 播客第 12 期 / 阅读截图词汇"
              value={importTitle}
              onChange={(e) => setImportTitle(e.target.value)}
            />
          </div>

          <div className="field-group">
            <label className="field-label">
              {importKind === "screenshot_vocab" ? "OCR 识别词表 / 粘贴生词" : "英文原句或文章内容"}
            </label>
            <textarea
              className="textarea"
              placeholder={
                importKind === "screenshot_vocab"
                  ? "输入空格或换行分隔的英文词汇，如：resilient pragmatic nuance"
                  : "粘贴英文句子或文稿，系统将按句分段并提取词义出现位置..."
              }
              value={importText}
              onChange={(e) => setImportText(e.target.value)}
            />
          </div>

          <button type="button" className="btn btn-primary btn-full" onClick={handleCreatePlan}>
            <Plus size={16} /> 生成学习计划并打开阅读
          </button>
        </section>
      )}

      {/* 原声与素材工具底部抽屉 */}
      <BottomSheet
        open={Boolean(audioToolsPlan)}
        title="原声与素材工具"
        onClose={() => setAudioToolsPlanId(null)}
      >
        {audioToolsPlan ? (
          <>
            <div className="card-subtle">
              <div style={{ fontWeight: 700, marginBottom: 4 }}>{audioToolsPlan.title}</div>
              <div className="hint">
                当前活动切片版本：<code>{audioToolsPlan.active_clip_version}</code> · 同步状态：
                {audioToolsPlan.audio_synced ? "已与云端一致" : "待上传/同步"}
              </div>
            </div>

            <div className="field-group">
              <div className="field-label">版本化重切粒度（写入独立版本目录并原子切换）</div>
              <div className="btn-row">
                {(["short", "sentence", "pair"] as Mp3Granularity[]).map((g) => (
                  <button
                    key={g}
                    type="button"
                    className={`btn btn-sm ${
                      audioToolsPlan.mp3_granularity === g ? "btn-primary" : ""
                    }`}
                    style={{ flex: 1 }}
                    onClick={() => resegmentPlanAudio(audioToolsPlan.id, g)}
                  >
                    {GRANULARITY_LABELS[g]}
                  </button>
                ))}
              </div>
            </div>

            <div className="divider" />

            <div className="field-group">
              <div className="field-label">跨端逐句原声包（/sync/media/，上限 128 MiB）</div>
              <div className="btn-row">
                <button
                  type="button"
                  className="btn btn-soft"
                  style={{ flex: 1 }}
                  onClick={() => togglePlanAudioSynced(audioToolsPlan.id, "upload")}
                >
                  <CloudUpload size={15} /> 上传逐句原声
                </button>
                <button
                  type="button"
                  className="btn"
                  style={{ flex: 1 }}
                  onClick={() => togglePlanAudioSynced(audioToolsPlan.id, "download")}
                >
                  <CloudDownload size={15} /> 下载逐句原声
                </button>
              </div>
            </div>
          </>
        ) : null}
      </BottomSheet>
    </>
  );
};
