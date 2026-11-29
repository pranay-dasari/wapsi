export const OBSERVATIONS = {
  stain: 'Stain',
  tear: 'Tear',
  missing_tag: 'Missing tag',
  wrong_item: 'Wrong item',
  wrong_colour: 'Wrong colour',
  loose_thread: 'Loose thread',
  other_damage: 'Other problem',
}

export const LOCATIONS = {
  collar: 'कॉलर',
  sleeve: 'आस्तीन',
  pocket: 'जेब',
  neck: 'गला',
  button: 'बटन',
  zip: 'ज़िप',
  front: 'आगे',
  back: 'पीछे',
  hem: 'नीचे',
  shoulder: 'कंधा',
  cuff: 'कफ़',
  stitching: 'सिलाई',
}

export const ITEM_MATCH = { yes: 'Yes', no: 'No', unsure: 'Unsure' }

export const ACTIONS = {
  restock: 'Restock',
  claim_draft: 'Claim draft',
  manual_review: 'Manual review',
}

const HINDI = {
  observations: {
    stain: 'दाग',
    tear: 'फटा हुआ',
    missing_tag: 'टैग गायब',
    wrong_item: 'गलत सामान',
    wrong_colour: 'गलत रंग',
    loose_thread: 'निकला हुआ धागा',
    other_damage: 'अन्य खराबी',
  },
  match: { yes: 'हाँ', no: 'नहीं', unsure: 'पक्का नहीं' },
  actions: { restock: 'वापस स्टॉक में', claim_draft: 'क्लेम ड्राफ्ट', manual_review: 'हाथ से जाँच' },
}

// The sentence spoken back to the person at the returns table.
export function readBack(inspection, lang) {
  const hindi = lang === 'hi-IN'
  const seen = inspection.observations.map(({ type, location }) => {
    const name = hindi ? HINDI.observations[type] : OBSERVATIONS[type]
    if (!location) return name
    return hindi ? `${LOCATIONS[location] ?? location} पर ${name}` : `${name} at ${location}`
  })
  if (hindi) {
    return [
      `देखा गया: ${seen.join(', ') || 'कुछ दर्ज नहीं'}.`,
      `सही सामान: ${HINDI.match[inspection.item_match]}.`,
      `सुझाव: ${HINDI.actions[inspection.proposed_action]}.`,
      'अभी मंज़ूर नहीं हुआ है.',
    ].join(' ')
  }
  return [
    `Observations: ${seen.join(', ') || 'none recorded'}.`,
    `Item match: ${ITEM_MATCH[inspection.item_match]}.`,
    `Proposed action: ${ACTIONS[inspection.proposed_action]}.`,
    'Not approved yet.',
  ].join(' ')
}
