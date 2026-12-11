import json
import unittest
from pathlib import Path

from bladegame import config as C
from bladegame.artset import overlay
from bladegame.motion import plant_shift, sample_frame

ROOT = Path(__file__).resolve().parents[1] / 'assets'


def sole_world(frames, index, phase, scale, travel, body):
    frame = frames[index]
    own = (frame['plantX'] - frame['anchor'][0]) * scale
    return body + own + plant_shift(frames, index, phase, scale, travel)


class FootPlantTest(unittest.TestCase):
    """Codex sprite review #1/#2: planted soles slid 18-24 px with the body while a pose was held."""

    def test_hero_run_sole_stays_on_one_spot_through_a_linked_chain(self):
        run = json.loads((ROOT / 'player' / 'v14' / 'animations.json').read_text('utf-8'))['animations']['run']
        frames = run['frames']
        scale = 148 / run['referenceBodyHeight']
        travel = lambda k: C.MOVE_SPEED * frames[k]['durationMs'] / 1000
        for contact in (0, 8):
            seen = []
            body = 0.
            k = contact
            while frames[k].get('plantLink'):
                for phase in (0., .5, .99):
                    seen.append(sole_world(frames, k, phase, scale, travel, body + phase * travel(k)))
                body += travel(k)
                k += 1
            self.assertGreaterEqual(len(seen), 9)
            self.assertLess(max(seen) - min(seen), .5, f'sole moved across chain starting at frame {contact}')

    def test_last_stance_frame_releases_the_hold_before_flight(self):
        run = json.loads((ROOT / 'player' / 'v14' / 'animations.json').read_text('utf-8'))['animations']['run']
        frames = run['frames']
        scale = 148 / run['referenceBodyHeight']
        travel = lambda k: C.MOVE_SPEED * frames[k]['durationMs'] / 1000
        last = next(i for i, f in enumerate(frames) if 'plantLink' in f and not f['plantLink'])
        self.assertAlmostEqual(plant_shift(frames, last, 1., scale, travel), 0., places=6)
        self.assertEqual(plant_shift(frames, last + 1, .5, scale, travel), 0.)

    def test_every_enemy_walk_frame_names_its_planted_sole(self):
        data = overlay(json.loads((ROOT / 'enemies' / 'rebuilt-animations.json').read_text('utf-8')),
                       'enemies', 'rebuilt-animations.json', C.ART_SET, ROOT)
        for family in ('sword', 'spear', 'sentinel', 'floodguard', 'boss'):
            clip = data[f'rebuilt-{family}-walk']
            for i, frame in enumerate(clip['frames']):
                self.assertIn('plantX', frame, f'{family} F{i}')
                self.assertIn('plantLink', frame, f'{family} F{i}')
                self.assertTrue(0 <= frame['plantX'] <= frame['rect'][2], f'{family} F{i}')


if __name__ == '__main__':
    unittest.main()
