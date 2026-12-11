import unittest
from bladegame.core import Game, Controls, Enemy
from bladegame import config as C


class ParryWeightTests(unittest.TestCase):
    """A successful parry reads as a clash: a longer freeze, then a short slow-down of the whole world."""
    def setUp(self):
        self.g=Game(41);self.g.start();self.p=self.g.player
        self.p.invulnerable=0
        self.a=Enemy(91,'sword',self.p.x+85,hp=500,max_hp=500,state='recovery',timer=99)
        self.g.enemies=[self.a]

    def parry(self):
        self.g.hit_stop=0;self.p.parry_cooldown=0
        self.g.tick(1/120,Controls(parry=True))
        self.g._enemy_strike(self.a)

    def test_parry_freezes_longer_than_a_hit(self):
        self.parry()
        self.assertGreaterEqual(self.g.hit_stop,C.PARRY_HIT_STOP)
        self.assertGreater(C.PARRY_HIT_STOP,.075)

    def test_world_runs_slow_after_the_freeze_then_normal(self):
        self.parry()
        for _ in range(round(self.g.hit_stop*120)+1):self.g.tick(1/120)
        start=self.g.time
        for _ in range(12):self.g.tick(1/120)  # 0.1 s of wall time inside the slow-down
        self.assertAlmostEqual(self.g.time-start,.1*C.PARRY_SLOW_SCALE,delta=.01)
        for _ in range(round(C.PARRY_SLOW_TIME*120)):self.g.tick(1/120)
        start=self.g.time
        for _ in range(12):self.g.tick(1/120)
        self.assertAlmostEqual(self.g.time-start,.1,delta=.001)

    def test_guard_without_contact_does_not_slow(self):
        self.g.tick(1/120,Controls(parry=True))
        start=self.g.time
        for _ in range(12):self.g.tick(1/120)
        self.assertAlmostEqual(self.g.time-start,.1,delta=.001)
