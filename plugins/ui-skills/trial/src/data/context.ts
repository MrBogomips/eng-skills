import { createContext } from 'react'
import type { RequestsClient } from './requests'

export const RequestsClientContext = createContext<RequestsClient | null>(null)
