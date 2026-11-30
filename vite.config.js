import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

export default defineConfig({
  plugins: [react()],
  server: {
    port: 5174,
    host: true,
    open: false,
    proxy: {
      '/api': {
        ws: true,
        target: process.env.API_TARGET || 'http://127.0.0.1:8000',
        changeOrigin: true,
        secure: false
      },
      '/ws': {
        target: (process.env.API_TARGET || 'http://127.0.0.1:8000').replace(/^http/, 'ws'),
        ws: true
      }
    }
  }
});
