/* Zevarix Themes — Zensical 0.1.6 two-state appearance bridge (MIT).
   Native palette inputs own the selection and persistence. This replaces only
   their visible presentation, and leaves the native control as a fallback. */
(() => {
  "use strict";
  let active;
  const schemes = { light: "default", dark: "slate" };

  function restore() {
    if (!active) return;
    active.observer.disconnect();
    active.form.classList.remove("zt-native-palette-hidden");
    active.group.remove();
    active = undefined;
  }

  function mount() {
    const form = document.querySelector('form[data-md-component="palette"]');
    if (active?.form === form && active.group.isConnected) return;
    restore();
    if (!form || !document.body) return;
    const inputs = [...form.querySelectorAll('input[type="radio"][data-md-color-scheme]')];
    const native = Object.fromEntries(Object.entries(schemes).map(([mode, scheme]) =>
      [mode, inputs.find(input => input.dataset.mdColorScheme === scheme)]));
    // Only enhance the qualified two-scheme native control, never an auto or
    // custom multi-palette configuration. Do not invent a second storage key.
    if (inputs.length !== 2 || !native.light || !native.dark) return;
    const current = () => Object.keys(schemes).find(mode =>
      document.body.dataset.mdColorScheme === schemes[mode]);
    if (!current()) return;

    const group = document.createElement("div");
    group.className = "mode-control zt-zensical-mode";
    group.setAttribute("role", "group");
    group.setAttribute("aria-label", "Appearance");
    const buttons = {};
    for (const mode of ["light", "dark"]) {
      const button = document.createElement("button");
      button.type = "button";
      button.dataset.mode = mode;
      button.textContent = mode === "light" ? "Light" : "Dark";
      button.setAttribute("aria-pressed", String(current() === mode));
      button.addEventListener("click", () => {
        if (current() === mode) return;
        // Zensical's native change handler updates the scheme and its own
        // stored preference. A selected radio may need an explicit event.
        if (native[mode].checked) native[mode].dispatchEvent(new Event("change", { bubbles: true }));
        else native[mode].click();
        if (current() !== mode) {
          // Incompatible host behavior: restore the native UI, never display
          // a selection that the actual documentation theme did not accept.
          restore();
          return;
        }
        sync();
      });
      buttons[mode] = button;
      group.append(button);
    }
    function sync() {
      const mode = current();
      if (!mode) {
        restore();
        return;
      }
      for (const [name, button] of Object.entries(buttons)) {
        button.setAttribute("aria-pressed", String(name === mode));
      }
    }
    const observer = new MutationObserver(sync);
    observer.observe(document.body, { attributes: true, attributeFilter: ["data-md-color-scheme"] });
    form.after(group);
    active = { form, group, observer };
    form.classList.add("zt-native-palette-hidden");
  }

  // Zensical documents this lifecycle for custom JavaScript, including instant
  // navigation. If the host doesn't expose it, keep its native control.
  if (typeof document$ !== "undefined" && typeof document$.subscribe === "function") {
    document$.subscribe(mount);
  }
})();
