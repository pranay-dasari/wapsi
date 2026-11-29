import { useCallback, useEffect, useState } from 'react'
import { getHealth, getInspections, getOrders } from './api.js'
import History from './History.jsx'
import NewInspection from './NewInspection.jsx'

function StatusBanner({ health }) {
  if (!health) return <p className="banner">Checking server…</p>
  if (!health.key_set) {
    return (
      <p className="banner banner-warn">
        <strong>Key not set.</strong> Speech will be read by simple keyword rules, not by AI.
      </p>
    )
  }
  if (!health.model_ready) {
    return (
      <p className="banner banner-warn">
        <strong>Key set, but LLM_BASE_URL or LLM_MODEL is missing.</strong> Using keyword rules, not AI.
      </p>
    )
  }
  return (
    <p className="banner">
      <strong>Model configured.</strong> The transcript (never the video) is sent to it. It only suggests.
    </p>
  )
}

export default function App() {
  const [health, setHealth] = useState(null)
  const [orders, setOrders] = useState([])
  const [inspections, setInspections] = useState([])
  const [error, setError] = useState(null)

  const loadHistory = useCallback(() => {
    getInspections()
      .then(setInspections)
      .catch((problem) => setError(problem.message))
  }, [])

  useEffect(() => {
    Promise.all([getHealth(), getOrders()])
      .then(([healthBody, orderList]) => {
        setHealth(healthBody)
        setOrders(orderList)
      })
      .catch((problem) => setError(problem.message))
    loadHistory()
  }, [loadHistory])

  return (
    <main>
      <header>
        <h1>WAPSI</h1>
        <p>Returns inspection by voice</p>
      </header>
      {error ? (
        <p className="banner banner-error">{error} Reload to try again.</p>
      ) : (
        <StatusBanner health={health} />
      )}
      <NewInspection orders={orders} onSaved={loadHistory} />
      <History orders={orders} inspections={inspections} />
    </main>
  )
}
