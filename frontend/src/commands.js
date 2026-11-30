// Spoken commands for hands-free mode. Chrome writes Latin or Devanagari depending on language.

// Not "ho gaya": people say "colour fade ho gaya" while describing damage.
// "check karo" may end a sentence. "done", "submit" and the like count only on their own,
// because "stitching is not done" is part of a description.
const CHECK =
  /(chec?k\s*(karo|kro|kar\s*do|kar\s*lo|kijiye)|चेक\s*(करो|कर\s*दो|कर\s*लो|कीजिए))[\s.!।]*$|^\s*(done|submit|check\s*(now|it)|डन|सबमिट|चेक\s*(नाउ|इट))[\s.!।]*$/i
// Only on its own: "ye naya order jaisa hai" must not throw the description away.
const NEXT = /^\s*((ok|okay|ab|अब|ओके)\s+)?(next|new|agla|naya|नेक्स्ट|अगला|नया)\s*(order|ऑर्डर|आर्डर)(\s+please)?[\s.!।]*$/i

// Returns the words before "check karo", or null if the command was not said.
export function beforeCheck(utterance) {
  const found = utterance.match(CHECK)
  return found ? utterance.slice(0, found.index).trim() : null
}

export const saysNextOrder = (utterance) => NEXT.test(utterance)
