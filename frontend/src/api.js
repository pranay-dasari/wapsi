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

export const createInspection = (orderId, transcript) =>
  post('/api/inspections', { order_id: orderId, transcript })

export const correctInspection = (id, text) => post(`/api/inspections/${id}/correct`, { text })
