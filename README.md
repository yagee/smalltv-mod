# SmallTV Mod · Yagee Edition

Firmware and pixel-art clocks for the GeekMagic SmallTV with an ESP8266 (ESP-12F), 4 MB flash and a 240 × 240 ST7789 display. This edition builds on [giovi321/smalltv-mod v3.18.0](https://github.com/giovi321/smalltv-mod/tree/v3.18.0).

[Interactive lab](https://yagee.github.io/smalltv-mod/) · [Releases](https://github.com/yagee/smalltv-mod/releases) · [Changelog](CHANGELOG.md) · [Upstream README](README.upstream.md)

| Digital Rain | Snow Shell | Orbital Dawn |
| --- | --- | --- |
| ![Digital Rain](docs/themes/digital-rain.gif) | ![Snow Shell](docs/themes/snow-shell.gif) | ![Orbital Dawn](docs/themes/orbital-dawn.gif) |

## Use the collection

Download `smalltv-lab.zip` from a release, extract it and open `index.html`. The English-only lab works offline. Browse **Themes** with local time or a demo clock. Use **Animations** and **API** to preview notifications and copy JSON or cURL. **Firmware** includes the binary and its SHA-256 checksum. You can also open [docs/index.html](docs/index.html) from a local checkout.

- **Firmware** — `firmware.bin` targets the standard ESP8266 SmallTV. Check the board before installing. Other SmallTV variants need different images.
- **Clock faces** — choose an individual [.stheme package](docs/themes/) or extract `themes.zip`. In the device UI, select **Display → Theme clocks → Install .stheme → Use theme**. Choose your timezone under **Clock & night mode**. Install only the themes you want within the available filesystem space.
- **Editing** — [theme sources](themes/) contain the manifests and original PNGs. Spec 1 opens in [SmallTV Studio V1](https://giovi321.github.io/smalltv-studio/). The minute indicators use Spec 2 and follow the device clock.
- **Notifications** — choose a color and edit the two text lines in the lab. Send a JSON body to `POST /api/notify` on your device.

```json
{"type":"done","anim":"matrix","color":"#00ff41","title":"CODEX","label":"Task finished","ttl":8}
```

The nine additional names are `codex`, `openai`, `openai_ascii`, `aperture`, `donut`, `ascii_cube`, `blackhole`, `matrix` and `reactor`. Omit `anim` to keep the original preset.

## Build a local release

Use Linux or WSL with Python 3.10+, venv, a C++11 compiler with AddressSanitizer and UBSan, Node.js, Bash and GNU coreutils. PlatformIO downloads the board platform, toolchain and pinned libraries on the first build.

```bash
python3 -m venv .venv-release
.venv-release/bin/python -m pip install platformio==6.2.0 -r tools/requirements-theme.txt
./tools/release.sh
```

The last command is sufficient on subsequent builds. It runs `pio run -e smalltv`, checks image headroom, runs notification, update and build-option tests, builds and validates the themes, renders previews, refreshes the notification gallery and verifies the checksums. It leaves the board and GitHub untouched.

Edit [lab/](lab/) for the UI and [themes/](themes/) for clocks. Regenerate `src/features/notify/NotifyAscii.h` with `python3 tools/generate_notify_ascii.py` after changing the offline ASCII projections. Run `python3 tools/gzip_webui.py` after editing the device web interface.

## Publish manually

1. Review the local build and test it on the target hardware. Commit the sources and refreshed `docs/index.html`, `docs/.nojekyll`, `docs/lab.css`, `docs/lab.js`, `docs/catalog.js`, `docs/notifications.js` and `docs/themes/` together. The original Astro documentation remains in `docs/src/`.
2. Configure **Settings → Pages → Deploy from a branch → main → /docs**. The two inherited workflows are manual only. The local release process needs no custom GitHub Actions workflow.
3. Create a public stable release in **yagee/smalltv-mod** with the tag printed by the script. Mark it as latest. Attach all four files from `dist/` under their exact names.

| File | Contents |
| --- | --- |
| `firmware.bin` | ESP8266 image used by the GitHub updater |
| `themes.zip` | Installable theme packages |
| `smalltv-lab.zip` | Offline lab, firmware.bin, previews and installable themes |
| `SHA256SUMS` | Checksums for the other three files |

The initial tag is `v3.18.0-yagee`. For each subsequent firmware release increase the numeric `FW_VERSION` in [src/config.h](src/config.h) before building, for example to `3.18.1`. The updater compares three numeric components and ignores suffixes. Keep minor and patch values below 100. The first switch from an upstream image requires manual installation. A public release with the exact asset name `firmware.bin` must exist for GitHub updates to work. A theme-only release marked latest would break update discovery.

## Credits

Original firmware by [giovi321](https://github.com/giovi321), distributed under the [WTFPL](LICENSE). Theme author and fork maintainer [yagee](https://github.com/yagee). The notification masks use [LobeHub](https://github.com/lobehub/lobe-icons) icon references. The lab includes the Adafruit GFX bitmap font and its license. This is an independent community fork.
