import { useState } from 'react'
import { PlotsPage } from './pages/PlotsPage'
import { WaitingListPage } from './pages/WaitingListPage'

export function App() {
  const [page, setPage] = useState<'plots' | 'waiting'>('plots')
  return (
    <main style={{ maxWidth: 960, margin: '0 auto', padding: 16 }}>
      <nav style={{ display: 'flex', gap: 12 }}>
        <a href="#plots" onClick={() => setPage('plots')}>Free plots</a>
        <a href="#waiting" onClick={() => setPage('waiting')}>Waiting list</a>
      </nav>
      {page === 'plots' ? <PlotsPage /> : <WaitingListPage />}
    </main>
  )
}
