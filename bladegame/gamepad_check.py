"""Drive the real SDL event queue via a virtual controller for local QA."""
from . import config as C


class PadCheck:
    def __init__(self,sdl):
        self.sdl=sdl
        sdl.SDL_SetHint(b'SDL_JOYSTICK_ALLOW_BACKGROUND_EVENTS',b'1')
        self.device=None
        self.joystick=None
        self.attach()
        self.seen={}

    def attach(self):
        sdl=self.sdl
        self.device=sdl.SDL_JoystickAttachVirtual(sdl.SDL_JOYSTICK_TYPE_GAMECONTROLLER,
                                                  sdl.SDL_CONTROLLER_AXIS_MAX,sdl.SDL_CONTROLLER_BUTTON_MAX,0)
        assert self.device>=0 and sdl.SDL_IsGameController(self.device)
        self.joystick=sdl.SDL_JoystickOpen(self.device)
        assert self.joystick

    def close(self):
        if self.joystick:self.sdl.SDL_JoystickClose(self.joystick)
        if self.device is not None:self.sdl.SDL_JoystickDetachVirtual(self.device)
        self.joystick=self.device=None

    def feed(self,frame,game):
        sdl=self.sdl
        if frame==43:
            p=game.player;p.x=600
            enemy,=game.living
            game._windup(enemy);enemy.timer=.10
        if frame==164:game.player.hp=70.
        if frame==279:self.close()
        if frame==286:self.attach()
        axes={8:3500,18:22000,33:10500,39:8500,42:0,276:19000,292:0}
        if frame in axes:
            assert sdl.SDL_JoystickSetVirtualAxis(self.joystick,sdl.SDL_CONTROLLER_AXIS_LEFTX,axes[frame])==0
        taps={2:'A',43:'RIGHTSHOULDER',57:'X',144:'DPAD_RIGHT',148:'A',154:'A',167:'Y',208:'Y',
              261:'START',265:'BACK',270:'B',273:'START',290:'START'}
        if frame in taps or frame-1 in taps:
            name=taps[frame] if frame in taps else taps[frame-1]
            button=getattr(sdl,'SDL_CONTROLLER_BUTTON_'+name)
            assert sdl.SDL_JoystickSetVirtualButton(self.joystick,button,int(frame in taps))==0
        sdl.SDL_JoystickUpdate()

    def observe(self,frame,game,renderer,pad):
        p=game.player
        if frame==3:self.seen['title_confirm']=game.state=='playing' and renderer.gamepad_active
        if frame==16:self.seen['drift_ignored']=p.x==160
        if frame==32:self.seen['stick_move']=p.x>205
        if frame==36:self.seen['hysteresis']=pad.move==1
        if frame==41:self.seen['stick_released']=pad.move==0
        if frame==52:self.seen['parry_contact']=p.parries==1 and p.hp==C.MAX_HP
        if frame==142:self.seen['riposte_kill']=game.state=='reward' and p.kills==1
        if frame==146:self.seen['reward_navigate']=renderer.ui.reward_focus==1
        if frame==151:self.seen['reward_confirm']=game.state=='playing' and 'flow' in p.augments
        if frame==157:self.seen['jump']=p.y>C.GROUND+10
        if frame==168:self.seen['air_heal_ignored']=p.heals==1 and p.action!='heal' and not p.grounded
        if frame==260:self.seen['heal']=p.heals==0 and any(e['kind']=='healed' for e in game.events)
        if frame==262:self.seen['pause']=game.state=='paused'
        if frame==266:self.seen['help']=renderer.ui.page=='help'
        if frame==271:self.seen['back']=renderer.ui.page=='main'
        if frame==274:self.seen['resume']=game.state=='playing'
        if frame==280:self.seen['disconnect_pauses']=game.state=='paused' and pad.move==0 and not renderer.gamepad_active
        if frame==293:self.seen['reconnect']=game.state=='playing' and renderer.gamepad_active

    @staticmethod
    def capture_name(frame):
        return {48:'pad-parry',71:'pad-counter',146:'pad-reward',262:'pad-pause',266:'pad-help'}.get(frame)

    def verify(self):
        if len(self.seen)!=18 or not all(self.seen.values()):raise AssertionError(self.seen)
        return self.seen
