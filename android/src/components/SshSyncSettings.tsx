import { useEffect, useState } from "react";
import { deviceSync, type SshProfile } from "../lib/syncTransport";

export function SshSyncSettings({ busy, onReady }: { busy: boolean; onReady: (ready: boolean) => void }) {
  const [profile, setProfile] = useState<SshProfile | null>(null);
  const [editing, setEditing] = useState(false);
  const [saving, setSaving] = useState(false);
  const [token, setToken] = useState("");
  const [removeToken, setRemoveToken] = useState(false);
  const [message, setMessage] = useState("");

  useEffect(() => {
    let active = true;
    deviceSync.getProfile().then((value) => { if (active) setProfile(value); })
      .catch((error) => { if (active) setMessage(String(error.message || error)); });
    return () => { active = false; };
  }, []);

  useEffect(() => { onReady(profile?.configured === true && !editing && !saving); }, [profile, editing, saving, onReady]);

  async function save() {
    if (!profile) return;
    setSaving(true);
    try {
      const updatedToken = removeToken ? { token: "" } : token.trim() ? { token: token.trim() } : {};
      await deviceSync.saveProfile({
        host: profile.host.trim(), port: profile.port, username: profile.username.trim(),
        fingerprint: profile.fingerprint.trim(), ...updatedToken,
      });
      setProfile(await deviceSync.getProfile());
      setToken("");
      setRemoveToken(false);
      setEditing(false);
      setMessage("已保存 SSH 连接。");
    } catch (error) {
      setMessage(error instanceof Error ? error.message : String(error));
    } finally {
      setSaving(false);
    }
  }

  async function copyKey() {
    if (!profile) return;
    try {
      await navigator.clipboard.writeText(profile.publicKey);
      setMessage("已复制手机公钥。请在服务器上登记此公钥。");
    } catch {
      setMessage("请长按下方公钥，选择全部并复制。");
    }
  }

  return <div className="field-group">
    {profile && <>
      <div className="card-header">
        <strong>{profile.configured && !editing
          ? `SSH · ${profile.username}@${profile.host}:${profile.port}`
          : "SSH 连接设置"}</strong>
        {!editing && <button type="button" className="btn btn-sm" disabled={busy}
          onClick={() => { setEditing(true); setMessage(""); }}>连接设置</button>}
      </div>
      {editing && <fieldset className="field-group" disabled={saving}>
        <label>服务器地址<input className="input" value={profile.host}
          onChange={e => setProfile({ ...profile, host: e.target.value, fingerprint: "" })} /></label>
        <label>SSH 端口<input className="input" type="number" min={1} max={65535} value={profile.port || ""}
          onChange={e => setProfile({ ...profile, port: Number(e.target.value), fingerprint: "" })} /></label>
        <label>SSH 用户名<input className="input" value={profile.username}
          onChange={e => setProfile({ ...profile, username: e.target.value })} /></label>
        <label>服务器 ECDSA 指纹<input className="input" value={profile.fingerprint} placeholder="SHA256:…"
          onChange={e => setProfile({ ...profile, fingerprint: e.target.value })} /></label>
        <label>手动同步令牌（选填）<input className="input" type="password" autoComplete="off" value={token} disabled={removeToken}
          placeholder={profile.hasToken ? "已保存" : "标准手机授权配置可留空"}
          onChange={e => setToken(e.target.value)} /></label>
        {profile.hasToken && <label>
          <input type="checkbox" checked={removeToken} onChange={e => setRemoveToken(e.target.checked)} /> 保存时清除已保存的令牌
        </label>}
        <div className="btn-row">
          <button type="button" className="btn btn-primary" onClick={() => void save()}>保存连接</button>
          <button type="button" className="btn" onClick={async () => {
            try { setProfile(await deviceSync.getProfile()); setToken(""); setRemoveToken(false); setEditing(false); setMessage(""); }
            catch (error) { setMessage(error instanceof Error ? error.message : String(error)); }
          }}>取消</button>
        </div>
      </fieldset>}
      {!profile.configured && !editing && <p className="hint">请先填写并保存 SSH 连接设置。</p>}
      <p className="hint">首次使用时，复制本机公钥交给服务器管理员。登记完成后即可同步；更换手机或卸载重装后需要重新登记。</p>
      <details><summary>查看本机公钥</summary>
        <textarea className="input" rows={4} readOnly value={profile.publicKey} aria-label="本机 SSH 公钥" />
      </details>
      <button type="button" className="btn" onClick={() => void copyKey()}>复制手机公钥</button>
    </>}
    {!profile && !message && <span className="hint">正在读取本机 SSH 密钥…</span>}
    {message && <p role="status" className="hint">{message}</p>}
  </div>;
}
