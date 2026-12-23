import { useEffect, useState } from 'react'
import { Button } from '../components/Button'
import { Message } from '../components/Message'
import { PlotCard } from '../components/PlotCard'
import './PlotsPage.css'

interface Plot { id: string; name: string; sizeSqm: number; reservedUntil: string | null }

export function PlotsPage() {
  const [plots, setPlots] = useState<Plot[] | null>(null)
  const [error, setError] = useState('')

  useEffect(() => {
    fetch('/api/plots?free=true')
      .then((r) => (r.ok ? r.json() : Promise.reject(new Error(String(r.status)))))
      .then(setPlots)
      .catch(() => setError('Something went wrong'))
  }, [])

  async function reserve(id: string) {
    const r = await fetch(`/api/plots/${id}/reservation`, { method: 'POST' })
    if (!r.ok) setError('Something went wrong')
  }

  if (error) return <Message kind="error" text={error} />
  if (!plots) return <Message kind="info" text="Loading" />
  return (
    <section className="plots">
      <h1>Free plots</h1>
      <div className="plots-grid">
        {plots.map((p) => (
          <PlotCard key={p.id} name={p.name} size={p.sizeSqm}>
            <Button onClick={() => reserve(p.id)}>Reserve</Button>
          </PlotCard>
        ))}
      </div>
    </section>
  )
}
