import { useCallback, useEffect, useState } from 'react'
import type { FormEvent } from 'react'
import { api, ApiError } from './api'
import type { Session, User } from './api'

export default function Users({ session, onSessionEnded }: { session: Session; onSessionEnded: () => void }) {
  const [users, setUsers] = useState<User[]>([])
  const [loading, setLoading] = useState(true)
  const [loadFailed, setLoadFailed] = useState(false)
  const [username, setUsername] = useState('')
  const [password, setPassword] = useState('')
  const [creating, setCreating] = useState(false)
  const [deleting, setDeleting] = useState<string | null>(null)
  const [confirming, setConfirming] = useState<string | null>(null)
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')
  const [attempt, setAttempt] = useState(0)

  const showError = useCallback((error: unknown) => {
    if (error instanceof ApiError && error.status === 401) onSessionEnded()
    else setError(error instanceof Error ? error.message : 'Something went wrong. Please try again.')
  }, [onSessionEnded])

  useEffect(() => {
    let active = true
    setLoading(true)
    setLoadFailed(false)
    setError('')
    void api<{ users: User[] }>('/admin/users').then((result) => {
      if (active) setUsers(result.users)
    }).catch((error: unknown) => { if (active) { setLoadFailed(true); showError(error) } })
      .finally(() => { if (active) setLoading(false) })
    return () => { active = false }
  }, [attempt, showError])

  async function create(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setCreating(true)
    setError('')
    setNotice('')
    try {
      const user = await api<User>('/admin/users', {
        method: 'POST', body: JSON.stringify({ username, password }),
      }, session.csrf_token)
      setUsers((current) => [...current, user].sort((a, b) => a.username.localeCompare(b.username)))
      setUsername('')
      setPassword('')
      setNotice(`Created ${user.username}.`)
    } catch (error) { showError(error) }
    finally { setCreating(false) }
  }

  async function remove(user: User) {
    setDeleting(user.id)
    setError('')
    setNotice('')
    try {
      await api<void>(`/admin/users/${user.id}`, { method: 'DELETE' }, session.csrf_token)
      setUsers((current) => current.filter((item) => item.id !== user.id))
      setConfirming(null)
      setNotice(`Deleted ${user.username}.`)
    } catch (error) { showError(error) }
    finally { setDeleting(null) }
  }

  return (
    <section className="workspace" aria-labelledby="users-title">
      <h1 id="users-title">Users</h1>
      <p className="muted section-description">Create and manage accounts.</p>
      {error && <p className="error" role="alert">{error} <button className="text-button" type="button" onClick={() => setAttempt((value) => value + 1)}>Reload users</button></p>}
      {notice && <p className="notice" role="status">{notice}</p>}
      <div className="users-layout">
        <section className="new-user" aria-labelledby="new-user-title">
          <h2 id="new-user-title">New user</h2>
          <form onSubmit={(event) => void create(event)}>
            <label htmlFor="new-username">Username</label>
            <input id="new-username" name="new-username" autoComplete="off" autoCapitalize="none" spellCheck={false}
              required minLength={3} maxLength={32} pattern="[A-Za-z0-9][A-Za-z0-9_.\-]{2,31}"
              aria-describedby="username-hint" value={username} onChange={(event) => setUsername(event.target.value)} />
            <p className="field-hint" id="username-hint">3-32 characters. Letters, numbers, dots, underscores or hyphens; start with a letter or number.</p>
            <label htmlFor="new-password">Password</label>
            <input id="new-password" name="new-password" type="password" autoComplete="new-password"
              required minLength={10} maxLength={128} aria-describedby="password-hint"
              value={password} onChange={(event) => setPassword(event.target.value)} />
            <p className="field-hint" id="password-hint">10-128 characters.</p>
            <button className="primary" type="submit" disabled={creating}>{creating ? 'Creating...' : 'Create user'}</button>
          </form>
        </section>
        <section className="user-list" aria-labelledby="existing-users-title">
          <div className="list-heading"><h2 id="existing-users-title">Existing users</h2><span className="count">{users.length}</span></div>
          {loading ? <p className="muted" role="status">Loading users...</p> : loadFailed ? <p className="muted">Could not load users.</p> : users.length === 0 ? <p className="muted">No users yet.</p> :
            <ul>{users.map((user) => <li key={user.id}>
              <div className="user-row"><span>{user.username}</span>
                <button className="text-button danger" type="button" aria-label={`Delete ${user.username}`}
                  disabled={deleting !== null} onClick={() => setConfirming(user.id)}>Delete</button></div>
              {confirming === user.id && <div className="delete-confirm">
                <p>Delete {user.username}? They will be signed out and lose access.</p>
                <div className="actions">
                  <button type="button" disabled={deleting !== null} onClick={() => setConfirming(null)}>Cancel</button>
                  <button className="destructive" type="button" disabled={deleting !== null} onClick={() => void remove(user)}>
                    {deleting === user.id ? 'Deleting...' : 'Delete user'}
                  </button>
                </div>
              </div>}
            </li>)}</ul>}
        </section>
      </div>
    </section>
  )
}
