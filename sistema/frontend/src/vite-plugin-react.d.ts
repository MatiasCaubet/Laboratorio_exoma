// Type declarations to override @vitejs/plugin-react types
// Workaround for TS 5.x compatibility issues with @vitejs/plugin-react v6.x

declare module '@vitejs/plugin-react' {
  import type { Plugin } from 'vite'

  interface ReactPluginOptions {
    include?: string | RegExp | (string | RegExp)[]
    exclude?: string | RegExp | (string | RegExp)[]
    jsxImportSource?: string
    jsxRuntime?: 'classic' | 'automatic' | 'preserve'
    babel?: {
      plugins?: unknown[]
      presets?: unknown[]
      babelrc?: boolean
      configFile?: string | false
    }
  }

  function react(options?: ReactPluginOptions): Plugin
  export default react
}