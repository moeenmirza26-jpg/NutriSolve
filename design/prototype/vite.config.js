import vue from '@vitejs/plugin-vue'
import tailwindcss from '@tailwindcss/vite'

export default {
  plugins: [vue(), tailwindcss()],
  server: { host: '127.0.0.1', port: 5180 },
}
