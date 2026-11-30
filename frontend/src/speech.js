// Thin wrappers around the browser's own speech features.

// Looked up when used, not at load time.
export const recognitionClass = () => window.SpeechRecognition || window.webkitSpeechRecognition

export function speak(text, lang, onDone) {
  if (!window.speechSynthesis) return onDone?.()
  window.speechSynthesis.cancel()
  const utterance = new SpeechSynthesisUtterance(text)
  utterance.lang = lang
  if (onDone) utterance.onend = utterance.onerror = onDone
  window.speechSynthesis.speak(utterance)
}

export const stopSpeaking = () => window.speechSynthesis?.cancel()

const DIGIT_WORDS = {
  zero: '0', one: '1', two: '2', three: '3', four: '4', five: '5',
  शून्य: '0', ज़ीरो: '0', जीरो: '0', वन: '1', एक: '1', टू: '2', दो: '2',
  थ्री: '3', तीन: '3', फोर: '4', चार: '4', फाइव: '5', पांच: '5', पाँच: '5',
}

// "W P one zero one" or "डब्ल्यू पी १०१" becomes WP-101. Anything else is left as heard.
export function spokenOrderId(heard) {
  const digits = heard
    .toLowerCase()
    .replace(/[०-९]/g, (d) => String(d.charCodeAt(0) - 0x0966))
    .split(/[\s.,\-।]+/)
    .map((word) => DIGIT_WORDS[word] ?? word)
    .join('')
    .match(/\d+/g)
  return digits?.length === 1 && digits[0].length === 3 ? `WP-${digits[0]}` : heard.trim()
}
