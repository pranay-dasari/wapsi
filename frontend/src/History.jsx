import Decision from './Decision.jsx'
import { ACTIONS } from './labels.js'
import Proposal from './Proposal.jsx'
import { SavedVideo } from './VideoEvidence.jsx'

const STATUS_LABELS = {
  draft: 'Draft, not analysed',
  proposed: 'Proposed, not approved',
  approved: 'Approved',
  rejected: 'Rejected',
}

export default function History({ orders, loaded, inspections, approved, onChanged, onStale }) {
  const products = new Map(orders.map((order) => [order.id, order.product]))

  return (
    <section className="card history-card">
      <div className="row">
        <h2>History</h2>
        {inspections.length > 0 && <span className="count">{inspections.length}</span>}
      </div>
      {!loaded && <p className="muted">Loading…</p>}
      {loaded && inspections.length === 0 && (
        <p className="empty">No inspections yet. Your saved records will appear here.</p>
      )}
      <ul className="history">
        {inspections.map((item) => (
          <li key={item.id}>
            <details>
              <summary>
                <span className="row">
                  <strong>
                    #{item.id} · {item.order_id}
                  </strong>
                  <span className={`status status-${item.status}`}>{STATUS_LABELS[item.status]}</span>
                </span>
                <span className="muted">
                  {products.get(item.order_id) ?? 'Unknown order'}
                  {item.proposed_action && ` · ${ACTIONS[item.proposed_action]}`}
                  {item.video_path && ' · video'}
                </span>
                <time className="muted" dateTime={item.created_at}>
                  {new Date(item.created_at).toLocaleString('en-IN')}
                </time>
              </summary>
              <p className="quote">{item.transcript}</p>
              {item.corrections.map((correction, index) => (
                <p className="muted" key={index}>
                  Correction: {correction}
                </p>
              ))}
              <Proposal inspection={item} />
              <SavedVideo inspection={item} />
              <Decision
                inspection={item}
                approvedId={approved.get(item.order_id)}
                onChanged={onChanged}
                onStale={onStale}
              />
            </details>
          </li>
        ))}
      </ul>
    </section>
  )
}
