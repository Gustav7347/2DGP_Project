"""Pack the gatekeeper's authored cutouts and register their ground anchors."""
import argparse
import json
import struct
import subprocess
from collections import deque
from pathlib import Path

ASSETS = Path(__file__).resolve().parents[1] / 'assets' / 'enemies'
# Hips and supporting knees/soles measured in the two original sheets.
COMBAT_HIPS = (184, 608, 1064, 178, 630, 1032, 192, 628, 1005)
WALK_HIPS = (239, 739, 1249, 240, 742, 1268)
WALK_SUPPORT = ((313, 356), (762, 786), (1253, 1262),
                (310, 348), (752, 769), (1330, 1372))
WALK_ORDER = (0, 1, 2, 5, 3, 4)
FOLLOWUP_HIPS = (377, 1055, 1827)


def cutouts(rgba, width, height, expected):
    unseen = bytearray(alpha >= 35 for alpha in rgba[3::4])
    groups = []
    for start in range(len(unseen)):
        if not unseen[start]:
            continue
        unseen[start] = 0
        pending = deque([start])
        points = []
        while pending:
            index = pending.popleft()
            y, x = divmod(index, width)
            points.append((x, y))
            for neighbor, valid in ((index - 1, x > 0), (index + 1, x + 1 < width),
                                    (index - width, y > 0), (index + width, y + 1 < height)):
                if valid and unseen[neighbor]:
                    unseen[neighbor] = 0
                    pending.append(neighbor)
        if len(points) > 1000:
            xs, ys = zip(*points)
            groups.append((points, (min(xs), min(ys), max(xs), max(ys))))
    if len(groups) != expected:
        raise ValueError(f'Expected {expected} separate figures, found {len(groups)}')
    groups.sort(key=lambda item: item[1][1] + item[1][3])
    return [item for start in range(0, expected, 3)
            for item in sorted(groups[start:start + 3], key=lambda item: item[1][0])]


def pack(ffmpeg, source, filename, source_size, hips, reference_height, order, support=()):
    width, height = struct.unpack('>II', source.read_bytes()[16:24])
    if (width, height) != source_size:
        raise ValueError(f'{source.name} dimensions do not match the registered artwork')
    rgba = subprocess.check_output([ffmpeg, '-v', 'error', '-i', str(source),
                                    '-frames:v', '1', '-pix_fmt', 'rgba', '-f', 'rawvideo', '-'])
    groups = cutouts(rgba, width, height, len(hips))
    cell_width = max(right - left + 7 for _, (left, _, right, _) in groups)
    cell_height = max(bottom - top + 7 for _, (_, top, _, bottom) in groups)
    out_width = cell_width * 3
    out_height = cell_height * (len(hips) // 3)
    output = bytearray(out_width * out_height * 4)
    frames = []
    for cell, index in enumerate(order):
        points, (left, top, right, bottom) = groups[index]
        x0, y0 = cell % 3 * cell_width, cell // 3 * cell_height
        # Export the connected figure and original antialiased edge. Adjacent
        # cells can overlap in x without carrying the other sprite into this one.
        fringe = {(x + dx, y + dy) for x, y in points
                  for dx in (-1, 0, 1) for dy in (-1, 0, 1)
                  if 0 <= x + dx < width and 0 <= y + dy < height}
        for x, y in fringe:
            src = (y * width + x) * 4
            dest = ((y0 + y - top + 3) * out_width + x0 + x - left + 3) * 4
            output[dest:dest + 4] = rgba[src:src + 4]
        frame = {'rect': [x0, y0, right - left + 7, bottom - top + 7],
                 'anchor': [hips[index] - left + 3, bottom - top + 4]}
        if support:
            knee, sole = support[index]
            frame['supportLeg'] = dict(hip=hips[index] - left + 3,
                                       knee=knee - left + 3, sole=sole - left + 3)
        frames.append(frame)
    subprocess.run([ffmpeg, '-y', '-v', 'error', '-f', 'rawvideo', '-pixel_format', 'rgba',
                    '-video_size', f'{out_width}x{out_height}', '-i', '-', '-frames:v', '1',
                    str(ASSETS / filename)], input=output, check=True)
    return dict(file=filename, size=[out_width, out_height],
                referenceBodyHeight=reference_height, frames=frames)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--combat', required=True, type=Path)
    parser.add_argument('--walk', required=True, type=Path)
    parser.add_argument('--followup', required=True, type=Path)
    parser.add_argument('--ffmpeg', default='ffmpeg')
    args = parser.parse_args()
    data = {
        'sentinel': pack(args.ffmpeg, args.combat, 'sentinel-combat.png',
                         (1254, 1254), COMBAT_HIPS, 403, range(9)),
        'sentinel-gait': pack(args.ffmpeg, args.walk, 'sentinel-gait.png',
                              (1536, 1024), WALK_HIPS, 460, WALK_ORDER, WALK_SUPPORT),
        'sentinel-followup': pack(args.ffmpeg, args.followup, 'sentinel-followup.png',
                                  (2172, 724), FOLLOWUP_HIPS, 530, range(3)),
    }
    (ASSETS / 'sentinel-registration.json').write_text(json.dumps(data, indent=2) + '\n', 'utf-8')


if __name__ == '__main__':
    main()
