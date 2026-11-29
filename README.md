# Okai Docs

Okai Docs is the local editor integration harness used by Okai for iframe embedding,
temporary brokered document sessions, force-save validation, and UI customization
work.

The editor engine uses the pinned Euro-Office DocumentServer 9.3.8 image.

```text
ghcr.io/euro-office/documentserver:v9.3.8@sha256:0f19cb676d48f85b826e199ac9e773ea12130f7d32bfc9a45e86aea320441b8a
```

Euro-Office is used as the upstream base because it publishes DocumentServer under
AGPLv3 without the extra logo/trademark clauses that existed in the previous
upstream lineage. Okai-specific changes are layered on top at build time: iframe
headers, JWT signing, brokered temporary saves, plugin/AI disablement, PT-BR
locale overrides, ribbon icons, UI restrictions, and blank internal pages.
The image uses the packaged DocumentServer and converter binaries with their
matching client bundles. See `NOTICE.md` for the upstream and security references.

## Quick Start

Create a local `.env` from the example and set a strong `OKD_JWT_SECRET`:

```powershell
Copy-Item .env.example .env
```

Start the local stack:

```powershell
.\Start-OkaiDocsEditorLocal.ps1 -Build
```

Local URLs:

- `http://127.0.0.1:8093/word`
- `http://127.0.0.1:8093/excel`
- `http://127.0.0.1:8093/pptx`
- `http://127.0.0.1:8093/pdf-readonly`

Expose the public development endpoint at `https://docs.okai.com.br`:

```powershell
.\Start-OkaiDocsEditorPublic.ps1 -NoBuild
```

See `DEPLOYMENT.md` for configuration, validation, Cloudflare Tunnel details, and
host-platform integration notes.

## Public Source And Internal Operation

This repository is intended to be public source for the modified Okai Docs editor
runtime while still being usable by the internal deployment. Keep real secrets,
Cloudflare credentials, machine-specific Compose overrides, logs, generated
packages, and runtime document files outside Git.

## Licensing And Notices

This repository keeps the runtime overlay aligned with the Euro-Office AGPLv3
base. The full AGPLv3 license text is available in `LICENSE`, and public
attribution notes are in `NOTICE.md`.

The image build context includes the overlay files listed in
`editor-engine/.dockerignore`. The tracked JavaScript server trees document
changes from the previous 9.3.1 integration.
