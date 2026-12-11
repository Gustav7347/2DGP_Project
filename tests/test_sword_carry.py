import unittest

from bladegame import config as C
from bladegame.motion import sword_carry_pose


def pose(name,**kw):
    args=dict(action='idle',grounded=True,moving=False,run_time=1.,brake_elapsed=1.,jump_frame=None,available=True)
    args.update(kw)
    return sword_carry_pose(name,**args)


class SwordCarryTests(unittest.TestCase):
    """The run trails the sword behind; every pose it hands over to holds it in front.
    The carry pose (sword hanging straight down) sits between them for a moment."""

    def test_stopping_passes_the_sword_down_first(self):
        self.assertEqual(pose('brake',brake_elapsed=0.),'carry')
        self.assertEqual(pose('brake',brake_elapsed=C.SWORD_CARRY_TIME*.9),'carry')
        self.assertEqual(pose('brake',brake_elapsed=C.SWORD_CARRY_TIME),'brake')

    def test_attack_from_run_uses_carry_for_the_whole_brake(self):
        self.assertEqual(pose('brake',action='attack',brake_elapsed=1.),'carry')
        self.assertEqual(pose('run-ready',action='attack'),'run-ready')

    def test_starting_to_run_passes_the_sword_down_first(self):
        self.assertEqual(pose('run',moving=True,run_time=0.),'carry')
        self.assertEqual(pose('run',moving=True,run_time=C.SWORD_CARRY_TIME),'run')

    def test_jumping_out_of_a_run(self):
        self.assertEqual(pose('jump',grounded=False,moving=True,jump_frame=0),'carry')
        self.assertEqual(pose('jump',grounded=False,moving=False,jump_frame=0),'jump')
        self.assertEqual(pose('jump',grounded=False,moving=True,jump_frame=1),'jump')

    def test_other_poses_and_art_without_carry_are_untouched(self):
        for name in ('idle','attack','parry','hurt','death','run-ready'):
            self.assertEqual(pose(name,brake_elapsed=0.,run_time=0.,moving=True),name)
        self.assertEqual(pose('brake',brake_elapsed=0.,available=False),'brake')
        self.assertEqual(pose('run',moving=True,run_time=0.,available=False),'run')


if __name__=='__main__':
    unittest.main()
