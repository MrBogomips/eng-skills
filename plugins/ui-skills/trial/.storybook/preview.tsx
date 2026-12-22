import addonA11y from '@storybook/addon-a11y'
import addonDocs from '@storybook/addon-docs'
import { definePreview } from '@storybook/react-vite'
import '../src/tokens/tokens.css'
import '../src/index.css'

export default definePreview({
  addons: [addonA11y(), addonDocs()],
  parameters: {
    // An accessibility violation fails the story test, locally and in CI.
    a11y: { test: 'error' },
    controls: {
      matchers: {
        color: /(background|color)$/i,
        date: /Date$/i,
      },
    },
  },
})
