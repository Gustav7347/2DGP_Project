import unittest
from unittest.mock import patch
from types import SimpleNamespace
from bladegame.render import Renderer
from bladegame.core import Game,Enemy


class AudioControlsTests(unittest.TestCase):
    def setUp(self):
        self.renderer=Renderer.__new__(Renderer)
        self.renderer.volume=.15
        self.renderer.muted=False
        self.renderer.last_event=None
        self.renderer.last_state='playing'
        self.renderer.sounds={'reward':object()}
        self.renderer.step_clock=(.56,(0.,.28))
        self.renderer.last_step=None
        self.renderer.footfall_delay=0.

    def test_fatal_contact_and_floor_impact_play_once_even_after_a_counter_parry(self):
        r=self.renderer
        r.sounds={name:object() for name in ('fatal_hit','hurt','parry3','land_wood')}
        r.audio_counter=0
        player=SimpleNamespace(x=400,grounded=False,moving=False,action='death')
        g=SimpleNamespace(state='dead',stage_index=4,player=player,events=[
            {'kind':'parry'},
            {'kind':'player_died','hit':{'reason':'counter_cost'}},
        ])
        with patch.object(r,'play_sound') as play,patch.object(r,'stop_sound'):
            r.sound(g);r.sound(g)
            g.events.append({'kind':'death_settled','y':112})
            r.sound(g);r.sound(g)
        self.assertEqual([call.args[0] for call in play.call_args_list],['parry3','fatal_hit','land_wood'])

    def test_volume_change_updates_already_playing_channels(self):
        with patch('bladegame.render.p2.audio_on',True), patch('bladegame.render.p2.Mix_Volume') as volume:
            self.renderer.set_volume(-.15)
        self.assertEqual(volume.call_count,6)
        self.assertEqual({call.args for call in volume.call_args_list},{(i,0) for i in range(6)})

    def test_muted_reward_is_not_replayed_after_unmuting(self):
        game=SimpleNamespace(state='reward',events=[])
        self.renderer.muted=True
        self.renderer.sound(game)
        self.renderer.muted=False
        with patch.object(self.renderer,'play_sound') as play:
            self.renderer.sound(game)
        play.assert_not_called()

    def test_mute_stops_current_sound_immediately(self):
        with patch('bladegame.render.p2.audio_on',True), patch('bladegame.render.p2.Mix_HaltChannel') as halt:
            self.renderer.toggle_mute()
        halt.assert_called_once_with(-1)
        self.assertTrue(self.renderer.muted)

    def test_combo_contacts_and_echo_use_distinct_audio_roles(self):
        self.renderer.sounds={k:object() for k in ('impact1','impact2','impact3','echo')}
        game=SimpleNamespace(state='playing',events=[
            {'kind':'enemy_hit','combo':i,'impact':'normal'} for i in (1,2,3)])
        game.events.append({'kind':'enemy_hit','combo':1,'impact':'echo'})
        with patch.object(self.renderer,'play_sound') as play:
            self.renderer.sound(game)
        self.assertEqual([c.args[0] for c in play.call_args_list],['impact1','impact2','impact3','echo'])
        self.assertNotEqual(Renderer.sound_channel('echo')[0],Renderer.sound_channel('impact1')[0])
        self.assertLess(Renderer.sound_channel('echo')[1],Renderer.sound_channel('impact1')[1])

    def test_footfalls_follow_run_beats_and_do_not_repeat_every_frame(self):
        p=SimpleNamespace(grounded=True,moving=True,action='idle',run_time=0.)
        g=SimpleNamespace(player=p,state='playing',stage_index=0,events=[])
        self.renderer.sounds={k:object() for k in ('footstep1','footstep2','land')}
        with patch.object(self.renderer,'play_sound') as play:
            previous=0.
            for time in (0.,.08,.20,.29,.40,.57):
                p.run_time=time;self.renderer.sound(g,time-previous)
                previous=time
            self.assertEqual([c.args[0] for c in play.call_args_list],['footstep1','footstep2','footstep1'])
            p.moving=False;self.renderer.sound(g)
            p.moving=True;p.grounded=False;self.renderer.sound(g)
            g.state='paused';p.grounded=True;self.renderer.sound(g)
            self.assertEqual(play.call_count,3)
        self.assertNotEqual(Renderer.sound_channel('footstep1')[0],Renderer.sound_channel('impact1')[0])

    def test_footfall_timing_uses_authored_contacts_and_pause_does_not_replay_one(self):
        p=SimpleNamespace(grounded=True,moving=True,action='idle',run_time=.08)
        g=SimpleNamespace(player=p,state='playing',stage_index=0,events=[])
        self.renderer.step_clock=(.56,(0.,.31))
        self.renderer.sounds={'footstep1':object(),'footstep2':object()}
        with patch.object(self.renderer,'play_sound') as play:
            self.renderer.sound(g,.08)
            g.state='paused';self.renderer.sound(g,.20)
            g.state='playing';p.run_time=.16;self.renderer.sound(g,.08)
            p.run_time=.29;self.renderer.sound(g,.13)
            self.assertEqual([c.args[0] for c in play.call_args_list],['footstep1'])
            p.run_time=.32;self.renderer.sound(g,.03)
            self.assertEqual([c.args[0] for c in play.call_args_list],['footstep1','footstep2'])

    def test_rapid_taps_do_not_sound_like_a_full_stride_and_land_uses_surface(self):
        from bladegame import config as C
        p=SimpleNamespace(grounded=True,moving=True,action='idle',run_time=.016,y=C.GROUND,facing=1)
        g=SimpleNamespace(player=p,state='playing',stage_index=C.FINAL_STAGE-1,events=[])
        self.renderer.sounds={k:object() for k in ('footstep1','footstep_wood1','land','land_wood')}
        with patch.object(self.renderer,'play_sound') as play:
            self.renderer.sound(g)
            for _ in range(2):
                p.moving=False;self.renderer.sound(g)
                p.moving=True;p.facing*=-1;self.renderer.sound(g)
            self.assertEqual([c.args[0] for c in play.call_args_list],['footstep_wood1'])
            g.events=[{'kind':'landed','y':274},{'kind':'landed','y':C.GROUND}]
            self.renderer.sound(g)
            self.assertEqual([c.args[0] for c in play.call_args_list],['footstep_wood1','land','land_wood'])

    def test_landing_owns_the_foley_channel_and_mute_does_not_replay_old_steps(self):
        p=SimpleNamespace(grounded=True,moving=True,action='idle',run_time=0.)
        g=SimpleNamespace(player=p,state='playing',events=[{'kind':'landed'}])
        self.renderer.sounds={k:object() for k in ('footstep1','land')}
        with patch.object(self.renderer,'play_sound') as play:
            self.renderer.sound(g)
            self.assertEqual([c.args[0] for c in play.call_args_list],['land'])
            self.renderer.muted=True;p.run_time=.3;self.renderer.sound(g)
            self.renderer.muted=False;self.renderer.sound(g)
            self.assertEqual(play.call_count,1)

    @patch('bladegame.config.INDOOR_SCORE',True)  # the indoor score is off in the shipped build; test it when on
    def test_sluice_hall_stone_foley_and_water_bed_leave_the_combat_cue_audible(self):
        from bladegame import config as C
        r=self.renderer
        r.sounds={key:object() for key in ('footstep1','footstep_wood1','land','land_wood','drop_ready')}
        r.music=(SimpleNamespace(wav='hall'),SimpleNamespace(wav='drums'))
        r.sluice_ambience=SimpleNamespace(wav='water')
        r.music_active=set();r.music_duck=0.
        r.channel_levels=[0.]*12
        game=Game(3);game.start();game.route='water';game._enter_stage(C.FINAL_STAGE-1)
        game.events=[]
        p=game.player;p.moving=True;p.run_time=.016
        with patch('bladegame.render.p2.Mix_PlayChannel',return_value=11) as loop, \
             patch('bladegame.render.p2.Mix_Volume'),patch.object(r,'play_sound') as play, \
             patch.object(r,'stop_sound'),patch('bladegame.render.p2.audio_on',True), \
             patch('bladegame.render.p2.Mix_HaltChannel'):
            r.sound(game)
            play.assert_called_once_with('footstep1')
            p.moving=False
            for _ in range(60):r.sound(game)
            loop.assert_any_call(11,'water',-1)
            regular=r.channel_levels[11]
            game.events=[{'kind':'enemy_warning','enemy':game.living[0].uid,'pattern':'drop','x':600.}]
            r.sound(game)
            self.assertIn('drop_ready',[call.args[0] for call in play.call_args_list])
            self.assertTrue(0<r.channel_levels[11]<regular)
            r.toggle_mute()
            self.assertEqual(r.channel_levels[11],0.)
            r.toggle_mute()
            r.sound(game)
            self.assertGreater(r.channel_levels[11],0.)
            game._enter_stage(C.FINAL_STAGE)
            for _ in range(60):r.sound(game)
            self.assertEqual(r.channel_levels[11],0.)
            self.assertNotIn(11,r.music_active)


    @patch('bladegame.config.INDOOR_SCORE',True)
    def test_indoor_score_keeps_position_through_reward_and_ducks_for_cues(self):
        r=self.renderer
        r.sounds={}
        r.music=(SimpleNamespace(wav='hall'),SimpleNamespace(wav='drums'))
        r.music_active=set();r.music_duck=0.
        r.channel_levels=[0.]*10
        g=SimpleNamespace(stage_index=3,state='playing',events=[],enemies=[])
        with patch('bladegame.render.p2.Mix_PlayChannel',return_value=8) as play, \
             patch('bladegame.render.p2.Mix_Volume'), patch.object(r,'stop_sound') as stop:
            for _ in range(60):r.sound(g)
            hall=r.channel_levels[8]
            self.assertGreater(hall,0)
            self.assertEqual(r.channel_levels[9],0)
            g.state='reward'
            for _ in range(60):r.sound(g)
            self.assertGreater(r.channel_levels[8],0)
            self.assertLess(r.channel_levels[8],hall)
            play.assert_called_once_with(8,'hall',-1)
            g.state='playing';g.stage_index=4
            boss=SimpleNamespace(alive=True,boss=True,phase=1)
            g.enemies=[boss]
            for _ in range(60):r.sound(g)
            self.assertEqual(r.channel_levels[9],0)
            boss.phase=2
            for _ in range(60):r.sound(g)
            self.assertGreater(r.channel_levels[9],0)
            regular=r.channel_levels[8:]
            g.events.append({'kind':'enemy_release','attack':'thrust'})
            for _ in range(6):r.sound(g)
            self.assertLess(r.channel_levels[8],regular[0])
            self.assertLess(r.channel_levels[9],regular[1])
            for _ in range(60):r.sound(g)
            self.assertEqual(r.channel_levels[8:],regular)
            self.assertEqual([call.args[0] for call in play.call_args_list],[8,9])
            g.state='clear'
            for _ in range(60):r.sound(g)
            self.assertEqual(r.channel_levels[8:],[0.,0.])
            self.assertEqual([call.args[0] for call in stop.call_args_list],[8,9])

    def test_without_indoor_score_the_wind_runs_through_every_stage_and_no_music_plays(self):
        from bladegame import config as C
        r=self.renderer
        r.music=(SimpleNamespace(wav='hall'),SimpleNamespace(wav='drums'))
        r.music_active=set();r.music_duck=0.;r.channel_levels=[0.]*12
        r.ambience=SimpleNamespace(wav='wind');r.ambience_active=False;r.muted=False
        with patch('bladegame.render.p2.Mix_PlayChannel',return_value=8) as play, \
             patch('bladegame.render.p2.Mix_FadeInChannel',return_value=7) as fade, \
             patch('bladegame.render.p2.Mix_Volume'):
            for stage in range(len(C.STAGES)):
                g=SimpleNamespace(stage_index=stage,state='playing',events=[],enemies=[],route='')
                r.update_music(g,1/60,False);r.update_ambience(g)
                self.assertGreater(r.channel_levels[7],0,stage)
            play.assert_not_called()
            self.assertEqual(fade.call_count,1)

    def test_special_warnings_pan_from_the_enemy_and_skip_expired_events(self):
        r=self.renderer
        r.sounds={'sweep_ready':object(),'drop_ready':object()}
        player=SimpleNamespace(x=400,grounded=True,moving=False,action='idle')
        g=SimpleNamespace(state='playing',player=player,events=[])
        with patch.object(r,'play_sound') as play,patch.object(r,'stop_sound') as stop:
            early={'kind':'enemy_warning','pattern':'sweep','enemy':1,'x':200}
            g.events=[early,{'kind':'enemy_release','attack':'sweep','enemy':1}]
            r.sound(g)
            play.assert_not_called()
            stop.assert_not_called()
            g.events.append({'kind':'enemy_warning','pattern':'drop','enemy':2,'x':620})
            r.sound(g);r.sound(g)
            play.assert_called_once_with('drop_ready',pan=220)

    def test_melee_prepare_cue_is_only_for_a_reachable_enemy_behind(self):
        for offset,warning in ((-96,True),(96,False),(-300,False)):
            with self.subTest(offset=offset):
                g=Game(9);g.start()
                g.player.x=640
                enemy=Enemy(99,'sword',g.player.x+offset)
                g.enemies=[enemy]
                g._windup(enemy)
                for _ in range(60):g.tick(1/120)
                warnings=[e for e in g.events if e['kind']=='enemy_warning' and e['pattern']=='rear']
                self.assertEqual(bool(warnings),warning)

    def test_release_uses_attacker_position_and_interrupted_warning_stops(self):
        r=self.renderer
        r.sounds={name:object() for name in ('enemy_swing','rear_ready')}
        player=SimpleNamespace(x=400,grounded=True,moving=False,action='idle')
        enemy=SimpleNamespace(uid=1,alive=True,state='windup')
        g=SimpleNamespace(state='playing',player=player,enemies=[enemy],events=[
            {'kind':'enemy_warning','pattern':'rear','enemy':1,'x':300}])
        with patch.object(r,'play_sound') as play,patch.object(r,'stop_sound') as stop:
            r.sound(g)
            play.assert_called_once_with('rear_ready',pan=-100)
            enemy.state='stunned'
            r.sound(g)
            stop.assert_called_once_with(10)
            g.events.append({'kind':'enemy_release','attack':'slash','enemy':2,'x':490})
            r.sound(g)
            play.assert_called_with('enemy_swing',pan=90)

    def test_mixer_keeps_a_center_channel_when_warning_is_panned(self):
        r=self.renderer;r.channel_levels=[0.]*11
        r.sounds={'drop_ready':SimpleNamespace(wav='drop')}
        with patch('bladegame.render.p2.Mix_SetPanning') as pan, \
             patch('bladegame.render.p2.Mix_Volume'),patch('bladegame.render.p2.Mix_PlayChannel'):
            r.play_sound('drop_ready',pan=-260)
            pan.assert_called_once_with(10,255,115)


if __name__=='__main__': unittest.main()
