// Writes public/audio/manifest.json listing the audio files actually present,
// so the game only ever requests cues that exist (no 404 noise, no probing).
// Runs automatically before `npm run dev` and `npm run build`.
import { readdirSync, writeFileSync, existsSync } from 'node:fs'
import { join, dirname } from 'node:path'
import { fileURLToPath } from 'node:url'

const root = join(dirname(fileURLToPath(import.meta.url)), '..', 'public', 'audio')
const files = []
for (const dir of ['sfx', 'music']) {
  const p = join(root, dir)
  if (!existsSync(p)) continue
  for (const f of readdirSync(p)) if (/\.(mp3|m4a|ogg|wav)$/i.test(f)) files.push(`${dir}/${f}`)
}
files.sort()
writeFileSync(join(root, 'manifest.json'), JSON.stringify({ files }, null, 2) + '\n')
console.log(`audio manifest: ${files.length} file(s)`)
