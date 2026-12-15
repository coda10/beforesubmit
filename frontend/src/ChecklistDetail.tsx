import { useEffect, useState } from 'react'
import type { FormEvent } from 'react'
import { api, ApiError } from './api'
import { contentOf } from './checklistTypes'
import type { Checklist, ChecklistContent, ChecklistItem, ChecklistProps } from './checklistTypes'

export default function ChecklistDetail({ id, initial, csrf, onSessionEnded, onDirtyChange, onBack }: ChecklistProps & {
  id: string; initial?: Checklist; onBack: () => void
}) {
  const [saved, setSaved] = useState<Checklist | null>(initial ?? null)
  const [draft, setDraft] = useState<ChecklistContent | null>(initial ? contentOf(initial) : null)
  const [editing, setEditing] = useState(Boolean(initial))
  const [loading, setLoading] = useState(!initial)
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')
  const [conflict, setConflict] = useState(false)
  const [confirmDelete, setConfirmDelete] = useState(false)
  const [attempt, setAttempt] = useState(0)
  const dirty = editing && saved !== null && draft !== null && JSON.stringify(draft) !== JSON.stringify(contentOf(saved))

  useEffect(() => {
    onDirtyChange(dirty)
    return () => onDirtyChange(false)
  }, [dirty, onDirtyChange])

  useEffect(() => {
    if (initial && attempt === 0) return
    let active = true
    setLoading(true)
    setError('')
    void api<Checklist>(`/checklists/${id}`).then((checklist) => {
      if (active) {
        setSaved(checklist); setDraft(contentOf(checklist)); setEditing(false); setConflict(false)
      }
    }).catch((error: unknown) => {
      if (!active) return
      if (error instanceof ApiError && error.status === 401) onSessionEnded()
      else setError(error instanceof Error ? error.message : 'Could not open the checklist.')
    }).finally(() => { if (active) setLoading(false) })
    return () => { active = false }
  }, [id, initial, attempt, onSessionEnded])

  function showError(error: unknown) {
    if (error instanceof ApiError && error.status === 401) onSessionEnded()
    else {
      setError(error instanceof Error ? error.message : 'Could not save changes.')
      if (error instanceof ApiError && error.status === 409) setConflict(true)
    }
  }

  async function persist(content: ChecklistContent) {
    if (!saved) return
    setSaving(true); setError(''); setNotice('')
    try {
      const checklist = await api<Checklist>(`/checklists/${id}`, {
        method: 'PUT', body: JSON.stringify({ ...content, revision: saved.revision }),
      }, csrf)
      setSaved(checklist); setDraft(contentOf(checklist)); setEditing(false); setConflict(false)
      onDirtyChange(false); setNotice('Saved.')
    } catch (error) { showError(error) }
    finally { setSaving(false) }
  }

  async function remove() {
    setSaving(true); setError('')
    try {
      await api<void>(`/checklists/${id}`, { method: 'DELETE' }, csrf)
      onDirtyChange(false); onBack()
    } catch (error) { showError(error) }
    finally { setSaving(false) }
  }

  function updateItem(itemId: string, change: Partial<ChecklistItem>) {
    setDraft((current) => current && ({ ...current, items: current.items.map((item) => item.id === itemId ? { ...item, ...change } : item) }))
  }

  function reload() {
    if (!dirty || window.confirm('Discard unsaved changes and reload?')) {
      setNotice(''); setAttempt((value) => value + 1)
    }
  }

  function back() {
    if (!dirty || window.confirm('Discard unsaved changes?')) onBack()
  }

  if (loading) return <section className="workspace"><p role="status">Loading checklist...</p></section>
  if (!saved || !draft) return <section className="workspace"><button type="button" className="text-button" onClick={onBack}>Back to checklists</button>
    <p className="error" role="alert">{error}</p><button type="button" onClick={reload}>Try again</button></section>

  const completed = saved.items.filter((item) => item.completed).length
  return <section className="workspace checklist-detail">
    <button type="button" className="text-button back-link" disabled={saving} onClick={back}>Back to checklists</button>
    <div className="workspace-heading"><h1>{saved.title}</h1>
      {!editing && <button type="button" disabled={saving} onClick={() => { setEditing(true); setNotice('') }}>Edit checklist</button>}</div>
    <div className="save-state" role="status" aria-live="polite">{saving ? 'Saving...' : dirty ? 'Unsaved changes' : notice}</div>
    {error && <p className="error" role="alert">{error}</p>}
    {Boolean(saved.generation?.omitted_items) && <p className="generation-warning">
      {saved.generation!.omitted_items} {saved.generation!.omitted_items === 1 ? 'suggestion had' : 'suggestions had'} no matching passage and {saved.generation!.omitted_items === 1 ? 'was' : 'were'} left out. Check the instructions for missing requirements.
    </p>}
    {conflict && <button type="button" className="reload-button" disabled={saving} onClick={reload}>Reload saved version</button>}
    {editing ? <form onSubmit={(event: FormEvent<HTMLFormElement>) => { event.preventDefault(); void persist(draft) }}>
      <fieldset disabled={saving}>
        {saved.generation && <p className="muted review-note">Review each requirement and its supporting passage before saving.</p>}
        <div className="checklist-basics">
          <label htmlFor="edit-title">Title</label><input id="edit-title" required maxLength={120} value={draft.title} onChange={(event) => setDraft({ ...draft, title: event.target.value })} />
          <label htmlFor="edit-instructions">Instructions</label>
          <textarea id="edit-instructions" required rows={6} maxLength={20000} value={draft.instructions} onChange={(event) => setDraft({ ...draft, instructions: event.target.value })} />
        </div>
        <div className="requirements-heading"><h2>Requirements</h2><span className="muted">{draft.items.length} / 100</span></div>
        {draft.items.length === 0 && <p className="muted">Add a requirement and copy the passage it comes from.</p>}
        {draft.items.map((item, index) => <section className="item-editor" key={item.id} aria-label={`Requirement ${index + 1}`}>
          <div className="item-editor-heading"><span className="muted">{index + 1}</span>
            <button type="button" className="text-button danger" aria-label={`Remove requirement ${index + 1}`} onClick={() => setDraft({ ...draft, items: draft.items.filter((other) => other.id !== item.id) })}>Remove</button></div>
          <label htmlFor={`text-${item.id}`}>Requirement {index + 1}</label>
          <input id={`text-${item.id}`} required maxLength={500} value={item.text} onChange={(event) => updateItem(item.id, { text: event.target.value })} />
          <label htmlFor={`source-${item.id}`}>Supporting passage {index + 1}</label>
          <textarea id={`source-${item.id}`} required rows={2} maxLength={2000} aria-describedby={`hint-${item.id}`}
            value={item.source} onChange={(event) => updateItem(item.id, { source: event.target.value })} />
          <p className="field-hint" id={`hint-${item.id}`}>Copy the exact words from the instructions. Line breaks may differ.</p>
        </section>)}
        <button type="button" disabled={draft.items.length >= 100} onClick={() => setDraft({ ...draft, items: [...draft.items, { id: crypto.randomUUID(), text: '', source: '', completed: false }] })}>Add requirement</button>
        <div className="editor-actions"><button className="primary" type="submit" disabled={conflict}>Save checklist</button>
          <button type="button" onClick={() => {
            if (!dirty || window.confirm('Discard unsaved changes?')) { setDraft(contentOf(saved)); setEditing(false); setError(''); setNotice('') }
          }}>Cancel</button></div>
      </fieldset>
    </form> : <>
      <p className="muted progress-summary">{completed} of {saved.items.length} requirements done</p>
      <details className="instructions-panel"><summary>Assignment instructions</summary><p className="instruction-text">{saved.instructions}</p></details>
      {saved.items.length === 0 ? <div className="empty-state"><h2>No requirements yet</h2><p className="muted">Use Edit checklist to add them.</p></div> :
        <ul className="requirement-list">{saved.items.map((item) => <li key={item.id}>
          <label className={`requirement-check ${item.completed ? 'completed' : ''}`}>
            <input type="checkbox" checked={item.completed} disabled={saving || conflict} onChange={() => void persist({ ...contentOf(saved), items: saved.items.map((other) => other.id === item.id ? { ...other, completed: !other.completed } : { ...other }) })} />
            <span>{item.text}</span>
          </label>
          <details className="supporting-passage"><summary>Supporting passage</summary><blockquote>{item.source}</blockquote></details>
        </li>)}</ul>}
    </>}
    <div className="checklist-footer">
      {!confirmDelete ? <button type="button" className="text-button danger" disabled={saving} onClick={() => setConfirmDelete(true)}>Delete checklist</button> :
        <div className="delete-confirm"><p>Delete this checklist? This cannot be undone.</p><div className="actions">
          <button type="button" disabled={saving} onClick={() => setConfirmDelete(false)}>Cancel deletion</button>
          <button type="button" className="destructive" disabled={saving} onClick={() => void remove()}>Delete permanently</button>
        </div></div>}
    </div>
  </section>
}
