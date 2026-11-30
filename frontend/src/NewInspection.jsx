import { useRef, useState } from 'react'
import { correctInspection, createInspection } from './api.js'
import HandsFree from './HandsFree.jsx'
import { readBack } from './labels.js'
import MicButton, { stopListening } from './MicButton.jsx'
import Result from './Result.jsx'
import { speak, spokenOrderId } from './speech.js'
import VideoEvidence from './VideoEvidence.jsx'

// Swatches for the sample colours.
const SWATCHES = {
  'Indigo blue': '#3d4a9a',
  White: '#ffffff',
  Maroon: '#7c2038',
  'Light blue': '#93bfe0',
  'Mustard yellow': '#d8a21c',
}

export default function NewInspection({ orders, inspections, approved, onChanged, onStale }) {
  const [lang, setLang] = useState('hi-IN')
  const [orderId, setOrderId] = useState('')
  const [transcript, setTranscript] = useState('')
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState(null)
  const [resultId, setResultId] = useState(null)
  const [video, setVideo] = useState(null)
  const [recording, setRecording] = useState(false)
  const [handsFree, setHandsFree] = useState(false)
  const stopVideo = useRef(null)

  const result = inspections.find((item) => item.id === resultId)
  const chosen = orderId.trim().toUpperCase().replace(/^WP[\s-]*(?=\d)/, 'WP-')
  const alreadyApproved = approved.get(chosen)
  const ready =
    orderId.trim() !== '' && transcript.trim() !== '' && !saving && !recording && alreadyApproved === undefined

  // Used by both the button and hands-free mode.
  async function create(id, text) {
    setError(null)
    setResultId(null)
    const recorded = await stopVideo.current?.()
    try {
      const saved = await createInspection(id, text, recorded ?? video)
      setTranscript('')
      setOrderId('')
      setVideo(null)
      onChanged(saved)
      setResultId(saved.id)
      return saved
    } catch (problem) {
      setError(problem.message)
      onStale()
      throw problem
    }
  }

  async function correct(id, text) {
    const updated = await correctInspection(id, text)
    onChanged(updated)
    return updated
  }

  async function save(event) {
    event.preventDefault()
    stopListening()
    setSaving(true)
    try {
      const saved = await create(orderId, transcript)
      speak(readBack(saved, lang), lang)
    } catch {
      // create() has already shown the message.
    } finally {
      setSaving(false)
    }
  }

  return (
    <>
      <form className="card" onSubmit={save}>
        <h2>New inspection</h2>

        <div className="segmented" role="radiogroup" aria-label="Voice language">
          {[
            ['hi-IN', 'Hindi / Hinglish'],
            ['en-IN', 'English / Hinglish'],
          ].map(([value, name]) => (
            <button
              type="button"
              role="radio"
              key={value}
              aria-checked={lang === value}
              onClick={() => {
                stopListening()
                setLang(value)
              }}
            >
              {name}
            </button>
          ))}
        </div>
        <p className="muted hint">
          Voice input uses the browser’s speech service. Chrome sends the audio to Google to turn it into text.
        </p>

        <HandsFree
          lang={lang}
          orders={orders}
          approved={approved}
          inspections={inspections}
          orderId={chosen}
          setOrderId={setOrderId}
          setTranscript={setTranscript}
          create={create}
          correct={correct}
          onActive={setHandsFree}
        />

        <fieldset>
          <legend>
            <span className="num">1</span>Pick a sample order
          </legend>
          <div className="orders">
            {orders.map((order) => (
              <button
                type="button"
                key={order.id}
                className="order"
                aria-pressed={order.id === chosen}
                onClick={() => setOrderId(order.id)}
              >
                <span className="swatch" style={{ background: SWATCHES[order.colour] }} />
                <span>
                  <strong>{order.product}</strong>
                  <span className="muted">
                    {order.id} · {order.colour} · size {order.size} · {order.sku}
                  </span>
                  {approved.has(order.id) && <span className="done">✓ already approved</span>}
                </span>
              </button>
            ))}
          </div>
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
        {!handsFree && (
          <MicButton lang={lang} label="Say order ID" onText={(heard) => setOrderId(spokenOrderId(heard).slice(0, 40))} />
        )}

        {alreadyApproved !== undefined && (
          <p role="alert" className="outcome outcome-warn">
            {chosen} already has an approved inspection (#{alreadyApproved}). A second one is blocked.
          </p>
        )}

        <label>
          <span className="heading">
            <span className="num">2</span>What do you see?
          </span>
          <textarea
            value={transcript}
            onChange={(event) => setTranscript(event.target.value)}
            maxLength={2000}
            rows={3}
            placeholder="Item sahi hai, collar pe stain hai"
          />
        </label>
        {!handsFree && (
          <MicButton
            lang={lang}
            label="Speak inspection"
            value={transcript}
            onText={(text) => setTranscript(text.slice(0, 2000))}
          />
        )}
        <p className="muted hint">Say whether it is the right item, for example “item sahi hai”.</p>

        <VideoEvidence video={video} onChange={setVideo} onRecording={setRecording} controller={stopVideo} />

        {recording && !handsFree && <p className="muted hint">Stop the video before checking.</p>}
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
          handsFree={handsFree}
          approvedId={approved.get(result.order_id)}
          onChanged={onChanged}
          onStale={onStale}
        />
      )}
    </>
  )
}
