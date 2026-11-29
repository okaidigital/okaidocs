# Upgrade Okai Docs to Euro-Office 9.3.8

The 9.3.8 engine keeps the Okai interface, PT-BR overrides, native review controls,
and existing iframe and save contracts. The upstream bundle includes the DOCX
page-number and image-wrapping icon fix.

## Prepare persistent state

Use the verified amd64 images and separate volumes. Inspect the running mounts
to identify the legacy volume names, then drain active editing sessions and
wait for callbacks and conversion jobs before taking the cutover copies. Keep
the original 9.3.1 volumes, images and Compose configuration available.

| Content | Old mount | New mount |
| --- | --- | --- |
| Engine data | `/var/www/onlyoffice/Data` | `/var/www/euro-office/Data` |
| Engine library | `/var/lib/onlyoffice` | `/var/lib/euro-office` |
| Engine logs | `/var/log/onlyoffice` | `/var/log/euro-office` |
| Custom fonts | `/usr/share/fonts/truetype/custom` | `/usr/share/fonts/truetype/custom` |
| Gateway files | `/app/files` | `/app/files` |

From the target Docker context, pass the verified engine image and the three
legacy volume names to the initializer. Choose a new prefix for every
preparation attempt.

```bash
bash scripts/initialize-euro-office-volumes.sh \
  "$ENGINE_CANDIDATE_IMAGE" "$LEGACY_DATA_VOLUME" "$LEGACY_LIB_VOLUME" \
  "$LEGACY_LOGS_VOLUME" "$UPGRADE_VOLUME_PREFIX"
```

The helper mounts the source volumes read-only. Docker seeds the new volumes
from their mount paths in the candidate image, then the helper overlays the
legacy contents. In the rehearsal, copying the old log volume into an empty
directory hid `documentserver/adminpanel`. Supervisor required the directory
while parsing its configuration, even with the admin panel disabled. Seeding
from the candidate image preserved the directory and resolved startup.
[Docker volume initialization](https://docs.docker.com/engine/storage/volumes/#populate-a-volume-using-a-container)

Remove the three legacy mount entries from the 9.3.8 persistence override.
Compose merges mounts by destination, so retaining those entries would also
attach the legacy paths. Set the new volume names in the override using the
logical names already mounted by the base Compose file.

```yaml
volumes:
  okai_docs_engine_data:
    external: true
    name: "${UPGRADE_VOLUME_PREFIX:?set UPGRADE_VOLUME_PREFIX}_data"
  okai_docs_engine_lib:
    external: true
    name: "${UPGRADE_VOLUME_PREFIX:?set UPGRADE_VOLUME_PREFIX}_lib"
  okai_docs_engine_logs:
    external: true
    name: "${UPGRADE_VOLUME_PREFIX:?set UPGRADE_VOLUME_PREFIX}_logs"
```

Copy any custom fonts and gateway state into separate volumes at their existing
mount paths. Take a consistent logical PostgreSQL dump of the old application
database with `pg_dump --format=custom --no-owner --no-privileges`. Restore that
dump into the prepared 9.3.8 application database `eurooffice` as the
`eurooffice` role. Use `pg_restore --clean --if-exists --no-owner --no-privileges
--single-transaction --exit-on-error --role=eurooffice` against the new copy.
Keep the gateway and engine JWT settings aligned and preserve the production
iframe origins in the effective Compose model.

Prepare a separate RabbitMQ volume after draining the legacy job queues. Compare
the durable queues, exchanges and bindings and let the new instance create its
own temporary pub/sub binding. The rehearsal found the legacy Redis volume
empty and no local Redis daemon running. Recheck that state at cutover and use a
consistent snapshot if there is persistent Redis data. Verify the resolved
Compose model for both services and every mount before starting the candidate.

## Native amd64 rehearsal

The 29 November 2026 rehearsal ran on `okaidocs1` using a separate Docker
project and internal network. No container port was published. The rehearsal
used persistent state copies and synthetic DOCX sessions. After the copies
were attached, the engine and gateway became healthy and the browser verified
the following through the iframe.

- Enabled track changes, accepted one change and rejected one.
- Observed callback 6 for force-save and callback 2 at close.
- Reopened the DOCX under a new session key with its tracked insertion preserved.
- Verified all six page-number icons and that the page field and edited text
  persisted after saving and reopening.

The images' configuration hashes and all root filesystem layers matched the
laboratory candidates. The Docker storage backend on the VM identifies them by
manifest digest.

| Image tag | Verified target image ID |
| --- | --- |
| `okai-docs-engine:9.3.8-amd64-candidate` | `sha256:7db1d00776614332a635da0208aa4e44ce811648c2b567997e229772b091868d` |
| `okai-docs-demo-gateway:9.3.8-amd64-candidate` | `sha256:5189b69f30eb5f013c903efe8f4b86695653e1a689838ae7d3735559ce035ca2` |

The eight rehearsal volumes, temporary network and containers were removed and
the two candidate images were retained. The live services' release, image IDs,
container identities and mounts matched the preflight, and public health
remained healthy. The temporary SSH rule was restored to `Deny`.
[Machine-readable evidence](evidence/euro-office-9.3.8.json) ·
[Synthetic DOCX in the review iframe](evidence/euro-office-9.3.8-revision.png)

## Promotion and rollback

Before a separate approved cutover, confirm the running release and image IDs
and pin the previous images to local rollback tags. Recreate the engine and
gateway with the verified candidate IDs and prepared volumes. Check health
and exercise the platform iframe with a synthetic DOCX before releasing new
sessions.

The verified rollback point is the 9.3.1 release with [PR #19](https://github.com/okaidigital/okaidocs/pull/19).

| Component | Rollback reference |
| --- | --- |
| Release commit | `108f837b4701472f97520d498366eb2113e90f83` |
| Engine image | `sha256:048567e68805d0a897e490c25615c42862c71a619bc32eeec944ccfd2279df09` |
| Gateway image | `sha256:c53f39d37d7de29638d19f278bfd64b801715855f94f3a72067e94f08ffb4342` |

1. If health, iframe launch, review, save, or reopen fails, keep new sessions
   closed. Preserve the candidate state and reconcile any saves accepted since
   cutover before releasing the previous runtime.
2. Restore the previous release pointer and its effective Compose configuration,
   including the original mount paths. Restore both verified previous image
   references and recreate the engine and gateway with `--no-build --pull never`
   and their preserved 9.3.1 volumes.
3. Confirm the previous image IDs, mounts and local and public health. Open,
   edit, save and reopen a synthetic DOCX through the platform iframe, then
   verify the watchdog and tunnel before permitting new editing sessions.
