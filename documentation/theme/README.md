# Zensical palette export

Selected palette: Arcade Midnight (gaming/arcade/arcade-midnight).
Target compatibility: 0.1.6. Both modes included.

Copy theme.css to docs/stylesheets/theme.css. Merge zensical-config.yml into your existing mkdocs.yml. Keep the native default/slate appearance control; it owns the mode and persistence. If using the shared two-button control, connect it to the native palette mechanism and qualify it separately.

Optional mode-control.css styles a labeled group of two native buttons, Light then Dark, with data-mode and aria-pressed. Host code owns initialization, switching and storage. It is not a universal mode-switching script.

Review actual foreground/background pairs, focus states and disabled controls in your application. This export is not an accessibility certification. Preserve LICENSE, CREDITS.md, SOURCE-CREDITS.md and manifest.json. No runtime fetch or CDN is required by these adapter files.
