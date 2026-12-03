# SPA-PROTOTYPE-001
Local-first Godot 4.7 Compatibility portrait room. Two generic drawn avatars,
touch movement, outfits, sound and pause. Supabase anonymous authenticated
sessions with a private room UUID invite, server-enforced max two memberships,
per-member writes, read-only peer state, persisted progress and polling after
reconnect. Configuration is owner-supplied at runtime; no backend keys committed.
Test model and real engine locally; separately test database membership with
local Supabase if available. Export single-threaded Web only; CI uploads an
artifact, never deploys. No merge before review.
