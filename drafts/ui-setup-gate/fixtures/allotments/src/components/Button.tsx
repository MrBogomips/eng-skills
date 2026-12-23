import type { ButtonHTMLAttributes } from 'react'
import './Button.css'

export function Button({ className = '', ...rest }: ButtonHTMLAttributes<HTMLButtonElement>) {
  return <button className={`btn ${className}`} {...rest} />
}
