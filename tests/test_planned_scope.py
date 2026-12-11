import itertools, json, unittest
from pathlib import Path
from unittest.mock import patch
from bladegame import config as C
from bladegame.core import Game, Controls, Enemy, Rect, Strike
from bladegame.render import Renderer


# Scripted scenarios press buttons on fixed frames timed against the pre-2026-12-08 parry presentation
# (0.075 s freeze, no slow-down). The presentation is wall-time only; tests/test_parry_weight.py covers it.
OLD_PARRY_PRESENTATION=patch.multiple(C,PARRY_HIT_STOP=.075,PARRY_SLOW_TIME=0.)

class PlannedScopeTests(unittest.TestCase):
    def test_seal_autoplay_faces_the_attacker_and_does_not_retreat_into_a_flank(self):
        from bladegame import autoplay
        g=Game(3);g.start('chaos');g.choose(g.choices.index('seal'))
        p=g.player;p.x,p.facing=270,-1
        rear=Enemy(80,'spear',170)
        front=Enemy(81,'sword',380,state='windup',timer=.04)
        g.enemies=[rear,front];g.attack_owner=front.uid
        self.assertEqual((autoplay.control(g).parry,autoplay.control(g).move),(True,1))
        g._place_seal()
        self.assertFalse(autoplay.seal_control(g,Controls(),front))

    @OLD_PARRY_PRESENTATION
    def test_seal_prism_rewards_leading_a_real_spearman_into_the_mark(self):
        for retreat in (False,True):
            with self.subTest(retreat=retreat):
                game=Game(3);game.start('chaos')
                self.assertTrue(game.choose(game.choices.index('seal')))
                p=game.player;p.x,p.invulnerable=520,0.
                target=Enemy(91,'spear',639,hp=52.,max_hp=52.)
                game.enemies=[target]
                for f in range(204):
                    game.tick(1/60,Controls(parry=f==42,move=-1 if retreat and 57<=f<92 else 0))
                self.assertEqual(p.parries,1)
                self.assertFalse(any(e['kind']=='attack' for e in game.events))
                bursts=[e for e in game.events if e['kind']=='seal_burst']
                self.assertEqual(len(bursts),int(retreat))
                self.assertEqual(target.hp,52.-(C.SEAL_DAMAGE if retreat else 0.))

    def test_seal_upgrades_change_spacing_and_elevation_without_hitting_through_the_floor(self):
        for upgrade,enemy_x,enemy_y,burst in (('',568,C.GROUND+91,False),
                ('seal_high',568,C.GROUND+91,True),('seal_high',568,C.GROUND-40,False),
                ('seal_wide',616,C.GROUND,True),('',616,C.GROUND,False)):
            with self.subTest(upgrade=upgrade,x=enemy_x,y=enemy_y):
                g=Game(3);g.start();p=g.player;p.x=520;p.prism='seal';p.prism_upgrade=upgrade
                g._place_seal()
                p.x=390
                g.enemies=[Enemy(91,'spear',enemy_x,y=enemy_y)]
                g._advance_seals(1/60)
                self.assertEqual(bool(g.strikes),burst)
        g=Game(3);g.start();g.player.prism_upgrade='seal_pair'
        for x in (520,660,800):
            g.player.x=x
            g._place_seal()
        self.assertEqual([s.x for s in g.player.seals],[660,800])
        g._enter_stage(1)
        self.assertFalse(g.player.seals)

    def test_seal_leap_and_slash_change_how_the_player_can_open_and_fire(self):
        g=Game(3);g.start();g.enemies=[]
        p=g.player;p.x=520;p.prism='seal';p.prism_fusion='seal_leap'
        g._place_seal()
        for f in range(10):g.tick(1/60,Controls(jump=f==0))
        self.assertTrue(p.seals[0].armed)
        self.assertEqual(p.x,520)

        g=Game(3);g.start()
        p=g.player;p.x=520;p.prism='seal';p.prism_fusion='seal_slash'
        g._place_seal()
        p.x,p.facing=406,1
        enemy=Enemy(83,'spear',623,state='recovery',timer=5.,hp=52.,max_hp=52.)
        g.enemies=[enemy]
        for f in range(30):g.tick(1/60,Controls(attack=f==2))
        self.assertEqual(enemy.hp,52.-C.SEAL_DAMAGE)
        self.assertFalse(p.seals)
        self.assertTrue(any(e['kind']=='seal_burst' for e in g.events))

    def test_seal_delayed_fuse_can_cover_another_foe_but_the_first_can_escape(self):
        g=Game(3);g.start()
        p=g.player;p.x=520;p.prism='seal';p.prism_fusion='seal_delay'
        g._place_seal()
        p.x=390
        a=Enemy(80,'spear',565,state='recovery',timer=5.,hp=52.,max_hp=52.)
        b=Enemy(81,'spear',617,state='recovery',timer=5.,hp=52.,max_hp=52.)
        g.enemies=[a,b]
        g.tick(1/60)
        self.assertEqual((a.hp,b.hp),(52.,52.))
        self.assertIsNotNone(p.seals[0].fuse)
        a.x=687
        for _ in range(18):g.tick(1/60)
        self.assertEqual((a.hp,b.hp),(52.,52.-C.SEAL_DAMAGE-8.))
        self.assertFalse(p.seals)

    def test_retreat_lets_a_ground_parry_exit_the_followup_sweep(self):
        result=[]
        for owned in (False,True):
            g=Game(104);g.start('gauntlet_master');g.choose(1)
            g.gauntlet_round=2;g._enter_stage(C.FINAL_STAGE)
            p=g.player;p.x=490;p.invulnerable=0.;p.prism=''
            p.augments={'retreat'} if owned else set()
            boss,=g.living;boss.x=600;boss.phase=2;boss.transitioned=True
            for frame in range(95):
                g.tick(1/60,Controls(parry=frame==34,move=-1 if frame==48 else 0))
            self.assertEqual(p.parries,1)
            self.assertEqual(sum(e['kind']=='retreat' for e in g.events),int(owned))
            result.append((p.hp,p.x))
        self.assertGreater(result[1][0],result[0][0])
        self.assertLess(result[1][1],result[0][1]-75)

    def test_stomp_is_unspent_until_landing_and_only_hits_the_floor_level(self):
        g=Game(104);g.start()
        p=g.player;p.x=600;p.y=205;p.augments={'stomp'}
        left=Enemy(97,'sword',560,y=205,state='stunned',timer=20,perch=(550,710))
        right=Enemy(98,'sword',690,y=205,state='stunned',timer=20,perch=(550,710))
        higher=Enemy(99,'sword',600,y=265,state='stunned',timer=20)
        below=Enemy(100,'sword',605,state='stunned',timer=20)
        g.enemies=[left,right,higher,below]
        p.action='parry';p.parry_ready=True
        g._enemy_strike(right)
        self.assertTrue(p.stomp_ready)
        g.tick(.15,Controls(jump=True))
        self.assertTrue(p.stomp_ready)
        self.assertTrue(all(e.hp==44 for e in g.enemies))
        for _ in range(145):g.tick(1/120)
        self.assertEqual([e.hp for e in g.enemies],[32.,32.,44.,44.])
        self.assertFalse(p.stomp_ready)
        self.assertEqual(sum(e['kind']=='stomp' for e in g.events),1)

    def test_bilateral_cut_hits_both_sides_once_after_a_parry(self):
        g=Game(21);g.start();p=g.player;p.x=630;p.invulnerable=0
        p.augments={'backcut'};p.action='parry';p.parry_ready=True
        front=Enemy(11,'sword',p.x+95,state='active',facing=-1)
        rear=Enemy(12,'sword',p.x-90,state='recovery',timer=9,facing=1)
        g.enemies=[front,rear]
        g._enemy_strike(front)
        self.assertEqual(p.parries,1)
        g._begin_attack();g._update_player(C.ATTACKS[0]['impact'],Controls())
        self.assertLess(front.hp,44)
        after,=g.strikes
        self.assertTrue(after.rect.overlaps(rear.bounds))
        self.assertFalse(after.rect.overlaps(front.bounds))
        g.strikes.clear();g._resolve_strike(after)
        self.assertLess(rear.hp,44)
        g._begin_attack();g._update_player(C.ATTACKS[0]['impact'],Controls())
        self.assertFalse(g.strikes)

    def test_parry_boosts_first_jump_without_becoming_a_double_jump(self):
        g=Game(21);g.start();p=g.player;p.x=630
        p.augments={'vault'};p.action='parry';p.parry_ready=True
        enemy=Enemy(11,'sword',p.x+95,state='active',facing=-1)
        g.enemies=[enemy];g._enemy_strike(enemy)
        g._update_player(1/120,Controls(jump=True))
        self.assertGreater(p.vy,C.JUMP_SPEED)
        first=p.vy
        g._update_player(1/120,Controls(jump=True))
        self.assertLess(p.vy,first)
        p.y=C.GROUND;p.vy=0;p.grounded=True
        g._update_player(1/120,Controls(jump=True))
        self.assertLess(p.vy,C.JUMP_SPEED)

    def test_all_45_style_augment_combinations_resolve_hit_and_parry(self):
        for style in C.STYLES:
            for augments in itertools.combinations(C.AUGMENTS,2):
                with self.subTest(style=style,augments=augments):
                    g=Game(2); g.start(); p=g.player
                    p.style=style; p.augments=set(augments); p.hp=50; p.invulnerable=0
                    e=Enemy(7,'sword',p.x+85,hp=500,max_hp=500,state='active')
                    g.enemies=[e]
                    g._resolve_strike(Strike(Rect(p.x,100,p.x+170,300),16))
                    hp=e.hp
                    self.assertEqual(p.stacks,1)
                    p.action='parry'; p.action_time=.1; p.parry_ready=True
                    g._enemy_strike(e)
                    self.assertEqual(p.parries,1)
                    expected=50-(C.ENEMIES['sword']['damage'] if 'counter' in augments else 0)+(C.MOON_HEAL if style=='moon' else 0)
                    self.assertAlmostEqual(p.hp,expected)
                    if style=='moon': self.assertEqual(e.state,'stunned')
                    if 'insight' in augments: self.assertTrue(p.insight)
                    if 'bleed' in augments: self.assertEqual(e.bleed_left,0)
                    if 'bleed' in augments:self.assertLess(e.hp,hp)
                    if 'counter' in augments:
                        self.assertTrue(p.counter_ready)
                        g._begin_attack()
                        self.assertTrue(p.attack_counter)
                        self.assertFalse(p.counter_ready)
                    self.assertGreater(p.hp,0)

    def test_movement_and_jump_are_stable_across_frame_rates(self):
        positions=[]
        for fps in (10,20,30,60,144):
            g=Game(7);g.start();g.enemies=[]
            for i in range(fps//2): g.tick(1/fps,Controls(move=1,jump=i==0))
            positions.append((g.player.x,g.player.y))
        self.assertLess(max(x for x,y in positions)-min(x for x,y in positions),.01)
        self.assertLess(max(y for x,y in positions)-min(y for x,y in positions),2.)

    def test_boss_patterns_and_stun_have_distinct_drawable_poses(self):
        data=json.loads((Path(__file__).resolve().parents[1]/'assets/enemies/animations.json').read_text('utf-8'))
        boss=Enemy(8,'boss',700,hp=200,max_hp=420,phase=2,transitioned=True)
        poses={}
        for pattern,state in [('slash','windup'),('slash','active'),('thrust','windup'),('thrust','active'),('slash','stunned')]:
            boss.pattern=pattern;boss.state=state
            asset,frame=Renderer.enemy_pose(boss)
            self.assertLess(frame,len(data[asset]['frames']))
            poses[(pattern,state)]=(asset,frame)
        self.assertEqual(len(set(poses.values())),5)

    def test_boss_rush_loads_low_and_advances_during_the_cut(self):
        g=Game(21);g.start();g.route='lower';g._enter_stage(C.FINAL_STAGE)
        boss=g.living[0]
        boss.phase=2;boss.pattern='slash'
        g._windup(boss)
        slash_pose=Renderer.enemy_pose(boss)
        boss.pattern='rush'
        g._windup(boss)
        self.assertNotEqual(Renderer.enemy_pose(boss),slash_pose)
        old_x=boss.x
        boss.timer=.001
        g._update_enemy(boss,1/120)
        self.assertLess(boss.x,old_x)
        self.assertEqual(boss.reach,C.BOSS_RUSH_REACH)

    def test_boss_rush_and_second_thrust_have_their_own_registered_poses(self):
        path=Path(__file__).resolve().parents[1]/'assets/enemies/animations.json'
        atlas=json.loads(path.read_text('utf-8'))
        boss=Enemy(8,'boss',700,hp=200,max_hp=420,phase=2,transitioned=True)
        poses=[]
        for pattern,state,index,elapsed in (
                ('slash','active',0,.07),('thrust','windup',0,.1),
                ('rush','windup',0,.1),('rush','active',0,.07),
                ('rush','recovery',0,.10),('double_thrust','windup',1,.1)):
            boss.pattern,boss.state,boss.combo_index,boss.elapsed=pattern,state,index,elapsed
            boss.attack_recovery=state=='recovery'
            asset,frame=Renderer.enemy_pose(boss)
            self.assertLess(frame,len(atlas[asset]['frames']))
            poses.append((asset,frame))
        self.assertEqual(len(set(poses)),6)
        self.assertTrue(all(asset=='boss-attack-links' for asset,_ in poses[2:]))
        boss.pattern='rush';boss.state='recovery';boss.elapsed=.02;boss.attack_recovery=True
        self.assertEqual(Renderer.enemy_pose(boss),poses[3])
        sheet=atlas[poses[3][0]]
        strike,brake=(sheet['frames'][i] for _,i in poses[3:5])
        scale=182/sheet['referenceBodyHeight']
        self.assertAlmostEqual((strike['tip'][0]-strike['anchor'][0])*scale,C.BOSS_RUSH_REACH,delta=1)
        self.assertEqual(strike['frontFoot']-strike['anchor'][0],brake['frontFoot']-brake['anchor'][0])

    def test_boss_phase_two_opens_with_the_route_move_regardless_of_phase_one_count(self):
        for route,opening in (('lower','rush'),('upper','return_thrust')):
            for previous_attacks in (1,2,5):
                with self.subTest(route=route,previous_attacks=previous_attacks):
                    g=Game(21);g.start();g.route=route;g._enter_stage(C.FINAL_STAGE)
                    boss=g.living[0];boss.pattern_count=previous_attacks
                    g.player.x=boss.x-132
                    g._hit_enemy(boss,boss.max_hp*.52)
                    self.assertEqual((boss.state,boss.phase),('transition',2))
                    for _ in range(280):
                        g.tick(1/120)
                        if boss.state=='windup':break
                    self.assertEqual((boss.state,boss.pattern),('windup',opening))

    def test_sentinel_uses_distinct_poses_for_slash_rush_and_guard(self):
        guard=Enemy(91,'sword',640,duel='sentinel',state='windup')
        guard.pattern='combo'
        slash=Renderer.enemy_pose(guard)
        guard.pattern='rush'
        rush=Renderer.enemy_pose(guard)
        guard.state='guard'
        block=Renderer.enemy_pose(guard)
        self.assertEqual({slash,rush,block},{('sentinel',2),('sentinel',8),('sentinel',6)})
        guard.state='approach';guard.moving=True
        self.assertEqual(Renderer.enemy_pose(guard),('sentinel-gait',0))

    def test_sentinel_followup_uses_a_rising_cut_and_its_own_recovery(self):
        g=Game(29);g.start()
        guard=Enemy(91,'sword',640,duel='sentinel',state='windup',
                    pattern='combo',combo_index=1,timer=.01)
        self.assertEqual(Renderer.enemy_pose(guard),('sentinel-followup',0))
        g._update_enemy(guard,.02)
        self.assertEqual(Renderer.enemy_pose(guard),('sentinel-followup',1))
        self.assertTrue(next(fx for fx in g.effects if fx['kind']=='enemy_slash')['rising'])
        g._update_enemy(guard,.2)
        g._update_enemy(guard,.09)
        self.assertEqual(Renderer.enemy_pose(guard),('sentinel-followup',2))

    def test_sentinel_rising_cut_reaches_a_jump_the_first_cut_misses(self):
        g=Game(29);g.start()
        guard=Enemy(91,'sword',640,duel='sentinel',pattern='combo',facing=-1)
        p=g.player;p.x=550;p.y=C.GROUND+140;p.grounded=False;p.invulnerable=0
        g._enemy_strike(guard)
        self.assertEqual(p.hp,100)
        guard.combo_index=1
        g._enemy_strike(guard)
        self.assertEqual(p.hp,100-C.ENEMIES['sword']['damage'])

    def test_configured_windup_and_healing_reach_gameplay(self):
        g=Game(3);g.start();p=g.player
        boss=Enemy(7,'boss',p.x+90,hp=420,max_hp=420,phase=2)
        g.enemies=[boss]
        with patch.object(C,'BOSS_FOLLOWUP_WINDUP',.8),patch.object(C,'BOSS_PHASE2_WINDUP',.5):
            g._windup(boss,True)
        self.assertAlmostEqual(boss.timer,.4)
        self.assertAlmostEqual(boss.windup_total,.4)
        p.hp=50;p.style='moon';p.action='parry';p.action_time=.1;p.parry_ready=True
        with patch.object(C,'MOON_HEAL',14): g._enemy_strike(boss)
        self.assertEqual(p.hp,64)

    def test_boss_guard_riposte_can_be_parried_or_escaped(self):
        for response in ('wait','parry','retreat'):
            with self.subTest(response=response):
                g=Game(41);g.start();g._enter_stage(C.FINAL_STAGE)
                p=g.player;p.x=565;p.invulnerable=0
                boss=Enemy(91,'boss',677,hp=200,max_hp=420,state='guard',timer=.65,
                           phase=2,transitioned=True,pattern='guard')
                g.enemies=[boss];g.attack_owner=boss.uid
                for frame in range(70):
                    g.tick(1/60,Controls(attack=frame in (6,33),
                           parry=response=='parry' and frame==49,
                           move=-1 if response=='retreat' and frame>=22 else 0))
                self.assertEqual(boss.hp,200)
                self.assertTrue(any(e.get('pattern')=='riposte' for e in g.events))
                self.assertEqual(p.parries,int(response=='parry'))
                # The riposte after a turned-back strike lands harder (RIPOSTE_DAMAGE).
                self.assertAlmostEqual(p.hp,100-C.ENEMIES['boss']['damage']*C.RIPOSTE_DAMAGE if response=='wait' else 100)

    def test_click_after_a_successful_parry_commits_the_followup(self):
        g=Game(41);g.start();g._enter_stage(C.FINAL_STAGE)
        p=g.player;p.x=565;p.invulnerable=0
        boss=Enemy(91,'boss',677,hp=200,max_hp=420,state='guard',timer=.65,
                   phase=2,transitioned=True,pattern='guard')
        g.enemies=[boss];g.attack_owner=boss.uid
        for frame in range(108):
            g.tick(1/60,Controls(attack=frame in (6,65),parry=frame==49))
        self.assertEqual(p.parries,1)
        self.assertLess(boss.hp,200)

    def test_prism_variants_change_where_damage_lands(self):
        g=Game(47);g.start();g.enemies=[]
        p=g.player;p.x=500
        p.prism='wave';p.prism_upgrade='return';p.prism_marks=[(p.x,p.y,1)]
        g._prism_attack(20)
        wave=g.waves_in_flight[0]
        target=Enemy(14,'sword',652,hp=100,max_hp=100)
        g.enemies=[target]
        for _ in range(34):
            g._advance_prism_waves(1/120)
        self.assertEqual(target.hp,83)
        self.assertEqual(wave['facing'],-1)
        outward_end=wave['x']
        for _ in range(26):
            g._advance_prism_waves(1/120)
        self.assertLess(wave['x'],outward_end)
        self.assertEqual(target.hp,66)

        g.strikes.clear()
        p.prism='rain';p.prism_upgrade='trace';p.prism_marks=[(320,180,-1),(420,274,1)]
        g._prism_attack(20)
        self.assertEqual([(s.rect.left+27,s.rect.bottom) for s in g.strikes],[(268,180),(472,274)])
        self.assertFalse(p.prism_marks)

        g.strikes.clear()
        p.prism='shades';p.prism_upgrade='advance';p.prism_marks=[(380,180,-1),(440,274,1)]
        g._prism_attack(20)
        self.assertEqual([(s.rect.left,s.rect.right,s.rect.bottom) for s in g.strikes],
                         [(135,290,180),(530,685,274)])
        self.assertFalse(p.prism_marks)

    def test_fusions_change_inputs_or_areas_instead_of_base_damage(self):
        g=Game(17);g.start();p=g.player;p.x=500;g.enemies=[]
        p.prism='wave';p.prism_fusion='wave_crosswind';p.prism_marks=[(500,p.y,1)]
        g._prism_attack(20)
        self.assertEqual([w['facing'] for w in g.waves_in_flight],[1,-1])
        p.prism_fusion='wave_rhythm';p.prism_marks=[(500,p.y,1)]*2
        g._prism_attack(20)
        self.assertEqual(len(p.prism_marks),1)
        g._prism_attack(20)
        self.assertTrue(all(w['large'] for w in g.waves_in_flight[-2:]))
        self.assertFalse(p.prism_marks)

        p.prism='rain';p.prism_fusion='rain_hold';p.prism_marks=[(450,p.y,1)]*3
        g._prism_attack(20)
        self.assertEqual((len(g.strikes),len(p.prism_marks)),(1,2))
        p.grounded=False
        g._prism_attack(20)
        self.assertEqual((len(g.strikes),len(p.prism_marks)),(3,0))
        p.prism_fusion='rain_landing';p.prism_marks=[(450,p.y,1)]
        p.y=C.GROUND+1;p.vy=-200
        g._update_player(1/60,Controls())
        self.assertEqual(len(g.strikes),4)
        self.assertEqual((g.strikes[-1].rect.left+27,g.strikes[-1].rect.bottom),(500,C.GROUND))
        self.assertFalse(p.prism_marks)

        p.prism='shades';p.prism_fusion='shade_trail';p.prism_marks=[(500,p.y,1)]
        g.strikes.clear();g._prism_attack(20,move=1)
        self.assertEqual([s.facing for s in g.strikes],[1,-1])
        p.prism_fusion='shade_watch';p.prism_upgrade='four';p.prism_marks=[(500,p.y,1)]*4
        enemy=Enemy(18,'sword',580,facing=-1,state='active')
        p.parry_ready=True;p.action='parry';p.action_time=.05
        g.enemies=[enemy];g.strikes.clear();g._enemy_strike(enemy)
        self.assertEqual(len(p.prism_marks),4)
        self.assertEqual(len(g.strikes),1)
        g._enemy_strike(enemy)
        self.assertEqual(len(g.strikes),1)

    def test_new_fusions_change_the_way_a_charge_is_spent(self):
        g=Game(17);g.start();p=g.player;p.x=500;g.enemies=[]
        p.prism='wave';p.prism_fusion='wave_dive';p.grounded=False;p.y=C.GROUND+100
        p.prism_marks=[(500,C.GROUND,1)]
        g._prism_attack(20)
        wave,=g.waves_in_flight
        g._advance_prism_waves(.1)
        self.assertLess(wave['y'],p.y+86)
        self.assertFalse(p.prism_marks)

        p.prism='rain';p.prism_fusion='rain_retreat';p.grounded=True;p.y=C.GROUND
        p.action='parry';p.parry_ready=True;p.parry_feedback=.15;p.parry_rewarded=True
        enemy=Enemy(18,'sword',610,facing=-1)
        g.enemies=[enemy];p.parried_targets={enemy.uid}
        p.prism_marks=[(500,p.y,1)]*2
        for _ in range(2):g._update_player(1/60,Controls(move=-1))
        strike,=g.strikes
        self.assertEqual((strike.rect.left+27,len(p.prism_marks)),(610,1))

        p.prism='shades';p.prism_fusion='shade_relay';p.prism_marks=[(500,p.y,1)]
        g.strikes.clear()
        for p.combo_index in (0,1):
            g._prism_attack(20)
            self.assertEqual(len(p.prism_marks),1)
            self.assertFalse(g.strikes)
        p.combo_index=2;g._prism_attack(20)
        self.assertEqual([strike.delay for strike in g.strikes],[.04,.22])
        self.assertFalse(p.prism_marks)

    def test_gatekeeper_reward_survives_checkpoint_and_changes_the_counter(self):
        for key,index,airborne in (('rip_wave',0,False),('fall_edge',0,True),('final_cut',2,False)):
            with self.subTest(form=key):
                g=Game(53);g.start();g.player.style='moon';g.route='lower'
                g._enter_stage(C.FINAL_STAGE-1)
                g.wave_index=len(g.stage['waves'])-1
                g.enemies=[]
                g._check_progress(1.)
                g.choices=[*g.choices[:2],key]
                self.assertTrue(g.choose(2))
                self.assertEqual(g.stage_index,C.FINAL_STAGE)
                restored=Game(4)
                self.assertTrue(restored.resume_checkpoint(g.checkpoint()))
                self.assertEqual(restored.player.form,key)
                self.assertFalse(restored.player.form_ready)
                p=g.player;p.x=420;p.form_ready=True
                g.enemies=[]
                if airborne:
                    p.grounded=False;p.y=C.GROUND+120
                g._begin_attack(index)
                g._update_player(C.ATTACKS[index]['impact'],Controls())
                self.assertFalse(p.form_ready)
                self.assertTrue(any(e.get('form')==key for e in g.events))

    def test_high_air_slash_leaves_grounded_damage_to_falling_blade(self):
        g=Game(53);g.start();g._enter_stage(C.FINAL_STAGE)
        p=g.player;p.x=540;p.y=C.GROUND+130;p.grounded=False
        p.form='fall_edge';p.form_ready=True
        boss=Enemy(91,'boss',650,state='recovery',timer=9,hp=500,max_hp=500)
        g.enemies=[boss]
        g._begin_attack()
        p.action_time=C.ATTACKS[0]['impact']-1/120
        g._update_player(1/120,Controls())
        self.assertEqual(boss.hp,500)
        self.assertEqual(g.strikes,[])
        self.assertIsNotNone(p.fall_edge_impact)
        for _ in range(120):
            g.tick(1/120)
            if p.grounded:break
            self.assertEqual(boss.hp,500)
        self.assertTrue(p.grounded)
        self.assertIsNone(p.fall_edge_impact)
        self.assertAlmostEqual(boss.hp,500-C.BASE_DAMAGE*C.FALL_EDGE_DAMAGE)
        landed=next(e for e in g.events if e['kind']=='landed')
        hit=next(e for e in g.events if e.get('impact')=='fall_edge')
        self.assertEqual(landed['time'],hit['time'])

    def test_ground_form_wave_and_prism_wave_take_separate_paths(self):
        g=Game(53);g.start();g.enemies=[]
        p=g.player;p.x=400;p.form='rip_wave';p.form_ready=True;p.prism='wave'
        p.prism_marks=[(p.x,p.y,1)]
        g._begin_attack()
        g._update_player(C.ATTACKS[0]['impact'],Controls())
        normal,formed=g.waves_in_flight
        self.assertLess(formed['y'],normal['y']-15)
        g._advance_prism_waves(.12)
        self.assertGreater(formed['x'],normal['x']+20)

    def test_air_form_locks_the_foe_below_the_blade_and_drives_down(self):
        for facing in (-1,1):
            with self.subTest(facing=facing):
                g=Game(53);g.start();g._enter_stage(C.FINAL_STAGE)
                p=g.player;p.x=540;p.y=C.GROUND+130;p.facing=facing
                p.grounded=False;p.vy=140.;p.form='fall_edge';p.form_ready=True
                boss=Enemy(91,'boss',540+180*facing,state='recovery',timer=9,hp=500,max_hp=500)
                g.enemies=[boss]
                g._begin_attack()
                p.action_time=C.ATTACKS[0]['impact']-1/120
                g._update_player(1/120,Controls())
                pending=p.fall_edge_impact
                self.assertEqual((pending.rect.left+pending.rect.right)/2,boss.x)
                self.assertTrue(pending.rect.overlaps(boss.bounds))
                self.assertLess(p.y,C.GROUND+130)
                self.assertEqual(boss.hp,500)

    def test_falling_form_marker_is_cleared_if_the_player_dies_in_midair(self):
        g=Game(53);g.start();g._enter_stage(C.FINAL_STAGE)
        p=g.player
        p.form='fall_edge';p.form_ready=True
        p.grounded=False;p.y=C.GROUND+120
        g._release_form(C.BASE_DAMAGE,False,C.ATTACKS[0]['reach'])
        self.assertIsNotNone(p.fall_edge_impact)
        g._hurt_player(C.MAX_HP,ignore_invulnerability=True)
        self.assertEqual(g.state,'dead')
        self.assertIsNone(p.fall_edge_impact)
        self.assertFalse(g.strikes)


if __name__=='__main__': unittest.main()
