// Decode SAN files through the firmware and compare with the fork's pixel functions.
#include "NotifyAnims.h"
#include "NotifyStream.h"
#include <cassert>
#include <cstdio>

uint16_t gfxTint(uint16_t rgb) { return rgb; }

struct Reader {
  FILE* file;
  size_t size() {
    fseek(file, 0, SEEK_END);
    return ftell(file);
  }
  size_t read(uint8_t* bytes, size_t n) { return fread(bytes, 1, n, file); }
  bool seek(size_t at) { return fseek(file, at, SEEK_SET) == 0; }
};

// The upstream registry ends before the first Yagee effect.
static int upstream(const char* name) {
  const int id = notifyAnimFind(name);
  return id < NOTIFY_ANIM_ID_CODEX ? id : -1;
}

int main(int argc, char** argv) {
  using namespace notifyPack;
  assert(argc > 1);
  for (int i = 1; i < argc; ++i) {
    Reader reader{fopen(argv[i], "rb")};
    Header h;
    Scratch scratch;
    assert(reader.file && reader.read(reinterpret_cast<uint8_t*>(&h), sizeof(h)) == sizeof(h));
    assert(h.valid(reader.size(), upstream));
    assert(!h.valid(reader.size(), notifyAnimFind));
    const auto& a = notify_anim_table[notifyAnimFind(h.id)];
    assert(a.pixel && h.frames == notifyAnimFrames(a));
    assert(h.width() == notifyAnimW(a) && h.height() == notifyAnimH(a));
    assert(stream(reader, h, scratch, -1, 0, [](unsigned, uint16_t*, unsigned) { assert(false); }));
    NotifyPixelCtx ctx = {a.procW, a.procH, 1, 0, 0xffff, 0};
    for (; ctx.frame < h.frames; ++ctx.frame) {
      assert(h.hold() == notifyAnimHold(a, ctx.frame));
      unsigned lines = 0;
      auto compare = [&](unsigned y, uint16_t* row, unsigned w) {
        assert(y == lines++ && w == h.width());
        for (unsigned x = 0; x < w; ++x) assert(row[x] == a.pixel(x, y, ctx));
      };
      assert(stream(reader, h, scratch, ctx.frame, ctx.accent, compare));
      assert(lines == h.height());
    }
    fclose(reader.file);
  }
}
