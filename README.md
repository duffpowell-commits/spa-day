# Spa Day

Generic prototype. No deployment or release.

## Prototype lane
Godot 4.7.2, Compatibility, portrait 540×960. Open the project for an offline
two-avatar preview, then tap/drag the rug and choose an outfit. Pause and
resume at any time. No personal assets.

### Local backend (owner setup)
Use a disposable local Supabase instance. Install the Supabase CLI and
Docker, run `supabase init`, enable anonymous sign-ins in its local config
and run `supabase start`. The migration creates a private two-member
room with row-level membership checks and per-member state writes.
Enter your local API URL and publishable/anon key in the game (never a
service-role key); create a room, copy the generated invite to another
browser profile, and join. The invite is a private bearer code; share it
only with the intended partner. Retry/resume refreshes the existing session
and loads the persisted state. Each profile maintains its own local session.
The project never includes an actual key or endpoint.

### Local verification
Run `tests/run.sh`. To exercise the real backend, provide
`SPA_LOCAL_URL` and `SPA_LOCAL_KEY` in the local environment, then run
`python3 tests/test_backend.py -v`. No values are printed.
Install matching Godot Web export templates, then export the Web preset.
CI is manual/PR only and artifact-only; it never deploys.
