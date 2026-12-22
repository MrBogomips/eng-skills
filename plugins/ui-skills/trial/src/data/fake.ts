import { RequestsError, type RequestsClient, type RequestsErrorCode, type SupportRequest } from './requests'

/** How a fake call answers: with a value, with a declared error, or never. */
export type FakeAnswer<T> = { value: T } | { error: RequestsErrorCode } | 'pending'

function answer<T>(a: FakeAnswer<T>): Promise<T> {
  if (a === 'pending') return new Promise<T>(() => {})
  if ('error' in a) return Promise.reject(new RequestsError(a.error))
  return Promise.resolve(a.value)
}

/** A client for page stories: every call answers as the story says, without a backend. */
export function createFakeClient(answers: {
  submit?: FakeAnswer<SupportRequest>
  search?: FakeAnswer<SupportRequest[]>
}): RequestsClient {
  return {
    submit: () => answer(answers.submit ?? 'pending'),
    search: () => answer(answers.search ?? 'pending'),
  }
}
