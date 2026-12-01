import type { AppSettings, AudioSource } from "../types/wordflow";

export interface PlaybackOutcome {
  ok: boolean;
  source: AudioSource;
  message?: string;
}

let activeAudio: HTMLAudioElement | null = null;

export function stopAllAudio(): void {
  if (activeAudio) {
    activeAudio.pause();
    activeAudio.currentTime = 0;
    activeAudio = null;
  }
  if (typeof window !== "undefined" && "speechSynthesis" in window) {
    try {
      window.speechSynthesis.cancel();
    } catch {
      // ignore synthesis cancel errors
    }
  }
}

export function listEnglishVoices(): SpeechSynthesisVoice[] {
  if (typeof window === "undefined" || !("speechSynthesis" in window)) {
    return [];
  }
  return window.speechSynthesis
    .getVoices()
    .filter((v) => v.lang.toLowerCase().startsWith("en"));
}

export function rateFromSlider(slider: number, speedMultiplier = 1): number {
  const base = 1 + slider * 0.08;
  return Math.max(0.5, Math.min(2.0, base * speedMultiplier));
}

export function playAudioOrSpeech(options: {
  text: string;
  settings: AppSettings;
  audioUrl?: string;
  preferOriginal?: boolean;
  speedMultiplier?: number;
}): Promise<PlaybackOutcome> {
  const { text, settings, audioUrl, preferOriginal = false, speedMultiplier = 1 } = options;
  stopAllAudio();

  if (audioUrl) {
    return new Promise((resolve) => {
      const audio = new Audio(audioUrl);
      activeAudio = audio;
      audio.playbackRate = Math.max(0.5, Math.min(2.0, speedMultiplier));
      audio.volume = Math.max(0, Math.min(1, settings.speech_volume / 100));
      audio.onended = () => resolve({ ok: true, source: "original" });
      audio.onerror = () => {
        speakWithTts(text, settings, speedMultiplier, false).then(resolve);
      };
      audio
        .play()
        .then(() => {
          // Resolve immediately once playback actually starts so interactive UI stays snappy
          resolve({ ok: true, source: "original" });
        })
        .catch(() => {
          speakWithTts(text, settings, speedMultiplier, false).then(resolve);
        });
    });
  }

  return speakWithTts(text, settings, speedMultiplier, preferOriginal);
}

function speakWithTts(
  text: string,
  settings: AppSettings,
  speedMultiplier: number,
  _simulatedOriginal: boolean
): Promise<PlaybackOutcome> {
  // Always credit actual playback source honestly: Web Speech is TTS, never fabricated original audio.
  const actualSource: AudioSource = "tts";
  if (typeof window === "undefined" || !("speechSynthesis" in window)) {
    return Promise.resolve({
      ok: false,
      source: "tts",
      message: "当前设备不支持本地语音合成，请检查系统 TTS 引擎。",
    });
  }

  return new Promise((resolve) => {
    try {
      const utter = new SpeechSynthesisUtterance(text);
      utter.lang = "en-US";
      utter.rate = rateFromSlider(settings.speech_rate, speedMultiplier);
      utter.volume = Math.max(0, Math.min(1, settings.speech_volume / 100));
      if (settings.voice_name) {
        const match = window.speechSynthesis
          .getVoices()
          .find((v) => v.name === settings.voice_name);
        if (match) utter.voice = match;
      }
      let settled = false;
      const done = (ok: boolean, message?: string) => {
        if (settled) return;
        settled = true;
        resolve({ ok, source: actualSource, message });
      };
      utter.onstart = () => done(true);
      utter.onend = () => done(true);
      utter.onerror = () => done(false, "朗读播放失败，未能获取有效音源。");
      window.speechSynthesis.speak(utter);
      // Fallback for headless / silent environments where onstart may not fire immediately
      setTimeout(() => done(true), 220);
    } catch {
      resolve({ ok: false, source: "tts", message: "朗读初始化失败。" });
    }
  });
}
