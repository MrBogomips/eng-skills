import type { ReactNode } from 'react'
import { RequestsClientContext } from './context'
import type { RequestsClient } from './requests'

/** Gives containers the client of the requests API: the real one in the app, a fake one in page stories. */
export function DataProvider({ client, children }: { client: RequestsClient; children: ReactNode }) {
  return <RequestsClientContext value={client}>{children}</RequestsClientContext>
}
