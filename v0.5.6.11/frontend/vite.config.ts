import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

const variant = process.env.FRONTEND_VARIANT ?? 'classic';
if (variant !== 'classic' && variant !== 'modern') {
  throw new Error('FRONTEND_VARIANT deve ser classic ou modern.');
}

export default defineConfig({
  plugins: [
    react(),
    ...(variant === 'modern' ? [{
      name: 'portal-modern-entry',
      transformIndexHtml: {
        order: 'pre' as const,
        handler: (html: string) => html
          .replace('/src/main.tsx', '/src/modern/main.tsx')
          .replace('#082B5D', '#f8f9fb'),
      },
    }] : []),
  ],
  server: {
    port: 5173,
  },
});
