/** A support request, as the API receives it. */
export interface NewRequest {
  email: string
  subject: string
}

/** A support request, as the API stores and returns it. */
export interface SupportRequest extends NewRequest {
  id: string
  status: 'open' | 'closed'
}

/** Error codes the requests API declares. */
export type RequestsErrorCode = 'REQUESTS_UNAVAILABLE' | 'REQUEST_REJECTED'

/** A failure the API reported, with its declared code. */
export class RequestsError extends Error {
  readonly code: RequestsErrorCode

  constructor(code: RequestsErrorCode, message: string = code) {
    super(message)
    this.name = 'RequestsError'
    this.code = code
  }
}

/** Calls the requests API. Views never see it: containers do. */
export interface RequestsClient {
  submit(request: NewRequest): Promise<SupportRequest>
  search(query: string): Promise<SupportRequest[]>
}

const KNOWN_CODES: readonly RequestsErrorCode[] = ['REQUESTS_UNAVAILABLE', 'REQUEST_REJECTED']

async function failure(response: Response): Promise<RequestsError> {
  const body: unknown = await response.json().catch(() => null)
  const code = (body as { code?: unknown } | null)?.code
  return KNOWN_CODES.includes(code as RequestsErrorCode)
    ? new RequestsError(code as RequestsErrorCode)
    : new RequestsError('REQUESTS_UNAVAILABLE', `unexpected response ${response.status}`)
}

export function createFetchClient(baseUrl = '/api'): RequestsClient {
  const call = async <T>(path: string, init?: RequestInit): Promise<T> => {
    let response: Response
    try {
      response = await fetch(`${baseUrl}${path}`, {
        ...init,
        headers: { 'content-type': 'application/json', ...init?.headers },
      })
    } catch (error) {
      throw new RequestsError('REQUESTS_UNAVAILABLE', error instanceof Error ? error.message : String(error))
    }
    if (!response.ok) throw await failure(response)
    return (await response.json()) as T
  }
  return {
    submit: (request) => call<SupportRequest>('/requests', { method: 'POST', body: JSON.stringify(request) }),
    search: (query) => call<SupportRequest[]>(`/requests?query=${encodeURIComponent(query)}`),
  }
}
