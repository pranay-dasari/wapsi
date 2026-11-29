import { useEffect, useState } from 'react'

function useHealth() {
  const [health, setHealth] = useState({ state: 'loading' })

  useEffect(() => {
    fetch('/api/health')
      .then((res) => {
        if (!res.ok) throw new Error(`HTTP ${res.status}`)
        return res.json()
      })
      .then((body) => setHealth({ state: 'ready', keySet: body.key_set }))
      .catch(() => setHealth({ state: 'error' }))
  }, [])

  return health
}

function StatusBanner({ health }) {
  if (health.state === 'loading') {
    return <p className="banner">Checking server…</p>
  }
  if (health.state === 'error') {
    return <p className="banner banner-error">Cannot reach the server. Reload to try again.</p>
  }
  if (!health.keySet) {
    return (
      <p className="banner banner-warn">
        <strong>Key not set.</strong> Speech will be read by simple keyword rules, not by AI.
      </p>
    )
  }
  return <p className="banner">Key set.</p>
}

export default function App() {
  const health = useHealth()

  return (
    <main>
      <header>
        <h1>WAPSI</h1>
        <p>Returns inspection by voice</p>
      </header>
      <StatusBanner health={health} />
      <section className="card">
        <h2>New inspection</h2>
        <p className="muted">Not built yet. Sample orders arrive in the next step.</p>
      </section>
    </main>
  )
}
