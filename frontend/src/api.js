async function request(path, options) {
  let response
  try {
    response = await fetch(path, options)
  } catch {
    throw new Error('Cannot reach the server.')
  }
  if (!response.ok) {
    const body = await response.json().catch(() => null)
    // Our own refusals carry a sentence; validation errors carry a list.
    const detail = typeof body?.detail === 'string' ? body.detail : null
    throw new Error(detail ?? `The server refused the request (HTTP ${response.status}).`)
  }
  return response.json()
}

export const getHealth = () => request('/api/health')
export const getOrders = () => request('/api/orders')
export const getInspections = () => request('/api/inspections')

const post = (path, body) =>
  request(path, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  })

// A form, because it may carry the video. Only the transcript is analysed.
export function createInspection(orderId, transcript, video) {
  const form = new FormData()
  form.set('order_id', orderId)
  form.set('transcript', transcript)
  if (video) form.set('video', video)
  return request('/api/inspections', { method: 'POST', body: form })
}

export const decideInspection = (id, decision) => post(`/api/inspections/${id}/decision`, { decision })

export const correctInspection = (id, text) => post(`/api/inspections/${id}/correct`, { text })
