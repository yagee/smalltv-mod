# Changelog

## Gallery · 2026-12-30

- Added Living City and a Live filter for nine designs. The sun and moon follow local time, including their reflections in Amber Bay and Duck Pond. Preview the full cycle with the slider or install a fixed Dawn, Day, Dusk or Night scene.
- Made Live the default, keeping the existing filenames and theme IDs for Amber Bay, Snow Shell, Santa Flight, Rainy Loft, Panel House, Midnight Express, Moomin House and Duck Pond. Rainy Loft now uses the previous Eco rain speed by default and the cat sleeps from 08:00 to 17:00.
- Removed the Studio filter and added an editing guide below the gallery. **Download for Studio** now offers 82 editable packages across 42 standard clocks, 27 fixed scenes and 13 Eco versions.

## [v3.28.0-yagee](https://github.com/yagee/smalltv-mod/releases/tag/v3.28.0-yagee) — 2026-12-29

- Added optional warm colours to the night schedule from [smalltv-mod v3.28.0](https://github.com/giovi321/smalltv-mod/tree/v3.28.0). Enable **Warm colours at night (less blue)** under **Display → Clock & night mode**. The tint is off by default ([#168](https://github.com/giovi321/smalltv-mod/pull/168)).
- Included the [v3.27.1 fix](https://github.com/giovi321/smalltv-mod/pull/293) for Yahoo and cash.ch tickers with Home Assistant connected. On ESP8266, the firmware can free 5,792 bytes of Home Assistant screen data for HTTPS while another page is visible and reload the screens when the page returns.

## [v3.27.0-yagee](https://github.com/yagee/smalltv-mod/releases/tag/v3.27.0-yagee) — 2026-12-28

- Updated the standard ESP8266 build to [smalltv-mod v3.27.0](https://github.com/giovi321/smalltv-mod/releases/tag/v3.27.0). Install one additional notification animation under **System → Notification animation**. The nine Yagee effects and existing presets remain available.
- Added individual `.sanim` downloads, a ZIP with all nine effects and installation instructions to Animation studio. Standard smalltv-mod 3.27.0 and later can use any one of these files at a time.
- Stored repeated groups of ASCII donut and cube glyphs in flash once, preserving every frame and its timing.

## [v3.26.1-yagee](https://github.com/yagee/smalltv-mod/releases/tag/v3.26.1-yagee) — 2026-12-27

- Updated Yagee Edition to [smalltv-mod v3.26.1](https://github.com/giovi321/smalltv-mod/releases/tag/v3.26.1). The ESP8266 keeps its 32 KB flash cache for animated clocks.
- The device now restarts if the main loop stalls for 60 seconds outside an update or upload, or if free memory stays below 4 KB for two minutes. The Status tab shows the reason.
- Compressed the settings page with Zopfli to save flash space.
- Staggered the falling characters in Matrix and darkened the rear edges of ASCII Cube. Removed the terminal prompt from Matrix and Aperture.

## [v3.25.0-yagee](https://github.com/yagee/smalltv-mod/releases/tag/v3.25.0-yagee) — 2026-12-26

- Updated to [smalltv-mod v3.25.0](https://github.com/giovi321/smalltv-mod/releases/tag/v3.25.0). Both editions now support rotation of 2–16 clocks and optional sync to local time. Existing clock lists and intervals carry over.
- Rotation moves on after three retries when a previously loaded clock no longer fits in memory. An interrupted data request uses the failure retry delay.
- Added the optional six-row ticker dashboard. The cash.ch ticker fetches quotes and charts together. Radar webhooks now use the TLS buffer size negotiated with their own server.
- Kept all nine Yagee notification effects. The firmware omits empty borders in the stored ASCII cube and donut frames to save flash.
- On ESP8266, HTTPS requests now reserve more memory for the TLS handshake. Running Home Assistant, a clock and the ticker together can cause skipped updates ([#254](https://github.com/giovi321/smalltv-mod/issues/254)).

## [v3.24.1-yagee](https://github.com/yagee/smalltv-mod/releases/tag/v3.24.1-yagee) — 2026-12-24

- Rotation keeps each data source's fetch schedule across clock changes and reordering. Fetched values are released with the face to conserve memory. A returning clock may show placeholders until the next scheduled update.
- Clocks that passed the memory check wait for a retry if memory temporarily runs low. Home and unrelated settings saves preserve the current clock.
- Invalid rotation settings now return HTTP 400 with a reason. Saving a long list reserves more memory, and startup moves the saved list after the JSON document is released.
- Reduced stack usage when checking a selected theme before deletion. The API still protects selected themes and refuses deletion when it cannot verify a package.

## [v3.24.0-yagee](https://github.com/yagee/smalltv-mod/releases/tag/v3.24.0-yagee) — 2026-12-23

- Added optional **Sync to clock** for theme rotation. At 30 seconds, clocks change at :00 and :30. Existing settings keep the visible-time timer.
- Updated the ESP8266 build to [smalltv-mod v3.24.0](https://github.com/giovi321/smalltv-mod/releases/tag/v3.24.0). The CPU now runs at 160 MHz. Theme rotation and the nine custom notification animations remain available.
- Theme messages and HTTP routes now live in flash on ESP8266. Failed TLS connections no longer retain memory for the full TCP retry period.
- Yahoo keeps the 512-byte TLS receive buffer until the third consecutive connection failure. Low memory can still interrupt updates ([#254](https://github.com/giovi321/smalltv-mod/issues/254)).
- Settings exports omit secrets when the web interface has no password. Calendar events now support Hebrew text and leave room for upcoming events during long appointments.

## Clock gallery — 2026-12-22

- Standard and Eco clocks now use Pixel Classic for time and date text. The gallery previews match the embedded glyphs, including the narrower colon and digit 1. Studio V1 copies retain the built-in font.
- Included [CC BY-NC 4.0 terms](themes/LICENSE.md) for the original designs and glyphs in the gallery and theme archives.

## [v3.21.0-yagee](https://github.com/yagee/smalltv-mod/releases/tag/v3.21.0-yagee) — 2026-12-21

- Updated the firmware base to [smalltv-mod v3.21.0](https://github.com/giovi321/smalltv-mod/releases/tag/v3.21.0), including the calendar mode and Russian dates on Spec 2 clocks with Cyrillic STF2 fonts.
- Select Russian in the gallery before downloading a theme, then choose Russian under **Clock & night mode** on the device. Rotation and the nine custom notification animations remain available.
- Adopted the upstream [PolyForm Noncommercial License 1.0.0](LICENSE) introduced in v3.20.0.

## Clock gallery — 2026-12-21

- Browse [60 clock faces](https://yagee.github.io/smalltv-mod/) for upstream smalltv-mod and Yagee Edition. Search by name, filter by style or compatibility and preview dates in seven languages.
- Standard Spec 2 downloads follow the device clock language for English, Portuguese, Spanish, French, German and Italian. For Russian dates, select Russian before downloading individual themes or the [full collection](https://yagee.github.io/smalltv-mod/downloads/themes-ru.zip). The included Cyrillic fonts require smalltv-mod v3.21.0 or later.
- Retained 43 English Studio V1 downloads and expanded the Eco selection to 14 clocks.
- [Animation Studio](https://yagee.github.io/smalltv-mod/#animations) and the [API builder](https://yagee.github.io/smalltv-mod/#api) now show which effects require Yagee Edition.

This Pages update leaves Yagee Edition firmware at v3.19.1. Use the standard downloads with this version.

## [v3.19.1-yagee](https://github.com/yagee/smalltv-mod/releases/tag/v3.19.1-yagee) — 2026-12-18

- Updated the firmware base to [smalltv-mod v3.19.1](https://github.com/giovi321/smalltv-mod/releases/tag/v3.19.1). On ESP8266, Yahoo tickers can reconnect after a restart and theme data requests handle responses that arrive in separate chunks.
- Theme checks now ask you to retry when memory is low. Themes can request the device location for data sources. During clock rotation, each theme uses its own permission for the listed hosts.

## Lab · Hosted analytics — 2026-12-14

- Added Umami analytics to the [public lab](https://yagee.github.io/smalltv-mod/). Local previews and the offline lab skip the analytics script.

## Lab · Eight new clocks and direct downloads — 2026-12-14

- Added eight Spec 2 clocks to the [gallery](https://yagee.github.io/smalltv-mod/#themes), bringing the collection to 60 standard themes and 10 Eco variants.
- Added the first two analog faces, Rive Gauche and Rive Emerald, with Roman numerals, three moving hands and a date window. The lab now renders hands using the firmware's angle and pixel rounding rules.
- Added Twin Dusk, Pulse Trace, Moss Lantern, Cocoa Poodle, Astro Unit and Quartz 84. Pulse Trace is a decorative animation with no sensor data.
- Added direct downloads for [all standard themes](https://yagee.github.io/smalltv-mod/downloads/themes.zip) and the [offline lab](https://yagee.github.io/smalltv-mod/downloads/smalltv-lab.zip). Gallery updates now ship through Pages. GitHub Releases remain dedicated to firmware.

Device firmware stays at [v3.18.1-yagee](https://github.com/yagee/smalltv-mod/releases/tag/v3.18.1-yagee).

## [Lab · Animation Studio and API defaults](https://github.com/yagee/smalltv-mod/commit/dea120ded5081d93af52816a9c1eea9173544f09) — 2026-12-14

- Added all six built-in animations to [Animation Studio](https://yagee.github.io/smalltv-mod/#animations). Browse 15 animations in two groups, Yagee Edition and Built-in. Previews use the firmware's frame timing, palettes and sizing for one or two lines of text.
- Updated the [API builder](https://yagee.github.io/smalltv-mod/#api) to start with the `info` preset and its default color. Enable **Custom color** to start with Matrix green (`#00FF41`). JSON and cURL omit unset colors and empty title, label and duration fields.
- Grouped the installation and rotation guides above the [clock gallery](https://yagee.github.io/smalltv-mod/#themes) filters.

Device firmware stays at [v3.18.1-yagee](https://github.com/yagee/smalltv-mod/releases/tag/v3.18.1-yagee).

## [v3.18.1-yagee](https://github.com/yagee/smalltv-mod/releases/tag/v3.18.1-yagee) — 2026-12-14

- Added optional [clock theme rotation](README.md#rotate-clock-themes) to **Display → Theme clocks**. Select installed clocks, reorder them with the arrows and choose 10–3,600 seconds per clock. Existing installations keep their single clock by default.
- Paused the timer during notifications and other carousel modes. Each switch loads one clock at a time, skips packages that fail to load and leaves the saved settings untouched.
- Added setup instructions to the [interactive lab](https://yagee.github.io/smalltv-mod/#themes). The release includes 52 standard clocks and 10 optional Eco variants in the offline lab.

## [Lab · Twelve animated clocks](https://github.com/yagee/smalltv-mod/commit/ff4d557cab30102e809f012e67f23898a4093c6f) — 2026-12-13

- Added 12 animated clocks to the [interactive gallery](https://yagee.github.io/smalltv-mod/#themes), bringing the collection to 52 standard themes and 10 optional Eco variants.
- Added Quiet Floor, Sky Radio, Aquarium, Lava Lamp, Christmas Tree, Moomin House, Santa Flight, UFO Abduction, Retro Mission Control, Hamster Powered, Retro TV and Panel House.
- Included editable Spec 1 sources, installable packages, PNG and GIF previews, and performance measurements for all 12 clocks.
- Fixed fractional pixel edges in the lab so the small date on Retro TV matches the device renderer.

Device firmware stays at [v3.18.0-yagee](https://github.com/yagee/smalltv-mod/releases/tag/v3.18.0-yagee).

## [Lab · Clock gallery and performance tools](https://github.com/yagee/smalltv-mod/commit/d1b1d30736e98dee95f245d17cad1b8b41bc744e) — 2026-12-13

- Added 27 clocks, bringing the [interactive gallery](https://yagee.github.io/smalltv-mod/#themes) to 40 standard themes. Ten of them also have optional slower Eco packages.
- Added a Performance view with a redraw heatmap and adjustable scanout simulation. Fixed a dialog closing when Performance was switched off.
- Moved RGB565 conversion to the packer, loaded nearby clock sheets on demand and deferred notification assets until the editor opens.
- Added a desktop profiler and reduced redundant display and package reads. The packer checks optimized clocks against the original RGB565 frames across midnight.

This tag covers the lab, clock sources and desktop tools. Device firmware stays at [v3.18.0-yagee](https://github.com/yagee/smalltv-mod/releases/tag/v3.18.0-yagee).

## [v3.18.0-yagee](https://github.com/yagee/smalltv-mod/releases/tag/v3.18.0-yagee) — 2026-12-13

Based on [upstream v3.18.0](https://github.com/giovi321/smalltv-mod/tree/v3.18.0).

- Added nine optional notification animations while keeping preset defaults.
- Added 13 clock themes with sources and previews.
- Added a static lab with editable notification previews and individual clock downloads.
- Added a local ESP8266 release script, theme and offline lab archives, and SHA-256 checksums.
- Switched GitHub firmware updates to the latest public release of yagee/smalltv-mod. The quotation feed keeps its original URL.
