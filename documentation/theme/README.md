# Zensical palette export

Selected palette: Command Blue (technology/terminals/command-blue).
Target compatibility: 0.1.6. Both modes included.

Copy theme.css to docs/stylesheets/theme.css. Merge zensical-config.yml into your existing mkdocs.yml. Keep the native default/slate mode entries and their media queries (system preference on first visit). When included, copy mode-control.css and zensical-mode-control.css to docs/stylesheets/ and zensical-mode-control.js to docs/javascripts/, then merge the matching extra_css and extra_javascript entries. The optional two-state bridge uses native palette inputs; Zensical still owns mode persistence.

Optional Zensical mode bridge uses the shared sliding Light/Dark control and native palette state. System preference is used initially; native saved choices remain authoritative. Unsupported palette markup retains the native control.

Review actual foreground/background pairs, focus states and disabled controls in your application. This export is not an accessibility certification. Preserve LICENSE, CREDITS.md, SOURCE-CREDITS.md and manifest.json. No runtime fetch or CDN is required by these adapter files.
