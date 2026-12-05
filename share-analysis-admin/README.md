# Share Analysis Admin

Standalone Angular admin UI for Share Analysis. The app uses PrimeNG with the
Aura theme and a responsive top navigation bar; it intentionally has no sidebar.

## Run locally

Requires Node.js 22.22.3 or newer and npm.

Start the API first in a second terminal from the repository root:

```powershell
uv run --env-file .env uvicorn share_analysis_api.main:app --reload
```

Then start the UI from this folder:

```powershell
npm install
npm start
```

Open http://localhost:4200. `npm run build` creates the production bundle under
`dist/share-analysis-admin/`.

## Main navigation

- Overview dashboard
- Option chain
- Notebooks
- Data imports

Dashboard figures are clearly labeled sample values. The option chain page
loads expiries and latest snapshots from the API. The development server proxies
`/api/options` requests to `http://127.0.0.1:8000/options`; other admin sections are still
navigation-ready placeholders.

## UI libraries

- Angular standalone components and router
- PrimeNG components with the Aura theme
- PrimeIcons Angular SVG components
