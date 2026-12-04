import { defineConfig } from 'vite'
import { fileURLToPath } from 'node:url'
import react from '@vitejs/plugin-react'

// Two pages from one codebase: the game (index.html) and the music
// students' page (music/index.html, served at /music/).
const page = (p) => fileURLToPath(new URL(p, import.meta.url))

export default defineConfig({
  plugins: [react()],
  build: {
    rollupOptions: {
      input: { main: page('./index.html'), music: page('./music/index.html') },
    },
  },
})
