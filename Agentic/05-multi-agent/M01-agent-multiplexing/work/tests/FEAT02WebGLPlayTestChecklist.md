# FEAT-02 WebGL Manual Play-Test Checklist

Feature: **Chiến Đấu Roguelike 2D Pixel (`FEAT-02`)**
Target Runtime: Unity `6000.7.1f1` WebGL build hosted on GitHub Pages (single-threaded browser main loop, New Input System, URP 2D, uGUI).

## Pre-Flight Environment Checks
- [ ] WebGL build loads without browser console uncaught exceptions or `System.IO` / `Thread.Sleep` hangs.
- [ ] Clicking inside the WebGL canvas captures keyboard (`WASD` / Arrow keys, `Space`) and mouse cursor focus cleanly.

## Acceptance Criteria Checks (`webgl_manual_check`)
- [ ] **AC-13:** Open the FEAT-02 WebGL build in a desktop browser, move with `WASD`/Arrow keys, aim with the mouse cursor, fire with Left Mouse Button, trigger Dodge Roll with `Space`, and observe the Dodge Roll cooldown HUD indicator. Verify all timers (`fire_rate`, `1.2s` reload, `0.25s` roll, `0.20s` i-frames, `1.0s` cooldown, `0.5s` hit blink) run smoothly on the browser main thread without stalls and the uGUI HUD stays aligned without layout clipping (`webgl_manual_check`).
