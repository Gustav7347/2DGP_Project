"""SDL menu-path checks with explicit reward/death fixtures; not a playthrough."""
import ctypes
from . import config as C


class UICheck:
    def __init__(self):
        self.seen={key:False for key in ('mouse_hover','help','settings','volume','mute','shake','hints','start','help_pauses','help_returns','mouse_settings','reward_help','reward_modal','reward_number','reward_enter','reward_return','reward_keyboard','result_title','mouse_start','bindings','binding_capture','binding_change','bound_attack')}
        self.seen.update(opening_trial_click=False,opening_rest_key=False)
        self.seen.update(practice_menu=False,practice_select=False,practice_back=False)
        self.seen.update(ending_enter=False,ending_click=False,ending_escape=False,fourth_reward_key=False,new_fusion_click=False)
        self.seen.update(airborne_retry_blocked=False,grounded_retry_accepted=False)
        self.seen.update(waterway_choice=False,floodguard_practice=False,seal_prism_choice=False)
        self.seen.update(boss_practice_unlock=False,boss_rematch_click=False,boss_rematch_retry=False,
                         boss_practice_title_menu=False,boss_practice_route_key=False)
        self.seen.update(style_back_key=False,style_back_mouse=False,style_revision_confirm=False)
        self.seen.update(modes_open=False,modes_back=False)

    def feed(self,frame,sdl):
        if frame==1:
            event=sdl.SDL_Event();event.type=sdl.SDL_MOUSEMOTION
            event.motion.x=300;event.motion.y=720-325;sdl.SDL_PushEvent(ctypes.byref(event))
        keys={6:'F1',8:'ESCAPE',10:'DOWN',11:'DOWN',14:'RETURN',18:'LEFT',
              20:'DOWN',22:'RETURN',24:'DOWN',26:'RETURN',28:'DOWN',30:'RETURN',34:'ESCAPE',38:'RETURN',
              44:'F1',48:'ESCAPE',52:'ESCAPE',60:'ESCAPE',64:'RETURN',90:'F1',91:'RIGHT',92:'2',93:'RETURN',94:'F1',95:'ESCAPE',96:'RIGHT',98:'RETURN',100:'RETURN',110:'t',116:'ESCAPE',127:'j',129:'ESCAPE',131:'ESCAPE',133:'ESCAPE',135:'j',141:'1',147:'ESCAPE',151:'ESCAPE',155:'RETURN',161:'ESCAPE',162:'t',169:'4',177:'RETURN',252:'RETURN',257:'3',264:'4',269:'4'}
        keys.update({285:'ESCAPE',287:'r',291:'ESCAPE',297:'3'})
        keys.update({303:'2',305:'ESCAPE',307:'RETURN',311:'3',313:'3',317:'DOWN',319:'RETURN',321:'ESCAPE'})
        if frame in keys:
            for kind in (sdl.SDL_KEYDOWN,sdl.SDL_KEYUP):
                event=sdl.SDL_Event();event.type=kind;event.key.keysym.sym=getattr(sdl,'SDLK_'+keys[frame]);event.key.repeat=0
                sdl.SDL_PushEvent(ctypes.byref(event))
        clicks={56:(640,291),91:(640,350),114:(300,325),118:(640,291),120:(620,235),125:(620,355),138:(780,350),143:(350,270),144:(350,300),145:(500,350),149:(640,229),158:(1100,60),173:(780,350)}
        clicks.update({281:(640,168),293:(640,100),294:(310,270),295:(310,250)})
        clicks[309]=(1050,154)
        if frame in clicks:
            x,y=clicks[frame]
            for kind in (sdl.SDL_MOUSEBUTTONDOWN,sdl.SDL_MOUSEBUTTONUP):
                event=sdl.SDL_Event();event.type=kind;event.button.button=sdl.SDL_BUTTON_LEFT
                event.button.x=x;event.button.y=720-y;sdl.SDL_PushEvent(ctypes.byref(event))
        if frame==324:
            event=sdl.SDL_Event();event.type=sdl.SDL_QUIT;sdl.SDL_PushEvent(ctypes.byref(event))

    def observe(self,frame,game,renderer):
        ui=renderer.ui
        checks={1:('mouse_hover',game.state=='title' and ui.page=='main' and ui.focus==0),
                6:('help',ui.page=='help'),14:('settings',ui.page=='settings'),18:('volume',abs(renderer.volume-.1)<1e-8),
                22:('mute',renderer.muted),26:('shake',not renderer.shake_enabled),30:('hints',not renderer.hints_enabled),
                38:('start',game.state=='playing'),44:('help_pauses',game.state=='paused' and ui.page=='help'),
                48:('help_returns',game.state=='playing' and ui.page=='main'),56:('mouse_settings',ui.page=='settings'),
                90:('reward_help',game.state=='reward' and ui.page=='help'),
                91:('reward_modal',game.state=='reward' and ui.reward_focus==0),
                92:('reward_number',game.state=='reward' and ui.page=='help' and ui.reward_focus==0),
                93:('reward_enter',game.state=='reward' and ui.page=='main' and ui.reward_focus==0),
                95:('reward_return',game.state=='reward' and ui.page=='main'),
                100:('reward_keyboard',game.stage_index==1 and game.player.style=='moon'),110:('result_title',game.state=='title'),
                114:('mouse_start',game.state=='playing' and game.stage_index==0),
                120:('bindings',ui.page=='bindings'),
                125:('binding_capture',ui.binding_target=='attack'),
                127:('binding_change',renderer.bindings['attack']==ord('j')),
                135:('bound_attack',game.state=='playing' and game.player.action=='attack'),
                138:('opening_trial_click',game.state=='playing' and game.opening_path=='opening_trial' and game.next_encounter is not None),
                141:('opening_rest_key',game.state=='reward' and game.opening_path=='opening_rest' and set(game.choices)==set(C.STYLES) and game.player.hp==84),
                144:('practice_menu',game.state=='reward' and tuple(game.choices)==tuple(C.PRACTICE_DRILLS)),
                145:('practice_select',game.state=='playing' and game.practice_drill=='practice_spear'),
                151:('practice_back',game.state=='title'),
                155:('ending_enter',game.state=='clear' and game.result_visible and ui.gauntlet_unlocked),
                158:('ending_click',game.state=='clear' and game.result_visible and ui.gauntlet_unlocked),
                161:('ending_escape',game.state=='clear' and game.result_visible and ui.gauntlet_unlocked),
                169:('fourth_reward_key',game.stage_index==3 and 'echo' in game.player.augments),
                173:('new_fusion_click',game.stage_index==3 and game.player.prism_fusion=='wave_dive'),
                177:('airborne_retry_blocked',game.state=='dead' and not game.player.grounded and not game.result_visible),
                252:('grounded_retry_accepted',game.state=='playing' and game.stage_index==0 and game.player.hp==C.MAX_HP),
                257:('waterway_choice',game.state=='playing' and game.stage_index==1 and game.route=='water'),
                264:('floodguard_practice',game.state=='playing' and game.practice_drill=='practice_floodguard'
                     and len(game.living)==1 and game.living[0].duel=='floodguard'),
                269:('seal_prism_choice',game.state=='playing' and game.mode=='chaos' and game.player.prism=='seal'),
                276:('boss_practice_unlock',ui.boss_practice_unlocked and not ui.gauntlet_unlocked),
                281:('boss_rematch_click',game.state=='playing' and game.boss_practice and game.route=='upper'
                     and game.living[0].phase==2 and game.player.style=='blood'),
                287:('boss_rematch_retry',game.state=='playing' and game.boss_practice and game.stage_time<.04
                     and game.living[0].phase==2),
                295:('boss_practice_title_menu',game.state=='reward' and tuple(game.choices)==tuple(C.BOSS_PRACTICE)),
                297:('boss_practice_route_key',game.state=='playing' and game.boss_practice
                     and game.route=='water' and game.living[0].phase==2),
                319:('modes_open',game.state=='title' and ui.page=='modes' and ui.focus==0),
                321:('modes_back',game.state=='title' and ui.page=='main' and ui.buttons(game)[ui.focus][0]=='modes')}
        if frame in checks:
            name,result=checks[frame];self.seen[name]=result
        if frame in (305,309):
            key='style_back_key' if frame==305 else 'style_back_mouse'
            self.seen[key]=game.choices==list(C.STYLES) and game.choices[ui.reward_focus]=='moon'
        if frame==313:
            self.seen['style_revision_confirm']=game.stage_index==1 and game.route=='water' and game.player.style=='chain'
        if frame==301:
            game.start('normal');game.state='reward';game.choices=list(C.STYLES);ui.reward_focus=0
        if frame==315:game.state='title';ui.page='main';ui.focus=0
        if frame==89:
            game.state='reward';game.stage_index=0;game.choices=['blood','moon','chain'];ui.reward_focus=0
        if frame==105:
            game._hurt_player(9999,ignore_invulnerability=True);game.player.action_time=1.
        if frame in (137,140):
            game.state='reward';game.wave_index=1;game.enemies=[];game.opening_path='';game.player.hp=60
            game.clear_wait=C.CLEAR_WAIT;game.choices=list(C.OPENING_PATHS);ui.reward_focus=0
        if frame==142:game.state='title';ui.focus=0
        if frame in (153,156,159):
            game.start('normal');game._enter_stage(C.FINAL_STAGE)
            game.enemies=[];game._check_progress(C.CLEAR_WAIT)
            ui.focus=0
        if frame in (168,172):
            game.start('chaos');game.choose(0);game.route='lower'
            game._enter_stage(2)
            game.state='reward';game.choices=[*C.PRISM_FUSIONS['wave'],'echo']
            ui.page='main';ui.reward_focus=0
        if frame==176:
            game.start('normal');game._enter_stage(C.FINAL_STAGE)
            game.player.y=C.GROUND+120
            game.player.grounded=False
            game._hurt_player(999,ignore_invulnerability=True,enemy=game.living[0])
            ui.page='main';ui.focus=0
        if frame==256:
            game.state='reward';game.choices=list(C.ROUTES);ui.reward_focus=0
        if frame==262:game.start('practice')
        if frame==267:game.start('chaos')
        if frame==275:
            ui.boss_practice_unlocked=ui.gauntlet_unlocked=False
            ui.gauntlet_best_ms=0
            game.start('normal');game.route='upper';game.player.style='blood'
            game._enter_stage(C.FINAL_STAGE)
        if frame==279:
            boss,=game.living
            boss.phase=2
            game._hurt_player(999,ignore_invulnerability=True,enemy=boss)
            game.player.action_time=C.DEATH_RESULT+.1

    def verify(self):
        if not all(self.seen.values()):raise AssertionError(self.seen)
        return self.seen
