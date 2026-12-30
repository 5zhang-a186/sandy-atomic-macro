import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'

export default defineConfig({
  cacheDir: '.vite-cache',
  plugins: [vue()],
  server: {
    // 本地联调代理：把 /chat /skills /models 等 API 请求转发到 FastAPI 后端
    // 前端只需请求相对路径（如 fetch('/chat')），由 Vite 转发到 127.0.0.1:8000，
    // 避免浏览器跨域问题，也无需把后端地址写死在前端代码里。
    proxy: {
      '/chat': { target: 'http://127.0.0.1:8000', changeOrigin: true },
      '/skills': { target: 'http://127.0.0.1:8000', changeOrigin: true },
      '/models': { target: 'http://127.0.0.1:8000', changeOrigin: true },
      '/health': { target: 'http://127.0.0.1:8000', changeOrigin: true },
    },
  },
})
