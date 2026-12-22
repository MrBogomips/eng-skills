import { useContext } from 'react'
import { RequestsClientContext } from './context'
import type { RequestsClient } from './requests'

export function useRequestsClient(): RequestsClient {
  const client = useContext(RequestsClientContext)
  if (client === null) throw new Error('useRequestsClient needs a DataProvider above it')
  return client
}
