# Clinical review workspace

Run `docker compose --profile clinical up --build -d clinician` from the repository root with a provisioned development database and a synthetic doctor or administrator account. Visit http://127.0.0.1:3080. This optional profile shares the backend and does not replace the research dashboard. It does not initialize a clinical database or create users.

Use synthetic data only. The client lists authorized patients and previously recorded results. Only login, identity and read operations are proxied. Search applies to the current page locally. Sign-out clears in-memory credentials and displayed data. Server-side tokens remain valid until expiration. The session closes after 15 idle minutes. Use a separate approved TLS configuration before any network deployment.

The browser checks use mocked API responses. The backend tests separately exercise role enforcement and result serialization. No clinical validation is implied. The legacy admin application remains unavailable.
