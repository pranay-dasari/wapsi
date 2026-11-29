import { useRef, useState } from 'react'
import { createInspection } from './api.js'
import { readBack } from './labels.js'
import MicButton, { stopListening } from './MicButton.jsx'
import Result from './Result.jsx'
import { speak, spokenOrderId } from './speech.js'
import VideoEvidence from './VideoEvidence.jsx'

export default function NewInspection({ orders, inspections, approved, onChanged, onStale }) {
  const [lang, setLang] = useState('hi-IN')
  const [orderId, setOrderId] = useState('')
  const [transcript, setTranscript] = useState('')
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState(null)
  const [resultId, setResultId] = useState(null)
  const [video, setVideo] = useState(null)
  const [recording, setRecording] = useState(false)
  // What was typed before the mic was tapped, so speech is added after it.
  const typed = useRef('')

  const result = inspections.find((item) => item.id === resultId)
  const chosen = orderId.trim().toUpperCase().replace(/^WP[\s-]*(?=\d)/, 'WP-')
  const alreadyApproved = approved.get(chosen)
  const ready =
    orderId.trim() !== '' && transcript.trim() !== '' && !saving && !recording && alreadyApproved === undefined

  function editTranscript(value) {
    setTranscript(value)
    typed.current = value
  }

  async function save(event) {
    event.preventDefault()
    stopListening()
    setSaving(true)
    setError(null)
    setResultId(null)
    try {
      const saved = await createInspection(orderId, transcript, video)
      editTranscript('')
      setOrderId('')
      setVideo(null)
      onChanged(saved)
      setResultId(saved.id)
      speak(readBack(saved, lang), lang)
    } catch (problem) {
      setError(problem.message)
      onStale()
    } finally {
      setSaving(false)
    }
  }

  return (
    <>
      <form className="card" onSubmit={save}>
        <h2>New inspection</h2>

        <label>
          Voice language
          <select
            value={lang}
            onChange={(event) => {
              stopListening()
              setLang(event.target.value)
            }}
          >
            <option value="hi-IN">Hindi / Hinglish (hi-IN)</option>
            <option value="en-IN">English / Hinglish (en-IN)</option>
          </select>
        </label>
        <p className="muted hint">
          Voice input uses the browser’s speech service. Chrome sends the audio to Google to turn it into text.
        </p>

        <fieldset>
          <legend>1. Pick a sample order</legend>
          {orders.map((order) => (
            <button
              type="button"
              key={order.id}
              className="order"
              aria-pressed={order.id === chosen}
              onClick={() => setOrderId(order.id)}
            >
              <strong>{order.id}</strong> {order.product}
              <span className="muted">
                {order.colour} · size {order.size} · {order.sku}
                {approved.has(order.id) && ' · ✓ already approved'}
              </span>
            </button>
          ))}
        </fieldset>

        <label>
          Or type the order ID
          <input
            value={orderId}
            onChange={(event) => setOrderId(event.target.value)}
            maxLength={40}
            placeholder="WP-101"
            autoComplete="off"
          />
        </label>
        <MicButton lang={lang} label="Say order ID" onText={(heard) => setOrderId(spokenOrderId(heard).slice(0, 40))} />

        {alreadyApproved !== undefined && (
          <p role="alert" className="outcome outcome-warn">
            {chosen} already has an approved inspection (#{alreadyApproved}). A second one is blocked.
          </p>
        )}

        <label>
          2. What do you see?
          <textarea
            value={transcript}
            onChange={(event) => editTranscript(event.target.value)}
            maxLength={2000}
            rows={3}
            placeholder="Item sahi hai, collar pe stain hai"
          />
        </label>
        <MicButton
          lang={lang}
          label="Speak inspection"
          onText={(heard) => setTranscript(`${typed.current} ${heard}`.trim().slice(0, 2000))}
        />
        <p className="muted hint">Say whether it is the right item, for example “item sahi hai”.</p>

        <VideoEvidence video={video} onChange={setVideo} onRecording={setRecording} />

        {recording && <p className="muted hint">Stop the video before checking.</p>}
        <button type="submit" className="primary" disabled={!ready}>
          {saving ? 'Checking…' : 'Check inspection'}
        </button>
        {error && (
          <p role="alert" className="note note-error">
            {error}
          </p>
        )}
      </form>

      {result && (
        <Result
          key={result.id}
          inspection={result}
          lang={lang}
          approvedId={approved.get(result.order_id)}
          onChanged={onChanged}
          onStale={onStale}
        />
      )}
    </>
  )
}
