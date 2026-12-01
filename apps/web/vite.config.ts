import { defineConfig, type Plugin } from 'vite'
import react from '@vitejs/plugin-react'

// A versão do commit entra no index.html uma única vez, na compilação, para
// que o mesmo dist/ possa ser conferido em qualquer ambiente (cenário 16). O
// ambiente não entra aqui: ele vem do config.json publicado em cada bucket.
function versaoNoHtml(): Plugin {
  const versao = process.env.VERSAO_WEB || 'desenvolvimento'
  if (!/^[\w.-]+$/.test(versao)) {
    throw new Error(`VERSAO_WEB inválida: ${versao}. Use letras, números, ponto, hífen ou sublinhado.`)
  }
  return {
    name: 'versao-no-html',
    transformIndexHtml: (html) => html.replace('%VERSAO_WEB%', versao),
  }
}

export default defineConfig({
  plugins: [react(), versaoNoHtml()],
  server: {
    proxy: { '/api': 'http://localhost:8080' },
  },
})
