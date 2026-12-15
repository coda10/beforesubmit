import { useEffect, useState } from 'react'
import type { FormEvent } from 'react'
import { api, ApiError } from './api'
import type { Checklist, ChecklistPage, ChecklistProps, ChecklistSummary } from './checklistTypes'
import ChecklistDetail from './ChecklistDetail'

function NewChecklist({ csrf, onSessionEnded, onDirtyChange, onCreated, onBack }: ChecklistProps & {
  onCreated: (checklist: Checklist) => void
  onBack: () => void
}) {
  const [title, setTitle] = useState('')
  const [instructions, setInstructions] = useState('')
  const [saving, setSaving] = useState(false)
  const [automatic, setAutomatic] = useState(true)
  const [error, setError] = useState('')
  const dirty = Boolean(title || instructions)
  useEffect(() => {
    onDirtyChange(dirty)
    return () => onDirtyChange(false)
  }, [dirty, onDirtyChange])

  async function create(useModel: boolean) {
    setAutomatic(useModel)
    setSaving(true)
    setError('')
    try {
      const checklist = await api<Checklist>(useModel ? '/checklists/generate' : '/checklists', {
        method: 'POST', body: JSON.stringify(useModel ? { title, instructions } : { title, instructions, items: [] }),
        signal: AbortSignal.timeout(useModel ? 305000 : 10000),
      }, csrf)
      onDirtyChange(false)
      onCreated(checklist)
    } catch (error) {
      if (error instanceof ApiError && error.status === 401) onSessionEnded()
      else setError(error instanceof Error ? error.message : 'Could not create the checklist.')
    } finally { setSaving(false) }
  }

  return <section className="workspace">
    <button className="text-button back-link" type="button" disabled={saving} onClick={() => {
      if (!dirty || window.confirm('Discard unsaved changes?')) onBack()
    }}>Back to checklists</button>
    <h1>New checklist</h1>
    <p className="muted section-description">Paste your instructions to draft a checklist. Review the requirements before using it.</p>
    <form className="checklist-form" onSubmit={(event: FormEvent<HTMLFormElement>) => { event.preventDefault(); void create(true) }}>
      <fieldset disabled={saving}>
        <label htmlFor="checklist-title">Title</label>
        <input id="checklist-title" required maxLength={120} value={title} onChange={(event) => setTitle(event.target.value)} />
        <label htmlFor="instructions">Instructions</label>
        <textarea id="instructions" required maxLength={20000} rows={12} aria-describedby="instructions-hint"
          value={instructions} onChange={(event) => setInstructions(event.target.value)} />
        <p className="field-hint" id="instructions-hint">Paste only instructions you can share. Remove names and personal details. Up to 20,000 characters.</p>
        {error && <p className="error" role="alert">{error}</p>}
        <div className="actions">
          <button className="primary" type="submit">{saving && automatic ? 'Preparing checklist...' : 'Generate checklist'}</button>
          <button type="button" onClick={(event) => { if (event.currentTarget.form?.reportValidity()) void create(false) }}>
            {saving && !automatic ? 'Creating...' : 'Create manually'}
          </button>
        </div>
      </fieldset>
    </form>
  </section>
}

export default function Checklists(props: ChecklistProps) {
  const [screen, setScreen] = useState<'list' | 'new' | 'detail'>('list')
  const [opened, setOpened] = useState<{ id: string; initial?: Checklist } | null>(null)
  const [checklists, setChecklists] = useState<ChecklistSummary[]>([])
  const [nextOffset, setNextOffset] = useState<number | null>(null)
  const [loading, setLoading] = useState(true)
  const [loadingMore, setLoadingMore] = useState(false)
  const [error, setError] = useState('')
  const [attempt, setAttempt] = useState(0)

  useEffect(() => {
    if (screen !== 'list') return
    let active = true
    setLoading(true)
    setError('')
    void api<ChecklistPage>('/checklists').then((page) => {
      if (active) { setChecklists(page.checklists); setNextOffset(page.next_offset) }
    }).catch((error: unknown) => {
      if (!active) return
      if (error instanceof ApiError && error.status === 401) props.onSessionEnded()
      else setError(error instanceof Error ? error.message : 'Could not load checklists.')
    }).finally(() => { if (active) setLoading(false) })
    return () => { active = false }
  }, [screen, attempt, props.onSessionEnded])

  function back() {
    props.onDirtyChange(false)
    setOpened(null)
    setScreen('list')
  }

  async function loadMore() {
    if (nextOffset === null) return
    setLoadingMore(true)
    setError('')
    try {
      const page = await api<ChecklistPage>(`/checklists?offset=${nextOffset}`)
      setChecklists((current) => [...current, ...page.checklists.filter((item) => !current.some((old) => old.id === item.id))])
      setNextOffset(page.next_offset)
    } catch (error) {
      if (error instanceof ApiError && error.status === 401) props.onSessionEnded()
      else setError(error instanceof Error ? error.message : 'Could not load checklists.')
    } finally { setLoadingMore(false) }
  }

  if (screen === 'new') return <NewChecklist {...props} onBack={back} onCreated={(checklist) => {
    setOpened({ id: checklist.id, initial: checklist }); setScreen('detail')
  }} />
  if (screen === 'detail' && opened) return <ChecklistDetail key={opened.id} {...props} {...opened} onBack={back} />

  return <section className="workspace" aria-labelledby="checklists-title">
    <div className="workspace-heading"><h1 id="checklists-title">Checklists</h1>
      <button className="primary" type="button" onClick={() => setScreen('new')}>New checklist</button></div>
    {error && <p className="error" role="alert">{error} <button className="text-button" type="button" onClick={() => setAttempt((value) => value + 1)}>Try again</button></p>}
    {loading ? <p className="muted" role="status">Loading checklists...</p> : error && checklists.length === 0 ? null : checklists.length === 0 ?
      <div className="empty-state"><h2>No checklists yet</h2><p className="muted">Start with an assignment's instructions.</p></div> :
      <ul className="checklist-list">{checklists.map((checklist) => <li key={checklist.id}>
        <button type="button" className="checklist-row" onClick={() => { setOpened({ id: checklist.id }); setScreen('detail') }}>
          <span className="checklist-name">{checklist.title}</span>
          <span className="checklist-meta">{checklist.item_count === 0 ? 'No requirements yet' : `${checklist.completed_count} of ${checklist.item_count} done`}</span>
          <time dateTime={checklist.updated_at}>{new Date(checklist.updated_at).toLocaleDateString(undefined, { month: 'short', day: 'numeric' })}</time>
        </button>
      </li>)}</ul>}
    {nextOffset !== null && !loading && <button type="button" className="load-more" disabled={loadingMore} onClick={() => void loadMore()}>{loadingMore ? 'Loading...' : 'Load more'}</button>}
  </section>
}
