import { act, fireEvent, render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { expect, test, vi } from 'vitest'
import App from './App'

const admin = { user: { id: 'admin-id', username: 'owner', role: 'admin' }, csrf_token: 'test-csrf' }
const student = { user: { id: 'student-id', username: 'student', role: 'user' }, csrf_token: 'test-csrf' }
const json = (body: unknown, status = 200) => new Response(JSON.stringify(body), { status })

test('signs in and sends credentials without storing them in the browser', async () => {
  const fetch = vi.fn(async (url: string) => url.endsWith('/checklists') ? json({ checklists: [], next_offset: null }) : url.endsWith('/auth/me')
    ? json({ detail: 'Please sign in.' }, 401) : json(student))
  vi.stubGlobal('fetch', fetch)
  render(<App />)
  await userEvent.type(await screen.findByLabelText('Username'), 'student')
  await userEvent.type(screen.getByLabelText('Password'), 'a-long-test-password')
  await userEvent.click(screen.getByRole('button', { name: 'Sign in' }))
  expect(await screen.findByRole('heading', { name: 'Checklists' })).toBeInTheDocument()
  expect(fetch.mock.calls.some(([url]) => url.endsWith('/auth/login'))).toBe(true)
  expect(localStorage.length).toBe(0)
  expect(sessionStorage.length).toBe(0)
})

test('regular users have no account management controls and can sign out', async () => {
  vi.stubGlobal('fetch', vi.fn(async (url: string) => url.endsWith('/checklists') ? json({ checklists: [], next_offset: null }) : url.endsWith('/auth/logout')
    ? new Response(null, { status: 204 }) : json(student)))
  render(<App />)
  expect(await screen.findByRole('heading', { name: 'Checklists' })).toBeInTheDocument()
  expect(screen.queryByRole('button', { name: 'Users' })).not.toBeInTheDocument()
  await userEvent.click(screen.getByRole('button', { name: 'Sign out' }))
  expect(await screen.findByRole('heading', { name: 'Sign in' })).toBeInTheDocument()
  expect(screen.getByRole('status')).toHaveTextContent('You have signed out.')
})

test('administrator creates a user and confirms deletion', async () => {
  const fetch = vi.fn(async (url: string, options?: RequestInit) => {
    if (url.endsWith('/checklists')) return json({ checklists: [], next_offset: null })
    if (url.endsWith('/auth/me')) return json(admin)
    if (options?.method === 'POST') return json(student.user, 201)
    if (options?.method === 'DELETE') return new Response(null, { status: 204 })
    return json({ users: [] })
  })
  vi.stubGlobal('fetch', fetch)
  render(<App />)
  await userEvent.click(await screen.findByRole('button', { name: 'Users' }))
  await screen.findByText('No users yet.')
  await userEvent.type(screen.getByLabelText('Username'), 'student')
  await userEvent.type(screen.getByLabelText('Password'), 'a-long-test-password')
  await userEvent.click(screen.getByRole('button', { name: 'Create user' }))
  expect(await screen.findByText('Created student.')).toBeInTheDocument()
  await userEvent.click(screen.getByRole('button', { name: 'Delete student' }))
  expect(fetch.mock.calls.some(([, options]) => options?.method === 'DELETE')).toBe(false)
  await userEvent.click(screen.getByRole('button', { name: 'Delete user' }))
  expect(await screen.findByText('Deleted student.')).toBeInTheDocument()
  expect(screen.getByText('No users yet.')).toBeInTheDocument()
  const creation = fetch.mock.calls.find(([, options]) => options?.method === 'POST')
  expect(new Headers(creation?.[1]?.headers).get('X-CSRF-Token')).toBe('test-csrf')
})

test('an account deleted in another session is signed out on focus', async () => {
  let deleted = false
  vi.stubGlobal('fetch', vi.fn(async (url: string) => url.endsWith('/checklists') ? json({ checklists: [], next_offset: null }) : deleted ? json({ detail: 'Please sign in.' }, 401) : json(student)))
  render(<App />)
  await screen.findByRole('heading', { name: 'Checklists' })
  deleted = true
  fireEvent.focus(window)
  await waitFor(() => expect(screen.getByRole('heading', { name: 'Sign in' })).toBeInTheDocument())
  expect(screen.getByRole('status')).toHaveTextContent('Your session has ended.')
})

test('incorrect credentials show an inline error without exposing a workspace', async () => {
  vi.stubGlobal('fetch', vi.fn(async () => json({ detail: 'Incorrect username or password.' }, 401)))
  render(<App />)
  await userEvent.type(await screen.findByLabelText('Username'), 'student')
  await userEvent.type(screen.getByLabelText('Password'), 'wrong-password')
  await userEvent.click(screen.getByRole('button', { name: 'Sign in' }))
  expect(await screen.findByRole('alert')).toHaveTextContent('Incorrect username or password.')
  expect(screen.queryByRole('heading', { name: 'Checklists' })).not.toBeInTheDocument()
})

test('a delayed session check cannot restore the workspace after logout', async () => {
  let checks = 0
  let completeCheck!: (response: Response) => void
  vi.stubGlobal('fetch', vi.fn(async (url: string) => {
    if (url.endsWith('/checklists')) return json({ checklists: [], next_offset: null })
    if (url.endsWith('/auth/logout')) return new Response(null, { status: 204 })
    if (checks++ === 0) return json(student)
    return new Promise<Response>((resolve) => { completeCheck = resolve })
  }))
  render(<App />)
  await screen.findByRole('heading', { name: 'Checklists' })
  fireEvent.focus(window)
  await userEvent.click(screen.getByRole('button', { name: 'Sign out' }))
  await screen.findByRole('heading', { name: 'Sign in' })
  await act(async () => { completeCheck(json(student)) })
  expect(screen.getByRole('heading', { name: 'Sign in' })).toBeInTheDocument()
  expect(screen.queryByRole('heading', { name: 'Checklists' })).not.toBeInTheDocument()
})

test('unsaved checklist instructions are not discarded when logout is cancelled', async () => {
  const fetch = vi.fn(async (url: string) => {
    if (url.endsWith('/checklists')) return json({ checklists: [], next_offset: null })
    if (url.endsWith('/auth/logout')) return new Response(null, { status: 204 })
    return json(student)
  })
  vi.stubGlobal('fetch', fetch)
  render(<App />)
  await userEvent.click(await screen.findByRole('button', { name: 'New checklist' }))
  await userEvent.type(screen.getByLabelText('Title'), 'Unfinished assignment')
  const confirm = vi.spyOn(window, 'confirm').mockReturnValue(false)
  await userEvent.click(screen.getByRole('button', { name: 'Sign out' }))
  expect(screen.getByLabelText('Title')).toHaveValue('Unfinished assignment')
  expect(fetch.mock.calls.some(([url]) => url.endsWith('/auth/logout'))).toBe(false)
  confirm.mockReturnValue(true)
  await userEvent.click(screen.getByRole('button', { name: 'Sign out' }))
  expect(await screen.findByRole('heading', { name: 'Sign in' })).toBeInTheDocument()
})
