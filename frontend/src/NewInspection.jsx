import { useState } from 'react'
import { createInspection } from './api.js'
import Proposal from './Proposal.jsx'

export default function NewInspection({ orders, onSaved }) {
  const [orderId, setOrderId] = useState('')
  const [transcript, setTranscript] = useState('')
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState(null)
  const [result, setResult] = useState(null)

  const ready = orderId.trim() !== '' && transcript.trim() !== '' && !saving

  async function save(event) {
    event.preventDefault()
    setSaving(true)
    setError(null)
    setResult(null)
    try {
      const saved = await createInspection(orderId, transcript)
      setTranscript('')
      setOrderId('')
      setResult(saved)
      onSaved()
    } catch (problem) {
      setError(problem.message)
    } finally {
      setSaving(false)
    }
  }

  return (
    <form className="card" onSubmit={save}>
      <h2>New inspection</h2>

      <fieldset>
        <legend>1. Pick a sample order</legend>
        {orders.map((order) => (
          <button
            type="button"
            key={order.id}
            className="order"
            aria-pressed={order.id === orderId}
            onClick={() => setOrderId(order.id)}
          >
            <strong>{order.id}</strong> {order.product}
            <span className="muted">
              {order.colour} · size {order.size} · {order.sku}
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

      <label>
        2. What do you see?
        <textarea
          value={transcript}
          onChange={(event) => setTranscript(event.target.value)}
          maxLength={2000}
          rows={3}
          placeholder="Collar pe stain hai, tag missing hai"
        />
      </label>

      <button type="submit" className="primary" disabled={!ready}>
        {saving ? 'Checking…' : 'Check inspection'}
      </button>

      <div role="status">
        {error && <p className="note note-error">{error}</p>}
        {result && (
          <>
            <p className="note">
              Proposal #{result.id} for {result.order_id}. <strong>Not approved yet.</strong>
            </p>
            <Proposal inspection={result} />
          </>
        )}
      </div>
    </form>
  )
}
