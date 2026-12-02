// Deck-level code highlighting (the shared theme in ./theme is left untouched).
// A dark syntax theme; style.css paints the panel itself in the brand navy.
import { defineShikiSetup } from '@slidev/types'

export default defineShikiSetup(() => ({
  themes: {
    dark: 'github-dark',
    light: 'github-dark',
  },
}))
