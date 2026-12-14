import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// `npm run dev` proxies API calls to the FastAPI server on :8000.
// `npm run build` writes the production bundle into app/static, which FastAPI serves at /.
export default defineConfig({
  plugins: [react()],
  build: { outDir: '../app/static', emptyOutDir: true },
  server: {
    proxy: { '/chat': 'http://localhost:8000', '/transcribe': 'http://localhost:8000' },
  },
})
