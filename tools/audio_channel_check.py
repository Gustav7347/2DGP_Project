"""Check actual SDL mixer voice ownership at zero volume, without user playback."""
from pathlib import Path
import argparse,json,sys

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--report',type=Path,required=True);args=parser.parse_args()
    from types import SimpleNamespace
    from pico2d import pico2d as p2
    from bladegame.render import Renderer
    from bladegame.config import FINAL_STAGE
    from bladegame.core import Game
    p2.open_canvas(1280,720);p2.SDL_HideWindow(p2.window)
    try:
        if not p2.audio_on:raise RuntimeError('Audio device unavailable: not verified')
        r=Renderer();r.volume=0.
        assert p2.Mix_AllocateChannels(-1)>=12
        r.play_sound('swing1');r.play_sound('impact1');r.play_sound('echo');r.play_sound('footstep1')
        r.play_sound('enemy_thrust')
        before=[int(p2.Mix_Playing(i)) for i in range(7)]
        assert before[0] and before[1] and before[4] and before[5] and before[6],before
        r.sound(SimpleNamespace(state='playing',events=[{'kind':'parry'}]))
        after=[int(p2.Mix_Playing(i)) for i in range(7)]
        assert not after[0] and after[1] and after[2] and after[4] and after[5] and not after[6],after
        r.toggle_mute();assert not p2.Mix_Playing(-1)
        r.toggle_mute()
        r.volume=.15
        r.ambience.set_volume(0)
        for track in r.music:track.set_volume(0)
        scene=SimpleNamespace(state='playing',stage_index=1,route='upper',events=[])
        r.sound(scene);assert p2.Mix_Playing(7)
        p2.SDL_Delay(270)
        scene.stage_index=3
        r.sound(scene);assert p2.Mix_FadingChannel(7)==p2.MIX_FADING_OUT
        assert p2.Mix_Playing(8) and not p2.Mix_Playing(9)
        p2.SDL_Delay(360)
        assert not p2.Mix_Playing(7)
        scene.stage_index=4
        scene.enemies=[SimpleNamespace(alive=True,boss=True,phase=1)]
        for _ in range(30):r.sound(scene)
        assert not p2.Mix_Playing(9)
        scene.enemies[0].phase=2
        for _ in range(30):r.sound(scene)
        assert p2.Mix_Playing(8) and p2.Mix_Playing(9)
        regular=[p2.Mix_Volume(channel,-1) for channel in (8,9)]
        scene.events=[{'kind':'enemy_release','attack':'thrust'}]
        r.sounds['enemy_thrust'].set_volume(0)
        for _ in range(6):r.sound(scene)
        lowered=[p2.Mix_Volume(channel,-1) for channel in (8,9)]
        assert all(0<low<full for low,full in zip(lowered,regular)),(lowered,regular)
        assert p2.Mix_Playing(6)
        for _ in range(60):r.sound(scene)
        assert [p2.Mix_Volume(channel,-1) for channel in (8,9)]==regular
        scene.state='paused'
        for _ in range(60):r.sound(scene)
        assert p2.Mix_Playing(8) and p2.Mix_Playing(9)
        assert 0<p2.Mix_Volume(9,-1)<regular[1]
        r.toggle_mute();assert not p2.Mix_Playing(-1)
        r.toggle_mute();r.sound(scene)
        assert p2.Mix_Playing(8) and p2.Mix_Playing(9)
        scene.state='clear'
        for _ in range(60):r.sound(scene)
        assert not p2.Mix_Playing(8) and not p2.Mix_Playing(9)
        scene.state='playing'
        scene.stage_index=0
        r.sound(scene);assert p2.Mix_Playing(7)
        r.toggle_mute();assert not p2.Mix_Playing(-1)
        r.toggle_mute()
        r.volume=0.
        player=SimpleNamespace(x=300,grounded=True,moving=False,action='idle')
        event={'kind':'enemy_warning','pattern':'sweep','enemy':1,'x':100}
        scene.player=player;scene.events=[event]
        r.sound(scene);assert p2.Mix_Playing(10)
        scene.events.append({'kind':'enemy_release','attack':'sweep','enemy':1})
        r.sound(scene);assert not p2.Mix_Playing(10) and p2.Mix_Playing(6)
        scene.events.append({'kind':'parry'})
        r.sound(scene);assert p2.Mix_Playing(2) and not p2.Mix_Playing(6)
        source=SimpleNamespace(uid=2,alive=True,state='windup')
        scene.enemies=[source]
        scene.events.append({'kind':'enemy_warning','pattern':'rear','enemy':2,'x':200})
        r.sound(scene);assert p2.Mix_Playing(10)
        scene.events.append({'kind':'enemy_release','attack':'slash','enemy':3,'x':400})
        r.sound(scene);assert p2.Mix_Playing(10) and p2.Mix_Playing(6)
        source.state='stunned'
        r.sound(scene);assert not p2.Mix_Playing(10)
        hall=Game(3);hall.start();hall.route='water';hall._enter_stage(FINAL_STAGE-1)
        r.volume=.15
        r.sluice_ambience.set_volume(0)
        r.sounds['drop_ready'].set_volume(0)
        for _ in range(42):r.sound(hall)
        water=p2.Mix_Volume(11,-1)
        assert p2.Mix_Playing(11) and water>0
        hall.event('enemy_warning',enemy=hall.living[0].uid,pattern='drop',x=600)
        r.sound(hall)
        assert p2.Mix_Playing(10) and 0<p2.Mix_Volume(11,-1)<water
        r.toggle_mute();assert not p2.Mix_Playing(11)
        r.toggle_mute();r.sound(hall);assert p2.Mix_Playing(11)
        hall._enter_stage(FINAL_STAGE)
        for _ in range(42):r.sound(hall)
        assert not p2.Mix_Playing(11)
        result={'status':'passed','purpose':'zero-volume SDL mixer routing; not listening assessment',
                'before_parry':before,'after_parry':after,'mute_stops_all':True,'echo_preserves_contact':True,
                'foley_preserves_contact':True,'ambience_fades_indoors_and_stops_on_mute':True,
                'music_phase_2':True,'music_lowered_during_cues':lowered,'music_recovered':regular,
                'music_quieter_during_pause':True,'music_ends_at_result':True,'music_resumes_on_unmute':True,
                'warning_own_channel_ends_at_release':True,'only_matching_warning_interruption_stops_cue':True,
                'sluice_loop_ducks_for_warning_resumes_on_unmute_and_ends_at_dojo':True}
        args.report.parent.mkdir(parents=True,exist_ok=True)
        args.report.write_text(json.dumps(result,indent=2),'utf-8');print(json.dumps(result))
    finally:p2.close_canvas()


if __name__=='__main__':main()
