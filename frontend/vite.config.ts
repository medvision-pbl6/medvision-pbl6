import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// https://vite.dev/config/
export default defineConfig({
  plugins: [react()],
  // xmlbuilder2, imported by Cornerstone, needs EventEmitter in the browser.
  resolve: { alias: { events: 'events/' } },
  server: {
    // Docker Desktop bind mounts may not forward native file events.
    watch: { usePolling: true, interval: 250 },
  },
})
