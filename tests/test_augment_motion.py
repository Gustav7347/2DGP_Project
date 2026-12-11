import json
from pathlib import Path
import unittest

from bladegame import config as C
from bladegame.core import Controls, Enemy, Game
from bladegame.motion import augment_player_pose

DT = 1/120


class AugmentMotionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        path = Path(__file__).resolve().parents[1]/'assets/player/augment-poses.json'
        cls.atlases = json.loads(path.read_text('utf-8'))

    def pose(self, player):
        return augment_player_pose(player, self.atlases)

    def test_flow_flips_on_crossing_then_releases_for_the_combo(self):
        for face in (-1, 1):
            for blocked in (False, True):
                with self.subTest(face=face, blocked=blocked):
                    game = Game(53)
                    game.start()
                    p = game.player
                    x = (45 if face < 0 else game.stage['width']-45) if blocked else 1000
                    target = Enemy(20, 'sword', x, state='stunned', timer=99)
                    game.enemies = [target]
                    p.x, p.facing = x-80*face, face
                    p.augments = {'flow'}
                    p.opening_mark = (p.x, p.y, face, target.uid, 8.)
                    poses = []
                    for frame in range(42):  # +3 frames: longer impact hit-stop (plan Task 1)
                        game.tick(DT, Controls(move=face, attack=frame in (0, 20)))
                        pose = self.pose(p)
                        if pose and (not poses or poses[-1][0] != pose[1]):
                            poses.append((pose[1], p.facing))
                    if blocked:
                        self.assertEqual(poses, [])
                        self.assertFalse(any(e['kind'] == 'flow_step' for e in game.events))
                    else:
                        self.assertEqual(poses, [('guard', face), ('drive', face),
                                                 ('turn-slash', -face), ('recover', -face)])
                        self.assertEqual(next(e for e in game.effects if e['kind'] == 'slash')['augment_pose'],
                                         ('augment-flow', 'turn-slash'))
                    for _ in range(20):
                        game.tick(DT)
                    self.assertEqual(p.combo_index, 1)
                    self.assertIsNone(self.pose(p))

    def test_retreat_pose_follows_the_full_recoil_timer(self):
        for face in (-1, 1):
            with self.subTest(face=face):
                game = Game(53)
                game.start()
                p = game.player
                p.x, p.facing = 540, face
                game.enemies = [Enemy(21, 'sword', 1000, state='stunned', timer=99)]
                p.augments = {'retreat'}
                p.action, p.parry_rewarded, p.parry_feedback = 'parry', True, .16
                game.tick(DT, Controls(move=-face))
                poses = []
                for _ in range(24):
                    pose = self.pose(p)
                    if pose and (not poses or poses[-1] != pose[1]):
                        poses.append(pose[1])
                    self.assertEqual(p.facing, face)
                    game.tick(DT)
                self.assertEqual(poses, ['guard', 'push', 'rear-plant', 'gather'])
                self.assertIsNone(self.pose(p))

    def test_fall_edge_holds_plunge_until_landing_then_recovers(self):
        for face in (-1, 1):
            with self.subTest(face=face):
                game = Game(53)
                game.start()
                game._enter_stage(C.FINAL_STAGE)
                p = game.player
                p.x, p.y, p.facing, p.grounded = 540, C.GROUND+130, face, False
                p.form, p.form_ready = 'fall_edge', True
                target = Enemy(22, 'boss', p.x+110*face, state='recovery', timer=9,
                               hp=500, max_hp=500)
                game.enemies = [target]
                game._begin_attack()
                p.action_time = C.ATTACKS[0]['impact']-DT*1.5
                self.assertEqual(self.pose(p), ('augment-fall', 'aerial-chamber'))
                game.tick(DT)
                game.tick(DT)
                self.assertEqual(next(e for e in game.effects if e['kind'] == 'slash')['augment_pose'],
                                 ('augment-fall', 'plunge'))
                while not p.grounded:
                    self.assertEqual(self.pose(p), ('augment-fall', 'plunge'))
                    self.assertEqual(target.hp, 500)
                    game.tick(DT)
                self.assertEqual(self.pose(p), ('augment-fall', 'landing'))
                self.assertAlmostEqual(target.hp, 500-C.BASE_DAMAGE*C.FALL_EDGE_DAMAGE)
                landing = next(e for e in game.events if e['kind'] == 'landed')
                impact = next(e for e in game.events if e.get('impact') == 'fall_edge')
                self.assertEqual(landing['time'], impact['time'])
                for _ in range(24):
                    game.tick(DT)
                    if self.pose(p) == ('augment-fall', 'recover'):
                        break
                self.assertEqual(self.pose(p), ('augment-fall', 'recover'))
                game._begin_attack()
                self.assertIsNone(self.pose(p))

    def test_vault_jump_keeps_the_existing_animation(self):
        game = Game(53)
        game.start()
        p = game.player
        p.augments = {'vault'}
        p.vault_ready = True
        game.tick(DT, Controls(jump=True))
        self.assertIsNone(self.pose(p))
        self.assertTrue(any(e['kind'] == 'vault' for e in game.events))
