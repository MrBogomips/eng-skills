import { useEffect, useRef, type FormEvent } from 'react'
import { Alert } from '../../kit/Alert/Alert'
import { Button } from '../../kit/Button/Button'
import { TextField } from '../../kit/TextField/TextField'
import './RequestForm.css'

export type RequestField = 'email' | 'subject'
export type RequestFormStatus = 'idle' | 'submitting' | 'submitted' | 'failed'

export interface RequestFormProps {
  values: Record<RequestField, string>
  errors: Partial<Record<RequestField, string>>
  status: RequestFormStatus
  /** What went wrong, shown when the status is "failed". */
  failure?: { title: string; message: string }
  /** Grows at every submit the form refused, so that focus moves to the first invalid field. */
  refusedSubmits: number
  onChange: (field: RequestField, value: string) => void
  onSubmit: () => void
}

/** The support request form. Takes plain values: the container talks to the API. */
export function RequestForm({ values, errors, status, failure, refusedSubmits, onChange, onSubmit }: RequestFormProps) {
  const form = useRef<HTMLFormElement>(null)

  useEffect(() => {
    if (refusedSubmits > 0) form.current?.querySelector<HTMLInputElement>('[aria-invalid="true"]')?.focus()
  }, [refusedSubmits])

  const submit = (event: FormEvent) => {
    event.preventDefault()
    onSubmit()
  }

  return (
    <section className="request-form" aria-labelledby="request-form-title">
      <h2 id="request-form-title">Ask for support</h2>
      {status === 'submitted' ? (
        <Alert variant="success" title="Request sent">
          We will answer within two working days.
        </Alert>
      ) : null}
      {status === 'failed' && failure ? (
        <Alert variant="error" title={failure.title}>
          {failure.message}
        </Alert>
      ) : null}
      <form ref={form} className="request-form__fields" noValidate onSubmit={submit}>
        <TextField
          label="Email address"
          type="email"
          autoComplete="email"
          required
          hint="We only use it to answer you."
          value={values.email}
          error={errors.email}
          onChange={(e) => onChange('email', e.target.value)}
        />
        <TextField
          label="Subject"
          required
          value={values.subject}
          error={errors.subject}
          onChange={(e) => onChange('subject', e.target.value)}
        />
        <div>
          <Button type="submit" loading={status === 'submitting'}>
            {status === 'submitting' ? 'Sending request…' : 'Send request'}
          </Button>
        </div>
      </form>
    </section>
  )
}
