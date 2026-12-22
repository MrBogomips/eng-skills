import preview from '../../../.storybook/preview'
import { expect } from 'storybook/test'
import { Alert } from './Alert'

const meta = preview.meta({
  component: Alert,
})

export const Success = meta.story({
  args: { variant: 'success', title: 'Request sent', children: 'We will answer within two working days.' },
  play: async ({ canvas }) => {
    const alert = canvas.getByRole('status')
    await expect(alert).toHaveTextContent('Request sent')
    await expect(alert).toHaveTextContent('We will answer within two working days.')
  },
})

export const Info = meta.story({
  args: { variant: 'info', title: 'No requests yet', children: 'Requests you send appear here.' },
  play: async ({ canvas }) => {
    await expect(canvas.getByRole('status')).toHaveTextContent('No requests yet')
  },
})

/** Announced at once, with a title that names the problem. */
export const ErrorAlert = meta.story({
  args: { variant: 'error', title: 'The service is not available', children: 'Try again in a few minutes.' },
  play: async ({ canvas }) => {
    const alert = canvas.getByRole('alert')
    await expect(alert).toHaveTextContent('The service is not available')
    await expect(canvas.queryByRole('status')).toBeNull()
  },
})
