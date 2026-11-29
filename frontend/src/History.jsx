import Proposal from './Proposal.jsx'
import { SavedVideo } from './VideoEvidence.jsx'

const STATUS_LABELS = {
  draft: 'Draft, not analysed',
  proposed: 'Proposed, not approved',
  approved: 'Approved',
  rejected: 'Rejected',
}

export default function History({ orders, inspections }) {
  const products = new Map(orders.map((order) => [order.id, order.product]))

  return (
    <section className="card">
      <h2>History</h2>
      {inspections.length === 0 && <p className="muted">No inspections yet.</p>}
      <ul className="history">
        {inspections.map((item) => (
          <li key={item.id}>
            <div className="row">
              <strong>
                #{item.id} · {item.order_id}
              </strong>
              <span className={`status status-${item.status}`}>{STATUS_LABELS[item.status]}</span>
            </div>
            <span className="muted">{products.get(item.order_id) ?? 'Unknown order'}</span>
            <p>{item.transcript}</p>
            {item.corrections.map((correction, index) => (
              <p className="muted" key={index}>
                Correction: {correction}
              </p>
            ))}
            <Proposal inspection={item} />
            <SavedVideo inspection={item} />
            <time className="muted" dateTime={item.created_at}>
              {new Date(item.created_at).toLocaleString('en-IN')}
            </time>
          </li>
        ))}
      </ul>
    </section>
  )
}
