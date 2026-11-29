import { useRef, useState } from 'react'
import { correctInspection } from './api.js'
import { readBack } from './labels.js'
import MicButton, { stopListening } from './MicButton.jsx'
import Proposal from './Proposal.jsx'
import { speak, stopSpeaking } from './speech.js'
import { SavedVideo } from './VideoEvidence.jsx'

// The latest proposal: read it back, and correct it by voice or text.
export default function Result({ inspection, lang, onCorrected }) {
  const [text, setText] = useState('')
  const [sending, setSending] = useState(false)
  const [error, setError] = useState(null)
  // What was typed before the mic was tapped, so speech is added after it.
  const typed = useRef('')

  async function send(event) {
    event.preventDefault()
    stopListening()
    setSending(true)
    setError(null)
    try {
      const updated = await correctInspection(inspection.id, text)
      setText('')
      typed.current = ''
      onCorrected(updated)
      speak(readBack(updated, lang), lang)
    } catch (problem) {
      setError(problem.message)
    } finally {
      setSending(false)
    }
  }

  return (
    <section className="card" aria-live="polite">
      <h2>
        Proposal #{inspection.id} for {inspection.order_id}
      </h2>
      <p>
        <strong>Not approved yet.</strong>
      </p>
      <p className="muted">Heard: {inspection.transcript}</p>
      {inspection.corrections.map((correction, index) => (
        <p className="muted" key={index}>
          Correction: {correction}
        </p>
      ))}
      <Proposal inspection={inspection} />
      <SavedVideo inspection={inspection} />
      <div className="row buttons">
        <button type="button" onClick={() => speak(readBack(inspection, lang), lang)}>
          🔊 Read aloud
        </button>
        <button type="button" onClick={stopSpeaking}>
          Stop voice
        </button>
      </div>

      <form onSubmit={send}>
        <label>
          Something wrong? Correct it
          <input
            value={text}
            onChange={(event) => {
              setText(event.target.value)
              typed.current = event.target.value
            }}
            maxLength={500}
            placeholder="Stain nahi, dhaaga nikla hai"
            autoComplete="off"
          />
        </label>
        <MicButton
          lang={lang}
          label="Speak correction"
          onText={(heard) => setText(`${typed.current} ${heard}`.trim().slice(0, 500))}
        />
        <button type="submit" className="primary" disabled={!text.trim() || sending}>
          {sending ? 'Applying…' : 'Apply correction'}
        </button>
        {error && <p className="note note-error">{error}</p>}
      </form>
    </section>
  )
}
