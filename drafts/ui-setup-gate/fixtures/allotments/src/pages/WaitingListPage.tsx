import { useEffect, useState } from 'react'
import { ActionButton } from '../components/ActionButton'
import './WaitingListPage.css'

interface Entry { id: string; applicant: string; since: string }

export function WaitingListPage() {
  const [entries, setEntries] = useState<Entry[]>([])
  useEffect(() => {
    fetch('/api/waiting-list').then((r) => r.json()).then(setEntries)
  }, [])
  return (
    <section className="waiting">
      <h1>Waiting list</h1>
      <table>
        <tbody>
          {entries.map((e) => (
            <tr key={e.id}>
              <td>{e.applicant}</td>
              <td>{e.since}</td>
              <td><ActionButton label="Remove" danger onPress={() => fetch(`/api/waiting-list/${e.id}`, { method: 'DELETE' })} /></td>
            </tr>
          ))}
        </tbody>
      </table>
      <button className="export" onClick={() => window.print()}>Print the list</button>
    </section>
  )
}
