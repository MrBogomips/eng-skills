import preview from '../../../.storybook/preview'
import { expect, fn } from 'storybook/test'
import { Button } from './Button'

const meta = preview.meta({
  component: Button,
  args: { children: 'Delete account', onClick: fn() },
})

export const Primary = meta.story({
  args: { children: 'Save changes' },
  play: async ({ canvas, userEvent, args }) => {
    await userEvent.click(canvas.getByRole('button', { name: 'Save changes' }))
    await expect(args.onClick).toHaveBeenCalledTimes(1)
  },
})

export const Secondary = meta.story({
  args: { variant: 'secondary', children: 'Cancel' },
  play: async ({ canvas, userEvent, args }) => {
    await userEvent.click(canvas.getByRole('button', { name: 'Cancel' }))
    await expect(args.onClick).toHaveBeenCalledTimes(1)
  },
})

/** Destructive action, for example on the settings page. */
export const Danger = meta.story({
  args: { variant: 'danger' },
  play: async ({ canvas, userEvent, args }) => {
    await userEvent.click(canvas.getByRole('button', { name: 'Delete account' }))
    await expect(args.onClick).toHaveBeenCalledTimes(1)
  },
})

/** The action is running: the button is busy and cannot be activated again. */
export const DangerBusy = meta.story({
  args: { variant: 'danger', loading: true, children: 'Deleting account…' },
  play: async ({ canvas, args }) => {
    const button = canvas.getByRole('button', { name: 'Deleting account…' })
    await expect(button).toBeDisabled()
    await expect(button).toHaveAttribute('aria-busy', 'true')
    await expect(args.onClick).not.toHaveBeenCalled()
  },
})

export const Small = meta.story({
  args: { variant: 'danger', size: 'small' },
  play: async ({ canvas }) => {
    await expect(canvas.getByRole('button', { name: 'Delete account' })).toHaveClass('kit-button--small')
  },
})

export const Disabled = meta.story({
  args: { variant: 'danger', disabled: true },
  play: async ({ canvas, userEvent, args }) => {
    const button = canvas.getByRole('button')
    await expect(button).toBeDisabled()
    await userEvent.click(button)
    await expect(args.onClick).not.toHaveBeenCalled()
  },
})

/** Reached with Tab, activated with Enter and with Space. */
export const KeyboardActivation = meta.story({
  args: { children: 'Save changes' },
  play: async ({ canvas, userEvent, args }) => {
    await userEvent.tab()
    await expect(canvas.getByRole('button', { name: 'Save changes' })).toHaveFocus()
    await userEvent.keyboard('{Enter}')
    await userEvent.keyboard(' ')
    await expect(args.onClick).toHaveBeenCalledTimes(2)
  },
})

/** A disabled button is skipped by Tab. */
export const KeyboardSkipsDisabled = meta.story({
  args: { disabled: true },
  play: async ({ canvas, userEvent }) => {
    await userEvent.tab()
    await expect(canvas.getByRole('button')).not.toHaveFocus()
  },
})
