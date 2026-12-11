import unittest
from unittest.mock import Mock, patch
from bladegame.core import Game, Controls, Enemy, Strike
from bladegame.interface import Interface, reward_sections, choice_detail, tag_line
from bladegame.presentation import GameUI, GLYPHS
from bladegame import config as C


class StyleSkillTests(unittest.TestCase):
    """Combat phase 2: each style adds one verb, skill cards swap the energy skill, tags pay set bonuses."""
    def setUp(self):
        self.g=Game(41);self.g.start();self.g.state='playing';self.p=self.g.player
        self.p.invulnerable=0;self.p.facing=1
        self.e=Enemy(91,'sword',self.p.x+85,hp=500,max_hp=500,state='recovery',timer=99)
        self.g.enemies=[self.e];self.g.attack_owner=None

    def cut(self,enemy=None):
        enemy=enemy or self.e
        self.g._resolve_strike(Strike(enemy.bounds,16.,facing=1))

    def test_blood_pays_missing_energy_with_health(self):
        self.p.style='blood';self.p.ki=1
        self.g.tick(1/120,Controls(skill=True))
        self.assertEqual(self.p.ki,0)
        self.assertEqual(self.p.hp,C.MAX_HP-2*C.BLOOD_KI_HP)
        self.assertEqual(self.p.attack_skill,'skill_cut')

    def test_other_styles_cannot_pay_with_health(self):
        self.p.style='moon';self.p.ki=1
        self.g.tick(1/120,Controls(skill=True))
        self.assertEqual((self.p.ki,self.p.action),(1,'idle'))

    def test_blood_execution_heals(self):
        self.p.style='blood';self.p.hp=50
        self.e.broken=True;self.e.state='stunned'
        self.cut()
        self.assertEqual(self.p.hp,50+C.BLOOD_EXECUTE_HEAL)

    def test_moon_widens_the_perfect_parry(self):
        self.assertAlmostEqual(self.p.perfect_window,C.PERFECT_WINDOW)
        self.p.style='moon'
        self.assertAlmostEqual(self.p.perfect_window,C.PERFECT_WINDOW+C.MOON_PERFECT_BONUS)

    def test_chain_hits_build_more_posture_and_breaks_spread(self):
        self.p.style='chain'
        self.cut()
        self.assertAlmostEqual(self.e.posture,C.POSTURE_HIT*C.CHAIN_POSTURE)
        other=Enemy(92,'spear',self.p.x+200,hp=500,max_hp=500,state='recovery',timer=99)
        self.g.enemies.append(other)
        self.e.posture=self.e.posture_cap-1
        self.cut()
        self.assertTrue(self.e.broken)
        self.assertAlmostEqual(other.posture,C.CHAIN_SPREAD)

    def test_choosing_a_skill_card_replaces_the_old_one(self):
        self.g.stage_index=1;self.g.state='reward'
        self.p.augments={'skill_spin','echo'}
        self.g.choices=['skill_mirror','bleed','insight']
        self.g.choose(0)
        self.assertEqual(self.p.augments,{'skill_mirror','echo'})
        self.assertEqual(self.p.skill,'skill_mirror')

    def test_spin_cuts_behind_as_well(self):
        self.p.augments.add('skill_spin');self.p.ki=3
        behind=Enemy(92,'sword',self.p.x-85,hp=500,max_hp=500,state='recovery',timer=99)
        self.g.enemies.append(behind)
        self.g.tick(1/120,Controls(skill=True))
        for _ in range(120):self.g.tick(1/120)
        self.assertLess(self.e.hp,500)
        self.assertLess(behind.hp,500)

    def test_mirror_turns_late_blocks_perfect(self):
        self.p.augments.add('skill_mirror');self.p.ki=2
        self.g.tick(1/120,Controls(skill=True))
        self.assertGreater(self.p.mirror_left,0)
        self.p.parry_cooldown=0
        self.g.tick(1/120,Controls(parry=True))
        self.p.action_time=C.PARRY_WINDOW-.01
        self.e.state='active'
        self.g._enemy_strike(self.e)
        self.assertTrue(self.e.riposte_open)

    def test_wake_adds_echoes_to_the_next_attacks(self):
        self.p.augments.add('skill_wake');self.p.ki=2
        self.g.tick(1/120,Controls(skill=True))
        self.assertEqual(self.p.wake_charges,C.WAKE_CHARGES)
        self.g.tick(1/120,Controls(attack=True))
        for _ in range(60):self.g.tick(1/120)
        self.assertEqual(self.p.wake_charges,C.WAKE_CHARGES-1)
        self.assertTrue(any(ev.get('impact')=='echo' for ev in self.g.events if ev['kind']=='enemy_hit'))

    def test_steady_raises_player_posture_limit(self):
        self.p.augments.add('steady')
        self.g._add_player_posture(C.PLAYER_POSTURE_MAX)
        self.assertNotEqual(self.p.action,'hurt')

    def test_every_augment_has_card_text_icon_and_tag_line(self):
        for key in C.AUGMENTS:
            with self.subTest(key=key):
                self.assertEqual(len(reward_sections(key,self.p)),3)
                self.assertIn(key,GLYPHS)
                if key not in ('vault','stomp'):self.assertTrue(choice_detail(key,self.p))
                tag_line(key,self.p)

    def test_reward_screen_draws_every_augment(self):
        keys=list(C.AUGMENTS)
        poses=('attack','attack2','attack3','parry','idle','jump')
        for start in range(0,len(keys),3):
            game=Game(104);game.start();game.stage_index=1;game.state='reward'
            game.choices=keys[start:start+3]
            skin=GameUI.__new__(GameUI)
            skin.r=Mock(ui=Interface(),gamepad_active=False)
            skin.r.hero_data={'animations':{pose:{'frames':[{'durationMs':40}]*6} for pose in poses}}
            skin.r.text_width.return_value=100
            for name in ('frame','icon','seal','block'):setattr(skin,name,Mock())
            skin.block.side_effect=lambda text,x,y,*args,**kwargs:y-26
            with patch('bladegame.presentation.rect'),patch('bladegame.presentation.p2.draw_rectangle'):
                skin.reward(game)


if __name__=='__main__':
    unittest.main()
