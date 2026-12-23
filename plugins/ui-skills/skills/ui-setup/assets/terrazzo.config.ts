import { defineConfig } from '@terrazzo/cli'
import css from '@terrazzo/plugin-css'

export default defineConfig({
  tokens: ['./tokens/tokens.resolver.json'],
  outDir: './src/tokens/',
  plugins: [
    css({
      filename: 'tokens.css',
      variableName: (token) => token.id.replace(/\./g, '-'),
      // One theme. A second one is a modifier in tokens.resolver.json, with one more entry here for its input.
      permutations: [{ input: {}, prepare: (c) => `:root {\n${c}\n}` }],
    }),
  ],
  lint: {
    rules: {
      'core/consistent-naming': ['error', { format: 'kebab-case' }],
      'a11y/min-contrast': [
        'error',
        {
          level: 'AA',
          // One pair for each text token and the surface it is read on.
          pairs: [{ foreground: 'color.text.default', background: 'color.surface.page' }],
        },
      ],
    },
  },
})
