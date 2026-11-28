# Audio files for Summer Quest

Drop files in here with **exactly these names** and they start playing on the
next deploy. Every file is optional — anything missing is simply silent.

## Format

- **MP3**, 44.1 kHz. Mono is fine for effects; stereo for music. 128–192 kbps.
- Loudness: aim for about **−16 LUFS** for music and **−12 LUFS** for effects,
  peaks under −1 dBFS, so nothing jumps out. Effects are played at 80 %
  volume, music at 35 %, on top of that.
- Effects: **short** — 0.2–1.5 s, with a clean start (no silence padding).
- Music: made to **loop seamlessly** (the player loops the file as-is, so
  trim to an exact bar and avoid reverb tails at the end). 45–120 s is plenty.
- Keep the whole folder under ~10 MB; these ship with the site.

## Sound effects — `sfx/`

| File | Plays when |
|---|---|
| `click.mp3` | any button is tapped |
| `correct.mp3` | an answer is graded right |
| `incorrect.mp3` | an answer is graded wrong |
| `timeout.mp3` | the question clock hits zero |
| `tick.mp3` | each of the last 10 seconds on the clock |
| `boss-hit.mp3` | the boss question is answered right (plays instead of `correct`) |
| `quest-complete.mp3` | the quest summary appears |
| `expedition-complete.mp3` | the expedition summary appears |
| `streak.mp3` | a streak bonus was paid (shortly after the summary sound) |
| `badge.mp3` | a new badge is unlocked (shortly after the summary sound) |
| `level-up.mp3` | the quest pushed the player to a new level |
| `sticker.mp3` | an expedition sticker is earned |
| `message-send.mp3` | a message is sent |
| `message-receive.mp3` | a new message arrives while the thread is open |
| `phone-ring.mp3` | an incoming Family Phone call (loops until answered) |

## Music — `music/` (all loop)

| File | Plays on |
|---|---|
| `home.mp3` | the "Who's playing?" screen and the home screen |
| `quest.mp3` | daily quest questions |
| `expedition.mp3` | expedition trivia questions |
| `boss-approaches.mp3` | the "THE BOSS APPROACHES…" intro card |
| `boss-battle.mp3` | the boss question itself |
| `victory.mp3` | the quest / expedition summary |
| `reading-room.mp3` | the Reading Room shelf and reader |

Music fades between tracks and is silent during Family Phone calls, in
Messages, and in the Parent Zone. The 🔊 button on the home screen cycles
sound on → effects only → muted, remembered per device.
