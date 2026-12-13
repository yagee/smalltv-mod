"""Measure SmallTV packages using the desktop build of the firmware compositor."""
import argparse
import csv
from collections import Counter
import json
from pathlib import Path
import sys

from theme_native import run

# Review hints, not hardware limits. Always publish the actual numbers too.
BUSY_PIXELS = 80000
BUSY_KIB = 300
LARGE_UPDATE = 240 * 120


def profile(package, reference=None):
    """Replay 60 s across midnight. A reference makes any RGB565 mismatch fatal."""
    trace = run('profile', package, *([reference] if reference else []))
    regions = Counter()
    rows = pixels = changed = reads = volume = peak = regular = 0
    for line in trace.splitlines():
        ms, lines, count, actual, requests, size, *rects = map(int, line.split())
        rows += lines
        pixels += count
        changed += actual
        reads += requests
        volume += size
        peak = max(peak, count)
        if not 30000 <= ms < 31000:
            regular = max(regular, count)
        for i in range(0, len(rects), 4):
            regions[tuple(rects[i:i+4])] += 1
    stats = dict(size=package.stat().st_size, pixels=round(pixels/60),
                 changed=round(100*changed/pixels, 2) if pixels else 0,
                 rows=round(rows/60, 1), reads=round(reads/60, 1),
                 kib=round(volume/61440, 1), peak=peak, regular=regular)
    hints = []
    if stats['pixels'] > BUSY_PIXELS:
        hints.append('High redraw rate')
    if stats['kib'] > BUSY_KIB:
        hints.append('High package traffic')
    if regular >= LARGE_UPDATE:
        hints.append('Large update')
    if stats['pixels'] > 25000 and stats['changed'] < 5:
        hints.append('Sparse changes')
    if volume > pixels * 3 and stats['pixels'] > 25000:
        hints.append('Check overlapping layers')
    stats['hints'] = hints
    stats['regions'] = [[*r, n] for r, n in sorted(regions.items())]
    return stats


def report(results, dest):
    dest.mkdir(exist_ok=True, parents=True)
    (dest/'clock-profile.json').write_text(json.dumps(results, indent=2)+'\n')
    with (dest/'clock-profile.csv').open('w', newline='') as stream:
        writer = csv.writer(stream)
        writer.writerow(['theme', 'bytes', 'pixels/s', 'changed %', 'row writes/s',
                         'package reads/s', 'package KiB/s', 'peak pixels',
                         'peak outside midnight second', 'review'])
        print('Theme                       pixels/s  KiB/s  changed  peak  Review')
        for name, s in sorted(results.items(), key=lambda p: -p[1]['pixels']):
            notes = ', '.join(s['hints'])
            writer.writerow([name, s['size'], s['pixels'], s['changed'], s['rows'],
                             s['reads'], s['kib'], s['peak'], s['regular'], notes])
            print(f"{name:28} {s['pixels']:7} {s['kib']:6.1f} {s['changed']:6.2f}% {s['peak']:5}  {notes}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('packages', nargs='*', type=Path, help='Default: packages under docs/themes and docs/eco')
    parser.add_argument('--compare', type=Path, help='Directory of original packages to compare pixel for pixel')
    parser.add_argument('--out', type=Path, default=Path('dist'))
    args = parser.parse_args()
    packages = args.packages or sorted(Path('docs/themes').glob('*.stheme')) + sorted(Path('docs/eco').glob('*.stheme'))
    if not packages:
        parser.error('No .stheme files found')
    results = {}
    for p in packages:
        if p.stem in results:
            parser.error(f'Duplicate package name {p.name}')
        try:
            results[p.stem] = profile(p, args.compare/p.name if args.compare else None)
        except (ValueError, OSError) as exc:
            sys.exit(f'{p}: {exc}')
    report(results, args.out)


if __name__ == '__main__':
    main()
