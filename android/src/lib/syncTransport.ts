import { Capacitor, registerPlugin } from "@capacitor/core";

export const DEVICE_SYNC_URL = "http://127.0.0.1:18766/sync";

export interface SshProfile {
  host: string;
  port: number;
  username: string;
  fingerprint: string;
  publicKey: string;
  hasToken: boolean;
  configured: boolean;
}

export type SshSettings = Pick<SshProfile, "host" | "port" | "username" | "fingerprint">;
type Method = "GET" | "PUT" | "HEAD";
type HeadersMap = Record<string, string>;
type ResponseData = { status: number; etag: string; body: string };

export const deviceSync = registerPlugin<{
  getProfile(): Promise<SshProfile>;
  saveProfile(options: SshSettings & { token?: string }): Promise<void>;
  request(options: { endpoint: string; method: Method; headers: HeadersMap; body?: string }): Promise<ResponseData>;
}>("WordFlowSync");

export const hasAndroidTransport = () => Capacitor.getPlatform() === "android";

export const usesDeviceCredentials = (endpoint: string) =>
  hasAndroidTransport() && endpoint.trim() === DEVICE_SYNC_URL;

export async function syncTargetId(endpoint: string): Promise<string> {
  if (usesDeviceCredentials(endpoint)) {
    const profile = await deviceSync.getProfile();
    return JSON.stringify(["ssh", profile.host.toLowerCase(), profile.port, profile.username, profile.fingerprint]);
  }
  return new URL(endpoint).href;
}

export async function syncRequest(endpoint: string, method: Method, headers: HeadersMap, body?: string): Promise<ResponseData> {
  const url = new URL(endpoint);
  if (url.username || url.password || url.hash || (url.protocol !== "https:" &&
      !(url.protocol === "http:" && ["127.0.0.1", "localhost", "[::1]"].includes(url.hostname)))) {
    throw new Error("请填写 HTTPS 同步地址或本机回环地址。");
  }
  if (hasAndroidTransport()) {
    return deviceSync.request({ endpoint: url.href, method, headers, body });
  }
  const res = await fetch(url, { method, headers, body, redirect: "error", credentials: "omit", cache: "no-store" });
  return { status: res.status, etag: res.headers.get("ETag") || "", body: await res.text() };
}
