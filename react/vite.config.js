import process from 'node:process';
import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

export default defineConfig({
  base: process.env.HSMS_WEB_BASE || '/',
  plugins: [react()],
  build: {
    rollupOptions: {
      output: {
        manualChunks: {
          mui: ['@mui/material', '@mui/icons-material', '@emotion/react', '@emotion/styled']
        }
      }
    }
  },
  server: {
    proxy: {
      '/api': process.env.HSMS_PROXY || 'http://localhost:8177',
      '/actuator': process.env.HSMS_PROXY || 'http://localhost:8177'
    }
  }
});
