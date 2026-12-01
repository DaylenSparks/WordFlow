import React, { useMemo, useState } from "react";
import {
  CheckCircle2,
  ClipboardCheck,
  Copy,
  Eye,
  EyeOff,
  KeyRound,
  MessageSquare,
  PlugZap,
  ShieldCheck,
  Sparkles,
} from "lucide-react";
import { SwitchControl } from "../components/UiPrimitives";
import { useWordFlow } from "../lib/store";
import type { CoachPreviewResult, CoachSubTab } from "../types/wordflow";

interface CoachViewProps {
  subTab: CoachSubTab;
  onSubTabChange: (tab: CoachSubTab) => void;
}

const PROVIDER_DEFAULTS = {
  deepseek: { base_url: "https://api.deepseek.com/v1", model: "deepseek-chat" },
  openai: { base_url: "https://api.openai.com/v1", model: "gpt-4o-mini" },
  custom: { base_url: "https://api.example.com/v1", model: "custom-model" },
} as const;

export const CoachView: React.FC<CoachViewProps> = ({ subTab, onSubTabChange }) => {
  const {
    state,
    updateSettings,
    buildCoachLesson,
    previewCoachResult,
    commitCoachResult,
    showToast,
  } = useWordFlow();

  const [lessonPlanId, setLessonPlanId] = useState<string>(state.active_plan_id ?? "");
  const [latestPrompt, setLatestPrompt] = useState<string>(
    state.coach_lessons[0]?.prompt_text || ""
  );
  const [resultJson, setResultJson] = useState("");
  const [preview, setPreview] = useState<CoachPreviewResult | null>(null);
  const [showKey, setShowKey] = useState(false);
  const [pingStatus, setPingStatus] = useState<string | null>(null);

  const poolStats = useMemo(() => {
    const active = state.senses.filter((s) => !s.archived);
    const scoped = lessonPlanId
      ? active.filter((s) => s.plan_ids.includes(lessonPlanId))
      : active;
    const targets = scoped.filter((s) => !s.abilities.speak.verified).slice(0, 6);
    const listenPool = active.filter((s) => s.abilities.listen.verified);
    const listenOrig = listenPool.filter(
      (s) => s.abilities.listen.last_audio_source === "original"
    ).length;
    const speakPool = active.filter((s) => s.abilities.speak.verified);
    return {
      targets: targets.length,
      listenTotal: listenPool.length,
      listenOrig,
      speakTotal: speakPool.length,
    };
  }, [state.senses, lessonPlanId]);

  const handleGenerateLesson = async () => {
    const record = buildCoachLesson(lessonPlanId || null);
    setLatestPrompt(record.prompt_text);
    try {
      await navigator.clipboard.writeText(record.prompt_text);
      showToast(`已生成并复制陪练课包（${record.lesson_id}）。`);
    } catch {
      showToast(`已生成陪练课包（${record.lesson_id}），可从下方复制。`);
    }
  };

  const handleFillSampleJson = () => {
    const latest = state.coach_lessons[0];
    if (!latest) {
      showToast("请先在步骤 1 点击「生成并复制陪练包」开课。");
      return;
    }
    const targetId = latest.target_sense_ids[0] || "sense-thrive";
    const sense = state.senses.find((s) => s.id === targetId);
    const sample = {
      lesson_id: latest.lesson_id,
      notes: "发音自然，能在换场景后主动说出目标词",
      observations: [
        {
          sense_id: targetId,
          lemma: sense?.lemma || "thrive",
          evidence: "independent",
          learner_utterance: `Good daily habits help our team ${sense?.lemma || "thrive"} even under tight deadlines.`,
          prompt_given: "",
          turn: 1,
        },
      ],
    };
    const text = JSON.stringify(sample, null, 2);
    setResultJson(text);
    setPreview(previewCoachResult(text));
  };

  const handlePreview = () => {
    if (!resultJson.trim()) {
      showToast("请先粘贴课后 JSON 总结。");
      return;
    }
    setPreview(previewCoachResult(resultJson));
  };

  const handleCommit = () => {
    const res = commitCoachResult(resultJson);
    showToast(res.message);
    if (res.ok) {
      setPreview(previewCoachResult(resultJson));
    }
  };

  const handleTestConnection = async () => {
    const { ai_base_url, ai_api_key, ai_model } = state.settings;
    if (!ai_base_url.trim() || !ai_api_key.trim()) {
      setPingStatus("请先填写 Base URL 和 API Key。");
      return;
    }
    setPingStatus("正在测试连接...");
    try {
      const url = `${ai_base_url.replace(/\/+$/, "")}/chat/completions`;
      const res = await fetch(url, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${ai_api_key.trim()}`,
        },
        body: JSON.stringify({
          model: ai_model || "deepseek-chat",
          messages: [
            { role: "system", content: "你是连接测试。" },
            { role: "user", content: "只回复 OK。" },
          ],
          max_tokens: 8,
        }),
      });
      if (!res.ok) {
        setPingStatus(`连接返回 HTTP ${res.status}，请检查密钥、模型名或跨域配置。`);
      } else {
        setPingStatus("连接成功，模型接口响应正常。");
      }
    } catch {
      setPingStatus("网络请求未能到达目标地址（请检查网络、HTTPS 证书或模型服务 CORS）。");
    }
  };

  return (
    <>
      <div className="subtabs" role="tablist">
        <button
          type="button"
          className={`subtab ${subTab === "coach" ? "active" : ""}`}
          onClick={() => onSubTabChange("coach")}
        >
          <MessageSquare size={14} /> 口语陪练
        </button>
        <button
          type="button"
          className={`subtab ${subTab === "assistant" ? "active" : ""}`}
          onClick={() => onSubTabChange("assistant")}
        >
          <PlugZap size={14} /> 模型接入
        </button>
      </div>

      {subTab === "coach" ? (
        <>
          {/* 步骤 1：课前生成并复制陪练包 */}
          <section className="card">
            <div className="card-header">
              <h2 className="section-title">
                <span className="badge badge-primary">步骤 1</span> 课前 · 生成陪练包
              </h2>
            </div>

            <div className="field-group">
              <label className="field-label">陪练目标计划</label>
              <select
                className="select"
                value={lessonPlanId}
                onChange={(e) => setLessonPlanId(e.target.value)}
              >
                <option value="">全局复习（跨计划选目标）</option>
                {state.plans.map((p) => (
                  <option key={p.id} value={p.id}>
                    {p.title}
                  </option>
                ))}
              </select>
            </div>

            <div className="metrics-grid-3">
              <div className="metric-box">
                <span className="metric-val" style={{ color: "var(--violet)" }}>
                  {poolStats.targets}
                </span>
                <span className="metric-lbl">本次目标词义</span>
              </div>
              <div className="metric-box">
                <span className="metric-val" style={{ color: "var(--blue)" }}>
                  {poolStats.listenTotal}
                </span>
                <span className="metric-lbl">听懂池(原声{poolStats.listenOrig})</span>
              </div>
              <div className="metric-box">
                <span className="metric-val" style={{ color: "var(--emerald)" }}>
                  {poolStats.speakTotal}
                </span>
                <span className="metric-lbl">独立可说池</span>
              </div>
            </div>

            <p className="hint">
              听懂背景池严格排除仅通过拼写验证（read-only）的词义，原声优先。
            </p>

            <button
              type="button"
              className="btn btn-primary btn-full"
              onClick={() => void handleGenerateLesson()}
            >
              <Copy size={15} /> 生成并复制陪练包
            </button>

            {latestPrompt ? (
              <textarea
                className="textarea"
                readOnly
                value={latestPrompt}
                style={{ fontSize: 12, minHeight: 112 }}
              />
            ) : null}
          </section>

          {/* 步骤 2：课后粘贴 JSON 总结并核对回写 */}
          <section className="card">
            <div className="card-header">
              <h2 className="section-title">
                <span className="badge badge-violet">步骤 2</span> 课后 · 核对并回写
              </h2>
              <button type="button" className="btn btn-sm" onClick={handleFillSampleJson}>
                <Sparkles size={13} /> 填入示例
              </button>
            </div>

            <textarea
              className="textarea"
              placeholder="粘贴语音聊天课后返回的 JSON 总结，严格区分 independent / prompted / imitated，重复粘贴自动幂等去重..."
              value={resultJson}
              onChange={(e) => setResultJson(e.target.value)}
            />

            <div className="btn-row">
              <button
                type="button"
                className="btn"
                style={{ flex: 1 }}
                onClick={handlePreview}
              >
                <ClipboardCheck size={15} /> 解析预览
              </button>
              <button
                type="button"
                className="btn btn-primary"
                style={{ flex: 1 }}
                onClick={handleCommit}
              >
                <CheckCircle2 size={15} /> 确认回写进度
              </button>
            </div>

            {preview ? (
              <div className="card-subtle" style={{ display: "flex", flexDirection: "column", gap: 8 }}>
                <div className="card-header">
                  <strong>预览核对结果</strong>
                  <span className={`badge ${preview.valid ? "badge-emerald" : "badge-rose"}`}>
                    {preview.valid ? "通过校验" : "存在冲突/错误"}
                  </span>
                </div>
                {preview.errors.map((err) => (
                  <div key={err} style={{ color: "var(--rose)", fontSize: 12.5 }}>
                    • {err}
                  </div>
                ))}
                {preview.items.map((item) => (
                  <div
                    key={item.key}
                    style={{
                      display: "flex",
                      flexDirection: "column",
                      gap: 3,
                      paddingTop: 6,
                      borderTop: "1px solid var(--border)",
                    }}
                  >
                    <div className="card-header">
                      <span>
                        <strong>{item.lemma}</strong> ({item.evidence})
                      </span>
                      <span
                        className={`badge ${
                          item.status === "ready"
                            ? "badge-emerald"
                            : item.status === "duplicate"
                            ? "badge-neutral"
                            : "badge-rose"
                        }`}
                      >
                        {item.status === "ready"
                          ? "待写入"
                          : item.status === "duplicate"
                          ? "已去重"
                          : "拦截"}
                      </span>
                    </div>
                    {item.learner_utterance ? (
                      <div className="hint">原话：“{item.learner_utterance}”</div>
                    ) : null}
                    {item.reason ? (
                      <div style={{ fontSize: 12, color: item.status === "invalid" ? "var(--rose)" : "var(--text-muted)" }}>
                        {item.reason}
                      </div>
                    ) : null}
                  </div>
                ))}
              </div>
            ) : null}
          </section>

          {/* 历史陪练课次 & 阅读器发送段落 */}
          <section className="card">
            <h3 className="section-title">历史陪练课次与助教选段</h3>
            {state.coach_lessons.length === 0 && state.passage_notes.length === 0 ? (
              <p className="muted">还没有陪练记录；可生成课包或在阅读器里将句段发给助教。</p>
            ) : (
              <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
                {state.coach_lessons.slice(0, 5).map((l) => (
                  <div key={l.lesson_id} className="card-subtle">
                    <div className="card-header">
                      <strong>{l.plan_title}</strong>
                      <span className={`badge ${l.committed_at ? "badge-emerald" : "badge-amber"}`}>
                        {l.committed_at ? "已回写" : "待结课"}
                      </span>
                    </div>
                    <div className="hint" style={{ marginTop: 3 }}>
                      课次 {l.lesson_id} · {l.committed_summary || `目标词 ${l.target_sense_ids.length} 条`}
                    </div>
                  </div>
                ))}
                {state.passage_notes.slice(0, 4).map((note) => (
                  <div key={note.id} className="card-subtle">
                    <div className="badge badge-neutral" style={{ marginBottom: 4 }}>
                      选段 · {note.plan_title}
                    </div>
                    <div style={{ fontSize: 13 }}>{note.text}</div>
                  </div>
                ))}
              </div>
            )}
          </section>
        </>
      ) : (
        /* 模型接入与隐私授权 */
        <>
          <section className="card">
            <div>
              <h2 className="section-title">
                <KeyRound size={15} /> 服务商与 API Key
              </h2>
              <p className="muted" style={{ marginTop: 4 }}>
                用于导入素材时可选生成中文参考译文与例句。基础背词、阅读与复习完全离线可用。
              </p>
            </div>

            <div className="field-group">
              <label className="field-label">模型服务商</label>
              <select
                className="select"
                value={state.settings.ai_provider}
                onChange={(e) => {
                  const provider = e.target.value as "deepseek" | "openai" | "custom";
                  updateSettings({
                    ai_provider: provider,
                    ai_base_url: PROVIDER_DEFAULTS[provider].base_url,
                    ai_model: PROVIDER_DEFAULTS[provider].model,
                  });
                }}
              >
                <option value="deepseek">DeepSeek</option>
                <option value="openai">OpenAI</option>
                <option value="custom">自定义 OpenAI 兼容接口</option>
              </select>
            </div>

            <div className="field-group">
              <label className="field-label">Base URL</label>
              <input
                className="input"
                value={state.settings.ai_base_url}
                onChange={(e) => updateSettings({ ai_base_url: e.target.value })}
              />
            </div>

            <div className="field-group">
              <label className="field-label">模型名称</label>
              <input
                className="input"
                value={state.settings.ai_model}
                onChange={(e) => updateSettings({ ai_model: e.target.value })}
              />
            </div>

            <div className="field-group">
              <label className="field-label">API Key（仅存本机，不随云同步上传）</label>
              <div style={{ display: "flex", gap: 6 }}>
                <input
                  className="input"
                  type={showKey ? "text" : "password"}
                  placeholder="sk-..."
                  value={state.settings.ai_api_key}
                  onChange={(e) => updateSettings({ ai_api_key: e.target.value })}
                />
                <button
                  type="button"
                  className="icon-btn"
                  aria-label="显示或隐藏密钥"
                  onClick={() => setShowKey((v) => !v)}
                >
                  {showKey ? <EyeOff size={16} /> : <Eye size={16} />}
                </button>
              </div>
            </div>

            <div className="btn-row">
              <button
                type="button"
                className="btn btn-primary"
                style={{ flex: 1 }}
                onClick={() => showToast("模型配置已保存至本机。")}
              >
                保存配置
              </button>
              <button
                type="button"
                className="btn"
                style={{ flex: 1 }}
                onClick={() => void handleTestConnection()}
              >
                测试连通性
              </button>
            </div>

            {pingStatus ? <div className="banner-info">{pingStatus}</div> : null}
          </section>

          <section className="card">
            <h3 className="section-title">
              <ShieldCheck size={15} /> 在线授权与隐私边界
            </h3>

            <SwitchControl
              checked={state.settings.ai_enabled}
              onChange={(v) => updateSettings({ ai_enabled: v })}
              label="启用在线模型服务"
            />
            <SwitchControl
              checked={state.settings.ai_consent}
              onChange={(v) => updateSettings({ ai_consent: v })}
              label="允许发送所选英文内容至当前模型"
            />
            <SwitchControl
              checked={state.settings.ai_material_consent}
              onChange={(v) => updateSettings({ ai_material_consent: v })}
              label="导入素材时自动生成参考译文与例句"
            />
            <div className="divider" />
            <SwitchControl
              checked={state.settings.ai_sense_disambiguate}
              onChange={(v) => updateSettings({ ai_sense_disambiguate: v })}
              label="启用在线词义消歧（默认关闭）"
              hint="仅当上述全部开关同时打开时才会触发；允许翻译不会自动开启判义。"
            />

            <p className="hint">
              安全边界：原始音视频、截图与学习库始终留在本机，API Key 绝不随学习快照上传。
            </p>
          </section>
        </>
      )}
    </>
  );
};
