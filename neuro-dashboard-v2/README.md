# NeuroPredict dashboard

A Persian, responsive research dashboard using 15,000 synthetic records (5,000 base records and 10,000 generated records). Cohort filters apply to summaries, charts, patient lists and CSV exports. The analytics view compares distributions, means, medians and quartiles by group. The quality view checks record structure. The NeuroPredict icon is in `assets/brand.svg` and is embedded in the portable build. No clinical prediction model or clinical validation is included.

## Local development

Install Python 3 and Node.js 22 or newer. From `neuro-dashboard-v2/`, run:

```sh
npm ci
npm run build
npm run check
npm test
npx wrangler dev
```

Open [dist/neuropredict-dashboard.html](dist/neuropredict-dashboard.html) directly for offline use, or serve this directory locally with `python3 -m http.server 8000` and visit `http://localhost:8000/` to work on the unbundled source. The additional records are generated deterministically by `src/data/synthetic.js` using a fixed seed. They are illustrative only.

| Directory / file | Purpose |
| --- | --- |
| `index.html`, `src/app.js` | HTML entry point and application UI/state |
| `src/components/` | Local CSV import and validation |
| `src/data/` | Existing synthetic fixture, generator, UCI voice fixture and MRI preview |
| `src/styles/`, `assets/` | Styles, fonts and brand icon |
| `src/worker/` | Worker template |
| `scripts/`, `mri/` | Build and provenance-specific preparation scripts |
| `tests/` | Portable UI, unbundled source and Worker tests |
| `dist/` | Generated portable HTML and Worker; do not edit by hand |
| `archive/` | Previous root standalone HTML snapshot, retained as historical evidence only |

Edit the source files and rebuild. Both reviewed outputs in `dist/` are tracked for offline use and Worker deployment. `npm run check` validates the portable HTML against the source and checks that the Worker embeds the exact same bytes (gzip bytes can differ across Python/zlib versions). The previous root HTML is preserved byte-for-byte in `archive/neuropredict-dashboard.html`; use the current build instead. This standalone application does not replace the missing API-integrated frontend and admin dashboard.

## Cloudflare deployment

Authenticate with `npx wrangler login`, then run `npm test` after building, then `npm run deploy` from this directory only when an actual release is intended. The deploy script rebuilds first. The configured Worker name is `neuropredict-dashboard`. Deploying updates that Worker in the authenticated account.

The clinical cohort is synthetic; the separate UCI voice dataset and OpenNeuro MRI preview have their own provenance descriptions. Do not embed identifiable patient information in the public bundle.

## Local CSV import

Use the local import page to load up to 10,000 pseudonymized records (2 MB maximum) per file. The browser validates required columns, dates, numeric values and unique identifiers. Download a sample from the same page. Imported data stays in page memory, is cleared on refresh, and is never sent to the Worker. CSV export can contain local records, so store exported files securely. Do not use direct patient identifiers.

## Real voice dataset

The separate voice view uses the UCI Parkinsons dataset, Little (2007), DOI
https://doi.org/10.24432/C59C74, licensed CC BY 4.0.
The official archive is https://archive.ics.uci.edu/static/public/174/parkinsons.zip .
The dashboard selects acoustic features and replaces source names with sequential
subject and recording codes. Run `python3 scripts/build_voice.py parkinsons.zip` to
recreate `src/data/voice.js` from the checksum-verified archive. UCI describes 31 people;
the downloaded file contains 32 distinct subject codes across 195 recordings.
These data are separate from synthetic clinical records. Repeated recordings
must not be treated as independent participants for model evaluation.
