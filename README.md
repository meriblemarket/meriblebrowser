# Merible Browser

A real desktop web browser built with PyQt5 + QtWebEngine.

- Launches with a full-window playback of `assets/intro.mp4` (click or press
  any key to skip).
- Home page is a native "speed dial" screen — 5 boxes: **Merible**,
  **Google**, and 3 blank "Add Link" slots. Click a filled box to go there,
  right-click any box (or click an empty one) to rename it / set its URL.
  Edits are saved to `links.json` next to the app, so they persist between
  runs.
- Colors are neon blue/cyan + neon green accents with neon pink used for
  hover/highlight states, matching merible.com. All defined once in the
  `COLORS` dict near the top of `main.py` — easy to tweak further.

## Run from source

```
pip install -r requirements.txt
python main.py
```

PyQtWebEngine bundles Chromium, so the install is a few hundred MB.

## Build a standalone .exe

PyInstaller builds for whatever OS it runs on, so the .exe has to be built
**on a Windows machine** (this can't be cross-compiled from here):

1. Copy this whole `merible_browser` folder to a Windows PC.
2. Open a command prompt in that folder and run:
   ```
   pip install -r requirements.txt
   build_exe.bat
   ```
3. The finished `Merible Browser.exe` appears in the `dist` folder. It's
   fully standalone — the intro video is bundled in, and `links.json` is
   created next to the .exe on first run.

## Notes

- Edit the `DEFAULT_LINKS` list in `main.py` to change what a fresh install
  starts with (existing `links.json` files aren't touched).
- The toolbar's address bar accepts URLs or search terms (falls back to a
  DuckDuckGo search if what you type doesn't look like a URL).
