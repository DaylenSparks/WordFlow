import React, { useEffect, useState } from "react";
import {
  ArrowLeft,
  Cloud,
  DatabaseBackup,
  Download,
  RefreshCw,
  RotateCcw,
  Upload,
  Volume2,
} from "lucide-react";
import { SwitchControl } from "../components/UiPrimitives";
import { SshSyncSettings } from "../components/SshSyncSettings";
import { DEVICE_SYNC_URL, hasAndroidTransport, usesDeviceCredentials } from "../lib/syncTransport";
import { listEnglishVoices, playAudioOrSpeech } from "../lib/audio";
import { useWordFlow } from "../lib/store";

interface SettingsViewProps {
  onBack: () => void;
}

export const SettingsView: React.FC<SettingsViewProps> = ({ onBack }) => {
  const {
    state,
    updateSettings,
    createLocalBackup,
    restoreLocalBackup,
    exportStudyJson,
    importStudyJson,
    syncNow,
    resetDemoData,
    showToast,
  } = useWordFlow();

  const [voices, setVoices] = useState<SpeechSynthesisVoice[]>([]);
  const [syncMessage, setSyncMessage] = useState<string | null>(null);
  const [syncBusy, setSyncBusy] = useState(false);
  const [sshReady, setSshReady] = useState(false);
  const sshMode = usesDeviceCredentials(state.settings.sync_endpoint);

  useEffect(() => {
    const refresh = () => setVoices(listEnglishVoices());
    refresh();
    if (typeof window !== "undefined" && "speechSynthesis" in window) {
      window.speechSynthesis.onvoiceschanged = refresh;
    }
  }, []);

  const handleSync = async (direction: "auto" | "pull" = "auto") => {
    setSyncBusy(true);
    setSyncMessage("正在连接自托管同步服务...");
    try {
      const res = await syncNow(direction);
      setSyncMessage(res.message);
      showToast(res.message);
    } catch (error) {
      setSyncMessage(error instanceof Error ? error.message : String(error));
    } finally {
      setSyncBusy(false);
    }
  };

  const handleDownloadJson = () => {
    const content = exportStudyJson();
    const blob = new Blob([content], { type: "application/json;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "wordflow-study.json";
    a.click();
    URL.revokeObjectURL(url);
    showToast("已导出安卓学习数据备份。");
  };

  const handleImportJson = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    const text = await file.text();
    const res = importStudyJson(text);
    showToast(res.message);
  };

  return (
    <>
      <div className="card-header" style={{ padding: "0 2px" }}>
        <button type="button" className="btn btn-sm" onClick={onBack}>
          <ArrowLeft size={14} /> 返回学习
        </button>
        <span className="hint">基础学习完全离线可用</span>
      </div>

      {/* 1. 外观与学习偏好 */}
      <section className="card">
        <h2 className="section-title">外观与学习偏好</h2>

        <div className="field-group">
          <label className="field-label">主题外观</label>
          <div className="btn-row">
            <button
              type="button"
              className={`btn btn-sm ${state.settings.theme === "light" ? "btn-primary" : ""}`}
              style={{ flex: 1 }}
              onClick={() => updateSettings({ theme: "light" })}
            >
              浅色主题
            </button>
            <button
              type="button"
              className={`btn btn-sm ${state.settings.theme === "dark" ? "btn-primary" : ""}`}
              style={{ flex: 1 }}
              onClick={() => updateSettings({ theme: "dark" })}
            >
              深色主题
            </button>
          </div>
        </div>

        <div className="tile-grid">
          <div className="field-group">
            <label className="field-label">每日新词目标</label>
            <input
              type="number"
              min={1}
              max={200}
              className="input"
              value={state.settings.daily_new_limit}
              onChange={(e) =>
                updateSettings({ daily_new_limit: Math.max(1, Number(e.target.value) || 20) })
              }
            />
          </div>
          <div className="field-group">
            <label className="field-label">FSRS 目标记忆率</label>
            <input
              type="number"
              step={0.01}
              min={0.8}
              max={0.95}
              className="input"
              value={state.settings.desired_retention}
              onChange={(e) =>
                updateSettings({
                  desired_retention: Math.min(0.95, Math.max(0.8, Number(e.target.value) || 0.9)),
                })
              }
            />
          </div>
        </div>

        <div className="field-group">
          <label className="field-label">多次遗忘标记阈值（次）</label>
          <input
            type="number"
            min={4}
            max={20}
            className="input"
            value={state.settings.leech_threshold}
            onChange={(e) =>
              updateSettings({ leech_threshold: Math.max(4, Number(e.target.value) || 8) })
            }
          />
        </div>

        <div className="divider" />

        <SwitchControl
          checked={state.settings.reminder}
          onChange={(v) => updateSettings({ reminder: v })}
          label="启动时提醒到期复习词"
        />
        <SwitchControl
          checked={state.settings.filter_stopwords}
          onChange={(v) => updateSettings({ filter_stopwords: v })}
          label="过滤常见功能词（a、the、of 等）"
        />
        <SwitchControl
          checked={state.settings.filter_proper}
          onChange={(v) => updateSettings({ filter_proper: v })}
          label="过滤专有名词"
        />
        <SwitchControl
          checked={state.settings.filter_acronyms}
          onChange={(v) => updateSettings({ filter_acronyms: v })}
          label="过滤全大写缩写"
        />
      </section>

      {/* 2. 语音与朗读 */}
      <section className="card">
        <div className="card-header">
          <h2 className="section-title">语音与朗读</h2>
          <button
            type="button"
            className="btn btn-sm btn-soft"
            onClick={() =>
              void playAudioOrSpeech({ text: "apple", settings: state.settings })
            }
          >
            <Volume2 size={14} /> 试听 apple
          </button>
        </div>

        <div className="field-group">
          <label className="field-label">英语语音引擎</label>
          <select
            className="select"
            value={state.settings.voice_name}
            onChange={(e) => updateSettings({ voice_name: e.target.value })}
          >
            <option value="">系统默认英语语音</option>
            {voices.map((v) => (
              <option key={v.name} value={v.name}>
                {v.name} ({v.lang})
              </option>
            ))}
          </select>
        </div>

        <div className="field-group">
          <label className="field-label">语速（{state.settings.speech_rate}）</label>
          <input
            type="range"
            min={-5}
            max={5}
            value={state.settings.speech_rate}
            onChange={(e) => updateSettings({ speech_rate: Number(e.target.value) })}
          />
        </div>

        <div className="field-group">
          <label className="field-label">音量（{state.settings.speech_volume}%）</label>
          <input
            type="range"
            min={0}
            max={100}
            value={state.settings.speech_volume}
            onChange={(e) => updateSettings({ speech_volume: Number(e.target.value) })}
          />
        </div>

        <SwitchControl
          checked={state.settings.auto_speak}
          onChange={(v) => updateSettings({ auto_speak: v })}
          label="打开题目时自动朗读"
        />
      </section>

      {/* 3. 自托管云同步 */}
      <section className="card">
        <div className="card-header">
          <h2 className="section-title">
            <Cloud size={15} /> 自托管云同步
          </h2>
          {state.settings.last_sync_at ? (
            <span className="badge badge-emerald">已同步</span>
          ) : (
            <span className="badge badge-neutral">未连接</span>
          )}
        </div>
        <p className="muted">
          从云端获取计划、词义和学习进度，并回传手机上对云端词义的阅读与听力作答。
        </p>

        {hasAndroidTransport() && <label className="field-group">连接方式
          <select className="select" disabled={syncBusy} value={sshMode ? "ssh" : "https"}
            onChange={e => {
              setSshReady(false);
              setSyncMessage(null);
              updateSettings({ sync_endpoint: e.target.value === "ssh" ? DEVICE_SYNC_URL : "", sync_token: "" });
            }}>
            <option value="ssh">SSH 密钥（手机直连）</option>
            <option value="https">自定义 HTTPS</option>
          </select>
        </label>}
        {sshMode ? <SshSyncSettings busy={syncBusy} onReady={setSshReady} /> : <>
        <div className="field-group">
          <label className="field-label">同步接口地址</label>
          <input
            className="input"
            placeholder="https://your-host/sync 或 http://127.0.0.1:18766/sync"
            value={state.settings.sync_endpoint}
            disabled={syncBusy}
            onChange={(e) => updateSettings({ sync_endpoint: e.target.value, sync_token: "" })}
          />
        </div>

        <div className="field-group">
          <label className="field-label">同步密钥（Bearer Token，至少 32 位）</label>
          <input
            type="password"
            className="input"
            placeholder="输入 WORDFLOW_SYNC_TOKEN"
            disabled={syncBusy}
            value={state.settings.sync_token}
            onChange={(e) => updateSettings({ sync_token: e.target.value })}
          />
        </div>
        </>}

        <div className="btn-row">
          <button
            type="button"
            className="btn btn-primary"
            style={{ flex: 1 }}
            disabled={syncBusy || (sshMode && !sshReady)}
            onClick={() => void handleSync("auto")}
          >
            <RefreshCw size={14} /> 同步学习进度
          </button>
          <button
            type="button"
            className="btn"
            style={{ flex: 1 }}
            disabled={syncBusy || (sshMode && !sshReady)}
            onClick={() => void handleSync("pull")}
          >
            <Download size={14} /> 拉取云端
          </button>
        </div>

        {syncMessage ? <div className="banner-info">{syncMessage}</div> : null}
      </section>

      {/* 4. 词库迁移、备份与恢复 */}
      <section className="card">
        <h2 className="section-title">
          <DatabaseBackup size={15} /> 备份、迁移与词典
        </h2>
        <p className="hint">
          在安卓设备之间迁移学习数据可导出或导入 <code>wordflow-study.json</code>。
        </p>

        <div className="btn-row">
          <button type="button" className="btn btn-sm" style={{ flex: 1 }} onClick={handleDownloadJson}>
            <Upload size={14} /> 导出 study.json
          </button>
          <label className="btn btn-sm" style={{ flex: 1 }}>
            <Download size={14} /> 导入 study.json
            <input
              type="file"
              accept=".json"
              style={{ display: "none" }}
              onChange={(e) => void handleImportJson(e)}
            />
          </label>
        </div>

        <div className="btn-row">
          <button
            type="button"
            className="btn btn-soft btn-sm"
            style={{ flex: 1 }}
            onClick={() => createLocalBackup()}
          >
            立即创建本机快照
          </button>
          <button
            type="button"
            className="btn btn-danger btn-sm"
            onClick={resetDemoData}
          >
            <RotateCcw size={13} /> 重置示例数据
          </button>
        </div>

        {state.backups.length > 0 ? (
          <div style={{ display: "flex", flexDirection: "column", gap: 6 }}>
            <div className="field-label">本机快照列表（{state.backups.length}）</div>
            {state.backups.map((b) => (
              <div key={b.id} className="card-subtle">
                <div className="card-header">
                  <div>
                    <div style={{ fontWeight: 600, fontSize: 13 }}>{b.label}</div>
                    <div className="hint">
                      {b.created_at.slice(0, 16).replace("T", " ")} · {b.plan_count} 计划 / {b.sense_count} 词义
                    </div>
                  </div>
                  <button
                    type="button"
                    className="btn btn-sm"
                    onClick={() => restoreLocalBackup(b.id)}
                  >
                    恢复
                  </button>
                </div>
              </div>
            ))}
          </div>
        ) : null}
      </section>

    </>
  );
};
