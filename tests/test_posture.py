import unittest
from bladegame.core import Game, Controls, Enemy, Strike
from bladegame.preferences import accepted_bindings, DEFAULT_BINDINGS
from bladegame import config as C


class PostureTests(unittest.TestCase):
    """Combat phase 1: posture breaks open an execution, parries come in two grades,
    and sword energy from parrying buys a wide finishing cut."""
    def setUp(self):
        self.g=Game(41);self.g.start();self.g.state='playing';self.p=self.g.player
        self.p.invulnerable=0;self.p.facing=1
        self.e=Enemy(91,'sword',self.p.x+85,hp=500,max_hp=500)
        self.g.enemies=[self.e];self.g.attack_owner=None

    def cut(self,damage=16.,combo=0):
        self.g._resolve_strike(Strike(self.e.bounds,damage,combo_index=combo,facing=1))

    def parry(self,late=False):
        self.e.state,self.e.timer='recovery',99
        self.p.parry_cooldown=0
        self.g.tick(1/120,Controls(parry=True))
        self.e.state='active'
        if late:self.p.action_time=(C.PERFECT_WINDOW+C.PARRY_WINDOW)/2
        self.g._enemy_strike(self.e)

    def test_hits_fill_posture(self):
        self.cut(combo=2)
        self.assertAlmostEqual(self.e.posture,C.POSTURE_HIT*C.ATTACKS[2]['damage'])

    def test_full_posture_breaks_and_the_next_cut_executes(self):
        self.e.posture=self.e.posture_cap-1
        self.cut()
        self.assertTrue(self.e.broken)
        self.assertEqual(self.e.state,'stunned')
        self.cut()
        self.assertFalse(self.e.alive)
        self.assertTrue(any(ev['kind']=='execute' for ev in self.g.events))
        self.assertEqual(self.p.ki,C.KI_EXECUTE)

    def test_boss_execution_is_a_large_fixed_hit(self):
        boss=Enemy(92,'boss',self.p.x+90,hp=420,max_hp=420)
        self.g.enemies=[boss];boss.broken=True;boss.state='stunned'
        self.g._resolve_strike(Strike(boss.bounds,16.,facing=1))
        self.assertAlmostEqual(boss.hp,420-C.EXECUTE_DAMAGE['boss'])
        self.assertFalse(boss.broken)

    def test_perfect_parry_opens_slows_and_pays_two_energy(self):
        self.parry()
        self.assertTrue(self.e.riposte_open)
        self.assertGreater(self.g.slow_left,0)
        self.assertEqual(self.p.ki,C.KI_PERFECT)
        self.assertAlmostEqual(self.e.posture,C.POSTURE_PERFECT)
        self.assertEqual(self.p.hp,C.MAX_HP)

    def test_late_parry_only_blocks(self):
        self.parry(late=True)
        self.assertEqual(self.p.hp,C.MAX_HP)
        self.assertFalse(self.e.riposte_open)
        self.assertEqual(self.g.slow_left,0)
        self.assertEqual(self.p.ki,C.KI_LATE)
        self.assertAlmostEqual(self.e.posture,C.POSTURE_LATE)
        self.assertAlmostEqual(self.p.posture,C.PLAYER_POSTURE_LATE)

    def test_posture_drains_after_a_pause(self):
        self.e.state,self.e.timer='recovery',99
        self.cut()
        start=self.e.posture
        for _ in range(int(C.POSTURE_DELAY*120)-6):self.g.tick(1/120)
        self.assertAlmostEqual(self.e.posture,start)
        for _ in range(60):self.g.tick(1/120)
        self.assertLess(self.e.posture,start)

    def test_heavy_hits_break_the_player_posture(self):
        self.e.state,self.e.timer='recovery',99
        self.g._hurt_player(C.PLAYER_POSTURE_MAX/C.PLAYER_POSTURE_HURT,enemy=self.e)
        self.assertEqual(self.p.action,'hurt')
        self.assertEqual(self.p.break_time,C.PLAYER_BREAK_TIME)
        for _ in range(int(C.HURT_TIME*120)+4):self.g.tick(1/120)
        self.assertEqual(self.p.action,'hurt')
        for _ in range(int(C.PLAYER_BREAK_TIME*120)):self.g.tick(1/120)
        self.assertEqual(self.p.action,'idle')

    def test_energy_buys_a_wide_finishing_cut(self):
        self.e.state,self.e.timer='recovery',99
        self.p.ki=C.KI_SKILL_COST
        self.g.tick(1/120,Controls(skill=True))
        self.assertEqual((self.p.action,self.p.combo_index,self.p.ki,self.p.attack_skill),('attack',2,0,'skill_cut'))
        for _ in range(120):
            self.g.tick(1/120)
            if self.p.attack_fired:break
        hit=next(ev for ev in self.g.events if ev['kind']=='enemy_hit')
        expected=C.BASE_DAMAGE*self.p.multiplier*C.ATTACKS[2]['damage']*C.SKILL_DAMAGE
        self.assertAlmostEqual(hit['damage'],round(expected,2))

    def test_no_energy_no_skill(self):
        self.p.ki=C.KI_SKILL_COST-1
        self.g.tick(1/120,Controls(skill=True))
        self.assertEqual(self.p.action,'idle')

    def test_old_settings_get_the_new_key(self):
        old={k:v for k,v in DEFAULT_BINDINGS.items() if k!='skill'}
        self.assertEqual(accepted_bindings(old)['skill'],DEFAULT_BINDINGS['skill'])
        custom={**old,'attack':DEFAULT_BINDINGS['skill']}
        self.assertEqual(accepted_bindings(custom),DEFAULT_BINDINGS)


if __name__=='__main__':
    unittest.main()
