import unittest
from bladegame.core import Game, Controls, Enemy, Strike
from bladegame import config as C


class PressureGuardTests(unittest.TestCase):
    """Mashing attack is turned back: hits outside an opening make an ordinary enemy guard,
    while a parry (or a stun, or the enemy's own attack recovery) opens it for a stronger hit."""
    def setUp(self):
        self.g=Game(41);self.g.start();self.g.state='playing';self.p=self.g.player
        self.p.invulnerable=0;self.p.facing=1
        self.e=Enemy(91,'sword',self.p.x+85,hp=500,max_hp=500)
        self.g.enemies=[self.e];self.g.attack_owner=None

    def cut(self,damage=16.):
        self.g._resolve_strike(Strike(self.e.bounds,damage,facing=1))

    def test_two_hits_in_a_row_make_the_enemy_guard(self):
        self.cut()
        self.assertEqual(self.e.state,'approach')
        self.cut()
        self.assertEqual(self.e.state,'guard')
        self.assertEqual(self.g.attack_owner,self.e.uid)

    def test_striking_the_guard_is_turned_into_a_harder_riposte(self):
        self.cut();self.cut();hp=self.e.hp
        self.cut()
        self.assertEqual(self.e.hp,hp)
        self.assertEqual((self.e.state,self.e.pattern),('windup','riposte'))
        self.assertTrue(any(ev['kind']=='sword_parry' for ev in self.g.events))
        self.e.state='active'
        before=self.p.hp
        self.g._enemy_strike(self.e)
        self.assertAlmostEqual(before-self.p.hp,C.ENEMIES['sword']['damage']*C.RIPOSTE_DAMAGE)

    def test_enemy_attacking_resets_the_count(self):
        self.cut()
        self.g._windup(self.e)
        self.e.state='approach'
        self.cut()
        self.assertEqual(self.e.state,'approach')

    def test_hits_after_a_parry_open_the_enemy_and_do_not_count(self):
        self.e.state='active'
        self.p.parry_cooldown=0
        self.g.tick(1/120,Controls(parry=True))
        self.g._enemy_strike(self.e)
        self.assertTrue(self.e.riposte_open)
        self.e.state,self.e.timer='recovery',99
        hp=self.e.hp
        self.cut()
        self.assertAlmostEqual(hp-self.e.hp,16*C.OPENING_DAMAGE)
        self.cut()
        self.assertNotEqual(self.e.state,'guard')

    def test_punishing_a_finished_attack_is_an_opening(self):
        self.e.state,self.e.timer,self.e.attack_recovery='recovery',99,True
        # Two cuts stay under the posture cap; a third would break the enemy instead.
        for _ in range(2):self.cut()
        self.assertEqual(self.e.state,'recovery')

    def test_duel_enemies_keep_their_own_patterns(self):
        self.e.duel='sentinel'
        for _ in range(3):self.cut()
        self.assertNotEqual(self.e.state,'guard')

    def test_breaker_stuns_a_guarding_enemy_instead_of_bouncing(self):
        self.p.augments.add('breaker')
        self.cut();self.cut();hp=self.e.hp
        self.cut()
        self.assertEqual(self.e.state,'stunned')
        self.assertLess(self.e.hp,hp)
        self.assertIsNone(self.g.attack_owner)

    def test_reprisal_counter_hits_harder_and_heals_on_a_kill(self):
        self.p.augments.add('reprisal');self.p.hp=50
        self.e.hp=20;self.e.riposte_open=True;self.e.state,self.e.timer='recovery',99
        self.cut()
        self.assertFalse(self.e.alive)
        self.assertEqual(self.p.hp,50+C.REPRISAL_HEAL)

    def test_potion_heals_a_fixed_amount(self):
        self.e.x+=900;self.e.state,self.e.timer='recovery',99
        self.p.hp=30;self.p.heals=1
        for _ in range(int(C.HEAL_TIME*120)+20):
            self.g.tick(1/120,Controls(heal=True) if self.p.action!='heal' else Controls())
        self.assertEqual(self.p.hp,30+C.HEAL_AMOUNT)
        self.assertEqual(self.p.heals,0)


if __name__=='__main__':
    unittest.main()
