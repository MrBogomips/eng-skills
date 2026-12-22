import { useId, type InputHTMLAttributes } from 'react'
import './TextField.css'

export interface TextFieldProps
  extends Omit<InputHTMLAttributes<HTMLInputElement>, 'id' | 'aria-invalid' | 'aria-describedby'> {
  /** Visible label. A field never relies on its placeholder alone. */
  label: string
  /** Help shown under the field while it is valid. */
  hint?: string
  /** Error message: marks the field invalid and replaces the hint. */
  error?: string
}

export function TextField({ label, hint, error, required = false, className, ...rest }: TextFieldProps) {
  const id = useId()
  const messageId = `${id}-message`
  const message = error ?? hint
  const classes = ['kit-text-field', error ? 'kit-text-field--invalid' : null, className].filter(Boolean).join(' ')

  return (
    <div className={classes}>
      <label className="kit-text-field__label" htmlFor={id}>
        {label}
        {required ? <span aria-hidden="true"> *</span> : null}
      </label>
      <input
        {...rest}
        id={id}
        className="kit-text-field__input"
        required={required}
        aria-invalid={error ? true : undefined}
        aria-describedby={message ? messageId : undefined}
      />
      {message ? (
        <p id={messageId} className="kit-text-field__message">
          {message}
        </p>
      ) : null}
    </div>
  )
}
