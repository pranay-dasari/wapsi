import { ACTIONS, ITEM_MATCH, OBSERVATIONS } from './labels.js'

const SOURCES = {
  rules: 'Read by keyword rules, not AI',
  model: 'Suggested by a language model, check it',
}

export default function Proposal({ inspection }) {
  // Drafts saved before analysis existed have nothing to show.
  if (!inspection.proposed_action) return null
  const { observations, item_match: match, proposed_action: action } = inspection

  return (
    <div className={`proposal tone-${action}`}>
      <div className="verdict">
        <span className="eyebrow">Proposed action</span>
        <strong>{ACTIONS[action]}</strong>
        <p>{inspection.reason}</p>
      </div>
      <dl>
        <dt>Observations</dt>
        <dd className="chips">
          {observations.length === 0 && <span className="chip">None recorded</span>}
          {observations.map(({ type, location }) => (
            <span className="chip" key={`${type}-${location}`}>
              {OBSERVATIONS[type] ?? type}
              {location && <em> {location}</em>}
            </span>
          ))}
        </dd>
        <dt>Item match</dt>
        <dd>
          <span className={`chip match-${match}`}>{ITEM_MATCH[match]}</span>
        </dd>
      </dl>
      <span className="source">{SOURCES[inspection.source]}</span>
    </div>
  )
}
