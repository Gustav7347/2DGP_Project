import unittest
from types import SimpleNamespace
from unittest.mock import Mock,patch
from bladegame.presentation import GameUI
from bladegame.render import Renderer
from bladegame.interface import Interface
from bladegame.core import Controls,Game
from bladegame.gamepad import use_gamepad
from bladegame import config as C


class PresentationTests(unittest.TestCase):
    def test_controller_can_open_and_leave_other_modes_from_the_title(self):
        game=Game(104);renderer=SimpleNamespace(ui=Interface())
        for command in ('down','confirm'):
            self.assertTrue(use_gamepad(command,game,renderer,Controls()))
        self.assertEqual((renderer.ui.page,renderer.ui.focus),('modes',0))
        self.assertTrue(use_gamepad('back',game,renderer,Controls()))
        self.assertEqual(renderer.ui.page,'main')
        self.assertEqual(renderer.ui.buttons(game)[renderer.ui.focus][0],'modes')

    def test_boss_transition_uses_phase_state_without_a_second_notice(self):
        game=Game(104);game.start();game._enter_stage(C.FINAL_STAGE)
        game.notices.clear()
        boss=game.living[0]
        game._hit_enemy(boss,boss.max_hp*(1-C.BOSS_PHASE_THRESHOLD))
        self.assertEqual((boss.phase,boss.state),(2,'transition'))
        self.assertFalse(game.notices)

    def test_returning_spear_starts_at_the_visible_sword_contact(self):
        renderer=Renderer.__new__(Renderer)
        renderer.roof_spear=Mock()
        renderer.contact_point=Mock(return_value=(130,200))
        game=Game(104);game.start()
        game.effect('roof_reflect',100,190,.25,to=(250,290),origin=(75,92))
        renderer.effects(game,20)
        self.assertEqual(renderer.roof_spear.call_args.args[:2],(110,200))

    def test_thrown_spear_uses_registered_world_length(self):
        renderer=Renderer.__new__(Renderer)
        renderer.enemy_weapon_image=Mock(h=1024)
        renderer.enemy_weapons={'spear':{'rect':[136,228,1265,71],
                                       'grip':[314,35],'tip':[1264,35],'forwardLength':145}}
        with patch('bladegame.render.p2.SDL_SetTextureColorMod'),patch('bladegame.render.p2.draw_line'):
            renderer.roof_spear(230,130,0,(120,193,181),220)
        draw=renderer.enemy_weapon_image.clip_composite_draw.call_args.args
        width=draw[-2]
        self.assertAlmostEqual(width*(1264-314)/1265,145)
        self.assertAlmostEqual(draw[6]+(1264/1265-.5)*width,230)

    def test_player_hud_stays_below_the_playable_ground(self):
        r=SimpleNamespace(text=Mock(),hp_trail=1.,hints_enabled=False,clock=0)
        r.hero={'idle':SimpleNamespace(h=1024,clip_draw=Mock())}
        r.hero_data={'animations':{'idle':{'frames':[{'rect':[0,400,200,200],'anchor':[90,190]}]}}}
        skin=GameUI.__new__(GameUI);skin.r=r
        for name in ('frame','icon','bar','key','seal'):setattr(skin,name,Mock())
        g=Game(104);g.start();g.notices=[];g.transition_banner=0
        with patch('bladegame.presentation.rect'),patch('bladegame.presentation.p2.draw_line'):
            skin.hud(g,0,(0,0))
        panels=[call.args for call in skin.frame.call_args_list if call.args[1]<100 and call.args[2]<200]
        self.assertTrue(panels)
        for _,x,y,w,h,*_ in panels:self.assertLessEqual(y+h,C.GROUND-8)

    def test_stage_title_does_not_hide_the_first_parry_prompt(self):
        r=SimpleNamespace(text=Mock(),hp_trail=1.,hints_enabled=True,clock=0)
        r.hero={'idle':SimpleNamespace(h=1024,clip_draw=Mock())}
        r.hero_data={'animations':{'idle':{'frames':[{'rect':[0,400,200,200],'anchor':[90,190]}]}}}
        skin=GameUI.__new__(GameUI);skin.r=r
        for name in ('frame','icon','bar','key','seal'):setattr(skin,name,Mock())
        g=Game(104);g.start()
        enemy,=g.living
        g.player.x=enemy.x-90;g._windup(enemy)
        self.assertGreater(g.transition_banner,0)
        with patch('bladegame.presentation.rect'),patch('bladegame.presentation.p2.draw_line'):
            skin.hud(g,0,(0,0))
        self.assertIn('적이 베기 직전에 패링',[call.args[0] for call in r.text.call_args_list])

    def test_first_fight_controls_do_not_follow_the_player_into_later_encounters(self):
        r=SimpleNamespace(text=Mock(),hp_trail=1.,hints_enabled=True,clock=0)
        r.hero={'idle':SimpleNamespace(h=1024,clip_draw=Mock())}
        r.hero_data={'animations':{'idle':{'frames':[{'rect':[0,400,200,200],'anchor':[90,190]}]}}}
        skin=GameUI.__new__(GameUI);skin.r=r
        for name in ('frame','icon','bar','key','seal','toast'):setattr(skin,name,Mock())
        g=Game(104);g.start()
        g.wave_index=1;g.enemies=[];g._spawn_wave()
        enemy=g.living[0]
        g.player.x=enemy.x-90;g._windup(enemy)
        with patch('bladegame.presentation.rect'),patch('bladegame.presentation.p2.draw_line'):
            skin.hud(g,0,(0,0))
        self.assertNotIn('적이 베기 직전에 패링',[call.args[0] for call in r.text.call_args_list])
        skin.toast.assert_not_called()

    def test_campaign_entry_uses_titles_without_encounter_instructions(self):
        g=Game(104);g.start();g.route='upper';g._enter_stage(1)
        r=SimpleNamespace(text=Mock(),hp_trail=1.,hints_enabled=True,clock=0)
        r.hero={'idle':SimpleNamespace(h=1024,clip_draw=Mock())}
        r.hero_data={'animations':{'idle':{'frames':[{'rect':[0,400,200,200],'anchor':[90,190]}]}}}
        skin=GameUI.__new__(GameUI);skin.r=r
        for name in ('frame','icon','bar','key','seal','toast'):setattr(skin,name,Mock())
        with patch('bladegame.presentation.rect'),patch('bladegame.presentation.p2.draw_line'):
            skin.hud(g,0,(0,0))
        labels=[call.args[0] for call in r.text.call_args_list]
        self.assertIn(g.stage['name'],labels)
        self.assertNotIn(g.stage['subtitle'],labels)
        skin.toast.assert_not_called()

    def help_text(self,player):
        renderer=Renderer.__new__(Renderer)
        renderer.ui=Interface();renderer.ui.page='help'
        renderer.volume=.15;renderer.muted=True;renderer.shake_enabled=renderer.hints_enabled=True
        renderer.text=Mock()
        renderer.skin=GameUI.__new__(GameUI);renderer.skin.r=renderer
        renderer.skin.frame=Mock();renderer.skin.seal=Mock();renderer.skin.button=Mock()
        with patch('bladegame.render.box'):
            renderer.menu(SimpleNamespace(state='paused',player=player,gauntlet_round=None),(0,0))
        return [call.args[0] for call in renderer.text.call_args_list]

    def test_help_exposes_owned_effects_without_hover(self):
        player=Game(104).player;player.style='chain';player.augments={'echo','revive'}
        words=self.help_text(player)
        for text in ('연참','잔영검','회생','적중마다 +4.5% · 최대 12중첩',
                     '연참과 연결: 적중 중첩을 두 번','치명상 무시 · 전체 체력 회복'):
            self.assertIn(text,words)
        self.assertNotIn('육참골단',words)

    def test_help_distinguishes_active_and_spent_survival_effects(self):
        player=Game(104).player;player.augments={'unyielding','revive'}
        player.unyielding_used=player.revive_used=True;player.unyielding_left=1.5
        words=self.help_text(player)
        self.assertIn('불굴 · 발동 중',words);self.assertIn('회생 · 소모',words)
        player.unyielding_left=0
        self.assertIn('불굴 · 소모',self.help_text(player))

    def test_help_explains_empty_reward_slots_in_one_line(self):
        words=self.help_text(Game(104).player)
        self.assertIn('아직 없음',words);self.assertIn('전투를 넘길 때마다 하나씩 고른다',words)
        self.assertFalse(any('미선택' in w for w in words))

    def test_combat_toasts_stay_visible_at_both_screen_edges(self):
        skin=GameUI.__new__(GameUI);skin.frame=Mock();skin.r=SimpleNamespace(text=Mock())
        for width in (110,130,600):
            for x in (-40,2,640,1278,1330):
                skin.toast('간파',x,200,width)
                _,left,_,w,*_=skin.frame.call_args.args
                self.assertGreaterEqual(left,8)
                self.assertLessEqual(left+w,1272)
                self.assertAlmostEqual(skin.r.text.call_args.args[1],left+w/2)

    def test_hall_progress_uses_a_separate_row_from_the_region_name(self):
        r=SimpleNamespace(text=Mock(),hp_trail=1.,hints_enabled=False,clock=0)
        r.hero={'idle':SimpleNamespace(h=1024,clip_draw=Mock())}
        r.hero_data={'animations':{'idle':{'frames':[{'rect':[0,400,200,200],'anchor':[90,190]}]}}}
        skin=GameUI.__new__(GameUI);skin.r=r
        for name in ('frame','icon','bar','seal','key'):setattr(skin,name,Mock())
        for route in C.ROUTES:
            g=Game(104);g.start();g.route=route;g._enter_stage(C.FINAL_STAGE-1)
            g.transition_banner=0
            with patch('bladegame.presentation.rect'),patch('bladegame.presentation.p2.draw_line'):
                skin.hud(g,0,(0,0))
            text={call.args[0]:call.args for call in r.text.call_args_list}
            name=text[g.stage['name']]
            encounter=text['전투 1/3']
            stage=text['구역 4/5']
            self.assertGreaterEqual(name[2]-encounter[2],24)
            self.assertEqual(encounter[2],stage[2])

    def test_deflected_attack_hud_shows_lock_without_disabling_parry(self):
        r=SimpleNamespace(text=Mock(),hp_trail=1.,hints_enabled=False,clock=0)
        r.hero={'idle':SimpleNamespace(h=1024,clip_draw=Mock())}
        r.hero_data={'animations':{'idle':{'frames':[{'rect':[0,400,200,200],'anchor':[90,190]}]}}}
        skin=GameUI.__new__(GameUI);skin.r=r
        for name in ('frame','icon','bar','seal','key'):setattr(skin,name,Mock())
        g=Game(104);g.start()
        g.player.attack_lock=C.BOSS_PARRY_LOCK*.5
        with patch('bladegame.presentation.rect') as draw,patch('bladegame.presentation.p2.draw_line'):
            skin.hud(g,0,(0,0))
        seals={call.args[0]:call.args for call in skin.seal.call_args_list}
        self.assertEqual(seals['pointy-sword'][-1],.45)
        self.assertEqual(seals['eye-shield'][-1],1.)
        self.assertTrue(any(call.args[:4]==(1089,64,21,3) for call in draw.call_args_list))

    def test_clear_screen_names_the_route_and_prism_variant(self):
        renderer=Renderer.__new__(Renderer)
        renderer.text=Mock()
        renderer.skin=SimpleNamespace(frame=Mock())
        game=Game(104);game.start('chaos');game.route='upper';game.state='clear'
        game.player.prism='rain';game.player.prism_upgrade='trace'
        with patch('bladegame.render.box'),patch('bladegame.render.p2.draw_circle'):
            renderer.result(game)
        labels=[call.args[0] for call in renderer.text.call_args_list]
        self.assertIn('위 발판길',labels)
        self.assertTrue(any('검우 → 흔적비' in label for label in labels))

    def test_every_scene_background_has_actor_tint(self):
        from bladegame import config as C
        def scenes(value):
            if isinstance(value,dict):
                found={value['background']} if isinstance(value.get('background'),str) else set()
                return found.union(*(scenes(v) for v in value.values()))
            if isinstance(value,(list,tuple)):return set().union(*(scenes(v) for v in value))
            return set()
        stage_scenes=set().union(*(scenes(getattr(C,k)) for k in dir(C) if k.isupper()))
        self.assertGreater(len(stage_scenes),3)
        self.assertTrue(stage_scenes<=set(C.SCENE_BACKGROUNDS))
        for k in C.SCENE_BACKGROUNDS:
            self.assertIn(k,C.ACTOR_TINT)
            self.assertTrue(all(170<=v<=255 for v in C.ACTOR_TINT[k]),k)

    def test_scene_name_follows_stage_and_route(self):
        from bladegame import config as C
        g=Game(3);g.start()
        self.assertEqual(Renderer.scene_name(g),'mountain')
        g._enter_stage(C.FINAL_STAGE)
        self.assertEqual(Renderer.scene_name(g),'dojo')

    def test_every_scene_background_has_ground_haze(self):
        from bladegame import config as C
        self.assertEqual(set(C.GROUND_HAZE),set(C.SCENE_BACKGROUNDS))
        for k,(r,g,b) in C.GROUND_HAZE.items():
            self.assertLess(max(r,g,b),80,k)  # haze is a dark scene colour, never a glow

    def _hud_keys(self,stage,pad=False):
        r=SimpleNamespace(text=Mock(),hp_trail=1.,hints_enabled=False,clock=0,gamepad_active=pad)
        r.hero={'idle':SimpleNamespace(h=1024,clip_draw=Mock())}
        r.hero_data={'animations':{'idle':{'frames':[{'rect':[0,400,200,200],'anchor':[90,190]}]}}}
        skin=GameUI.__new__(GameUI);skin.r=r
        for name in ('frame','icon','bar','seal','key'):setattr(skin,name,Mock())
        g=Game(104);g.start()
        if stage:g._enter_stage(stage)
        with patch('bladegame.presentation.rect'),patch('bladegame.presentation.p2.draw_line'):
            skin.hud(g,0,(0,0))
        return [c.args[0] for c in skin.key.call_args_list],[c.args[0] for c in skin.seal.call_args_list]

    def test_input_hints_only_first_stage(self):
        keys,seals=self._hud_keys(0)
        self.assertEqual(keys,['좌클릭','우클릭'])
        keys,seals=self._hud_keys(2)
        self.assertEqual(keys,[])
        self.assertEqual(seals,[])  # without their key caps the seals were bare corner icons, so they leave together

    def test_input_hints_follow_same_rule_for_pad(self):
        self.assertEqual(self._hud_keys(0,pad=True)[0],['X','RB'])
        self.assertEqual(self._hud_keys(2,pad=True)[0],[])

    def test_geometry_vertices_carry_the_scene_tint(self):
        # SDL_RenderGeometry ignores texture colour mod, so the tint must ride on vertex colours.
        r=Renderer.__new__(Renderer)
        self.assertEqual(r.vertex_colour(255,1.),(255,255,255,255))
        r.draw_tint=(200,100,50)
        self.assertEqual(r.vertex_colour(255,1.),(200,100,50,255))
        self.assertEqual(r.vertex_colour(128,.5),(100,50,25,128))

if __name__=='__main__':unittest.main()
