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
  const [loaded, setLoaded] = useState(false)
  const [error, setError] = useState(null)

  const loadHistory = useCallback(() => {
    getInspections()
      .then((records) => {
        setInspections(records)
        setLoaded(true)
      })
      .catch((problem) => setError(problem.message))
  }, [])

  // Put one new or changed record into the list straight away.
  const upsert = useCallback((record) => {
    setInspections((list) =>
      list.some((item) => item.id === record.id)
        ? list.map((item) => (item.id === record.id ? record : item))
        : [record, ...list],
    )
  }, [])

  // order ID -> number of its approved inspection
  const approved = new Map(
    inspections.filter((item) => item.status === 'approved').map((item) => [item.order_id, item.id]),
  )
  const records = { inspections, approved, onChanged: upsert, onStale: loadHistory }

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
    <>
      <header className="topbar">
        <div className="wrap">
          <img src="/favicon.svg" alt="" width="40" height="40" />
          <div>
            <h1>WAPSI</h1>
            <p>Returns inspection by voice</p>
          </div>
        </div>
      </header>
      <main className="wrap">
        {error ? (
          <p className="banner banner-error">{error} Reload to try again.</p>
        ) : (
          <StatusBanner health={health} />
        )}
        <div className="layout">
          <div>
            <NewInspection orders={orders} {...records} />
          </div>
          <History orders={orders} loaded={loaded} {...records} />
        </div>
      </main>
    </>
  )
}
