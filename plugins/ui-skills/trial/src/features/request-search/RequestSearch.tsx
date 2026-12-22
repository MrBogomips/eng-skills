import type { FormEvent } from 'react'
import { Alert } from '../../kit/Alert/Alert'
import { Button } from '../../kit/Button/Button'
import { TextField } from '../../kit/TextField/TextField'
import './RequestSearch.css'

/** A request as the results list shows it. */
export interface RequestSummary {
  id: string
  subject: string
  email: string
  status: 'open' | 'closed'
}

export type RequestSearchResult =
  | { status: 'idle' }
  | { status: 'loading' }
  | { status: 'loaded'; requests: RequestSummary[] }
  | { status: 'failed'; title: string; message: string }

export interface RequestSearchProps {
  query: string
  result: RequestSearchResult
  onQueryChange: (query: string) => void
  onSearch: () => void
}

const STATUS_LABEL: Record<RequestSummary['status'], string> = { open: 'Open', closed: 'Closed' }

function Results({ result }: { result: RequestSearchResult }) {
  if (result.status === 'failed') {
    return (
      <Alert variant="error" title={result.title}>
        {result.message}
      </Alert>
    )
  }
  if (result.status !== 'loaded') return null
  if (result.requests.length === 0) {
    return (
      <Alert variant="info" title="No requests found">
        Try another word of the subject, or the email address you used.
      </Alert>
    )
  }
  return (
    <ul className="request-search__results" aria-label="Requests found">
      {result.requests.map((request) => (
        <li key={request.id} className="request-search__item">
          <span className="request-search__subject">{request.subject}</span>
          <span className="request-search__meta">
            {request.email} · {STATUS_LABEL[request.status]}
          </span>
        </li>
      ))}
    </ul>
  )
}

/** Searches the support requests. Takes plain values: the container talks to the API. */
export function RequestSearch({ query, result, onQueryChange, onSearch }: RequestSearchProps) {
  const submit = (event: FormEvent) => {
    event.preventDefault()
    onSearch()
  }
  const loading = result.status === 'loading'

  return (
    <section className="request-search" aria-labelledby="request-search-title">
      <h2 id="request-search-title">Find a request</h2>
      <form role="search" className="request-search__form" onSubmit={submit}>
        <TextField
          label="Subject or email address"
          type="search"
          value={query}
          onChange={(e) => onQueryChange(e.target.value)}
        />
        <div>
          <Button type="submit" variant="secondary" loading={loading}>
            {loading ? 'Searching…' : 'Search'}
          </Button>
        </div>
      </form>
      <Results result={result} />
    </section>
  )
}
