import type { ReactNode } from 'react'
import './PlotCard.css'

interface Props { name: string; size: number; children?: ReactNode }

export function PlotCard({ name, size, children }: Props) {
  return (
    <article className="plot-card">
      <h3>{name}</h3>
      <p>{size} m²</p>
      {children}
    </article>
  )
}
