export type User = { id: string; username: string; role: 'admin' | 'user' }
export type Session = { user: User; csrf_token: string }

export class ApiError extends Error {
  constructor(public status: number, message: string) { super(message) }
}

export async function api<T>(path: string, options: RequestInit = {}, csrf?: string): Promise<T> {
  const headers = new Headers(options.headers)
  if (options.method && options.method !== 'GET') {
    headers.set('X-Requested-With', 'BeforeSubmit')
    if (csrf) headers.set('X-CSRF-Token', csrf)
    if (options.body) headers.set('Content-Type', 'application/json')
  }
  let response: Response
  try {
    response = await fetch(`/api${path}`, {
      ...options, credentials: 'same-origin', cache: 'no-store', headers,
      signal: options.signal ?? AbortSignal.timeout(10000),
    })
  } catch { throw new ApiError(0, 'Could not connect. Please try again.') }
  if (!response.ok) {
    let message = 'Something went wrong. Please try again.'
    try {
      const body = await response.json()
      if (typeof body.detail === 'string') message = body.detail
      else if (response.status === 422) message = path.startsWith('/checklists')
        ? 'Check the checklist fields and their length limits.' : 'Check the username and password requirements.'
    } catch { /* A proxy error may not contain JSON. */ }
    throw new ApiError(response.status, message)
  }
  return response.status === 204 ? undefined as T : response.json() as Promise<T>
}
