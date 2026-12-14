# Terminal colorations

Five original palettes for developer tools, command-line-inspired interfaces and
technical documentation. Each has a deliberately designed light and dark mode.

[Browse the collection](https://themes.zevarix.com/browse/technology/terminals/) ·
[Try Command Blue](https://themes.zevarix.com/#palette=command-blue&mode=light&view=compare) ·
[Collection directory](../../COLLECTIONS.md)

[![Terminal palettes in light and dark with decorative swatches](preview.svg)](preview.svg)

| ID | Palette | Direction |
| --- | --- | --- |
| command-blue | Command Blue | Navy, cyan and cool paper white. |
| phosphor | Phosphor | Green phosphor, forest and mint. |
| amber-screen | Amber Screen | Amber glow, espresso and cream. |
| graphite-prompt | Graphite Prompt | Neutral graphite, silver and steel blue. |
| violet-shell | Violet Shell | Lavender, indigo and night violet. |

**Default:** Command Blue, light appearance. This default applies to this pack;
it is not a decision about any consuming project's branding.

Use [themes.json](themes.json) as the canonical data, [themes.css](themes.css)
for CSS variables, or [themes.tokens.json](themes.tokens.json) for DTCG tokens.
The [platform adapter guide](../../docs/ADAPTERS.md) explains Zensical,
Starlight, Bootstrap and Tailwind exports.

The collection is original Zevarix Themes work developed with ChatGPT and
distributed under the [MIT License](../../LICENSE). Its inspirations are
general terminal and console aesthetics. It does not reproduce or claim
compatibility with a particular terminal emulator's ANSI color profile.

Text and controls are designed against intended role pairs, with shared
semantic colors for status messages. Decorative pop swatches are not
automatically text colors. Subtle surface borders need not define interactive
control boundaries; use the stronger control border and verify actual focus
and component states. These color-pair checks are not an accessibility audit
of a consuming website or application.
