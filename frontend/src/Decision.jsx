import { useState } from 'react'
import { decideInspection } from './api.js'
import { ACTIONS } from './labels.js'
import { stopSpeaking } from './speech.js'

const AFTER_APPROVAL = {
  restock: 'No stock system was updated.',
  claim_draft: 'No claim was filed anywhere.',
  manual_review: 'Check the item by hand.',
}

// What the record's state means, and the Approve and Reject buttons while it is open.
export default function Decision({ inspection, approvedId, onChanged, onStale }) {
  const [sending, setSending] = useState(null)
  const [error, setError] = useState(null)
  const { id, status, proposed_action: action, decided_at: decidedAt } = inspection
  const when = decidedAt && new Date(decidedAt).toLocaleString('en-IN')

  async function decide(decision) {
    stopSpeaking()
    setSending(decision)
    setError(null)
    try {
      onChanged(await decideInspection(id, decision))
    } catch (problem) {
      setError(problem.message)
      onStale() // it may have been decided elsewhere
    } finally {
      setSending(null)
    }
  }

  if (status === 'approved') {
    return (
      <p role="status" className="outcome outcome-approved">
        <strong>Approved and saved: {ACTIONS[action]}.</strong> {when}. {AFTER_APPROVAL[action]}
      </p>
    )
  }
  if (status === 'rejected') {
    return (
      <p role="status" className="outcome outcome-rejected">
        <strong>Rejected.</strong> {when}. The proposed action was not accepted.
      </p>
    )
  }
  if (status !== 'proposed') return null

  const blocked = approvedId !== undefined
  return (
    <div className="decision">
      {blocked && (
        <p className="outcome outcome-warn">
          This order already has an approved inspection (#{approvedId}). This one cannot be approved.
        </p>
      )}
      <div className="row buttons">
        <button type="button" className="approve" disabled={blocked || sending} onClick={() => decide('approve')}>
          {sending === 'approve' ? 'Approving…' : `Approve: ${ACTIONS[action]}`}
        </button>
        <button type="button" className="reject" disabled={Boolean(sending)} onClick={() => decide('reject')}>
          {sending === 'reject' ? 'Rejecting…' : 'Reject'}
        </button>
      </div>
      {error && (
        <p role="alert" className="note note-error">
          {error}
        </p>
      )}
    </div>
  )
}
