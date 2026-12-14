# Arcade colorations

**3 palettes** inspired by arcade hardware families and original arcade
interface design, with light and dark modes: **6 light/dark combinations**. Find this pack under
**Gaming → Arcade** in the explorer.

**[Try the default palette](https://themes.zevarix.com/#collection=gaming%2Farcade&palette=cps2&mode=light&view=workspace)** · [Gaming overview](../README.md) · [System index](../SYSTEMS.md)

[![Arcade palettes: light and dark interface colors with decorative pop swatches](preview.svg)](preview.svg)

## Files and defaults

| File | Use |
| --- | --- |
| [themes.json](themes.json) | Canonical colors, palette IDs, labels, and inspiration notes. |
| [themes.css](themes.css) | Ready-to-use CSS custom properties for every palette in this pack. |
| [preview.svg](preview.svg) | Downloadable overview of the pack's light and dark colors. |

**Default:** Capcom CPS-2 (`cps2`), **light** mode.

**Data version:** `1.0.0` · **Pack name:** `gaming-arcade-colorations`.

## Use a palette

Copy `themes.css` beside your HTML file, then select the mode and palette on the
document root. Load one pack's stylesheet at a time.

```html
<html lang="en" data-theme="light" data-coloration="cps2">
  <head>
    <link rel="stylesheet" href="themes.css">
  </head>
</html>
```

Use the shared token names in your components:

```css
body { background: var(--ground); color: var(--ink); }
.card { background: var(--card); border: 1px solid var(--line); }
button { background: var(--accent); color: var(--on-ink); }
button:hover { background: var(--accent-hover); }
.decoration { color: var(--pop-1); }
```

Select the ID from the table below with `data-coloration`, and switch
`data-theme` between `light` and `dark`. The files work without a build step or
runtime dependencies.

For JSON consumers, select an entry from `colorations`, combine its `light` or
`dark` object with `semantic` for the same mode, and read decorative swatches
from `pop`. Every palette supplies 20 interface tokens per mode and four pop
colors; each semantic mode supplies 12 status tokens. See the shared
[token reference](../consoles/README.md#interface-tokens) for roles and CSS aliases.

## Palette IDs

| ID | Palette |
| --- | --- |
| `cps2` | Capcom CPS-2 |
| `naomi` | Sega NAOMI |
| `arcade-midnight` | Arcade Midnight |

## Credit and contribution

The CPS-2 and NAOMI palettes are original work by **Wren**, distributed under the
[MIT License](../../LICENSE). These are independent interpretations of the
named hardware, with source notes describing design intent. They do not claim
official manufacturer color accuracy or endorsement. Review the contrast of
the combinations and text sizes used in your interface.

**Arcade Midnight** is an original Zevarix Themes palette developed with ChatGPT for [Arcade Builders](https://github.com/zevarix/arcade-builders). Cool white/slate reading surfaces and blue accents in light mode become midnight/slate surfaces with cyan accents in dark mode. The sidebar tokens deliberately remain midnight in both modes, matching the Arcade Builders navigation. Decorative pink stays a pop swatch rather than a reading accent. Review the actual foreground/background combinations in each consuming interface.

[Preview Arcade Midnight — light](https://themes.zevarix.com/#collection=gaming%2Farcade&palette=arcade-midnight&mode=light&view=workspace) · [dark](https://themes.zevarix.com/#collection=gaming%2Farcade&palette=arcade-midnight&mode=dark&view=workspace).

Actual explorer captures of Arcade Midnight: [light](screenshots/midnight-light.jpg) and [dark](screenshots/midnight-dark.jpg). Both use the shared Light/Dark control; no mockups or retouching.

See the [import provenance](../README.md#import-provenance) for the
source archive and preservation details. To contribute, read the
[contributor guide](../../CONTRIBUTING.md) and
[theme guide](../../docs/THEME_GUIDE.md). Edit `themes.json`, update this
palette list, and run from the repository root:

```sh
node scripts/build-themes.mjs
node scripts/build-themes.mjs --check
```

The build regenerates this pack's CSS and SVG and the interactive explorer.
Review both modes and include the generated files with your contribution.
