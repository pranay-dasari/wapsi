import { useEffect, useRef, useState } from 'react'
import { MicIcon, StopIcon } from './icons.jsx'
import { recognitionClass, stopSpeaking } from './speech.js'

const PROBLEMS = {
  'not-allowed': 'Microphone is blocked. Allow it in the browser, or type instead.',
  'service-not-allowed': 'Speech recognition is blocked here. Type instead.',
  'audio-capture': 'No microphone found. Type instead.',
  network: 'Speech recognition needs the internet. Type instead.',
  'no-speech': 'Nothing was heard. Tap to try again.',
  'language-not-supported': 'This language is not supported here. Type instead.',
}

// Only one microphone listens at a time.
let activeRecognition = null

// Calls onText with the speech heard since the button was tapped, added after `value`
// (the box's text at that moment), so a second tap does not wipe the first.
export default function MicButton({ lang, onText, label, value = '' }) {
  const [listening, setListening] = useState(false)
  const [interim, setInterim] = useState('')
  const [problem, setProblem] = useState(null)
  const own = useRef(null)

  useEffect(() => () => own.current?.abort(), [])

  if (!recognitionClass()) {
    return <p className="muted hint">Voice input is not available in this browser. Type instead.</p>
  }

  function start() {
    activeRecognition?.abort()
    stopSpeaking() // so the app does not hear itself
    setProblem(null)

    const before = value
    const Recognition = recognitionClass()
    const recognition = new Recognition()
    recognition.lang = lang
    recognition.continuous = true
    recognition.interimResults = true
    recognition.onresult = (event) => {
      let final = ''
      let pending = ''
      for (const result of event.results) {
        if (result.isFinal) final += `${result[0].transcript} `
        else pending += result[0].transcript
      }
      if (final.trim()) onText(`${before} ${final}`.trim())
      setInterim(pending)
    }
    recognition.onerror = (event) => {
      if (event.error !== 'aborted') setProblem(PROBLEMS[event.error] ?? `Voice error: ${event.error}.`)
    }
    recognition.onend = () => {
      setListening(false)
      setInterim('')
      if (activeRecognition === recognition) activeRecognition = null
    }

    own.current = activeRecognition = recognition
    try {
      recognition.start()
      setListening(true)
    } catch {
      setProblem('Could not start the microphone. Type instead.')
    }
  }

  return (
    <div className="mic">
      <button type="button" aria-pressed={listening} onClick={listening ? () => own.current.stop() : start}>
        {listening ? <StopIcon /> : <MicIcon />}
        {listening ? 'Stop listening' : label}
      </button>
      {interim && <p className="muted hint">Hearing: {interim}</p>}
      {problem && <p className="note-error hint">{problem}</p>}
    </div>
  )
}

export const stopListening = () => activeRecognition?.abort()
