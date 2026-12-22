import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import './tokens/tokens.css'
import './index.css'
import { App } from './App.tsx'
import { DataProvider } from './data/DataProvider'
import { createFetchClient } from './data/requests'

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <DataProvider client={createFetchClient()}>
      <App />
    </DataProvider>
  </StrictMode>,
)
