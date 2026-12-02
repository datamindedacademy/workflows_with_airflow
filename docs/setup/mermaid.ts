// Deck-level Mermaid styling in the Data Minded palette, instead of Mermaid's default blue.
import { defineMermaidSetup } from '@slidev/types'

export default defineMermaidSetup(() => ({
  theme: 'base',
  themeVariables: {
    fontFamily: 'DM Sans, sans-serif',
    fontSize: '15px',
    primaryColor: '#e9edff',        // --dm-authentic: node fill
    primaryBorderColor: '#543edc',  // --dm-connecting: node border
    primaryTextColor: '#080635',    // --dm-premium: node text
    lineColor: '#543edc',
    secondaryColor: '#f2f2f4',
    tertiaryColor: '#ffffff',
    edgeLabelBackground: '#ffffff',
  },
}))
