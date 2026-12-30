# SmallTV Mod · Yagee Edition

Firmware and pixel-art clocks for the GeekMagic SmallTV with an ESP8266 (ESP-12F), 4 MB flash and a 240 × 240 ST7789 display. Yagee Edition includes nine extra notification animations, including Codex, OpenAI and ASCII effects. This edition builds on [giovi321/smalltv-mod v3.28.0](https://github.com/giovi321/smalltv-mod/tree/v3.28.0).

[Clock gallery](https://yagee.github.io/smalltv-mod/) · [Releases](https://github.com/yagee/smalltv-mod/releases) · [Changelog](CHANGELOG.md) · [Upstream README](README.upstream.md)

| Digital Rain | Snow Shell | Orbital Dawn |
| --- | --- | --- |
| ![Digital Rain](docs/themes/digital-rain.gif) | ![Snow Shell](docs/themes/snow-shell.gif) | ![Orbital Dawn](docs/themes/orbital-dawn.gif) |

## Use the collection

The gallery works with upstream smalltv-mod. Standard Spec 2 downloads follow the device clock language for English, Portuguese, Spanish, French, German and Italian. For Russian dates, select Russian in the gallery before downloading and use smalltv-mod 3.21.0 or later with Russian selected on the device. Yagee Edition 3.21.0 and later support the same Russian packages through STF2 fonts.

Standard and Eco downloads embed Pixel Classic for time and date text (firmware 3.6.0+). Nixie Tube, Flip Clock, Dot Matrix and Seven Segment keep their illustrated digits and require 3.9.0+. The [original theme artwork, layouts and Pixel Classic glyphs](themes/LICENSE.md) by [yagee](https://github.com/yagee) are licensed under [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/).

[Browse 61 clocks](https://yagee.github.io/smalltv-mod/#themes), including two analog faces, Rive Gauche and Rive Emerald. [Download all themes](https://yagee.github.io/smalltv-mod/downloads/themes.zip) for the 61 designs and 36 fixed scenes. Thirteen clocks also have [Eco variants](docs/eco/) with slower animation.

The [Live filter](https://yagee.github.io/smalltv-mod/?filter=live#themes) shows nine clocks that change with local time. Dawn starts at 05:00, Day at 08:00, Dusk at 17:00 and Night at 21:00. The sun and moon move across each scene between these transitions. These fixed hours use the device time zone and need no location or weather service. Live clocks require smalltv-mod 3.9.0 or later.

These nine clocks use **Live** by default. Preview the whole day with the slider. Choose **Dawn**, **Day**, **Dusk** or **Night** to lock the lighting and celestial positions while time and scene animations continue. Each choice downloads a separate package, so you only need to install the version you want.

[Download the offline lab](https://yagee.github.io/smalltv-mod/downloads/smalltv-lab.zip) for the complete gallery, all standard and Eco packages, the nine animation files and the ESP8266 firmware. Extract the archive and open `index.html`. Browse **Gallery** with local time or a demo clock. Use **Animations** and **API** to preview notifications and copy JSON or cURL. **Yagee Edition** includes the binary and its SHA-256 checksum. You can also open [docs/index.html](docs/index.html) from a local checkout.

- **Firmware** — `firmware.bin` targets the standard ESP8266 SmallTV. Check the board before installing. Other SmallTV variants need different images.
- **Clock faces** — choose an individual [.stheme package](docs/themes/) or extract `themes.zip`. In the device UI, select **Display → Theme clocks → Install .stheme → Use theme**. Choose your timezone under **Clock & night mode**. Install only the themes you want within the available filesystem space.
- **Editing** — [theme sources](themes/) contain the manifests and original PNGs. The gallery builds Live clocks from the source art with [day_cycle.py](tools/day_cycle.py). Select a version in the gallery and choose **Download for Studio** to get an editable copy with English dates and the built-in font. Import it into [SmallTV Studio](https://giovi321.github.io/smalltv-studio/). The button appears only for compatible versions. For Live designs, try a fixed scene.
- **Notifications** — choose a color and edit the two text lines in the lab. Send a JSON body to `POST /api/notify` on your device.

```json
{"type":"done","anim":"matrix","color":"#00ff41","title":"CODEX","label":"Task finished","ttl":8}
```

## Install a notification animation

In [Animation studio](https://yagee.github.io/smalltv-mod/#animations), select an effect to preview it and download its `.sanim` file. You can also [download all nine animations](https://yagee.github.io/smalltv-mod/downloads/animations.zip) and extract the ZIP. Each file uses the notification color you choose when sending a request.

- **Standard smalltv-mod 3.27.0 or later** — open **System → Notification animation**, select a file and click **Install**. The device keeps one installed animation across reboots. Wait for any notification to finish and remove the previous file before installing another.
- **Yagee Edition** — all nine effects are built in. Use their names directly. From 3.27.0-yagee, the install slot accepts one more animation with a unique name. The installer rejects built-in names and aliases.

If you installed one of these files on standard smalltv-mod, remove it before switching to Yagee Edition to free the slot.

Copy the matching JSON or cURL command from the gallery. The nine names are `codex`, `openai`, `openai_ascii`, `aperture`, `donut`, `ascii_cube`, `blackhole`, `matrix` and `reactor`. Omit `anim` to keep the original preset.

## Warm colours at night

In **Display → Clock & night mode**, set a night schedule and enable **Warm colours at night (less blue)**. Save the settings. The tint is off by default. It reduces blue across the screen while the schedule is active and restores the original colours when the window ends. Set colour order and inversion for your panel first. After a restart, night mode waits for a fresh time sync.

## Rotate clock themes

Both [upstream smalltv-mod v3.25.0](https://github.com/giovi321/smalltv-mod/releases/tag/v3.25.0) and Yagee Edition support rotation of 2–16 installed clocks. Rotation is off by default. Yagee Edition first included rotation in v3.18.1-yagee.

1. In the device web interface, open **Display → Theme clocks** and install at least two `.stheme` packages.
2. Choose **Theme clock** as the display mode, or enable **Theme clock** in **Carousel**.
3. Turn on **Rotate clock themes**. Check the clocks you want and use ↑ and ↓ to put them in order.
4. Set **Seconds per clock** from 10 to 3,600 (default 60) and press **Save settings**.

By default, the timer pauses during notifications and other carousel modes. For example, with 30 seconds per clock and a 10-second carousel slot, each clock appears for about three visits. The device keeps one package open at a time and skips clocks that fail to load. It saves the list and interval, so changing clocks requires no flash writes.

Enable **Sync to clock** to align switches to local time starting at midnight.
With a 30-second interval, the face changes at :00 and :30. With 60 seconds,
it changes on the minute. The first interval can be shorter. If the clock was
hidden across several boundaries, it advances once when it returns.
Until the device has the time, the visible-time timer applies.

Switching clocks preserves the next fetch time for each dynamic source. Only the current face holds its values. A returning face may show placeholders until its next update. If a previously loaded clock runs short of memory, the device retries up to three times at five-second intervals before moving on.

Theme files share storage with rain radar frames. Check free space if the rain radar reports `storage full`. Removing an unused theme can make room for the radar.

To remove a clock from rotation, uncheck it and save. To switch back to one clock, turn rotation off, save and choose **Use theme**.

For themes that request your location, select the installed theme and review the listed hosts before enabling location sharing. Permission applies only to that theme, including during rotation. Reinstalling a theme clears its permission.

## Build a local release

Use Linux or WSL with Python 3.10+, venv, a C++11 compiler with AddressSanitizer and UBSan, Node.js, Bash and GNU coreutils. PlatformIO downloads the board platform, toolchain and pinned libraries on the first build.

```bash
python3 -m venv .venv-release
.venv-release/bin/python -m pip install platformio==6.2.0 -r tools/requirements-theme.txt
./tools/release.sh
```

The last command is sufficient on subsequent builds. It runs `pio run -e smalltv`, checks image headroom, runs notification, update and build-option tests, builds and validates the themes, renders previews, refreshes the notification gallery and verifies the checksums. It leaves the board and GitHub untouched.

Edit [lab/](lab/) for the UI and [themes/](themes/) for clocks. Regenerate `src/features/notify/NotifyAscii.h` with `python3 tools/generate_notify_ascii.py` after changing the offline ASCII projections. Run `python3 tools/gzip_webui.py` after editing the device web interface. Install `tools/requirements.txt` for Zopfli compression before regenerating the header.

## Profile clock themes

Open **Gallery → Performance** in the [lab](docs/index.html) and select a clock. The redraw heatmap shows how often the renderer writes each pixel. Green means fewer than one update per second, yellow means one to fewer than four, and red means four or more. The scanout simulator paints rows at an adjustable pixel budget and skips frames when busy. Its throughput is illustrative. Actual panel refresh, flash latency and Wi-Fi scheduling require a device test.

**Standard** preserves the original motion. For sustained animation above 80,000 pixels/s, the lab can also offer an **Eco** package with a lower frame rate and a separate theme ID. Eco preserves all frames and plays the animation more slowly. It reduces average traffic, but a single update can still be large. The individual packages are available from the viewer and the offline lab. The main themes archive contains the standard versions.

From the activated release environment, use these commands.

```bash
# Profile existing .stheme files. A C++ compiler and the local PlatformIO libraries are required.
python tools/theme_profile.py

# Check a specific package against a directory containing its previous version.
python tools/theme_profile.py docs/themes/server-room.stheme --compare /path/to/originals --out /tmp/clock-check

# Rebuild the local lab using an existing Yagee Edition firmware build.
python tools/package_release.py --lab-only

# Run the profiling regression tests.
python tests/theme/test_profile.py
```

The lab loads one generated PNG sprite sheet per visible or nearby clock. Keep `docs/sprites/` together with the generated catalog and lab scripts. Notification data loads on the first visit to Animations or API. The packer generates the SAN files from the same C++ frames and checks every pixel and frame duration with the firmware decoder.

The analyzer writes `dist/clock-profile.csv` and `dist/clock-profile.json`. It replays 60 seconds across midnight in the desktop firmware engine at 120 ticks/s. It excludes the first paint and counts display pixels, changed RGB565 values, row writes, logical package reads and peak update size. Review flags highlight sustained writes over 80,000 pixels/s, reads over 300 KiB/s, updates covering at least half the panel outside midnight, sparse changes and possible layer overlap. These are review heuristics. The most useful comparison is between versions of the same theme.

The packer cuts opaque animation windows out of the backdrop and separates moving regions when beneficial. Editable sources remain in `themes/`. A mismatch at any rendered frame in the replay stops packaging. A candidate is only used when it reduces package traffic without increasing the other measured work or package size. The lab-only command refreshes `docs/`, `dist/preview-lab.zip`, `dist/preview-themes.zip` and `dist/preview-eco.zip` while preserving the four release files.

## Publish lab updates

For themes and gallery changes, run `python tools/package_release.py --lab-only` in the release environment. Check the preview and all four ZIPs in `docs/downloads/`. Add a dated entry to `CHANGELOG.md` and commit the sources and refreshed `docs/` files together. Pushing `main` publishes the gallery and downloads through GitHub Pages. Reserve Git tags and GitHub Releases for firmware updates.

## Publish firmware manually

1. Review the local build and test it on the target hardware. Commit the sources and refreshed `docs/index.html`, `docs/.nojekyll`, `docs/lab.css`, `docs/lab.js`, `docs/catalog.js`, `docs/notifications.js`, `docs/animations/`, `docs/sprites/`, `docs/themes/`, `docs/eco/`, `docs/ru/`, `docs/studio/`, `docs/FONT-LICENSE.txt`, `docs/THEME-LICENSE.md` and `docs/downloads/` together. The original Astro documentation remains in `docs/src/`.
2. Configure **Settings → Pages → Deploy from a branch → main → /docs**. The two inherited workflows are manual only. The local release process needs no custom GitHub Actions workflow.
3. Create a public stable release in **yagee/smalltv-mod** with the tag printed by the script. Mark it as latest. Attach all four files from `dist/` under their exact names.

| File | Contents |
| --- | --- |
| `firmware.bin` | ESP8266 image used by the GitHub updater |
| `themes.zip` | Installable theme packages |
| `smalltv-lab.zip` | Offline lab, firmware.bin, previews and installable themes |
| `SHA256SUMS` | Checksums for the other three files |

The initial tag is `v3.18.0-yagee`. For each subsequent firmware release increase the numeric `FW_VERSION` in [src/config.h](src/config.h) before building, for example from `3.18.1` to `3.18.2`. The updater compares three numeric components and ignores suffixes. Keep minor and patch values below 100. The first switch from an upstream image requires manual installation. A public release with the exact asset name `firmware.bin` must exist for GitHub updates to work. A theme-only release marked latest would break update discovery.

## Credits

Original firmware by [giovi321](https://github.com/giovi321), distributed under the [PolyForm Noncommercial License 1.0.0](LICENSE) from upstream v3.20.0 onward. Earlier releases through v3.19.1 remain under the WTFPL. Theme author and fork maintainer [yagee](https://github.com/yagee). The notification masks use [LobeHub](https://github.com/lobehub/lobe-icons) icon references. The lab includes the Adafruit GFX bitmap font and its license. This is an independent community fork.
