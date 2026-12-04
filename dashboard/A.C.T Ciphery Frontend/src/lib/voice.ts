/**
 * Browser-native voice assistance. No provider key is shipped to the client.
 * Some browsers load their voice list asynchronously, so speech starts only
 * after voices are ready or after a short fallback delay.
 */
export function canSpeak(): boolean {
  return typeof window !== "undefined" && "speechSynthesis" in window && "SpeechSynthesisUtterance" in window;
}

export function speak(text: string): Promise<boolean> {
  const clean = text.replace(/\s+/g, " ").trim().slice(0, 900);
  if (!clean || !canSpeak()) return Promise.resolve(false);

  return new Promise((resolve) => {
    const synthesis = window.speechSynthesis;
    const utterance = new SpeechSynthesisUtterance(clean);
    let started = false;
    let settled = false;
    let fallbackTimer: number | undefined;

    const finish = (spoken: boolean) => {
      if (settled) return;
      settled = true;
      if (fallbackTimer !== undefined) window.clearTimeout(fallbackTimer);
      synthesis.removeEventListener("voiceschanged", start);
      resolve(spoken);
    };

    const start = () => {
      if (started || settled) return;
      started = true;
      synthesis.removeEventListener("voiceschanged", start);
      synthesis.cancel();
      const voices = synthesis.getVoices();
      const preferred = voices.find((voice) => /^en(-|_|$)/i.test(voice.lang)) ?? voices[0];
      if (preferred) utterance.voice = preferred;
      utterance.rate = 1.02;
      utterance.pitch = 1;
      utterance.onstart = () => resolve(true);
      utterance.onend = () => finish(true);
      utterance.onerror = () => finish(false);
      // A small delay avoids Chrome/Safari dropping speech immediately after cancel().
      window.setTimeout(() => {
        try {
          synthesis.speak(utterance);
        } catch {
          finish(false);
        }
      }, 45);
    };

    synthesis.addEventListener("voiceschanged", start, { once: true });
    fallbackTimer = window.setTimeout(start, 180);
    if (synthesis.getVoices().length > 0) start();
  });
}

export function stopSpeak() {
  if (canSpeak()) window.speechSynthesis.cancel();
}
