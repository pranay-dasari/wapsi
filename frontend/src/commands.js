// Spoken commands for hands-free mode. Chrome writes Latin or Devanagari depending on language.

// Not "ho gaya": people say "colour fade ho gaya" while describing damage.
const CHECK = /(check\s*(karo|kar do|kijiye|now|it)|चेक\s*(करो|कर दो|कीजिए|नाउ|इट)|\bdone\b|डन)[\s.!।]*$/i
const NEXT = /(next|new|agla|naya|नेक्स्ट|अगला|नया)\s*(order|ऑर्डर|आर्डर)/i

// Returns the words before "check karo", or null if the command was not said.
export function beforeCheck(utterance) {
  const found = utterance.match(CHECK)
  return found ? utterance.slice(0, found.index).trim() : null
}

export const saysNextOrder = (utterance) => NEXT.test(utterance)
