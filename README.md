# mautrix-mirror

Unmodified copies of [mautrix](https://github.com/mautrix) bridge images on GHCR.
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

The images are the work of the mautrix authors under the licenses of their
repositories. This is not an official mautrix project.
