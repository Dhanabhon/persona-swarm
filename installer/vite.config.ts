import { defineConfig } from 'vite';
import { svelte } from '@sveltejs/vite-plugin-svelte';
import tailwindcss from '@tailwindcss/vite';

export default defineConfig({
  plugins: [svelte(), tailwindcss()],
  clearScreen: false,
  server: {
    host: '127.0.0.1',
    port: 1420,
    strictPort: true,
    fs: { allow: ['.', '../guide', '../skills/persona-swarm/assets/fonts'] },
    watch: { ignored: ['**/src-tauri/**'] }
  },
  build: { target: ['es2022', 'safari16.4'] }
});
