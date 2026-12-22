import { useState } from 'react'
import { useRequestsClient } from '../../data/useRequestsClient'
import { RequestsError, type RequestsErrorCode } from '../../data/requests'
import { RequestForm, type RequestField, type RequestFormProps, type RequestFormStatus } from './RequestForm'

const EMAIL = /^[^\s@]+@[^\s@]+\.[^\s@]+$/

const FAILURES: Record<RequestsErrorCode, { title: string; message: string }> = {
  REQUESTS_UNAVAILABLE: { title: 'The service is not available', message: 'Your request was not sent. Try again in a few minutes.' },
  REQUEST_REJECTED: { title: 'The request was not accepted', message: 'Check the email address and the subject, then send it again.' },
}

function validate(values: Record<RequestField, string>): Partial<Record<RequestField, string>> {
  const errors: Partial<Record<RequestField, string>> = {}
  if (!EMAIL.test(values.email.trim())) errors.email = 'Enter an email address like name@example.com.'
  if (values.subject.trim() === '') errors.subject = 'Enter a subject.'
  return errors
}

/** Connects the request form to the requests API. */
export function RequestFormContainer() {
  const client = useRequestsClient()
  const [values, setValues] = useState<Record<RequestField, string>>({ email: '', subject: '' })
  const [errors, setErrors] = useState<RequestFormProps['errors']>({})
  const [status, setStatus] = useState<RequestFormStatus>('idle')
  const [failure, setFailure] = useState<RequestFormProps['failure']>()
  const [refusedSubmits, setRefusedSubmits] = useState(0)

  const submit = async () => {
    const found = validate(values)
    setErrors(found)
    if (Object.keys(found).length > 0) {
      setRefusedSubmits((n) => n + 1)
      return
    }
    setStatus('submitting')
    try {
      await client.submit({ email: values.email.trim(), subject: values.subject.trim() })
      setStatus('submitted')
      setValues({ email: '', subject: '' })
    } catch (error) {
      const code = error instanceof RequestsError ? error.code : 'REQUESTS_UNAVAILABLE'
      if (!(error instanceof RequestsError)) console.error('Request submission failed', error)
      setFailure(FAILURES[code])
      setStatus('failed')
    }
  }

  return (
    <RequestForm
      values={values}
      errors={errors}
      status={status}
      failure={failure}
      refusedSubmits={refusedSubmits}
      onChange={(field, value) => setValues((v) => ({ ...v, [field]: value }))}
      onSubmit={() => void submit()}
    />
  )
}
