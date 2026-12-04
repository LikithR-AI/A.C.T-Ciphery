const ELEVEN_KEY = "sk_f4f21d057f1a4eddb9ad603415a8c35193ddcc9699f93bd5";
const VOICE_ID = "cgSgspJ2msm6clMCkdW9";

let currentAudio: HTMLAudioElement | null = null;

export async function speak(text: string): Promise<void> {
  const clean = text.replace(/\s+/g, " ").trim();
  if (!clean) return;
  if (currentAudio) {
    try { currentAudio.pause(); } catch { /* ignore */ }
    currentAudio = null;
  }
  try {
    const res = await fetch(`https://api.elevenlabs.io/v1/text-to-speech/${VOICE_ID}`, {
      method: "POST",
      headers: {
        "xi-api-key": ELEVEN_KEY,
        "Content-Type": "application/json",
        Accept: "audio/mpeg",
      },
      body: JSON.stringify({
        text: clean.slice(0, 900),
        model_id: "eleven_multilingual_v2",
        voice_settings: { stability: 0.3, similarity_boost: 0.8, style: 0.5, use_speaker_boost: true },
      }),
    });
    if (!res.ok) throw new Error(`elevenlabs ${res.status}`);
    const blob = await res.blob();
    const url = URL.createObjectURL(blob);
    const audio = new Audio(url);
    currentAudio = audio;
    audio.onended = () => { URL.revokeObjectURL(url); if (currentAudio === audio) currentAudio = null; };
    await audio.play();
  } catch (err) {
    // Fallback to browser TTS
    try {
      if ("speechSynthesis" in window) {
        const u = new SpeechSynthesisUtterance(clean.slice(0, 900));
        u.rate = 1.02;
        u.pitch = 1.0;
        window.speechSynthesis.cancel();
        window.speechSynthesis.speak(u);
      }
    } catch { /* ignore */ }
  }
}

export function stopSpeak() {
  if (currentAudio) { try { currentAudio.pause(); } catch { /* ignore */ } currentAudio = null; }
  if ("speechSynthesis" in window) window.speechSynthesis.cancel();
}