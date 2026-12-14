import { useEffect, useState } from 'react'

type Connection = 'checking' | 'connected' | 'database-offline' | 'api-offline'

const connectionText: Record<Connection, { title: string; detail: string }> = {
  checking: {
    title: 'Checking your local setup',
    detail: 'Connecting to the application and database.',
  },
  connected: {
    title: 'Your local setup is connected',
    detail: 'The application can reach the API and MongoDB.',
  },
  'database-offline': {
    title: 'The database is unavailable',
    detail: 'The API is responding. Start MongoDB, then check again.',
  },
  'api-offline': {
    title: 'The application cannot reach the API',
    detail: 'Start the Python backend, then check again.',
  },
}

export default function App() {
  const [connection, setConnection] = useState<Connection>('checking')
  const [attempt, setAttempt] = useState(0)

  useEffect(() => {
    const controller = new AbortController()
    let active = true
    const timeout = window.setTimeout(() => controller.abort(), 5000)
    setConnection('checking')

    async function checkConnection() {
      try {
        const response = await fetch('/api/health', { signal: controller.signal })
        const body: unknown = await response.json()
        let next: Connection = 'api-offline'
        if (typeof body === 'object' && body !== null && 'status' in body && 'database' in body) {
          if (response.ok && body.status === 'healthy' && body.database === 'connected') {
            next = 'connected'
          } else if (response.status === 503 && body.status === 'degraded' && body.database === 'disconnected') {
            next = 'database-offline'
          }
        }
        if (active) setConnection(next)
      } catch {
        if (active) setConnection('api-offline')
      } finally {
        window.clearTimeout(timeout)
      }
    }

    void checkConnection()
    return () => {
      active = false
      window.clearTimeout(timeout)
      controller.abort()
    }
  }, [attempt])

  const status = connectionText[connection]

  return (
    <div className="page">
      <header className="site-header">
        <a className="brand" href="/" aria-label="BeforeSubmit home">
          <span className="brand-mark" aria-hidden="true">✓</span>
          BeforeSubmit
        </a>
        <span className="environment-label">Local development</span>
      </header>

      <main>
        <section className="intro" aria-labelledby="page-title">
          <p className="eyebrow">A little clarity before the deadline</p>
          <h1 id="page-title">Catch the small things<br />before you submit.</h1>
          <p className="intro-copy">
            Turn assignment instructions into a clear checklist, with the original
            requirements close at hand. Review it once. Come back when you need it.
          </p>
        </section>

        <section className="connection-panel" aria-labelledby="connection-heading">
          <div className="panel-topline">
            <span className="eyebrow">Phase 1 / Local foundation</span>
            <span className={`status-dot ${connection}`} aria-hidden="true" />
          </div>
          <div role="status" aria-live="polite" aria-atomic="true">
            <h2 id="connection-heading">{status.title}</h2>
            <p>{status.detail}</p>
          </div>
          <button
            type="button"
            disabled={connection === 'checking'}
            onClick={() => setAttempt((value) => value + 1)}
          >
            {connection === 'checking' ? 'Checking…' : 'Check connection again'}
          </button>
          <p className="development-note">
            This is the foundation screen. Accounts and checklist creation are coming in later phases.
          </p>
        </section>

        <section className="workflow" aria-label="Planned checklist workflow">
          <article><span className="step-number">01</span><h2>Bring the instructions</h2><p>Start with the assignment brief, with personal details removed.</p></article>
          <article><span className="step-number">02</span><h2>Review the requirements</h2><p>Check each suggested item against its supporting passage.</p></article>
          <article><span className="step-number">03</span><h2>Return with confidence</h2><p>Save your checklist and keep track of what still needs attention.</p></article>
        </section>
      </main>
      <footer>BeforeSubmit <span aria-hidden="true">/</span> One requirement at a time.</footer>
    </div>
  )
}
