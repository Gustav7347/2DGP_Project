import json, tempfile, unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from bladegame.core import Game,Controls,Enemy
from bladegame.interface import Interface,choice_detail
from bladegame.preferences import Preferences,RunCheckpoint,DEFAULTS,DEFAULT_BINDINGS
from bladegame import autoplay,config as C


# Scripted scenarios press buttons on fixed frames timed against the pre-2026-12-08 parry presentation
# (0.075 s freeze, no slow-down). The presentation is wall-time only; tests/test_parry_weight.py covers it.
OLD_PARRY_PRESENTATION=patch.multiple(C,PARRY_HIT_STOP=.075,PARRY_SLOW_TIME=0.)

class ProductFlowTests(unittest.TestCase):
    def test_opening_mixed_pair_rewards_parrying_the_braced_lead(self):
        def play(parry):
            game = Game(104)
            game.start()
            game.wave_index = 1
            game.enemies = []
            game._spawn_wave()
            lead, = game.living
            self.assertEqual((lead.kind, lead.duel, lead.hp), ('spear', 'trial_spear', 56.))
            game.player.x = lead.x - 112
            game.player.invulnerable = 0
            game.player.heals = 0
            game.camera = game.player.x - 500
            for _ in range(600):
                controls = autoplay.control(game)
                if not parry:
                    controls.parry = False
                    nearest = min(game.living, key=lambda enemy: abs(enemy.x - game.player.x))
                    distance = nearest.x - game.player.x
                    controls.attack = abs(distance) < 155 and distance * game.player.facing >= 0
                game.tick(1 / 60, controls)
                if not game.living:
                    break
            self.assertFalse(game.living)
            self.assertEqual(game.player.parries>0, parry)
            return game.time, game.player.hp

        attack_time, attack_hp = play(False)
        parry_time, parry_hp = play(True)
        self.assertLess(parry_time, attack_time)
        self.assertGreater(parry_hp, attack_hp)

    def test_title_keeps_main_actions_visible_and_groups_optional_modes(self):
        game=Game(104);ui=Interface()
        ui.checkpoint={'stage':1}
        ui.boss_practice_unlocked=ui.gauntlet_unlocked=True
        ui.gauntlet_best_ms=1000
        self.assertEqual([button[0] for button in ui.buttons(game)],[
            'continue_run','start','modes','settings','quit'])
        ui.activate(game,None,2)
        self.assertEqual([button[0] for button in ui.buttons(game)],[
            'chaos','practice','boss_practice','gauntlet','gauntlet_master','back'])
        ui.back(game)
        self.assertEqual(ui.buttons(game)[ui.focus][0],'modes')

    def test_help_from_modes_returns_to_the_same_mode(self):
        game=Game(104);ui=Interface()
        ui.activate(game,None,1)
        ui.focus=1
        ui.open_help(game);ui.back(game)
        self.assertEqual((ui.page,ui.buttons(game)[ui.focus][0]),('modes','practice'))

    def test_dojo_visit_unlocks_three_phase_two_drills_without_a_campaign_win(self):
        g=Game(104);g.start();ui=Interface()
        self.assertFalse(any(action=='boss_practice' for action,*_ in ui.buttons(g)))
        g.route='upper';g._enter_stage(C.FINAL_STAGE)
        ui.record_boss_visit(g)
        stored=ui.records()
        self.assertFalse(stored['gauntlet_unlocked'])
        restored=Interface();restored.load_records(stored)
        g.state='title'
        restored.activate(g,None,1)
        button=next(i for i,button in enumerate(restored.buttons(g)) if button[0]=='boss_practice')
        restored.activate(g,SimpleNamespace(muted=True),button)
        choices=tuple(g.choices)
        self.assertEqual(len(choices),3)
        for route,choice in zip(C.ROUTES,choices):
            g.start('boss_practice');self.assertTrue(g.choose(g.choices.index(choice)))
            boss,=g.living
            self.assertEqual((g.mode,g.route,g.stage_index,boss.phase),('boss_practice',route,C.FINAL_STAGE,2))
            self.assertEqual(boss.hp,boss.max_hp*C.BOSS_PHASE_THRESHOLD)
            g.tick(1/60)
            self.assertEqual(boss.pattern,C.DOJO_PATTERNS[route][2][0])

    def test_boss_rematch_from_death_repeats_the_phase_and_player_build(self):
        g=Game(3);g.start('chaos');g.route='water'
        p=g.player;p.style='chain';p.augments={'retreat','insight'};p.form='rip_wave'
        p.prism,p.prism_upgrade,p.prism_fusion='seal','seal_high','seal_delay'
        g._enter_stage(C.FINAL_STAGE)
        boss,=g.living;boss.phase=2
        g._hurt_player(999.,ignore_invulnerability=True,enemy=boss)
        self.assertFalse(g.result_visible)
        ui=Interface()
        g.player.action_time=C.DEATH_RESULT+.1
        index=next(i for i,b in enumerate(ui.buttons(g)) if b[0]=='boss_rematch')
        ui.activate(g,SimpleNamespace(muted=True),index)
        replay,=g.living
        self.assertEqual((g.state,g.route,replay.phase,g.player.hp,g.player.heals),
                         ('playing','water',2,C.MAX_HP,0))
        self.assertEqual((g.player.style,g.player.augments,g.player.form,g.player.prism,
                          g.player.prism_upgrade,g.player.prism_fusion),
                         ('chain',{'retreat','insight'},'rip_wave','seal','seal_high','seal_delay'))
        g._hit_enemy(replay,999.)
        for _ in range(60):g.tick(1/60)
        self.assertFalse(g.result_visible)
        self.assertFalse(any(e['kind']=='run_cleared' for e in g.milestones))
        self.assertEqual(g.living[0].phase,2)

    def test_boss_drill_prompts_a_counter_only_after_the_last_thrust(self):
        g=Game(3);g.start('boss_practice')
        g.choose(g.choices.index('practice_boss_upper'))
        boss,=g.living
        feedback=[]
        for _ in range(140):
            before=g.player.parries
            g.tick(1/60,Controls(parry=boss.state=='windup' and boss.timer<.09))
            if g.player.parries>before:
                feedback.append((g.practice_feedback,g.practice_counter_target))
                if len(feedback)==2:break
        self.assertEqual(feedback,[('연계 남음 · 다음 공격을 읽어라',None),('패링 성공 · 지금 좌클릭',boss.uid)])
        g.toggle_pause();g.restart()
        self.assertEqual((g.state,g.player.parry_cooldown,g.living[0].phase),('playing',0.,2))

    def test_boss_drill_counts_evading_the_final_sweep_as_an_opening(self):
        g=Game(3);g.start('boss_practice')
        g.choose(g.choices.index('practice_boss_water'))
        boss,=g.living
        for _ in range(130):
            ready=boss.state=='windup' and boss.combo_index==0 and boss.timer<.09
            jump=boss.state=='windup' and boss.combo_index==1 and boss.timer<.17
            g.tick(1/60,Controls(parry=ready,jump=jump))
            if g.practice_counter_target is not None:break
        self.assertEqual((g.player.hp,g.player.parries),(C.MAX_HP,1))
        self.assertEqual(g.practice_feedback,'연계를 피했다 · 내려오며 좌클릭')
        self.assertEqual(g.practice_counter_target,boss.uid)

    def test_campaign_epilogue_keeps_clear_record_and_clock_while_waiting(self):
        for mode in ('normal','chaos'):
            with self.subTest(mode=mode):
                g=Game(7);g.start(mode);g._enter_stage(C.FINAL_STAGE)
                g.time=41.25
                g._hit_enemy(g.enemies[0],9999)
                g._check_progress(C.CLEAR_WAIT)
                ui=Interface();ui.record_result(g)
                self.assertEqual((g.state,g.result_visible),('clear',False))
                self.assertTrue(ui.gauntlet_unlocked)
                self.assertEqual([action for action,*_ in ui.buttons(g)],['ending_result'])
                g.tick(1/60,Controls(move=1,attack=True,parry=True))
                self.assertEqual(g.time,41.25)
                for _ in range(300):g.tick(1/60)
                self.assertTrue(g.result_visible)
                self.assertEqual(g.time,41.25)
                self.assertEqual(sum(e['kind']=='run_cleared' for e in g.milestones),1)

    def test_epilogue_can_skip_to_result_and_gauntlet_has_no_epilogue(self):
        g=Game(7);g.start();g._enter_stage(C.FINAL_STAGE)
        g._hit_enemy(g.enemies[0],9999);g._check_progress(C.CLEAR_WAIT)
        ui=Interface()
        self.assertFalse(g.result_visible)
        ui.activate(g,None)
        self.assertEqual((g.state,g.result_visible),('clear',True))
        g.start('gauntlet')
        g.gauntlet_round=len(C.GAUNTLET_ARENAS)-1;g._enter_stage(C.FINAL_STAGE)
        g._hit_enemy(g.enemies[0],9999);g._check_progress(C.CLEAR_WAIT)
        self.assertEqual((g.state,g.result_visible),('clear',True))

    def game(self):
        g=Game(3);g.start();g.enemies=[Enemy(99,'sword',2000,state='stunned',timer=99)]
        return g

    def test_retry_only_accepts_input_once_result_is_visible(self):
        g=self.game();g._hurt_player(999,ignore_invulnerability=True)
        ui=Interface()
        self.assertEqual(ui.button_at(g,640,230),-1)
        ui.activate(g,None)
        self.assertEqual(g.state,'dead')
        for _ in range(60):g.tick(1/60)
        self.assertEqual(ui.button_at(g,640,230),0)
        ui.activate(g,None)
        self.assertEqual((g.state,g.stage_index,g.player.hp),('playing',0,C.MAX_HP))

    def test_airborne_death_falls_to_the_platform_before_showing_retry(self):
        g=self.game();g.route='lower';g._enter_stage(C.FINAL_STAGE-1)
        g.enemies=[Enemy(77,'sword',1460,facing=-1,state='active',timer=.1)]
        p=g.player
        p.x,p.y,p.vy,p.grounded=1350,285,180,False
        g._hurt_player(999,ignore_invulnerability=True,enemy=g.enemies[0],direction=-1)
        for _ in range(29):g.tick(1/60,Controls(move=1,jump=True,attack=True,parry=True))
        self.assertTrue(p.grounded)
        self.assertEqual(p.y,185)
        self.assertFalse(g.result_visible)
        for _ in range(60):g.tick(1/60)
        self.assertEqual(sum(e['kind']=='death_settled' for e in g.events),1)
        self.assertEqual(g.enemies[0].state,'approach')
        self.assertTrue(g.result_visible)

    def test_jump_pressed_just_before_landing_is_not_lost(self):
        g=self.game();p=g.player;p.y=C.GROUND+1;p.grounded=False;p.vy=-100
        g.tick(1/120,Controls(jump=True))
        for _ in range(4):g.tick(1/120)
        self.assertGreater(p.vy,0)
        self.assertEqual(sum(e['kind']=='jumped' for e in g.events),1)

    def test_expired_jump_buffer_does_not_create_an_automatic_jump(self):
        g=self.game();p=g.player;p.y=500;p.grounded=False
        g.tick(1/120,Controls(jump=True))
        for _ in range(120):g.tick(1/120)
        self.assertTrue(p.grounded)
        self.assertFalse(any(e['kind']=='jumped' for e in g.events))

    def test_ledge_grace_allows_one_jump_but_never_a_double_jump(self):
        g=self.game();p=g.player;x,top,width=g.stage['platforms'][0]
        p.x=x+width+14;p.y=top;p.grounded=True
        g.tick(1/120,Controls(move=1))
        for _ in range(8):g.tick(1/120,Controls(move=1))
        self.assertFalse(p.grounded)
        g.tick(1/120,Controls(jump=True))
        self.assertGreater(p.vy,0)
        for _ in range(18):g.tick(1/120,Controls(jump=True))
        self.assertEqual(sum(e['kind']=='jumped' for e in g.events),1)

    @OLD_PARRY_PRESENTATION
    def test_practice_repeats_the_same_drill_and_distinguishes_early_late_and_counter(self):
        g=Game(4);ui=Interface()
        ui.activate(g,None,1)
        index=next(i for i,b in enumerate(ui.buttons(g)) if b[0]=='practice')
        ui.activate(g,None,index)
        self.assertEqual(tuple(g.choices),tuple(C.PRACTICE_DRILLS))
        g.choose(0)
        p=g.player;enemy=g.living[0];p.x=enemy.x-85;p.invulnerable=0
        g._windup(enemy);enemy.timer=.35
        g.tick(1/120,Controls(parry=True))
        for _ in range(55):g.tick(1/120)
        self.assertIn('빠름',g.practice_feedback)
        g.tick(1/120,Controls(parry=True))
        self.assertIn('늦음',g.practice_feedback)
        for _ in range(55):g.tick(1/120)
        p.x=enemy.x-85;g._windup(enemy);enemy.timer=.08
        g.tick(1/120,Controls(parry=True))
        for _ in range(17):g.tick(1/120)
        self.assertIn('성공',g.practice_feedback)
        g.tick(1/120,Controls(attack=True))
        for _ in range(65):g.tick(1/120)
        self.assertEqual(g.practice_ripostes,1)
        self.assertIn('반격 적중',g.practice_feedback)
        g._hit_enemy(enemy,9999)
        for _ in range(100):g.tick(1/120)
        self.assertEqual((g.state,g.practice_drill,g.player.hp),('playing','practice_sword',C.MAX_HP))
        self.assertNotEqual(g.living[0].uid,enemy.uid)

    def test_practice_recovers_after_knockout_without_a_campaign_result(self):
        g=Game(4);g.start('practice');g.choose(2)
        before=g.living[0].uid
        g._hurt_player(999,ignore_invulnerability=True,enemy=g.living[0])
        self.assertFalse(g.result_visible)
        for _ in range(125):g.tick(1/120)
        self.assertEqual((g.state,g.practice_drill,g.player.hp,g.player.heals),('playing','practice_sentinel',C.MAX_HP,0))
        self.assertGreater(g.living[0].uid,before)

    def test_route_requires_progress_before_the_next_encounter(self):
        g=Game(3);g.start()
        for e in g.living:g._hit_enemy(e,9999)
        for _ in range(240):g.tick(1/120)
        self.assertEqual(g.wave_index,0)
        self.assertEqual(g.state,'playing')
        trigger=g.next_encounter['trigger'];g.player.x=trigger
        g.tick(1/120)
        self.assertEqual(g.wave_index,1)
        self.assertEqual([e.x for e in g.living],g.encounter['positions'])
        self.assertTrue(all(e.state=='arriving' for e in g.living))

    def test_upper_trail_guard_cannot_hit_ground_or_be_shoved_off_the_ledge(self):
        g=Game(3);g.start();g.route='upper';g._enter_stage(1)
        guard=next(enemy for enemy in g.enemies if enemy.perch)
        g.player.x=guard.x-70
        for _ in range(120):g._update_enemy(guard,1/120)
        self.assertEqual(guard.state,'approach')
        self.assertIsNone(g.attack_owner)
        g._hit_enemy(guard,1,facing=1)
        guard.recoil_distance=1000
        g._update_enemy(guard,guard.recoil_time)
        self.assertEqual(guard.x,guard.perch[1])
        self.assertEqual(guard.y,274)
        guard.hurt=0
        g.player.x=guard.x-70
        g.player.y=guard.y
        g._update_enemy(guard,1/120)
        self.assertEqual(guard.state,'windup')

    def test_water_courtyard_spacing_and_final_spear_health(self):
        for layout in (0,1):
            with self.subTest(layout=layout):
                game=Game(17);game.start();game.route='water'
                game.courtyard_layout=layout;game.inner_hall_layout=0
                game.player.style='moon'
                game._enter_stage(2)
                restored=Game(8)
                self.assertTrue(restored.resume_checkpoint(game.checkpoint()))
                game=restored
                self.assertEqual([len(wave) for wave in game.stage['waves']],[2,3,2,3])
                self.assertEqual(game.stage['encounters'][2]['trigger'],1690)
                self.assertEqual({kind:sum(w.count(kind) for w in game.stage['waves'])
                                  for kind in ('sword','spear')},{'sword':5,'spear':5})
                for wave,wave_kinds in enumerate(game.stage['waves']):
                    game.wave_index=wave;game.enemies=[];game._spawn_wave()
                    self.assertEqual([enemy.kind for enemy in game.living],wave_kinds)
                    for index,enemy in enumerate(game.living):
                        expected_hp=64. if (wave,index)==(3,1) else C.ENEMIES[enemy.kind]['hp']
                        self.assertEqual((enemy.hp,enemy.max_hp),(expected_hp,expected_hp))
                combo_damage=C.BASE_DAMAGE*sum(attack['damage'] for attack in C.ATTACKS)
                self.assertLess(combo_damage,game.living[1].hp)
                self.assertLessEqual(game.living[1].hp,combo_damage+C.BASE_DAMAGE)

    def test_courtyard_and_boss_patterns_follow_the_saved_route(self):
        campaigns={}
        for route in ('lower','upper'):
            g=Game(3);g.start();g.route=route;g.player.style='moon'
            g._enter_stage(2)
            self.assertGreaterEqual(len(g.stage['encounters']),5)
            self.assertTrue(Game(4).resume_checkpoint(g.checkpoint()))
            names=[encounter['name'] for encounter in g.stage['encounters']]
            elevation=any(encounter.get('perches') for encounter in g.stage['encounters'])
            self.assertEqual(elevation,route=='upper')
            g._enter_stage(len(C.STAGES)-1)
            boss=g.enemies[0];boss.phase=2;g.player.x=boss.x-100
            g._update_enemy(boss,1/120)
            campaigns[route]=(names,boss.pattern)
        self.assertTrue(set(campaigns['lower'][0]).isdisjoint(campaigns['upper'][0]))
        self.assertNotEqual(campaigns['lower'][1],campaigns['upper'][1])

    @OLD_PARRY_PRESENTATION
    def test_dojo_upper_second_thrust_repositions_and_can_be_parried(self):
        for direction in (-1,1):
            for press_second_parry in (False,True):
                with self.subTest(direction=direction,parry=press_second_parry):
                    g=Game(17);g.start();g.route='upper';g._enter_stage(C.FINAL_STAGE)
                    boss,=g.living
                    boss.x=640+direction*58
                    boss.phase,boss.transitioned,boss.hp=2,True,boss.max_hp/2
                    g.player.x,g.player.facing,g.player.invulnerable=boss.x-direction*116,direction,0
                    g.player.style='blood'
                    gaps=[]
                    for frame in range(108):
                        g.tick(1/60,Controls(parry=frame==34 or (press_second_parry and frame==85)))
                        if boss.combo_index==1 and boss.state=='windup':
                            gaps.append(abs(boss.x-g.player.x))
                    self.assertTrue(gaps)
                    self.assertGreater(max(gaps)-min(gaps),90)
                    self.assertEqual([e['attack'] for e in g.events if e['kind']=='enemy_release'],
                                     ['thrust','thrust'])
                    warnings=[e for e in g.events if e['kind']=='enemy_warning']
                    self.assertEqual([e['pattern'] for e in warnings],['return_thrust'])
                    self.assertGreater((warnings[0]['x']-g.player.x)*direction,150)
                    self.assertEqual(g.player.parries,2 if press_second_parry else 1)
                    self.assertEqual(g.player.hp,100 if press_second_parry else 76)

    def test_courtyard_sweep_can_be_jumped_or_parried(self):
        for response in ('stand','jump','parry'):
            g=Game(3);g.start();g.route='lower';g._enter_stage(2)
            g.wave_index=3;g.enemies=[];g._spawn_wave()
            enemy=g.enemies[0];self.assertEqual(enemy.duel,'sweep_spear')
            p=g.player;p.x=enemy.x-100;p.invulnerable=0;g.camera=p.x-500
            g.enemies=[enemy];enemy.state='approach';g._update_enemy(enemy,1/120)
            self.assertEqual(enemy.current_attack,'sweep')
            enemy.timer=.14
            for frame in range(23):
                g.tick(1/120,Controls(jump=response=='jump' and frame==0,parry=response=='parry' and frame==0))
            self.assertEqual(p.hp,85 if response=='stand' else 100)
            self.assertEqual(p.parries,int(response=='parry'))

    def test_roof_attack_locks_the_mark_and_can_be_reflected(self):
        for response in ('stand','move','parry','counter'):
            g=Game(3);g.start();g.route='upper';g._enter_stage(2)
            g.wave_index=4;g.enemies=[];g._spawn_wave()
            enemy=g.enemies[0];self.assertEqual(enemy.duel,'drop_spear')
            p=g.player;p.x=enemy.x-195;p.invulnerable=0;g.camera=p.x-500
            g.enemies=[enemy];enemy.state='approach';g._update_enemy(enemy,1/120)
            self.assertEqual(enemy.current_attack,'drop')
            self.assertEqual(enemy.aim_x,p.x)
            if response=='counter':p.augments={'counter'}
            guarding=response in ('parry','counter')
            for frame in range(175):
                g.tick(1/120,Controls(move=-1 if response=='move' else 0,
                       parry=guarding and enemy.state=='windup' and enemy.timer<.11 and p.parries==0))
            self.assertEqual(p.hp,85 if response in ('stand','counter') else 100)
            self.assertEqual(p.parries,int(guarding))
            spear=C.ENEMIES['spear']['hp']
            self.assertEqual(enemy.hp,spear-C.DROP_REFLECT_DAMAGE if response=='parry' else spear)
            self.assertEqual(p.counter_ready,response=='counter')

    def test_special_spear_cues_emit_once_before_each_attack(self):
        for route,wave,pattern in (('lower',3,'sweep'),('upper',4,'drop')):
            g=Game(3);g.start();g.route=route;g.courtyard_layout=0;g._enter_stage(2)
            g.wave_index=wave;g.enemies=[];g._spawn_wave();enemy=g.enemies[0];g.enemies=[enemy]
            enemy.state='approach'
            g.player.x=enemy.x-(195 if pattern=='drop' else 100);g.camera=g.player.x-500
            for _ in range(120):g.tick(1/120)
            warnings=[e for e in g.events if e['kind']=='enemy_warning']
            release=next(e for e in g.events if e['kind']=='enemy_release')
            self.assertEqual(len(warnings),1)
            self.assertEqual(warnings[0]['pattern'],pattern)
            self.assertGreater(release['time']-warnings[0]['time'],.30)

    def test_trial_spear_finishes_its_opening_thrust_under_frontal_slashes(self):
        g=Game(3);g.start();g.opening_path='opening_trial';g.wave_index=2;g.enemies=[]
        g._spawn_wave()
        guard,=g.living
        guard.state='approach'
        g.player.x=guard.x-90;g.player.y=guard.y
        for _ in range(3):g._hit_enemy(guard,C.BASE_DAMAGE,facing=1)
        self.assertEqual((guard.state,guard.hurt,guard.recoil_left),('windup',0,0))
        self.assertEqual([e['kind'] for e in g.effects if e['kind'] in ('brace','hit')],['brace']*3)
        self.assertTrue(g.events[-1]['braced'])
        self.assertGreater(guard.hp, C.ENEMIES['spear']['hp'] / 2)
        g.player.action='parry';g.player.parry_ready=True
        g._update_enemy(guard,guard.timer)
        self.assertEqual(g.player.parries,1)
        self.assertFalse(guard.trial_braced)
        hp=guard.hp
        g._hit_enemy(guard,C.BASE_DAMAGE,facing=1)
        self.assertEqual(guard.hp,hp-C.BASE_DAMAGE)
        self.assertEqual(g.effects[-1]['kind'],'hit')
        self.assertFalse(g.events[-1].get('braced'))

    def test_lower_mountain_leads_commit_to_different_attacks_under_pressure(self):
        for wave,pattern in ((1,'thrust'),(2,'sweep')):
            with self.subTest(wave=wave):
                g=Game(104);g.start();g.route='lower';g._enter_stage(1)
                g.wave_index=wave;g.enemies=[];g._spawn_wave()
                lead=g.living[0]
                g.player.x=lead.x-112
                for frame in range(180):
                    g.tick(1/60,Controls(attack=frame>45 and frame%4==0))
                    released=[e for e in g.events if e['kind']=='enemy_release' and e['enemy']==lead.uid]
                    if released:break
                self.assertTrue(released)
                self.assertEqual(released[0]['attack'],pattern)
                self.assertGreater(lead.hp,0)
                self.assertFalse(lead.trial_braced)

    def test_parry_and_riposte_dispatch_the_braced_mountain_leads_faster(self):
        for wave in (1,2):
            with self.subTest(wave=wave):
                results={}
                for can_parry in (False,True):
                    game=Game(104);game.start();game.route='lower';game._enter_stage(1)
                    game.wave_index=wave;game.enemies=[];game._spawn_wave()
                    lead=game.living[0]
                    game.player.x=lead.x-112;game.player.invulnerable=0
                    game.camera=game.player.x-500
                    for _ in range(600):
                        controls=autoplay.control(game)
                        if not can_parry and controls.parry:
                            controls.parry=False
                            controls.attack=True
                        game.tick(1/60,controls)
                        if not lead.alive:break
                    self.assertFalse(lead.alive)
                    hits=[e for e in game.events if e['kind']=='enemy_hit' and e['enemy']==lead.uid]
                    results[can_parry]=(game.time,len(hits),[e['damage'] for e in hits])
                self.assertLess(results[True][0],results[False][0])
                self.assertLess(results[True][1],results[False][1])
                self.assertIn(C.BASE_DAMAGE*C.OPENING_DAMAGE,results[True][2])

    def test_narrowed_normal_augment_pool_keeps_existing_checkpoints(self):
        game=Game(17);game.start();game.route='upper';game.player.style='moon'
        game.player.augments={'stomp','vault','backcut','unyielding','revive'};game._enter_stage(3)
        restored=Game(9)
        self.assertTrue(restored.resume_checkpoint(game.checkpoint()))
        self.assertEqual(restored.player.augments,game.player.augments)

    def test_waterway_intro_shows_cover_before_mixed_combat(self):
        game=Game(17);game.start();game.route='water';game._enter_stage(1)
        for _ in range(190):
            game.tick(1/60,Controls(move=int(game.player.x<535)))
        self.assertEqual(game.player.hp,C.MAX_HP)
        self.assertEqual([enemy.duel for enemy in game.living],['drop_spear'])
        self.assertTrue(any(event['kind']=='roof_blocked' for event in game.events))

    def test_last_waterway_encounter_can_begin_with_a_forward_climb(self):
        game=Game(104);game.start();game.route='water';game._enter_stage(1)
        game.wave_index=2;game.enemies=[];game._spawn_wave()
        for enemy in game.living:enemy.state,enemy.timer='stunned',99.
        game.player.x=game.encounter['trigger']
        x=game.player.x
        for frame in range(48):game.tick(1/60,Controls(jump=frame==0))
        self.assertEqual(game.player.y,180)
        self.assertEqual(game.player.x,x)
        for frame in range(57):
            game.tick(1/60,Controls(jump=frame==0,move=int(game.player.x<1650)))
        self.assertEqual(game.player.y,278)
        self.assertGreater(game.player.x,x)

    def test_waterway_bridge_blocks_a_drop_at_the_covered_floor(self):
        for x,y,covered in ((540,C.GROUND,True),(690,C.GROUND,False),(540,278,False)):
            with self.subTest(x=x,y=y):
                game=Game(17);game.start();game.route='water';game._enter_stage(1)
                self.assertEqual(game.stage['name'],'수로길')
                enemy=next(e for e in game.living if e.duel=='drop_spear')
                game.player.x,game.player.y=x,y
                game.player.invulnerable=0
                game.enemies=[enemy]
                enemy.pattern='drop'
                game._windup(enemy)
                for _ in range(70):game.tick(1/60)
                self.assertEqual(game.player.hp,100 if covered else 85)
                self.assertEqual(any(e['kind']=='roof_blocked' for e in game.events),covered)

    def test_waterway_is_a_selectable_route_with_a_checkpointed_late_game(self):
        game=Game(17);game.start();game.player.style='moon'
        game.state='reward';game.choices=list(C.ROUTES)
        self.assertIn('water',game.choices)
        self.assertTrue(game.choose(game.choices.index('water')))
        for stage,label in ((1,'수로길'),(2,'수문 마당'),(3,'수문 회랑')):
            game._enter_stage(stage)
            copy=Game(8)
            self.assertTrue(copy.resume_checkpoint(game.checkpoint()))
            self.assertEqual(copy.stage,game.stage)
            self.assertEqual(copy.stage['name'],label)
        game._enter_stage(C.FINAL_STAGE)
        boss,=game.living
        boss.phase=2;game.player.x=boss.x-105
        game._update_enemy(boss,1/120)
        self.assertEqual(boss.pattern,'pierce_sweep')

    def test_waterway_spear_gatekeeper_sweep_then_thrust_requires_two_responses(self):
        for direction in (-1,1):
            for defend,hp in ((False,85),(True,100)):
                with self.subTest(direction=direction,defend=defend):
                    g=Game(3);g.start();g.route='water';g.player.style='blood'
                    g._enter_stage(C.FINAL_STAGE-1)
                    g.enemies.clear();g.wave_index=2;g._spawn_wave()
                    enemy,=g.living
                    self.assertEqual((enemy.kind,enemy.duel),('spear','floodguard'))
                    enemy.state='approach'
                    g.player.x,g.player.facing,g.player.invulnerable=enemy.x-118*direction,direction,0.
                    g.camera=g.stage['width']-C.WIDTH
                    for frame in range(94):
                        g.tick(1/60,Controls(jump=frame==34,parry=defend and frame==76))
                    self.assertEqual([e['attack'] for e in g.events if e['kind']=='enemy_release'],
                                     ['sweep','thrust'])
                    self.assertEqual((g.player.hp,g.player.parries),(hp,int(defend)))

    def test_spear_gatekeeper_guard_blocks_damage_then_gives_time_to_parry(self):
        g=Game(3);g.start('practice')
        g.choose(list(g.choices).index('practice_floodguard'))
        enemy,=g.living
        self.assertEqual(enemy.duel,'floodguard')
        enemy.state,enemy.pattern,enemy.timer='guard','guard',C.BOSS_GUARD_TIME
        enemy.facing=-1;g.attack_owner=enemy.uid
        p=g.player;p.x,p.facing,p.invulnerable=enemy.x-90,1,0.
        g.tick(1/60,Controls(attack=True))
        for _ in range(20):
            if any(e['kind']=='sword_parry' for e in g.events):break
            g.tick(1/60,Controls())
        self.assertEqual((p.attack_lock,enemy.hp,enemy.current_attack),
                         (C.BOSS_PARRY_LOCK,C.FLOODGUARD_HEALTH,'thrust'))
        for _ in range(55):
            ready=enemy.state=='windup' and enemy.timer<.085
            g.tick(1/60,Controls(parry=ready))
            if p.parries:break
        self.assertEqual((p.parries,p.hp),(1,C.MAX_HP))

    def test_courtyard_patrol_reaches_the_inner_hall_and_survives_resume(self):
        for route,kind,duel in (('lower','spear','brace_sweep'),('upper','spear','drop_spear')):
            with self.subTest(route=route):
                g=Game(17);g.start();g.route=route;g.courtyard_layout=g.inner_hall_layout=1
                g.player.style='moon';g._enter_stage(C.FINAL_STAGE-1)
                self.assertNotEqual(g.encounter,C.INNER_HALLS[route]['encounters'][0])
                threat=next(e for e in g.living if e.kind==kind and e.duel==duel)
                if route=='lower':
                    self.assertLess(threat.x,g.player.x)
                else:
                    self.assertGreater(threat.y,g.player.y)
                restored=Game(8)
                self.assertTrue(restored.resume_checkpoint(g.checkpoint()))
                self.assertEqual(restored.stage,g.stage)
                self.assertEqual(restored.encounter,g.encounter)
                self.assertEqual(g.stage['encounters'][-1],C.INNER_HALLS[route]['encounters'][-1])

    def test_hall_and_courtyard_layouts_vary_independently_and_survive_resume(self):
        seen=set()
        for seed in range(24):
            game=Game(seed);game.start();game.route='upper';game.player.style='moon'
            game._enter_stage(2)
            pair=(game.courtyard_layout,game.inner_hall_layout)
            seen.add(pair)
            state=game.checkpoint()
            resumed=Game(88)
            self.assertTrue(resumed.resume_checkpoint(state))
            self.assertEqual((resumed.courtyard_layout,resumed.inner_hall_layout),pair)
            resumed._enter_stage(C.FINAL_STAGE-1)
            expected=C.INNER_HALL_ALTERNATES if pair[1] else C.INNER_HALLS
            self.assertIs(resumed.stage,expected['upper'])
            state.pop('inner_hall_layout')
            self.assertTrue(resumed.resume_checkpoint(state))
            resumed._enter_stage(C.FINAL_STAGE-1)
            self.assertEqual(resumed.inner_hall_layout,pair[0])
        self.assertEqual(seen,{(0,0),(0,1),(1,0),(1,1)})

    def test_hall_upper_pincer_starts_with_a_rear_sweep_and_hands_off_to_drop(self):
        game=Game(17);game.start();game.route='upper';game.inner_hall_layout=1
        game.player.style='blood';game._enter_stage(C.FINAL_STAGE-1)
        game.enemies=[];game.wave_index=1;game._spawn_wave()
        p=game.player;p.x,p.facing,p.invulnerable=1180,1,0.
        game.camera=540
        rear,front=game.living
        self.assertLess(rear.x,p.x)
        self.assertGreater(front.y,p.y)
        for f in range(176):
            game.tick(1/60,Controls(jump=f==84))
            threats=[e for e in game.living if e.state in ('windup','active')]
            self.assertLessEqual(len(threats),1)
        releases=[(e['enemy'],e['attack']) for e in game.events if e['kind']=='enemy_release']
        self.assertEqual(releases[:2],[(rear.uid,'sweep'),(front.uid,'drop')])

    def test_inner_hall_ambush_can_be_evaded_or_parried_from_the_correct_side(self):
        for layout,move,jump,hp,parries in ((0,0,False,100,1),(1,0,False,85,0),
                                          (1,-1,False,100,1),(1,0,True,100,0)):
            with self.subTest(layout=layout,move=move,jump=jump):
                g=Game(17);g.start();g.route='lower';g.inner_hall_layout=layout
                g.player.style='blood';g._enter_stage(C.FINAL_STAGE-1)
                g.player.x=g.living[0].x+(125 if layout else -125)
                g.player.invulnerable=0
                for frame in range(58):
                    g.tick(1/60,Controls(parry=not jump and frame==40,move=move if frame==40 else 0,
                                         jump=jump and frame==34))
                self.assertEqual((g.player.hp,g.player.parries),(hp,parries))

    @OLD_PARRY_PRESENTATION
    def test_upper_patrol_reflects_the_first_attack_up_to_the_spear_perch(self):
        g=Game(17);g.start();g.route='upper';g.inner_hall_layout=1
        g.player.style='blood';g._enter_stage(C.FINAL_STAGE-1)
        spear,guard=g.living
        g.player.x=spear.x-170;g.player.invulnerable=0
        for frame in range(70):g.tick(1/60,Controls(parry=frame==38))
        self.assertEqual(g.player.hp,100)
        self.assertEqual(spear.hp,spear.max_hp-C.DROP_REFLECT_DAMAGE)
        self.assertEqual(guard.hp,guard.max_hp)

    def test_lower_hall_holds_first_sweep_under_frontal_slashes(self):
        g=Game(3);g.start();g.route='lower';g._enter_stage(C.FINAL_STAGE-1)
        enemy=g.living[0]
        g.player.x=enemy.x-110
        for _ in range(3):
            g._hit_enemy(enemy,C.BASE_DAMAGE,facing=1)
        self.assertEqual((enemy.state,enemy.pattern,enemy.hurt),('windup','sweep',0))
        self.assertGreater(enemy.hp,0)
        g._update_enemy(enemy,enemy.timer+.001)
        self.assertFalse(enemy.trial_braced)

    @OLD_PARRY_PRESENTATION
    def test_sentinel_second_cut_changes_the_response_between_routes(self):
        for route, response, second, hp in (
            ('lower', 'jump', 'slash', 88),
            ('upper', 'jump', 'sweep', 100),
            ('upper', 'wait', 'sweep', 88),
            ('upper', 'parry', 'sweep', 100),
        ):
            for direction in (-1, 1):
                with self.subTest(route=route, response=response, direction=direction):
                    g=Game(3);g.start();g.route=route;g._enter_stage(C.FINAL_STAGE-1)
                    g.wave_index=len(g.stage['waves'])-1
                    g.enemies.clear();g._spawn_wave()
                    enemy,=g.living
                    enemy.state='approach'
                    g.player.x=enemy.x-direction*91
                    g.player.facing=direction
                    g.player.style='blood'
                    g.player.invulnerable=0
                    g.camera=g.stage['width']-C.WIDTH
                    for frame in range(102):
                        g.tick(1/60,Controls(parry=frame==39 or (response=='parry' and frame==78),
                                             jump=response=='jump' and frame==72))
                    attacks=[e['attack'] for e in g.events if e['kind']=='enemy_release']
                    self.assertEqual(attacks,['slash',second])
                    self.assertEqual(g.player.parries,2 if response=='parry' else 1)
                    self.assertEqual(g.player.hp,hp)

    def test_gauntlet_sentinel_keeps_its_recorded_course_pattern(self):
        g=Game(3);g.start('gauntlet');g.choose(0)
        g.gauntlet_round=1;g._enter_stage(C.FINAL_STAGE-1)
        enemy,=g.living
        g.player.x=enemy.x-91
        g._update_enemy(enemy,1/60)
        self.assertEqual(enemy.pattern,'rush')

    def test_gatekeeper_is_a_separate_round_and_old_final_save_still_loads(self):
        g=Game(3);g.start();g.route='lower';g.player.style='moon'
        final=len(C.STAGES)-1
        g._enter_stage(final-1)
        g.wave_index=len(g.stage['waves'])-1;g.enemies=[];g._spawn_wave()
        guard=g.living[0];guard.state='approach'
        self.assertEqual(guard.duel,'sentinel')
        self.assertGreater(guard.hp,C.ENEMIES['sword']['hp'])
        g.player.x=guard.x-85;g.camera=guard.x-500
        g._update_enemy(guard,1/120)
        self.assertEqual(guard.pattern,'combo')
        guard.state='active';guard.timer=.01;guard.strike_spent=True
        g._update_enemy(guard,.02)
        self.assertEqual((guard.state,guard.combo_index),('windup',1))
        legacy=g.checkpoint()
        legacy.update(version=1,stage=3)
        legacy.pop('courtyard_layout')
        legacy.pop('form')
        restored=Game(4)
        self.assertTrue(restored.resume_checkpoint(legacy))
        self.assertEqual(restored.stage_index,final)
        self.assertTrue(restored.living[0].boss)

    def test_courtyard_variant_changes_encounters_and_survives_resume(self):
        for route in ('lower','upper'):
            layouts=[]
            for seed in range(10):
                g=Game(seed);g.start();g.route=route;g.player.style='moon';g._enter_stage(2)
                layout=[(area['name'],tuple(area['positions'])) for area in g.stage['encounters']]
                layouts.append(tuple(layout))
                restored=Game(99)
                self.assertTrue(restored.resume_checkpoint(g.checkpoint()))
                self.assertEqual(restored.stage['encounters'],g.stage['encounters'])
            self.assertEqual(len(set(layouts)),2)

    def test_progress_evidence_survives_the_bounded_combat_event_tail(self):
        g=Game(3);g.start()
        for i in range(400):g.event('enemy_hit',enemy=i)
        self.assertEqual(len(g.events),300)
        self.assertTrue(any(e['kind']=='stage_entered' and e['stage']==1 for e in g.milestones))
        g.start();self.assertEqual(sum(e['kind']=='run_started' for e in g.milestones),1)

    def test_gauntlet_opens_after_clear_and_carries_damage_and_heal_between_rounds(self):
        game=Game(3);ui=Interface()
        ui.activate(game,None,1)
        self.assertNotIn('gauntlet',[button[0] for button in ui.buttons(game)])
        ui.back(game)
        game.start();game._enter_stage(C.FINAL_STAGE);game.enemies=[]
        game._check_progress(C.CLEAR_WAIT)
        ui.record_result(game)
        self.assertTrue(ui.gauntlet_unlocked)
        ui.activate(game,None,0)
        action=next(i for i,b in enumerate(ui.buttons(game)) if b[0]=='gauntlet')
        ui.activate(game,None,action)
        self.assertEqual(tuple(game.choices),tuple(C.GAUNTLET_KITS))
        game.choose(0)
        self.assertEqual([e.duel for e in game.living],['sweep_spear','drop_spear'])
        self.assertEqual(game.player.heals,1)
        game.player.hp=61;game.player.heals=0
        game.enemies=[];game._check_progress(C.CLEAR_WAIT)
        self.assertEqual((game.gauntlet_round,game.player.hp,game.player.heals),(1,61,0))
        self.assertEqual(game.living[0].duel,'sentinel')
        game.enemies=[];game._check_progress(C.CLEAR_WAIT)
        self.assertEqual(game.gauntlet_round,2);self.assertTrue(game.living[0].boss)
        game.time=31.4;game.enemies=[];game._check_progress(C.CLEAR_WAIT)
        self.assertEqual(game.state,'clear')
        ui.record_result(game)
        self.assertEqual(ui.gauntlet_best_ms,31400)
        self.assertEqual(ui.gauntlet_times_ms,{'gauntlet_moon':31400})
        other=Interface();other.load_records(ui.records())
        self.assertTrue(other.gauntlet_unlocked)
        self.assertEqual(other.gauntlet_times_ms,ui.gauntlet_times_ms)
        game.start();self.assertEqual(game.state,'reward');self.assertEqual(game.gauntlet_round,0)
        game.start('normal');self.assertIsNone(game.gauntlet_round)

    def test_gauntlet_profile_keeps_an_independent_best_for_each_kit(self):
        game=Game(3);ui=Interface();game.start('gauntlet')
        for key,time in (('gauntlet_rain',33.),('gauntlet_rain',38.),('gauntlet_wave',29.)):
            game.gauntlet_kit=key;game.time=time;game.state='clear'
            ui.record_result(game)
        root=Path(__file__).resolve().parents[1]/'verification'/'test-temp'
        root.mkdir(parents=True,exist_ok=True)
        with tempfile.TemporaryDirectory(dir=root) as folder:
            records=RunCheckpoint(Path(folder)/'records.json')
            self.assertTrue(records.save(ui.records()))
            reopened=Interface();reopened.load_records(records.load())
        self.assertTrue(reopened.gauntlet_unlocked)
        self.assertEqual(reopened.gauntlet_best_ms,29000)
        self.assertEqual(reopened.gauntlet_times_ms,{'gauntlet_rain':33000,'gauntlet_wave':29000})

    def test_master_gauntlet_unlocks_after_gauntlet_and_keeps_separate_records(self):
        game=Game(3);ui=Interface()
        ui.load_records({'gauntlet_unlocked':True})
        ui.activate(game,None,1)
        self.assertNotIn('gauntlet_master',[button[0] for button in ui.buttons(game)])
        ui.back(game)
        game.start('gauntlet');game.choose(0)
        game.state='clear';game.time=31.
        ui.record_result(game)
        action=next(i for i,b in enumerate(ui.buttons(game)) if b[0]=='gauntlet_master')
        self.assertTrue(ui.activate(game,None,action))
        self.assertTrue(game.choose(0))
        self.assertEqual(game.player.heals,0)
        drop=next(e for e in game.living if e.duel=='drop_spear')
        sweep=next(e for e in game.living if e.duel=='brace_sweep')
        self.assertLess(drop.x,game.player.x)
        self.assertGreater(sweep.x,game.player.x)
        for _ in range(2):
            game.player.hp=64;game.enemies=[]
            game._check_progress(C.CLEAR_WAIT)
            self.assertEqual((game.player.hp,game.player.heals),(64,0))
        boss,=game.living
        game.player.x=boss.x-115
        game.tick(1/60)
        self.assertEqual((boss.state,boss.pattern),('guard','guard'))
        game.enemies=[];game.time=29.
        game._check_progress(C.CLEAR_WAIT)
        ui.record_result(game)
        reopened=Interface();reopened.load_records(ui.records())
        self.assertEqual(reopened.gauntlet_best_ms,31000)
        self.assertEqual(reopened.gauntlet_master_times_ms,{'gauntlet_moon':29000})

    def test_master_boss_follows_thrust_with_a_jumpable_sweep(self):
        outcomes=[]
        for jump in (False,True):
            game=Game(104);game.start('gauntlet_master');game.choose(1)
            game.gauntlet_round=2;game._enter_stage(C.FINAL_STAGE)
            boss,=game.living;boss.x=600;boss.phase=2;boss.transitioned=True
            game.player.x=490
            for _ in range(240):
                leap=jump and boss.current_attack=='sweep' and boss.state=='windup' and boss.timer<.19
                game.tick(1/60,Controls(jump=leap))
                releases=[e['attack'] for e in game.events if e['kind']=='enemy_release']
                if len(releases)==2:break
            self.assertEqual(releases,['thrust','sweep'])
            self.assertEqual([e['pattern'] for e in game.events if e['kind']=='enemy_warning'],['sweep'])
            outcomes.append(game.player.hp)
        self.assertEqual(outcomes[1]-outcomes[0],C.ENEMIES['boss']['damage'])

    def test_arrival_telegraph_does_not_attack_the_player(self):
        g=self.game();e=g.enemies[0];e.x=g.player.x+80;e.state='arriving';e.timer=C.ARRIVAL_TIME
        g.player.invulnerable=0
        for _ in range(60):g.tick(1/120)
        self.assertEqual(g.player.hp,C.MAX_HP)
        self.assertEqual(e.state,'arriving')
        self.assertIsNone(g.attack_owner)

    def test_stage_layouts_are_valid_and_final_stage_has_flanking_entries(self):
        for stage in C.STAGES:
            self.assertEqual(len(stage['encounters']),len(stage['waves']))
            self.assertEqual(sorted(e['trigger'] for e in stage['encounters']),[e['trigger'] for e in stage['encounters']])
            for kinds,area in zip(stage['waves'],stage['encounters']):
                self.assertEqual(len(kinds),len(area['positions']))
                self.assertTrue(all(40<x<stage['width']-40 for x in area['positions']))
        area=C.STAGES[2]['encounters'][1]
        self.assertLess(min(area['positions']),area['trigger'])
        self.assertGreater(max(area['positions']),area['trigger'])

    def test_help_pauses_and_returns_to_the_same_run(self):
        g=self.game();ui=Interface();old=(g.player.x,g.player.hp,g.time)
        ui.open_help(g);g.tick(.2,Controls(move=1))
        self.assertEqual(g.state,'paused');self.assertEqual(old,(g.player.x,g.player.hp,g.time))
        ui.back(g);self.assertEqual(g.state,'playing');self.assertEqual(ui.page,'main')

    def test_losing_focus_pauses_without_automatic_resume(self):
        g=self.game();ui=Interface();ui.focus_lost(g);ui.focus_lost(g)
        self.assertEqual(g.state,'paused')

    def test_menu_click_and_keyboard_use_the_same_actions(self):
        g=Game(3);ui=Interface();renderer=SimpleNamespace()
        for page in ('settings','help'):
            index=next(i for i,button in enumerate(ui.buttons(g)) if button[0]==page)
            _,_,x,y,w,h=ui.buttons(g)[index]
            self.assertEqual(ui.button_at(g,x+w/2,y+h/2),index)
            ui.activate(g,renderer,index)
            self.assertEqual(ui.page,page)
        ui.back(g);self.assertEqual(ui.page,'settings')
        ui.back(g);self.assertEqual(ui.page,'main')
        ui.activate(g,renderer,0);self.assertEqual(g.state,'playing')
        g.state='paused';ui.activate(g,renderer,0);self.assertEqual(g.state,'playing')

    def test_preferences_validate_and_survive_a_new_instance(self):
        temp_root=Path(__file__).resolve().parents[1]/'verification'/'test-temp'
        temp_root.mkdir(parents=True,exist_ok=True)
        with tempfile.TemporaryDirectory(dir=temp_root) as directory:
            path=Path(directory)/'settings.json';prefs=Preferences(path)
            self.assertEqual(prefs.load(),{**DEFAULTS,'bindings':DEFAULT_BINDINGS})
            renderer=SimpleNamespace(volume=.10,muted=True,shake_enabled=False,hints_enabled=False)
            self.assertTrue(prefs.save(renderer))
            self.assertEqual(Preferences(path).load(),prefs.snapshot(renderer))
            path.write_text('{broken','utf-8');self.assertEqual(prefs.load(),{**DEFAULTS,'bindings':DEFAULT_BINDINGS})
            path.write_text(json.dumps({'volume':99,'muted':'false','shake_enabled':False}),'utf-8')
            self.assertEqual(prefs.load()['volume'],.5);self.assertIs(prefs.load()['muted'],False)
            self.assertIs(prefs.load()['shake_enabled'],False)
            path.write_text('{"volume": NaN}','utf-8');self.assertEqual(prefs.load()['volume'],.15)

    def test_read_only_preferences_do_not_stop_play(self):
        with patch('pathlib.Path.mkdir',side_effect=PermissionError('read only')):
            self.assertFalse(Preferences(Path('unused')/'settings.json').save(SimpleNamespace(**DEFAULTS)))

    def test_reward_details_match_actual_balance_and_do_not_promise_another_style(self):
        g=self.game();g.player.style='moon'
        with patch.object(C,'INSIGHT_DAMAGE',2.25):
            self.assertIn('2.25',' '.join(choice_detail('insight',g.player)))
        self.assertNotIn('연참',' '.join(choice_detail('echo',g.player)))


if __name__=='__main__':unittest.main()
