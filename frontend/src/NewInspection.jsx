import { useState } from 'react'
import { createInspection } from './api.js'

export default function NewInspection({ orders, onSaved }) {
  const [orderId, setOrderId] = useState('')
  const [transcript, setTranscript] = useState('')
  const [saving, setSaving] = useState(false)
  const [message, setMessage] = useState(null)

  const ready = orderId.trim() !== '' && transcript.trim() !== '' && !saving

  async function save(event) {
    event.preventDefault()
    setSaving(true)
    setMessage(null)
    try {
      const saved = await createInspection(orderId, transcript)
      setTranscript('')
      setOrderId('')
      setMessage({ text: `Draft #${saved.id} saved for ${saved.order_id}. Not final.` })
      onSaved()
    } catch (error) {
      setMessage({ text: error.message, isError: true })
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
        {saving ? 'Saving…' : 'Save draft'}
      </button>

      {message && (
        <p role="status" className={message.isError ? 'note note-error' : 'note'}>
          {message.text}
        </p>
      )}
    </form>
  )
}
