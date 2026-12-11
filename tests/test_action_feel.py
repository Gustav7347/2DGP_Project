import unittest
from bladegame import config as C
from bladegame.core import Game,Controls,Enemy,Strike,Rect
from bladegame.render import Renderer


class ActionFeelTests(unittest.TestCase):
    def game(self):
        game=Game(5);game.start();game.enemies=[Enemy(99,'sword',1800,state='recovery',timer=99)]
        return game

    def test_short_and_long_holds_both_remain_one_cut(self):
        for held_frames,expected in ((12,[1]),(108,[1])):
            game=self.game()
            for i in range(200):
                game.tick(1/120,Controls(attack=i==0,attack_held=i<held_frames))
            self.assertEqual([e['combo'] for e in game.events if e['kind']=='attack'],expected)

    def test_attack_step_is_continuous_not_an_impact_teleport(self):
        game=self.game(); xs=[game.player.x]
        for i in range(60):
            game.tick(1/120,Controls(attack=i==0));xs.append(game.player.x)
        self.assertGreater(xs[-1],xs[0]+15)
        self.assertLess(max(b-a for a,b in zip(xs,xs[1:])),4)

    def test_hit_recoil_moves_over_time(self):
        game=self.game();enemy=Enemy(20,'sword',240,hp=500,max_hp=500,state='recovery',timer=10)
        game.enemies=[enemy];x=enemy.x
        game._resolve_strike(Strike(Rect(160,100,330,280),10))
        self.assertEqual(enemy.x,x)
        for i in range(40):game.tick(1/120)
        self.assertGreater(enemy.x,x+5)

    def test_echo_keeps_original_direction_after_player_turns(self):
        game=self.game();enemy=Enemy(20,'sword',240,hp=500,max_hp=500,state='recovery',timer=10)
        game.enemies=[enemy];game.player.facing=-1;game.player.combo_index=2
        strike=Strike(Rect(160,100,330,280),10,kind='echo')
        strike.facing=1;strike.combo_index=0
        x=enemy.x;game._resolve_strike(strike)
        for i in range(40):game.tick(1/120)
        self.assertGreater(enemy.x,x)

    def test_damage_flash_does_not_hide_committed_attack_pose(self):
        for state,pose in (('windup',2),('active',3)):
            with self.subTest(state=state):
                enemy=Enemy(20,'sword',240,state=state,hurt=.18)
                self.assertEqual(Renderer.enemy_pose(enemy),('sword',pose))

    def test_grounded_advance_and_attack_stop_before_the_opponent_body(self):
        for direction in (-1,1):
            with self.subTest(direction=direction):
                game=self.game();p=game.player;p.x=900;p.facing=direction
                enemy=Enemy(20,'spear',p.x+direction*90,hp=90,max_hp=90,state='stunned',timer=99)
                game.enemies=[enemy]
                for i in range(90):
                    game.tick(1/120,Controls(move=direction,attack=i==6))
                    self.assertGreaterEqual((enemy.x-p.x)*direction,63.99)
                self.assertLess(enemy.hp,90)

    def test_jump_clears_body_spacing_and_reverses_the_sides(self):
        game=self.game();p=game.player;p.x=900
        game.enemies=[Enemy(20,'spear',964,state='stunned',timer=99)]
        for i in range(120):game.tick(1/120,Controls(move=1,jump=i==0))
        self.assertTrue(p.grounded)
        self.assertGreater(p.x,1028)

    def test_flow_can_cross_a_nearby_enemy_but_needs_room_to_land(self):
        for at_wall in (False,True):
            with self.subTest(at_wall=at_wall):
                game=self.game();p=game.player
                target=game.stage['width']-45 if at_wall else 1000
                enemy=Enemy(20,'sword',target,hp=90,max_hp=90,state='stunned',timer=99)
                game.enemies=[enemy]
                p.x=target-80;p.augments={'flow'}
                p.opening_mark=(p.x,p.y,1,enemy.uid,8.)
                for i in range(32):game.tick(1/120,Controls(move=1,attack=i==0))
                self.assertEqual(p.x>target,not at_wall)
                self.assertEqual(p.facing,1 if at_wall else -1)
                self.assertLess(enemy.hp,90)

    def test_boss_rush_stops_on_the_same_side_and_can_still_hit(self):
        game=self.game();p=game.player
        p.x=1000;p.invulnerable=0
        boss=Enemy(20,'boss',1082,facing=-1,state='active',timer=.12,pattern='rush')
        game.enemies=[boss]
        for _ in range(15):game.tick(1/120)
        self.assertGreaterEqual(boss.x-p.x,76.)
        self.assertLess(p.hp,100.)

    def test_empty_cut_does_not_create_hit_stop(self):
        game=self.game()
        for i in range(65):game.tick(1/120,Controls(attack=i==0))
        self.assertEqual(game.hit_stop,0)
        self.assertFalse(any(e['kind']=='enemy_hit' for e in game.events))

    def test_hit_stop_preserves_single_edge_input(self):
        game=self.game();game.hit_stop=.05
        game.tick(1/120,Controls(parry=True))
        for _ in range(12): game.tick(1/120)
        self.assertEqual(game.player.action,'parry')
        self.assertFalse(game.pending.parry)

    def test_landing_pose_is_brief_and_does_not_delay_attack(self):
        game=self.game()
        game.tick(1/120,Controls(jump=True,move=1))
        for _ in range(120):
            game.tick(1/120,Controls(move=1))
            if game.player.grounded:break
        self.assertTrue(game.player.grounded)
        self.assertGreater(game.player.landing_left,0.)
        self.assertLess(game.player.landing_left,.1)
        game.tick(1/120,Controls(attack=True))
        self.assertEqual(game.player.action,'attack')
        for _ in range(12):game.tick(1/120)
        self.assertEqual(game.player.landing_left,0.)

    def test_thrust_whiff_retracts_before_returning_to_idle(self):
        for kind in ('spear','boss'):
            with self.subTest(kind=kind):
                game=self.game()
                enemy=Enemy(20,kind,900,state='active',timer=.01,pattern='thrust')
                active=Renderer.enemy_pose(enemy)
                game._update_enemy(enemy,.02)
                self.assertEqual(enemy.state,'recovery')
                self.assertEqual(Renderer.enemy_pose(enemy),active)
                game._update_enemy(enemy,.1)
                pullback=Renderer.enemy_pose(enemy)
                self.assertNotEqual(pullback,active)
                game._update_enemy(enemy,.15)
                self.assertNotEqual(Renderer.enemy_pose(enemy),pullback)

    def test_landing_cut_retains_the_plant_pose_without_delaying_the_hit(self):
        g=self.game()
        p=g.player;p.landing_left=.035;p.run_time=.04
        g.tick(1/120,Controls(attack=True))
        self.assertEqual(p.action,'attack')
        self.assertGreater(p.attack_landing_entry,0.)
        self.assertFalse(p.attack_from_run)
        for _ in range(32):g.tick(1/120)
        started=1/120
        impact=next(e['time'] for e in g.events if e['kind']=='attack')
        self.assertAlmostEqual(impact-started,C.ATTACKS[0]['impact'],delta=1/120+.001)

    def test_impact_stops_are_stronger(self):
        self.assertEqual([i['stop'] for i in C.IMPACTS],[.06,.066,.09])

    def test_hit_sets_and_decays_flash(self):
        game=self.game();enemy=Enemy(20,'sword',240,hp=500,max_hp=500,state='recovery',timer=10)
        game.enemies=[enemy];game._resolve_strike(Strike(Rect(160,100,330,280),10))
        self.assertAlmostEqual(enemy.hit_flash,C.HIT_FLASH)
        for _ in range(60):game.tick(1/120,Controls())
        self.assertEqual(enemy.hit_flash,0.)

    def test_flash_cleared_on_death(self):
        game=self.game();enemy=Enemy(20,'sword',240,hp=1,max_hp=44,state='recovery',timer=10)
        game.enemies=[enemy];game._resolve_strike(Strike(Rect(160,100,330,280),10))
        self.assertEqual(enemy.state,'dead')
        self.assertEqual(enemy.hit_flash,0.)

    def test_flash_runs_on_real_time_through_hit_stop(self):
        game=self.game();enemy=Enemy(20,'sword',240,hp=500,max_hp=500,state='recovery',timer=10)
        game.enemies=[enemy];game._resolve_strike(Strike(Rect(160,100,330,280),10))
        self.assertGreater(game.hit_stop,0.05)
        for _ in range(11):game.tick(1/120,Controls())   # ~92 ms of wall time, most of it frozen
        self.assertEqual(enemy.hit_flash,0.)

if __name__=='__main__':unittest.main()
