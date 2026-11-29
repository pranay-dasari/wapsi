import { ACTIONS, ITEM_MATCH, OBSERVATIONS } from './labels.js'

const SOURCES = {
  rules: 'Read by keyword rules, not AI',
  model: 'Suggested by a language model, check it',
}

function describe(observations) {
  if (observations.length === 0) return 'None recorded'
  return observations
    .map(({ type, location }) => {
      const name = OBSERVATIONS[type] ?? type
      return location ? `${name} (${location})` : name
    })
    .join(', ')
}

export default function Proposal({ inspection }) {
  // Drafts saved before analysis existed have nothing to show.
  if (!inspection.proposed_action) return null

  return (
    <div className="proposal">
      <span className="source">{SOURCES[inspection.source]}</span>
      <dl>
        <dt>Observations</dt>
        <dd>{describe(inspection.observations)}</dd>
        <dt>Item match</dt>
        <dd>{ITEM_MATCH[inspection.item_match]}</dd>
        <dt>Proposed action</dt>
        <dd>
          <strong>{ACTIONS[inspection.proposed_action]}</strong>
        </dd>
      </dl>
      <p className="muted">{inspection.reason}</p>
    </div>
  )
}
