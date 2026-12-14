import { useCallback, useEffect, useRef, useState } from 'react'
import type { FormEvent } from 'react'
import { api, ApiError } from './api'
import type { Session } from './api'
import Users from './Users'
import Checklists from './Checklists'

function SignIn({ onSignIn }: { onSignIn: (session: Session) => void }) {
  const [username, setUsername] = useState('')
  const [password, setPassword] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setBusy(true)
    setError('')
    try {
      const session = await api<Session>('/auth/login', {
        method: 'POST', body: JSON.stringify({ username, password }),
      })
      setPassword('')
      onSignIn(session)
    } catch (error) {
      setError(error instanceof Error ? error.message : 'Could not sign in.')
      setPassword('')
    } finally { setBusy(false) }
  }

  return (
    <section className="sign-in" aria-labelledby="sign-in-title">
      <h1 id="sign-in-title">Sign in</h1>
      <p className="muted">Use the account provided by your administrator.</p>
      <form onSubmit={(event) => void submit(event)}>
        <label htmlFor="username">Username</label>
        <input id="username" name="username" autoComplete="username" autoCapitalize="none" spellCheck={false}
          required maxLength={32} value={username} onChange={(event) => setUsername(event.target.value)} />
        <label htmlFor="password">Password</label>
        <input id="password" name="password" type="password" autoComplete="current-password"
          required maxLength={128} value={password} onChange={(event) => setPassword(event.target.value)} />
        {error && <p className="error" role="alert">{error}</p>}
        <button className="primary" type="submit" disabled={busy}>{busy ? 'Signing in...' : 'Sign in'}</button>
      </form>
    </section>
  )
}

export default function App() {
  const [session, setSession] = useState<Session | null>(null)
  const sessionRef = useRef<Session | null>(null)
  const sessionRevision = useRef(0)
  const dirtyRef = useRef(false)
  const dirtyChanged = useCallback((dirty: boolean) => { dirtyRef.current = dirty }, [])

  function confirmLeave() {
    return !dirtyRef.current || window.confirm('Discard unsaved changes?')
  }

  useEffect(() => {
    const warn = (event: BeforeUnloadEvent) => {
      if (dirtyRef.current) { event.preventDefault(); event.returnValue = '' }
    }
    window.addEventListener('beforeunload', warn)
    return () => window.removeEventListener('beforeunload', warn)
  }, [])
  const [loading, setLoading] = useState(true)
  const [notice, setNotice] = useState('')
  const [error, setError] = useState('')
  const [signingOut, setSigningOut] = useState(false)
  const [view, setView] = useState<'checklists' | 'users'>('checklists')

  const updateSession = useCallback((value: Session | null) => {
    sessionRevision.current += 1
    sessionRef.current = value
    setSession(value)
  }, [])

  const sessionEnded = useCallback(() => {
    updateSession(null)
    setNotice('Your session has ended. Please sign in again.')
    setError('')
  }, [updateSession])

  useEffect(() => {
    let active = true
    let checking = false
    async function refresh() {
      if (checking) return
      checking = true
      const revision = sessionRevision.current
      try {
        const current = await api<Session>('/auth/me')
        if (active && revision === sessionRevision.current) { updateSession(current); setError('') }
      } catch (error) {
        if (active && revision === sessionRevision.current) {
          if (error instanceof ApiError && error.status === 401) {
            if (sessionRef.current) sessionEnded()
            else updateSession(null)
          } else setError('Could not check your session. Please try again.')
        }
      } finally {
        checking = false
        if (active) setLoading(false)
      }
    }
    void refresh()
    const onFocus = () => { void refresh() }
    const onVisibility = () => { if (!document.hidden) void refresh() }
    window.addEventListener('focus', onFocus)
    document.addEventListener('visibilitychange', onVisibility)
    const timer = window.setInterval(() => { if (!document.hidden && sessionRef.current) void refresh() }, 30000)
    return () => {
      active = false
      window.clearInterval(timer)
      window.removeEventListener('focus', onFocus)
      document.removeEventListener('visibilitychange', onVisibility)
    }
  }, [updateSession, sessionEnded])

  function signedIn(value: Session) {
    updateSession(value)
    setView(value.user.role === 'admin' ? 'users' : 'checklists')
    setNotice('')
    setError('')
  }

  async function signOut() {
    if (!session || !confirmLeave()) return
    setSigningOut(true)
    setError('')
    try {
      await api<void>('/auth/logout', { method: 'POST' }, session.csrf_token)
      updateSession(null)
      setNotice('You have signed out.')
    } catch (error) {
      if (error instanceof ApiError && error.status === 401) sessionEnded()
      else setError(error instanceof Error ? error.message : 'Could not sign out. Try again.')
    } finally { setSigningOut(false) }
  }

  return (
    <div className="shell">
      <header className="header">
        <a className="wordmark" href="/" onClick={(event) => { if (!confirmLeave()) event.preventDefault() }}>BeforeSubmit</a>
        {session && <div className="account"><span>{session.user.username}</span>
          <button className="text-button" type="button" disabled={signingOut} onClick={() => void signOut()}>
            {signingOut ? 'Signing out...' : 'Sign out'}
          </button></div>}
      </header>
      <main>
        {error && <p className="banner error" role="alert">{error}</p>}
        {notice && !session && <p className="banner" role="status">{notice}</p>}
        {loading ? <p className="loading" role="status">Loading...</p> : !session ? <SignIn onSignIn={signedIn} /> : <>
          {session.user.role === 'admin' && <nav className="tabs" aria-label="Workspace">
            <button type="button" aria-current={view === 'checklists' ? 'page' : undefined} onClick={() => { if (view === 'checklists' || confirmLeave()) setView('checklists') }}>Checklists</button>
            <button type="button" aria-current={view === 'users' ? 'page' : undefined} onClick={() => { if (view === 'users' || confirmLeave()) setView('users') }}>Users</button>
          </nav>}
          {session.user.role === 'admin' && view === 'users' ? <Users session={session} onSessionEnded={sessionEnded} /> :
            <Checklists key={session.user.id} csrf={session.csrf_token} onSessionEnded={sessionEnded} onDirtyChange={dirtyChanged} />}
        </>}
      </main>
    </div>
  )
}
