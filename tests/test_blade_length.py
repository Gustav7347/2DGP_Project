"""The hero's blade keeps one length across every sword frame (user complaint: sword size changed mid-swing)."""
import json
import math
import os
import unittest

from PIL import Image

ROOT = os.path.join(os.path.dirname(__file__), '..', 'assets', 'player')
SKIP = {'death', 'run'}          # death lies on the ground; run frames have no grip data
LOW, HIGH = 112, 150             # displayed px at body height 278; canonical blade ~134 (idle 126-140)


def steel(p):
    r, g, b, a = p
    return a > 128 and max(r, g, b) > 120 and max(r, g, b) - min(r, g, b) < 38 and b >= r - 12


def visible_blade(sheet, frame):
    """Length of the steel run that ends farthest along the grip->tip ray."""
    x0, y0, w, h = frame['rect']
    px = sheet.load()
    gx, gy = frame['grip']
    tx, ty = frame['tip']
    length = math.dist((gx, gy), (tx, ty))
    ux, uy = (tx - gx) / length, (ty - gy) / length
    hits = []
    for step in range(-10, int(length) + 60):
        for off in range(-4, 5):
            x = int(round(gx + step * ux - off * uy))
            y = int(round(gy + step * uy + off * ux))
            if 0 <= x < w and 0 <= y < h and steel(px[x0 + x, y0 + y]):
                hits.append(step)
                break
    if not hits:
        return 0
    end = start = hits[-1]
    for s in reversed(hits):
        if start - s > 7:
            break
        start = s
    return end - start


class BladeLengthTest(unittest.TestCase):
    def test_v14_blade_length_is_consistent(self):
        bad = []
        for name in ('animations.json', 'air-cuts.json'):
            with open(os.path.join(ROOT, 'v14', name), encoding='utf8') as fh:
                data = json.load(fh)
            clips = data.get('animations', data)
            for clip, anim in clips.items():
                if clip in SKIP or not isinstance(anim, dict) or 'frames' not in anim:
                    continue
                if 'grip' not in anim['frames'][0]:
                    continue
                sheet = Image.open(os.path.join(ROOT, anim['file'])).convert('RGBA')
                # in displayed units: each clip's referenceBodyHeight sets its on-screen scale
                scale = 278 / anim['referenceBodyHeight']
                for i, frame in enumerate(anim['frames']):
                    blade = round(visible_blade(sheet, frame) * scale)
                    if not LOW <= blade <= HIGH:
                        bad.append(f'{clip} {i + 1}: {blade}')
        self.assertEqual(bad, [])


if __name__ == '__main__':
    unittest.main()
