import unittest

from bladegame import config as C
from bladegame.core import Controls, Enemy, Game
from bladegame.motion import attack_recover_pose


class AttackRecoverTests(unittest.TestCase):
    """The second cut ends with the sword overhead (the third cut starts there). Ending the combo
    on it brings the sword down through a recovery pose before the guard."""

    def finish_second_cut(self, chain=False):
        g=Game(1);g.start();g.transition_banner=0;p=g.player
        g.enemies=[Enemy(99,'sword',p.x+2000,state='recovery',timer=99)]
        dt=1/120
        g.tick(dt,Controls(attack=True))
        for _ in range(int(C.ATTACKS[0]['link']/dt)+2):g.tick(dt,Controls())
        g.tick(dt,Controls(attack=True))
        self.assertEqual(p.combo_index,1)
        for _ in range(int(C.ATTACKS[1]['link']/dt)-4):g.tick(dt,Controls())
        if chain:g.tick(dt,Controls(attack=True))
        while p.action=='attack' and p.combo_index==1:g.tick(dt,Controls())
        return g,p

    def test_ending_on_the_second_cut_starts_the_recovery(self):
        g,p=self.finish_second_cut()
        self.assertEqual(p.action,'idle')
        self.assertGreater(p.recover_left,C.ATTACK2_RECOVER*.8)
        g.tick(C.ATTACK2_RECOVER+1e-6,Controls())
        self.assertEqual(p.recover_left,0.)

    def test_chaining_into_the_third_cut_skips_it(self):
        g,p=self.finish_second_cut(chain=True)
        self.assertEqual(p.combo_index,2)
        self.assertEqual(p.recover_left,0.)

    def test_an_air_cut_that_lands_skips_it(self):
        # air-cut-2 ends low, unlike the ground cut that ends overhead
        g=Game(1);g.start();g.transition_banner=0;p=g.player
        g.enemies=[Enemy(99,'sword',p.x+2000,state='recovery',timer=99)]
        dt=1/120
        g.tick(dt,Controls(jump=True))
        for _ in range(4):g.tick(dt,Controls())
        g.tick(dt,Controls(attack=True))
        for _ in range(int(C.ATTACKS[0]['link']/dt)+2):g.tick(dt,Controls())
        g.tick(dt,Controls(attack=True))
        self.assertEqual(p.combo_index,1)
        self.assertFalse(p.attack_grounded)
        for _ in range(600):
            g.tick(dt,Controls())
            self.assertEqual(p.recover_left,0.)

    def test_pose_selection(self):
        self.assertEqual(attack_recover_pose('idle',recover_left=.05,grounded=True,available=True),'attack2-recover')
        self.assertEqual(attack_recover_pose('idle',recover_left=0.,grounded=True,available=True),'idle')
        self.assertEqual(attack_recover_pose('run',recover_left=.05,grounded=True,available=True),'run')
        self.assertEqual(attack_recover_pose('idle',recover_left=.05,grounded=True,available=False),'idle')


if __name__=='__main__':
    unittest.main()
