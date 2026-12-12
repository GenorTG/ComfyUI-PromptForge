# Security

Samurai Forge runs inside ComfyUI, which has no authentication and is often reachable on a LAN or a
Tailscale network. The pack is built so that the powerful parts stay on the machine that runs ComfyUI.

## API profiles

- Profile keys are stored encrypted in `models/SamuraiForge/writer_api_profiles.json`; the encryption
  secret is `models/SamuraiForge/api_profiles.key` (mode 0600).
- The profile listing served to the browser **never contains the key**. It reports `has_key` only.
  A workflow stores the profile name and a `*****` mask, and the server fills in the real key when it
  makes the request.
- A saved key is only sent to the address that was saved with it. If a request names a different
  endpoint, the key is withheld instead of being forwarded.
- `GET /samuraiforge/v2/api-profiles/env`, which reads the plaintext key from `.env.katannaapi`, is
  restricted to a loopback caller.

## Writing through an external endpoint

The writer calls an HTTP endpoint only when the Prompt Writer's backend is set to `api`. The address
comes from the node or from the profile; the key comes from the node or the profile. Nothing else is
sent: no telemetry, no usage reporting, no update checks. This is the only outbound network path in
the pack, apart from the explicit "sync to another instance" buttons described below.

## Sync between instances

`/samuraiforge/lorebooks/*` and `/samuraiforge/prompts/*` exchange files only when the user presses a
sync button. A key supplied in the request is used for that request. A key stored on the server is
only used when the request targets the exact address that was stored with it. Addresses must be
`https://` or a Tailscale host; plain `http://` is refused for anything else.

## File access

File routes resolve under ComfyUI's own `input/`, `output/`, `user/` and `models/` folders and reject
paths that escape them. Model, LoRA and media pickers use ComfyUI's folder registry.

## Registry scanning

The Comfy registry's automated scan flags packs that make network requests (`any-network-requests`).
This pack does, by design, through the optional external writer. The scan also runs a bytecode /
dynamic-import rule that can match `importlib.import_module("comfy.ldm....")`, which the pack uses to
reach ComfyUI's own model modules. Neither is a vulnerability by itself; the registry review team
handles those versions by hand.

Report a problem through the repository's issue tracker.
