import type { StoryContext } from '@storybook/react-vite'
import preview from '../../../.storybook/preview'
import { expect } from 'storybook/test'
import { DataProvider } from '../../data/DataProvider'
import { createFakeClient, type FakeAnswer } from '../../data/fake'
import type { SupportRequest } from '../../data/requests'
import { RequestSearchContainer } from './RequestSearch.container'

const found: SupportRequest[] = [
  { id: 'r-1', email: 'ada@example.com', subject: 'Cannot sign in', status: 'open' },
  { id: 'r-2', email: 'ada@example.com', subject: 'Sign-in link expired', status: 'closed' },
]

/** Renders the page with a client whose search answers as given. */
const withSearch = (search: FakeAnswer<SupportRequest[]>) => () => (
  <DataProvider client={createFakeClient({ search })}>
    <RequestSearchContainer />
  </DataProvider>
)

const meta = preview.meta({
  title: 'Features/Request search',
  component: RequestSearchContainer,
  parameters: { layout: 'padded' },
})

async function searchFor({ canvas, userEvent }: Pick<StoryContext, 'canvas' | 'userEvent'>) {
  await userEvent.type(canvas.getByRole('searchbox', { name: 'Subject or email address' }), 'sign in')
  await userEvent.click(canvas.getByRole('button', { name: 'Search' }))
}

export const Idle = meta.story({
  render: withSearch('pending'),
  play: async ({ canvas }) => {
    await expect(canvas.getByRole('heading', { name: 'Find a request' })).toBeVisible()
    await expect(canvas.getByRole('searchbox', { name: 'Subject or email address' })).toHaveValue('')
    await expect(canvas.queryByRole('list', { name: 'Requests found' })).toBeNull()
  },
})

export const Loading = meta.story({
  render: withSearch('pending'),
  play: async (context) => {
    await searchFor(context)
    await expect(context.canvas.getByRole('button', { name: 'Searching…' })).toBeDisabled()
    await expect(context.canvas.queryByRole('list', { name: 'Requests found' })).toBeNull()
  },
})

export const Empty = meta.story({
  render: withSearch({ value: [] }),
  play: async (context) => {
    await searchFor(context)
    await expect(await context.canvas.findByRole('status')).toHaveTextContent('No requests found')
  },
})

export const Loaded = meta.story({
  tags: ['key-page'],
  render: withSearch({ value: found }),
  play: async (context) => {
    await searchFor(context)
    const list = await context.canvas.findByRole('list', { name: 'Requests found' })
    const items = await context.canvas.findAllByRole('listitem')
    await expect(items).toHaveLength(2)
    await expect(list).toHaveTextContent('Cannot sign in')
    await expect(list).toHaveTextContent('Closed')
  },
})

export const ServiceUnavailable = meta.story({
  render: withSearch({ error: 'REQUESTS_UNAVAILABLE' }),
  play: async (context) => {
    await searchFor(context)
    await expect(await context.canvas.findByRole('alert')).toHaveTextContent('The service is not available')
    await expect(context.canvas.getByRole('searchbox', { name: 'Subject or email address' })).toHaveValue('sign in')
  },
})
