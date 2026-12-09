# Production workflow (stages, files, commands)

| Stage | Command | Output |
|---|---|---|
| Setup | `setup`, `doctor` | `.venv`, READY |
| Scaffold | `quick "idea" --genre X -o story.stk` or `new myfilm` | story.stk |
| Validate | `lint story.stk` | LINT_OK + hints |
| Storyboard | `sheet story.stk -o storyboard.png` | one frame per shot |
| Cast lock | `characters story.stk -o characters.png` | characters.png + characters.lock.json |
| Estimate | `estimate story.stk` | runtime + render minutes |
| Draft | `render story.stk -o out --quality draft` | out/<Title>.mp4 |
| Fix one shot | `render ... --only s7` | other shots cached |
| Final | `render ... --quality standard` (or `high`) | MP4, subtitles.srt/.vtt, manifest.json |

Quality presets: draft 640x360@12 | lite 854x480@15 | standard 1280x720@24 | high 1920x1080@24 | ultra 1920x1080@30.
Slow computer: use draft/lite, `--workers 2`, fewer actors per shot. Fast computer: `--workers 8`.

## Episodes and videos longer than 10 minutes
One `.stk` per episode (`ep01.stk`, `ep02.stk`). Share characters through the library (`library save`) or copy CHARACTER lines. Render each separately. Join with ffmpeg: `ffmpeg -f concat -safe 0 -i list.txt -c copy season.mp4`.

## Outputs folder
`out/<Title>.mp4` final | `out/audio.wav` mix | `out/subtitles.srt|vtt` | `out/manifest.json` timeline + character fingerprints | `out/clips/` cached shots (delete to force re-render) | `out/cache/` cached voices.

## Resume
Re-running render reuses unchanged shots and voices automatically (content hash).
