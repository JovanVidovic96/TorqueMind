# TorqueMind web app

React 19, TypeScript, Vite, Mantine, React Router and TanStack Query.

## Development

Requires the Node.js version in the root `.nvmrc`. Run everything from this folder.

```bash
npm install
npm run dev          # http://localhost:5173, /api is proxied to http://localhost:8000
```

## Checks

These are the same steps the `frontend` CI job runs:

```bash
npm run format:check # Prettier (npm run format fixes the files)
npx oxlint           # lint
npm test             # Vitest (npm run test:watch while developing)
npm run build        # type check and production build
```
