process.env.NODE_ENV = 'production'
// T16 V4: regenerate the read-only transparency payload before bundling so the SPA ships current data.
const { execFileSync } = await import('node:child_process')
execFileSync(process.execPath, ['dev/transparency.mjs'], { stdio: 'inherit' })
const { build } = await import('vite')
await build({ mode: 'production' })
