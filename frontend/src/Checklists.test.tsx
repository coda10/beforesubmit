import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { expect, test, vi } from 'vitest'
import Checklists from './Checklists'
import type { Checklist } from './checklistTypes'

const instructions = 'Submit a report as a PDF. Include three references.'
const original: Checklist = {
  id: 'checklist-1', title: 'Research report', instructions, revision: 1,
  created_at: '2026-12-14T12:00:00Z', updated_at: '2026-12-14T12:00:00Z',
  items: [{ id: '323c19bc-3fcd-46bd-8a33-136f21ba51aa', text: 'Submit a PDF', source: 'Submit a report as a PDF.', completed: false }],
}
const json = (body: unknown, status = 200) => new Response(JSON.stringify(body), { status })

function setup(initial: Checklist | null = null, rejectSave?: number, rejectGeneration = false) {
  let stored = initial ? structuredClone(initial) : null
  const onSessionEnded = vi.fn()
  const onDirtyChange = vi.fn()
  const fetch = vi.fn(async (url: string, options?: RequestInit) => {
    if (options?.method === 'POST') {
      if (url.endsWith('/generate')) {
        if (rejectGeneration) return json({ detail: 'Automatic extraction is unavailable. Try again, or create the checklist manually.' }, 503)
        stored = { ...structuredClone(original), ...JSON.parse(String(options.body)),
          generation: { model: 'test-model', request_id: 'test-request', elapsed_ms: 100, prompt_tokens: 100, completion_tokens: 30 } }
        return json(stored, 201)
      }
      stored = { ...original, ...JSON.parse(String(options.body)), revision: 1 }
      return json(stored, 201)
    }
    if (options?.method === 'PUT') {
      if (rejectSave) return json({ detail: rejectSave === 409 ? 'This checklist changed in another tab. Reload it before saving.' : 'Each supporting passage must come from the instructions.' }, rejectSave)
      stored = { ...stored!, ...JSON.parse(String(options.body)), revision: stored!.revision + 1 }
      return json(stored)
    }
    if (options?.method === 'DELETE') { stored = null; return new Response(null, { status: 204 }) }
    if (url === '/api/checklists') return json({
      checklists: stored ? [{ id: stored.id, title: stored.title, item_count: stored.items.length,
        completed_count: stored.items.filter((item) => item.completed).length, updated_at: stored.updated_at }] : [],
      next_offset: null,
    })
    return json(stored)
  })
  vi.stubGlobal('fetch', fetch)
  render(<Checklists csrf="test-csrf" onSessionEnded={onSessionEnded} onDirtyChange={onDirtyChange} />)
  return { fetch, onSessionEnded, onDirtyChange, stored: () => stored }
}

test('pastes instructions, adds a source-backed item, saves progress, and reopens', async () => {
  const state = setup()
  await screen.findByText('No checklists yet')
  await userEvent.click(screen.getByRole('button', { name: 'New checklist' }))
  await userEvent.type(screen.getByLabelText('Title'), 'Research report')
  await userEvent.type(screen.getByLabelText('Instructions'), instructions)
  await userEvent.click(screen.getByRole('button', { name: 'Create manually' }))
  await userEvent.click(await screen.findByRole('button', { name: 'Add requirement' }))
  await userEvent.type(screen.getByRole('textbox', { name: 'Requirement 1' }), 'Submit a PDF')
  await userEvent.type(screen.getByLabelText('Supporting passage 1'), 'Submit a report as a PDF.')
  await userEvent.click(screen.getByRole('button', { name: 'Save checklist' }))
  const checkbox = await screen.findByRole('checkbox', { name: 'Submit a PDF' })
  expect(checkbox).not.toBeChecked()
  await userEvent.click(checkbox)
  await waitFor(() => expect(screen.getByRole('checkbox')).toBeChecked())
  expect(screen.getByText('1 of 1 requirements done')).toBeInTheDocument()
  await userEvent.click(screen.getByRole('button', { name: 'Back to checklists' }))
  await userEvent.click(await screen.findByRole('button', { name: /Research report/ }))
  expect(await screen.findByRole('checkbox', { name: 'Submit a PDF' })).toBeChecked()
  expect(state.stored()?.instructions).toBe(instructions)
  expect(state.stored()?.items[0].source).toBe('Submit a report as a PDF.')
  const save = state.fetch.mock.calls.find(([, options]) => options?.method === 'PUT')
  expect(new Headers(save?.[1]?.headers).get('X-CSRF-Token')).toBe('test-csrf')
})

test('keeps the draft when a supporting passage is rejected', async () => {
  setup(original, 422)
  await userEvent.click(await screen.findByRole('button', { name: /Research report/ }))
  await userEvent.click(await screen.findByRole('button', { name: 'Edit checklist' }))
  await userEvent.clear(screen.getByLabelText('Supporting passage 1'))
  await userEvent.type(screen.getByLabelText('Supporting passage 1'), 'An invented requirement.')
  await userEvent.click(screen.getByRole('button', { name: 'Save checklist' }))
  expect(await screen.findByRole('alert')).toHaveTextContent('Each supporting passage must come from the instructions.')
  expect(screen.getByLabelText('Supporting passage 1')).toHaveValue('An invented requirement.')
  expect(screen.getByRole('status')).toHaveTextContent('Unsaved changes')
})

test('a stale revision offers reload without silently discarding the draft', async () => {
  setup(original, 409)
  await userEvent.click(await screen.findByRole('button', { name: /Research report/ }))
  await userEvent.click(await screen.findByRole('button', { name: 'Edit checklist' }))
  await userEvent.clear(screen.getByLabelText('Title'))
  await userEvent.type(screen.getByLabelText('Title'), 'Changed title')
  await userEvent.click(screen.getByRole('button', { name: 'Save checklist' }))
  const reload = await screen.findByRole('button', { name: 'Reload saved version' })
  expect(screen.getByLabelText('Title')).toHaveValue('Changed title')
  expect(screen.getByRole('button', { name: 'Save checklist' })).toBeDisabled()
  const confirm = vi.spyOn(window, 'confirm').mockReturnValue(false)
  await userEvent.click(reload)
  expect(screen.getByLabelText('Title')).toHaveValue('Changed title')
  confirm.mockReturnValue(true)
  await userEvent.click(reload)
  expect(await screen.findByRole('heading', { name: 'Research report' })).toBeInTheDocument()
  expect(screen.queryByLabelText('Title')).not.toBeInTheDocument()
})

test('warns before leaving unsaved instructions', async () => {
  const state = setup()
  await userEvent.click(screen.getByRole('button', { name: 'New checklist' }))
  await userEvent.type(screen.getByLabelText('Title'), 'Unfinished draft')
  expect(state.onDirtyChange).toHaveBeenLastCalledWith(true)
  const confirm = vi.spyOn(window, 'confirm').mockReturnValue(false)
  await userEvent.click(screen.getByRole('button', { name: 'Back to checklists' }))
  expect(screen.getByLabelText('Title')).toHaveValue('Unfinished draft')
  confirm.mockReturnValue(true)
  await userEvent.click(screen.getByRole('button', { name: 'Back to checklists' }))
  expect(await screen.findByText('No checklists yet')).toBeInTheDocument()
})

test('requires confirmation before deleting a saved checklist', async () => {
  const state = setup(original)
  await userEvent.click(await screen.findByRole('button', { name: /Research report/ }))
  await userEvent.click(await screen.findByRole('button', { name: 'Delete checklist' }))
  expect(state.fetch.mock.calls.some(([, options]) => options?.method === 'DELETE')).toBe(false)
  await userEvent.click(screen.getByRole('button', { name: 'Delete permanently' }))
  expect(await screen.findByText('No checklists yet')).toBeInTheDocument()
  expect(state.stored()).toBeNull()
})

test('generates a checklist and opens its requirements for review before use', async () => {
  const state = setup()
  await userEvent.click(screen.getByRole('button', { name: 'New checklist' }))
  await userEvent.type(screen.getByLabelText('Title'), 'Research report')
  await userEvent.type(screen.getByLabelText('Instructions'), instructions)
  await userEvent.click(screen.getByRole('button', { name: 'Generate checklist' }))
  expect(await screen.findByRole('textbox', { name: 'Requirement 1' })).toHaveValue('Submit a PDF')
  expect(screen.getByLabelText('Supporting passage 1')).toHaveValue('Submit a report as a PDF.')
  expect(screen.getByText('Review each requirement and its supporting passage before saving.')).toBeInTheDocument()
  await userEvent.click(screen.getByRole('button', { name: 'Save checklist' }))
  expect(await screen.findByRole('checkbox', { name: 'Submit a PDF' })).not.toBeChecked()
  expect(state.fetch.mock.calls.some(([url]) => url === '/api/checklists/generate')).toBe(true)
})

test('an extraction failure preserves instructions and allows manual creation', async () => {
  const state = setup(null, undefined, true)
  await userEvent.click(screen.getByRole('button', { name: 'New checklist' }))
  await userEvent.type(screen.getByLabelText('Title'), 'Research report')
  await userEvent.type(screen.getByLabelText('Instructions'), instructions)
  await userEvent.click(screen.getByRole('button', { name: 'Generate checklist' }))
  expect(await screen.findByRole('alert')).toHaveTextContent('Automatic extraction is unavailable.')
  expect(screen.getByLabelText('Instructions')).toHaveValue(instructions)
  expect(state.stored()).toBeNull()
  await userEvent.click(screen.getByRole('button', { name: 'Create manually' }))
  expect(await screen.findByRole('button', { name: 'Add requirement' })).toBeInTheDocument()
  expect(state.stored()?.items).toEqual([])
})

test('shows when unsupported model suggestions were excluded', async () => {
  setup({ ...original, generation: {
    model: 'test-model', request_id: 'test-request', elapsed_ms: 100,
    prompt_tokens: 100, completion_tokens: 30, omitted_items: 1,
  } })
  await userEvent.click(await screen.findByRole('button', { name: /Research report/ }))
  expect(await screen.findByText(/1 suggestion had no matching passage and was left out/)).toBeInTheDocument()
  expect(screen.getByRole('checkbox', { name: 'Submit a PDF' })).toBeInTheDocument()
})
