import { useState } from 'react'
import { useRequestsClient } from '../../data/useRequestsClient'
import { RequestsError } from '../../data/requests'
import { RequestSearch, type RequestSearchResult } from './RequestSearch'

const UNAVAILABLE = {
  title: 'The service is not available',
  message: 'The search did not run. Try again in a few minutes.',
}

/** Connects the request search to the requests API. */
export function RequestSearchContainer() {
  const client = useRequestsClient()
  const [query, setQuery] = useState('')
  const [result, setResult] = useState<RequestSearchResult>({ status: 'idle' })

  const search = async () => {
    setResult({ status: 'loading' })
    try {
      const found = await client.search(query.trim())
      setResult({
        status: 'loaded',
        requests: found.map(({ id, subject, email, status }) => ({ id, subject, email, status })),
      })
    } catch (error) {
      if (!(error instanceof RequestsError)) console.error('Request search failed', error)
      setResult({ status: 'failed', ...UNAVAILABLE })
    }
  }

  return <RequestSearch query={query} result={result} onQueryChange={setQuery} onSearch={() => void search()} />
}
