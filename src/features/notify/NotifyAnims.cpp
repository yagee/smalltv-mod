#include "NotifyAnims.h"
#include <Arduino.h>
#include <Arduino_GFX_Library.h>
#include <string.h>
#include <strings.h>   // strcasecmp
#include "Gfx.h"
#include "NotifyMarks.h"
#include "NotifyAscii.h"

// ---- shape predicates -----------------------------------------------------
// Everything below is integer-only and squared-distance based: these run once
// per pixel per frame (~30k calls at 24x24 units on a 168 px box), and the
// ESP8266 has no FPU.

static uint16_t dim565(uint16_t c, int num, int den) {
  if (num <= 0) return 0;
  const uint16_t r = (c >> 11) & 0x1F, g = (c >> 5) & 0x3F, b = c & 0x1F;
  return (uint16_t)((r * num / den) << 11 | (g * num / den) << 5 | (b * num / den));
}

static inline bool inDisc(int dx, int dy, int r) {
  return dx * dx + dy * dy <= r * r;
}

static inline bool inRing(int dx, int dy, int rIn, int rOut) {
  const int d = dx * dx + dy * dy;
  return d >= rIn * rIn && d <= rOut * rOut;
}

static inline bool inRect(int x, int y, int rx, int ry, int rw, int rh) {
  return x >= rx && x < rx + rw && y >= ry && y < ry + rh;
}

// The two glyphs the badges need, as rectangles rather than the scaled 6x8 font:
// at this size the font's stair-stepping is visible and a bar reads cleaner.
// Both are 2u wide and 11u tall, so callers centre them the same way.
#define GLYPH_H_UNITS 11

static inline bool inGlyphBang(int x, int y, int cx, int top, int u) {
  return inRect(x, y, cx - u, top, 2 * u, 7 * u) ||
         inRect(x, y, cx - u, top + 9 * u, 2 * u, 2 * u);
}

static inline bool inGlyphInfo(int x, int y, int cx, int top, int u) {
  return inRect(x, y, cx - u, top, 2 * u, 2 * u) ||
         inRect(x, y, cx - u, top + 4 * u, 2 * u, 7 * u);
}

// Stroke width for rings, never below one pixel on a small box.
static inline int stroke(int u) { return u / 2 > 0 ? u / 2 : 1; }

// The warning triangle, grown outward by `g` so the same test serves the body
// (g = 0) and the outline emanating from it.
static inline bool inTri(int x, int y, int cx, int cy, int u, int g) {
  const int apexY = cy - 8 * u - g, baseY = cy + 8 * u + g;
  if (y < apexY || y > baseY) return false;
  const int half = (10 * u + g) * (y - apexY) / (baseY - apexY);
  return x >= cx - half && x <= cx + half;
}

// ---- procedural animations ------------------------------------------------
// Each works on a grid of square cells. To add one: write the function, then add a row
// to notify_anim_table below and an id next to the others in NotifyAnims.h.

// INFO — a steady badge with a halo that swells outward and restarts. Calm on
// purpose: this is the one that fires for things nobody has to act on.
static uint16_t pxInfo(int x, int y, const NotifyPixelCtx& c) {
  const int u = c.u, cx = c.w / 2, cy = c.h / 2;
  const int dx = x - cx, dy = y - cy;

  if (inDisc(dx, dy, 7 * u)) {
    return inGlyphInfo(x, y, cx, cy - GLYPH_H_UNITS * u / 2, u) ? c.bg : c.accent;
  }
  const int halo = 8 * u + (int)c.frame * u / 2;
  if (inRing(dx, dy, halo, halo + stroke(u))) {
    return dim565(c.accent, 7 - (int)(c.frame % 8), 12);
  }
  return c.bg;
}

// WARNING — a still road sign with an outline emanating from its edge.
//
// The body is a constant colour and never moves. Two earlier versions animated
// it and both read as a fault rather than an animation: first a two-state blink,
// then a gentler brightness ramp. Amplitude was never the problem — changing a
// large filled area at all is. Only the thin outline animates.
static uint16_t pxWarn(int x, int y, const NotifyPixelCtx& c) {
  const int u = c.u, cx = c.w / 2, cy = c.h / 2;

  if (inTri(x, y, cx, cy, u, 0)) {
    // A triangle narrows towards its apex and carries most of its area low, so
    // the glyph is neither centred (it looks adrift high) nor full height (its
    // foot lands on the base). Shrunk to 7/8 and hung 6u above the base: ~2u of
    // clearance underneath, and still well inside the edges at its top.
    const int ug = (u * 7) / 8 > 0 ? (u * 7) / 8 : 1;
    if (inGlyphBang(x, y, cx, cy + 6 * u - GLYPH_H_UNITS * ug, ug)) return c.bg;
    return c.accent;
  }

  // Growth is capped so the widest outline still lands inside the box: the base
  // is 10u of half-width, the box 12u, and the stroke takes the last half unit.
  const int phase = c.frame % 4;
  const int g = phase * u / 2;
  if (inTri(x, y, cx, cy, u, g + stroke(u)) && !inTri(x, y, cx, cy, u, g)) {
    return dim565(c.accent, 8 - phase * 2, 12);
  }
  return c.bg;
}

// ALERT — a still badge throwing off rings, faster than the warning sign.
//
// Same shape as warn, same rule, different tempo: that is the whole difference
// between "look at this" and "act now". Two earlier versions flashed the disc and
// then shook it sideways; the flash strobed, and the shake tore — translating a
// 168 px disc while the panel scans out and we write row by row with no
// framebuffer shows the new position up top and the old one below it. Nothing
// large may change colour OR move.
static uint16_t pxBang(int x, int y, const NotifyPixelCtx& c) {
  const int u = c.u, cx = c.w / 2, cy = c.h / 2;
  const int dx = x - cx, dy = y - cy;

  if (inDisc(dx, dy, 9 * u)) {
    return inGlyphBang(x, y, cx, cy - GLYPH_H_UNITS * u / 2, u) ? c.bg : c.accent;
  }
  const int phase = c.frame % 4;
  const int r = 10 * u + phase * u / 2;
  if (inRing(dx, dy, r, r + stroke(u))) return dim565(c.accent, 8 - phase * 2, 12);
  return c.bg;
}

// PULSE — shape-free rings, for a type that wants attention without saying what
// kind. The generic fallback when a new preset has no art of its own yet.
static uint16_t pxPulse(int x, int y, const NotifyPixelCtx& c) {
  const int u = c.u, cx = c.w / 2, cy = c.h / 2;
  const int dx = x - cx, dy = y - cy;

  if (inDisc(dx, dy, 3 * u)) return c.accent;
  for (int k = 0; k < 3; k++) {
    const int phase = (c.frame + k * 3) % 8;
    const int r = 4 * u + phase * u;
    if (inRing(dx, dy, r, r + stroke(u))) return dim565(c.accent, 8 - phase, 12);
  }
  return c.bg;
}

static uint16_t asciiPixel(int col, int row, int glyph, int light, const NotifyPixelCtx& c) {
  // Horizontal strokes, plus signs and hashes give the sweep different densities.
  static const uint8_t glyphs[][5] PROGMEM = {
    {0x5, 0xF, 0x5, 0xF, 0x5},  // #
    {0x2, 0x2, 0x7, 0x2, 0x2},  // +
    {0x0, 0xF, 0x0, 0xF, 0x0},  // =
    {0x1, 0x2, 0x2, 0x4, 0x8},  // /
  };
  if (col >= 4 || row >= 5) return c.bg;
  if (!(pgm_read_byte(&glyphs[glyph][row]) & (8 >> col))) return c.bg;
  return dim565(c.accent, light, 16);
}

// Fixed 96 px mark in a 176 px box. Only the thin outer ring changes.
static uint16_t pxMark(int x, int y, const NotifyPixelCtx& c, const uint8_t mask[][12]) {
  const int dx = x - c.w / 2, dy = y - c.h / 2;
  const int phase = c.frame % 16;
  const int radius = 56 + 2 * phase;
  if (inRing(dx, dy, radius - 2, radius)) {
    return dim565(c.accent, phase < 4 ? phase * 3 : 16 - phase, 16);
  }
  const int mx = dx + 48, my = dy + 48;
  if (mx < 0 || mx >= 96 || my < 0 || my >= 96) return c.bg;
  const uint8_t bits = pgm_read_byte(&mask[my][mx / 8]);
  return (bits & (0x80 >> (mx % 8))) ? c.accent : c.bg;
}

static uint16_t pxCodex(int x, int y, const NotifyPixelCtx& c) {
  return pxMark(x, y, c, codexMask);
}

static uint16_t pxOpenAI(int x, int y, const NotifyPixelCtx& c) {
  return pxMark(x, y, c, openaiMask);
}

// A diagonal highlight moves through the 35x35 character grid.
static uint16_t pxOpenAIAscii(int x, int y, const NotifyPixelCtx& c) {
  const int col = x / 5, row = y / 5;
  if (!(pgm_read_byte(&asciiMask[row][col / 8]) & (0x80 >> (col % 8)))) return c.bg;
  const int age = (c.frame + 16 - (col + row) / 5) % 16;
  const int glyph = age < 3 ? 0 : age < 6 ? 1 : (col + row) % 2 ? 2 : 3;
  const int light = age < 3 ? 12 + age * 2 : max(8, 19 - age);
  return asciiPixel(x % 5, y % 5, glyph, light, c);
}

// ASCII shutter. Each digit identifies a blade, dots are transparent.
// One 4x5 character per 5x6 cell, with a bright sweep around the aperture.
static const char apertureBlades[][34] PROGMEM = {
  "..............44444..............",
  "..........3.44444444444..........",
  "........333.4444444444..5........",
  "......33333.444444444.55555......",
  ".....333333.44444444.5555555.....",
  "....3333333.444444..555555555....",
  "...33333333.44444..55555555555...",
  "...33333333.4444.55555555555555..",
  "..2.3333333.444...5555555555555..",
  ".222..33333.4....................",
  ".2222..3333...........6666666666.",
  ".22222..333...........6666666666.",
  ".2222222.3.............666666666.",
  ".22222222...............66666666.",
  ".222222222.............7.6666666.",
  ".2222222222...........777..66666.",
  ".2222222222...........7777..6666.",
  "....................0.77777..666.",
  "..1111111111111...000.7777777.6..",
  "..11111111111111.0000.77777777...",
  "...11111111111..00000.77777777...",
  "....111111111..000000.7777777....",
  ".....1111111.00000000.777777.....",
  "......11111.000000000.77777......",
  "........1..0000000000.777........",
  "..........00000000000.7..........",
  "..............00000..............",
};

static uint16_t pxAperture(int x, int y, const NotifyPixelCtx& c) {
  x /= c.u;
  y /= c.u;
  const int col = x % 5, row = y % 6;
  if (col == 4 || row == 5) return c.bg;
  const char blade = pgm_read_byte(&apertureBlades[y / 6][x / 5]);
  if (blade == '.') return c.bg;

  const int age = (c.frame + 16 - 2 * (blade - '0')) % 16;
  const int glyph = age < 4 ? 0 : age < 8 ? 1 : (blade & 1) ? 2 : 3;
  const int light = age < 2 ? 10 + age * 3 : max(7, 18 - age);
  return asciiPixel(col, row, glyph, light, c);
}

// 5x7 glyphs, one row per byte. The first ten are the torus luminance ramp.
static const uint8_t effectGlyphs[][7] PROGMEM = {
  {0,0,0,0,0,0,0}, {0,0,0,0,0,6,6}, {0,4,4,0,4,4,0},
  {0,0,9,22,0,0,0}, {0,0,31,0,31,0,0}, {0,4,4,31,4,4,0},
  {4,4,4,4,4,0,4}, {0,21,14,31,14,21,0}, {10,10,31,10,31,10,10},
  {4,15,20,14,5,30,4}, {14,17,23,21,23,16,14},
  {14,17,19,21,25,17,14}, {4,12,4,4,4,4,14}, {1,2,2,4,8,8,16},
  {2,4,8,16,8,4,2}, {8,4,2,1,2,4,8}
};

static uint16_t effectGlyph(int x, int y, int glyph, int light, const NotifyPixelCtx& c) {
  if (x >= 5 || y >= 7 || !(pgm_read_byte(&effectGlyphs[glyph][y]) & (16 >> x))) return c.bg;
  return dim565(c.accent, light, 16);
}

// Each of the 36x22 cells is one glyph index, not a bitmap. No depth buffer
// on the device: the offline projection already resolved the visible surfaces.
// Only the inner 28x20 cells contain ink in any frame of either projection.
static inline int projectionCell(int x, int y) {
  const int col = x / 6 - AsciiLeft, row = y / 8 - AsciiTop;
  if (col < 0 || col >= AsciiCols || row < 0 || row >= AsciiRows) return -1;
  return row * AsciiCols + col;
}

static uint16_t pxDonut(int x, int y, const NotifyPixelCtx& c) {
  const int i = projectionCell(x, y);
  if (i < 0) return c.bg;
  // Four cells per tile. The high two index bits share one byte across four tiles.
  const unsigned pos = (c.frame * AsciiRows * AsciiCols + i) / 4;
  const unsigned hi = pgm_read_byte(&donutHigh[pos / 4]) >> (2 * (pos % 4));
  const unsigned tile = pgm_read_byte(&donutIndex[pos]) | ((hi & 3) << 8);
  const uint8_t pair = pgm_read_byte(&donutTiles[2 * tile + (i / 2) % 2]);
  const int glyph = (pair >> (4 * (i % 2))) & 15;
  return effectGlyph(x % 6, y % 8, glyph, 6 + glyph, c);
}

static uint16_t pxCube(int x, int y, const NotifyPixelCtx& c) {
  const int i = projectionCell(x, y);
  if (i < 0) return c.bg;
  // Each cube tile stores two adjacent rows of four cells.
  const unsigned row = i / AsciiCols;
  const unsigned pos = (c.frame * AsciiRows + row) / 2 * (AsciiCols / 4) + (i % AsciiCols) / 4;
  const unsigned tile = pgm_read_byte(&cubeIndex[pos]);
  const uint8_t group = pgm_read_byte(&cubeTiles[2 * tile + row % 2]);
  const int level = (group >> (2 * (i % 4))) & 3;
  const int light = level == 2 ? 9 : 4 + 4 * level;
  return effectGlyph(x % 6, y % 8, level == 3 ? 10 : level == 2 ? 8 : level, light, c);
}

static uint16_t pxMatrix(int x, int y, const NotifyPixelCtx& c) {
  // Independent offsets break the repeating diagonals. Each stream wraps
  // once or twice in 48 frames, so the loop never resets a falling glyph.
  static const uint8_t offsets[] PROGMEM = {
    234,186,58,3,137,11,109,92,221,139,172,237,25,78,
    226,55,100,69,108,181,211,226,36,21,183,230,68,148
  };
  static const uint8_t speeds[] PROGMEM = {
    14,6,10,6,5,10,5,12,14,12,14,10,6,7,
    10,7,5,7,10,14,6,5,7,10,12,6,10,5
  };
  const int col = x / (8 * c.u);
  const int offset = pgm_read_byte(&offsets[col]);
  const int speed = pgm_read_byte(&speeds[col]);
  const int wrap = speed * (speed < 10 ? 48 : 24);
  const int age = (offset + c.frame * speed + wrap - y / c.u) % wrap;
  if (age >= 120) return c.bg;
  static const uint8_t symbols[] PROGMEM = {11,12,8,13,14,15,9,5,7,4,12,5,11,14,9,8};
  const int slot = age / 10;
  const int glyph = pgm_read_byte(&symbols[(offset + slot + (c.frame + offset) / 3) & 15]);
  return effectGlyph(x % 8, 9 - age % 10, glyph, ((12 - slot) * (12 - slot) + 8) / 9, c);
}

// Approximate the polar angle in 768 units per turn, divisible by every
// segment count. Fold into one octant, then reflect across the axes.
static int polarAngle(int x, int y) {
  const int ax = abs(x), ay = abs(y);
  const int t = min(ax, ay) * 96 / max(1, max(ax, ay));
  int angle = t + t * (96 - t) / 336;
  if (ay > ax) angle = 192 - angle;
  if (x < 0) angle = 384 - angle;
  return y < 0 ? 768 - angle : angle;
}

static uint16_t pxReactor(int x, int y, const NotifyPixelCtx& c) {
  const int dx = x - c.w / 2, dy = y - c.h / 2;
  const int d = dx * dx + dy * dy;
  const int pulse = abs((int)c.frame % 16 - 8);
  const int core = 8 + pulse / 2;
  if (d <= core * core) return dim565(c.accent, 8 + pulse, 16);
  int span, speed;
  if (d >= 19*19 && d <= 25*25) { span = 128; speed = 16; }
  else if (d >= 36*36 && d <= 46*46) { span = 256; speed = -8; }
  else if (d >= 57*57 && d <= 62*62) { span = 64; speed = 6; }
  else if (d >= 77*77 && d <= 81*81) { span = 16; speed = -3; }
  else return c.bg;
  const int angle = polarAngle(dx, dy);
  const int pos = (angle + 768 + speed * c.frame) % span;
  if (pos >= span * 4 / 5) return c.bg;
  const int sweep = (angle + 768 - c.frame * 24) % 768;
  return dim565(c.accent, 16 - sweep / 64, 16);
}

static uint16_t pxBlackhole(int x, int y, const NotifyPixelCtx& c) {
  const int dx = x - c.w / 2, dy = y - c.h / 2;
  const int d = dx * dx + dy * dy;
  uint32_t seed = (x + y * 241u) * 2654435761u;
  seed = (seed ^ (seed >> 16)) * 2246822519u;
  // Rotate into the disk plane. The far side curves up behind the shadow.
  const int u = (dx * 249 - dy * 58) / 256;
  const int v = (dx * 58 + dy * 249) / 256;
  if (d >= 34*34 && d <= 36*36) {
    const int phase = (polarAngle(dx, dy) + 24 * c.frame) % 768;
    return dim565(c.accent, 16 - phase / 96, 16);
  }
  const int front = u*u + 30*v*v;
  const int back = u*u + v*v;
  const bool nearSide = v >= 0 && front >= 37*37 && front <= 105*105;
  const bool farSide = v < 0 && back >= 37*37 && back <= 84*84;
  if (nearSide || farSide) {
    const int radius2 = nearSide ? front : back;
    const int flow = (u + 128 + (nearSide ? 3 : -2) * c.frame + radius2 / 32) & 31;
    const int grain = seed >> 27;
    const int fade = radius2 / (nearSide ? 720 : 460);
    const int wave = abs(flow - 16);
    if (grain + wave / 2 < fade + (nearSide ? 9 : 19)) return c.bg;
    const int light = 7 + u / 24 - fade + grain / 8 + wave / 2;
    return dim565(c.accent, min(16, light), 16);
  }
  if (d > 40*40 && (seed >> 24) == 0) return dim565(c.accent, 3 + ((seed >> 16) & 3), 16);
  return c.bg;
}

// ---- the registry ---------------------------------------------------------
// Pixel rows point into the generated table; procedural rows carry a function.
// The renderer reads both through the accessors below and never branches on kind
// beyond "is `pixels` NULL".

const NotifyAnimEntry notify_anim_table[NOTIFY_ANIM_ID_COUNT] = {
  //  name       pixel frames                        procedural   w   h  fr   ms
  {"jumping", &notify_anims[NOTIFY_ANIM_DONE],    nullptr,  0,  0, 0,   0},
  {"waving",  &notify_anims[NOTIFY_ANIM_WAITING], nullptr,  0,  0, 0,   0},
  {"info",    nullptr,                            pxInfo,  24, 24, 8, 110},
  {"warn",    nullptr,                            pxWarn,  24, 24, 4, 220},
  {"bang",    nullptr,                            pxBang,  24, 24, 4,  80},
  {"pulse",   nullptr,                            pxPulse, 24, 24, 8,  90},
  {"codex",   nullptr,                            pxCodex, 176, 176, 16, 85},
  {"aperture", nullptr,                           pxAperture, 165, 162, 16, 100},
  {"openai", nullptr,                             pxOpenAI, 176, 176, 16, 85},
  {"openai_ascii", nullptr,                       pxOpenAIAscii, 175, 175, 16, 100},
  {"donut", nullptr,                              pxDonut, 216, 176, 32, 90},
  {"ascii_cube", nullptr,                         pxCube, 216, 176, 32, 90},
  {"blackhole", nullptr,                          pxBlackhole, 224, 176, 32, 90},
  {"matrix", nullptr,                             pxMatrix, 224, 176, 48, 90},
  {"reactor", nullptr,                            pxReactor, 176, 176, 32, 90},
};

uint8_t notifyAnimW(const NotifyAnimEntry& e) {
  return e.pixels ? e.pixels->w : e.procW;
}
uint8_t notifyAnimH(const NotifyAnimEntry& e) {
  return e.pixels ? e.pixels->h : e.procH;
}
uint16_t notifyAnimFrames(const NotifyAnimEntry& e) {
  return e.pixels ? e.pixels->frame_count : e.procFrames;
}
uint16_t notifyAnimHold(const NotifyAnimEntry& e, uint16_t frame) {
  if (!e.pixels) return e.procPeriodMs;
  return e.pixels->holds[frame % e.pixels->frame_count];
}

void notifyAnimRender(Arduino_GFX* gfx, const NotifyAnimEntry& e, int x0, int y0,
                      int cell, uint16_t frame, uint16_t accent) {
  NotifyPixelCtx c;
  c.w      = e.procW * cell;
  c.h      = e.procH * cell;
  c.u      = cell;           // the box is procW units wide, one unit per cell
  c.frame  = frame;
  c.accent = accent;
  c.bg     = C_BLACK;        // hoisted: gfxTint() must not run once per pixel

  // One row at a time out of the stack. A whole-box buffer would be 56 KB, which
  // the ESP8266 does not have; a row is 480 B at the widest the panel can be.
  uint16_t row[TFT_WIDTH];
  const int w = c.w > TFT_WIDTH ? TFT_WIDTH : c.w;
  for (int y = 0; y < c.h; y++) {
    for (int x = 0; x < w; x++) row[x] = e.pixel(x, y, c);
    gfx->draw16bitRGBBitmap(x0, y0 + y, row, w, 1);
  }
}

int notifyAnimFind(const char* name) {
  if (!name || !*name) return -1;
  for (int i = 0; i < NOTIFY_ANIM_ID_COUNT; i++) {
    if (!strcasecmp(name, notify_anim_table[i].name)) return i;
  }
  // The endpoint shipped with the animations named after the two states it had.
  // Scripts written against that still work.
  if (!strcasecmp(name, "done"))    return NOTIFY_ANIM_ID_JUMPING;
  if (!strcasecmp(name, "waiting")) return NOTIFY_ANIM_ID_WAVING;
  return -1;
}
