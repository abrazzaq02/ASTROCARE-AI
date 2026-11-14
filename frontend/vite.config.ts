import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite'

export default defineConfig(({mode})=>{
  if(mode==='production'&&process.env.VERCEL==='1'&&!process.env.VITE_API_URL){
    throw new Error('Set VITE_API_URL in Vercel to the deployed FastAPI base URL before building.')
  }
  return {plugins:[react(),tailwindcss()]}
})
