import type { ReactNode } from 'react'
import './Alert.css'

export type AlertVariant = 'success' | 'info' | 'error'

export interface AlertProps {
  variant?: AlertVariant
  /** Names the kind of message: color is never the only cue. */
  title: string
  children?: ReactNode
}

export function Alert({ variant = 'info', title, children }: AlertProps) {
  return (
    <div className={`kit-alert kit-alert--${variant}`} role={variant === 'error' ? 'alert' : 'status'}>
      <p className="kit-alert__title">{title}</p>
      {children ? <div className="kit-alert__body">{children}</div> : null}
    </div>
  )
}
