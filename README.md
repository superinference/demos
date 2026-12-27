# SuperInference — Demos

Auto-published recordings of the interactive **ami** TUI, consumed by
[www.superinference.org/demos](https://www.superinference.org/demos).

Bundled at the repo root as:

```
<scene-id>/
  <scene-id>.cast   # asciinema recording
  <scene-id>.gif    # rendered animation
  <scene-id>.png    # poster thumbnail
  <scene-id>.yml    # metadata (title, description, model, categories, duration)
index.json          # aggregated manifest the site fetches
```

Note: Do not hand-edit the demo folders or index.json: each publish adds new
demos and rebuilds the manifest.

## Shared media (`assets/media/`)

Images and clips the **Multimedia** demos download and open in the TUI, drawn
from scratch by the recorder's `scripts/demo-media.sh` and released under
[CC0](https://creativecommons.org/publicdomain/zero/1.0/). `assets/media/index.json`
lists each file with its media type, size, pixels, frames, sha256 and what it
shows. Fetch one from
`https://raw.githubusercontent.com/superinference/demos/main/assets/media/<name>`.

| File | What it is |
|---|---|
| `chart.png` | A labelled bar chart, "Requests per day" |
| `landscape.jpg` | A drawn landscape: sky, sun, mountains, a lake |
| `bounce.gif` | An animated ball bouncing across the frame |
| `clip.webm`, `clip.mp4` | A 3-second clip of a square crossing the frame |
