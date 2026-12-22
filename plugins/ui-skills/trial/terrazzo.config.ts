import { defineConfig } from '@terrazzo/cli'
import css from '@terrazzo/plugin-css'
import js from '@terrazzo/plugin-js'

const indent = (declarations: string, spaces: number) =>
  declarations
    .split('\n')
    .map((line) => `${' '.repeat(spaces)}${line.trim()}`)
    .join('\n')

export default defineConfig({
  tokens: ['./tokens/tokens.resolver.json'],
  outDir: './src/tokens/',
  plugins: [
    css({
      filename: 'tokens.css',
      variableName: (token) => token.id.replace(/\./g, '-'),
      // Light is the default. Dark follows the system setting unless the page
      // forces a theme with data-theme on the root element.
      permutations: [
        {
          input: {},
          prepare: (c) => `:root {\n  color-scheme: light dark;\n${indent(c, 2)}\n}`,
        },
        {
          input: { theme: 'dark' },
          prepare: (c) =>
            `@media (prefers-color-scheme: dark) {\n  :root:not([data-theme="light"]) {\n${indent(c, 4)}\n  }\n}\n\n[data-theme="dark"] {\n  color-scheme: dark;\n${indent(c, 2)}\n}`,
        },
        {
          input: { theme: 'light' },
          prepare: (c) => `[data-theme="light"] {\n  color-scheme: light;\n${indent(c, 2)}\n}`,
        },
      ],
    }),
    js({ filename: 'tokens.js', contexts: { theme: ['light', 'dark'] } }),
  ],
  lint: {
    rules: {
      'core/consistent-naming': ['error', { format: 'kebab-case' }],
      'a11y/min-contrast': [
        'error',
        {
          level: 'AA',
          pairs: [
            { foreground: 'color.text.default', background: 'color.surface.page' },
            { foreground: 'color.text.muted', background: 'color.surface.page' },
            { foreground: 'color.feedback.danger.text', background: 'color.surface.page' },
            { foreground: 'color.feedback.success.text', background: 'color.surface.page' },
            { foreground: 'color.feedback.info.text', background: 'color.surface.page' },
            { foreground: 'color.text.default', background: 'color.field.background' },
            {
              foreground: 'color.action.primary.text',
              background: 'color.action.primary.background',
            },
            {
              foreground: 'color.action.secondary.text',
              background: 'color.action.secondary.background',
            },
            {
              foreground: 'color.action.danger.text',
              background: 'color.action.danger.background',
            },
          ],
        },
      ],
    },
  },
})
