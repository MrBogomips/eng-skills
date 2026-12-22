import preview from '../../../.storybook/preview'
import { expect, fn } from 'storybook/test'
import { TextField } from './TextField'

const meta = preview.meta({
  component: TextField,
  args: { label: 'Email address', onChange: fn() },
})

export const Default = meta.story({
  play: async ({ canvas, userEvent, args }) => {
    const input = canvas.getByRole('textbox', { name: 'Email address' })
    await userEvent.type(input, 'ada@example.com')
    await expect(input).toHaveValue('ada@example.com')
    await expect(args.onChange).toHaveBeenCalled()
  },
})

/** The hint is announced with the field. */
export const WithHint = meta.story({
  args: { hint: 'We only use it to answer you.' },
  play: async ({ canvas }) => {
    const input = canvas.getByRole('textbox', { name: 'Email address' })
    await expect(input).toHaveAccessibleDescription('We only use it to answer you.')
    await expect(input).not.toHaveAttribute('aria-invalid')
  },
})

/** The error replaces the hint, is announced with the field, and marks it invalid. */
export const Invalid = meta.story({
  args: { hint: 'We only use it to answer you.', error: 'Enter an email address like name@example.com.' },
  play: async ({ canvas }) => {
    const input = canvas.getByRole('textbox', { name: 'Email address' })
    await expect(input).toBeInvalid()
    await expect(input).toHaveAccessibleDescription('Enter an email address like name@example.com.')
  },
})

export const Required = meta.story({
  args: { required: true },
  play: async ({ canvas }) => {
    await expect(canvas.getByRole('textbox', { name: 'Email address' })).toBeRequired()
  },
})

export const Disabled = meta.story({
  args: { disabled: true, defaultValue: 'ada@example.com' },
  play: async ({ canvas }) => {
    await expect(canvas.getByRole('textbox', { name: 'Email address' })).toBeDisabled()
  },
})

/** Tab reaches the field and typing goes into it; clicking the label focuses it. */
export const KeyboardEntry = meta.story({
  play: async ({ canvas, userEvent }) => {
    const input = canvas.getByRole('textbox', { name: 'Email address' })
    await userEvent.tab()
    await expect(input).toHaveFocus()
    await userEvent.keyboard('ada')
    await expect(input).toHaveValue('ada')
    await userEvent.tab()
    await expect(input).not.toHaveFocus()
    await userEvent.click(canvas.getByText('Email address'))
    await expect(input).toHaveFocus()
  },
})
