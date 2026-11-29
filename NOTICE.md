# Notices

Okai Docs uses Euro-Office DocumentServer as the upstream editor runtime base:

```text
ghcr.io/euro-office/documentserver:v9.3.8@sha256:0f19cb676d48f85b826e199ac9e773ea12130f7d32bfc9a45e86aea320441b8a
```

The modified runtime source for Okai's public editor deployment is published in
this repository under AGPLv3. The repository contains Okai-specific integration
and runtime overlay changes for iframe embedding, signed launch sessions,
temporary brokered document sessions, force-save routing, PT-BR locale
overrides, UI restrictions, icon patches, and local deployment automation.

This repository intentionally excludes private runtime state such as real
environment files, Cloudflare credentials, local document sessions, logs,
generated deployment packages, Docker volumes, and machine-specific overrides.

The [Euro-Office 9.3.8 release and source tree](https://github.com/Euro-Office/DocumentServer/releases/tag/v9.3.8)
identify the source and submodule revisions for the stock editor and server
bundles. The DOCX picker fix from
[Euro-Office/web-apps#320](https://github.com/Euro-Office/web-apps/pull/320)
is included in the upstream bundles. The build verifies the page-number and
text-wrapping templates and regenerates the asset cache tag for the Okai overlay.

The image updates Nginx from the Ubuntu 24.04 signed archive to the package
version identified in `editor-engine/server/Dockerfile.level1`.
[USN-9159-1](https://ubuntu.com/security/notices/USN-9159-1) and
[USN-9182-1](https://ubuntu.com/security/notices/USN-9182-1) describe the fixes.
