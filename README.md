# mautrix-mirror

Unmodified copies of [mautrix](https://github.com/mautrix) bridge images on GHCR, and
one [patched image](#patched-image).
The upstream registry, `dock.mau.dev`, deletes old builds of a moving tag within
days, so a deployment pinned to a digest can stop being pullable. These copies stay.

| Image | Upstream tag | Source |
| --- | --- | --- |
| `ghcr.io/bierdav/mautrix-mirror/whatsapp` | `mautrix/whatsapp:latest` | [mautrix/whatsapp](https://github.com/mautrix/whatsapp) |
| `ghcr.io/bierdav/mautrix-mirror/telegram` | `mautrix/telegram:latest` | [mautrix/telegram](https://github.com/mautrix/telegram) |
| `ghcr.io/bierdav/mautrix-mirror/discord` | `mautrix/discord:megadiscord` | [mautrix/discord](https://github.com/mautrix/discord) |
| `ghcr.io/bierdav/mautrix-mirror/slack` | `mautrix/slack:latest` | [mautrix/slack](https://github.com/mautrix/slack) |
| `ghcr.io/bierdav/mautrix-mirror/meta` | `mautrix/meta:latest` | [mautrix/meta](https://github.com/mautrix/meta) |
| `ghcr.io/bierdav/mautrix-mirror/instagram` | `mautrix/meta:ig-latest` | [mautrix/meta](https://github.com/mautrix/meta) |
| `ghcr.io/bierdav/mautrix-mirror/twitter` | `mautrix/twitter:latest` | [mautrix/twitter](https://github.com/mautrix/twitter) |

Four times a day, `mirror.py` copies new images to an `upstream-<sha256>` tag, with
their original digests, and reads every layer back for amd64 and arm64. Only when all
new images have passed do the `latest` tags move to them. `upstream-` tags are never
overwritten or deleted, so `latest` plus its digest is safe to pin and to follow with
Renovate.

## Patched image

`ghcr.io/bierdav/mautrix-mirror/whatsapp-patched` is not an unmodified copy. It is
the mirrored `whatsapp` image with its binary rebuilt from the same upstream commit
plus the patches in `patched/whatsapp`:

- `group-name-suffix.patch` adds the `group_name_suffix` option, a suffix such as
  ` (WA)` on the Matrix room names of groups and communities. Upstream's
  `displayname_template` covers only contacts.
- `receiver-name.patch` resolves a private room's name from its receiving
  login's contacts. Two accounts can share one WhatsApp ghost but have
  different names for that number. The bridge checks existing room names
  on startup and updates bot-managed titles when contacts change. It skips
  groups, manually named rooms and rooms with additional participants.
- `retry-media.patch` makes old media arrive that WhatsApp's servers have deleted and
  the phone uploads again on request:
  - The phone's copy often isn't byte for byte the original, so upstream rejects it
    with `hash of media ciphertext doesn't match`
    ([mautrix/whatsapp#1106](https://github.com/mautrix/whatsapp/issues/1106)). The
    patch accepts it when its MAC is valid, which takes the media key from the message.
  - Notices say when the phone no longer has a file. Edits that report a failure carry
    `io.github.bierdav.whatsapp.media_state`: `not_on_phone` (permanent) or `failed`.
  - The outcome is kept in `whatsapp_media_backfill_request.status`: 200 bridged,
    201 not on the phone, 202 unreadable, 100 to 102 requested again.
  - `history_sync.media_requests.backlog_interval` (off by default) requests media that
    is still missing again, one file per interval, at most three times each. It covers
    failures from before this patch and requests lost in a restart. It applies to every
    login of the bridge.

The workflow rebuilds it after mirroring whenever the upstream image or a patch
changed, starts it on both architectures, and only then moves `latest`. If a patch no
longer applies, the run fails and `latest` stays on the last good build.

The images are the work of the mautrix authors under the licenses of their
repositories. This is not an official mautrix project.
