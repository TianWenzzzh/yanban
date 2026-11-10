/// <reference types="vitest/config" />
import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

export default defineConfig({
  plugins: [react()],
  test: { include: ['tests/**/*.test.ts'] },
  server: { host: '127.0.0.1', proxy: { '/functions/v1/app': 'http://127.0.0.1:8000' } },
  preview: { host: '127.0.0.1', proxy: { '/functions/v1/app': 'http://127.0.0.1:8000' } },
  build: { outDir: 'dist' },
})
