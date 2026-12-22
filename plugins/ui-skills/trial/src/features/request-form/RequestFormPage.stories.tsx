import type { StoryContext } from '@storybook/react-vite'
import preview from '../../../.storybook/preview'
import { expect } from 'storybook/test'
import { DataProvider } from '../../data/DataProvider'
import { createFakeClient, type FakeAnswer } from '../../data/fake'
import type { SupportRequest } from '../../data/requests'
import { RequestFormContainer } from './RequestForm.container'

const sent: SupportRequest = { id: 'r-1', email: 'ada@example.com', subject: 'Cannot sign in', status: 'open' }

/** Renders the page with a client whose submit answers as given. */
const withSubmit = (submit: FakeAnswer<SupportRequest>) => () => (
  <DataProvider client={createFakeClient({ submit })}>
    <RequestFormContainer />
  </DataProvider>
)

const meta = preview.meta({
  title: 'Features/Request form',
  component: RequestFormContainer,
  parameters: { layout: 'padded' },
})

async function fillAndSend({ canvas, userEvent }: Pick<StoryContext, 'canvas' | 'userEvent'>) {
  await userEvent.type(canvas.getByRole('textbox', { name: 'Email address' }), 'ada@example.com')
  await userEvent.type(canvas.getByRole('textbox', { name: 'Subject' }), 'Cannot sign in')
  await userEvent.click(canvas.getByRole('button', { name: 'Send request' }))
}

export const Idle = meta.story({
  tags: ['key-page'],
  render: withSubmit('pending'),
  play: async ({ canvas }) => {
    await expect(canvas.getByRole('heading', { name: 'Ask for support' })).toBeVisible()
    await expect(canvas.getByRole('textbox', { name: 'Email address' })).toHaveValue('')
    await expect(canvas.queryByRole('alert')).toBeNull()
  },
})

/** Sent empty: both fields say what to enter, and focus moves to the first one. */
export const Invalid = meta.story({
  render: withSubmit('pending'),
  play: async ({ canvas, userEvent }) => {
    await userEvent.click(canvas.getByRole('button', { name: 'Send request' }))
    const email = canvas.getByRole('textbox', { name: 'Email address' })
    await expect(email).toBeInvalid()
    await expect(email).toHaveAccessibleDescription('Enter an email address like name@example.com.')
    await expect(canvas.getByRole('textbox', { name: 'Subject' })).toHaveAccessibleDescription('Enter a subject.')
    await expect(email).toHaveFocus()
  },
})

export const Submitting = meta.story({
  render: withSubmit('pending'),
  play: async (context) => {
    await fillAndSend(context)
    const button = context.canvas.getByRole('button', { name: 'Sending request…' })
    await expect(button).toBeDisabled()
    await expect(context.canvas.getByRole('textbox', { name: 'Subject' })).toHaveValue('Cannot sign in')
  },
})

export const Submitted = meta.story({
  tags: ['key-page'],
  render: withSubmit({ value: sent }),
  play: async (context) => {
    await fillAndSend(context)
    await expect(await context.canvas.findByRole('status')).toHaveTextContent('Request sent')
    await expect(context.canvas.getByRole('textbox', { name: 'Subject' })).toHaveValue('')
  },
})

export const ServiceUnavailable = meta.story({
  render: withSubmit({ error: 'REQUESTS_UNAVAILABLE' }),
  play: async (context) => {
    await fillAndSend(context)
    await expect(await context.canvas.findByRole('alert')).toHaveTextContent('The service is not available')
    await expect(context.canvas.getByRole('textbox', { name: 'Subject' })).toHaveValue('Cannot sign in')
  },
})

export const Rejected = meta.story({
  render: withSubmit({ error: 'REQUEST_REJECTED' }),
  play: async (context) => {
    await fillAndSend(context)
    await expect(await context.canvas.findByRole('alert')).toHaveTextContent('The request was not accepted')
  },
})
