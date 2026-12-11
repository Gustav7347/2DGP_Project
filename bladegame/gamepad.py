"""SDL controller events and their gameplay/menu bindings."""
import ctypes


def events(sdl):
    event=sdl.SDL_Event()
    while sdl.SDL_PollEvent(ctypes.byref(event)):
        yield event


def stick_direction(value,previous):
    limit=9000 if previous and value*previous>0 else 13000
    return (1 if value>0 else -1) if abs(value)>=limit else 0


class Gamepad:
    def __init__(self,sdl):
        self.sdl=sdl
        self.handle=None
        self.instance=None
        self.enabled=sdl.SDL_InitSubSystem(sdl.SDL_INIT_GAMECONTROLLER)==0
        self.clear()
        self.buttons={sdl.SDL_CONTROLLER_BUTTON_A:'confirm',sdl.SDL_CONTROLLER_BUTTON_B:'back',
                      sdl.SDL_CONTROLLER_BUTTON_X:'attack',sdl.SDL_CONTROLLER_BUTTON_Y:'heal',
                      sdl.SDL_CONTROLLER_BUTTON_RIGHTSHOULDER:'parry',
                      sdl.SDL_CONTROLLER_BUTTON_LEFTSHOULDER:'skill',sdl.SDL_CONTROLLER_BUTTON_START:'pause',
                      sdl.SDL_CONTROLLER_BUTTON_BACK:'help',sdl.SDL_CONTROLLER_BUTTON_DPAD_LEFT:'left',
                      sdl.SDL_CONTROLLER_BUTTON_DPAD_RIGHT:'right',sdl.SDL_CONTROLLER_BUTTON_DPAD_UP:'up',
                      sdl.SDL_CONTROLLER_BUTTON_DPAD_DOWN:'down'}
        if self.enabled:self.connect()

    def clear(self):
        self.held=set()
        self.x=self.y=0

    def connect(self):
        sdl=self.sdl
        for index in range(sdl.SDL_NumJoysticks()):
            if not sdl.SDL_IsGameController(index):continue
            handle=sdl.SDL_GameControllerOpen(index)
            if handle:
                self.handle=handle
                self.instance=sdl.SDL_JoystickInstanceID(sdl.SDL_GameControllerGetJoystick(handle))
                return

    def close(self):
        if self.handle:self.sdl.SDL_GameControllerClose(self.handle)
        self.handle=self.instance=None
        self.clear()

    @property
    def move(self):
        if self.held.intersection(('left','right')):
            return int('right' in self.held)-int('left' in self.held)
        return self.x

    def command(self,event,focused):
        if not self.enabled:return
        sdl=self.sdl
        if event.type==sdl.SDL_CONTROLLERDEVICEADDED and not self.handle:
            self.connect()
            if focused and self.handle:return 'connected'
        if event.type==sdl.SDL_CONTROLLERDEVICEREMOVED and event.cdevice.which==self.instance:
            self.close()
            self.connect()
            return 'disconnect'
        if not focused or self.instance is None:return
        if event.type in (sdl.SDL_CONTROLLERBUTTONDOWN,sdl.SDL_CONTROLLERBUTTONUP) and event.cbutton.which==self.instance:
            action=self.buttons.get(event.cbutton.button)
            if event.type==sdl.SDL_CONTROLLERBUTTONUP:self.held.discard(action)
            elif action and action not in self.held:
                self.held.add(action)
                return action
        if event.type==sdl.SDL_CONTROLLERAXISMOTION and event.caxis.which==self.instance:
            axis=event.caxis.axis
            if axis==sdl.SDL_CONTROLLER_AXIS_LEFTX:
                value=stick_direction(event.caxis.value,self.x)
                changed=value!=self.x
                self.x=value
                if changed and value:return 'right' if value>0 else 'left'
            elif axis==sdl.SDL_CONTROLLER_AXIS_LEFTY:
                value=stick_direction(event.caxis.value,self.y)
                changed=value!=self.y
                self.y=value
                if changed and value:return 'down' if value>0 else 'up'


def use_gamepad(command,game,renderer,controls):
    """Route a controller edge through the same menu and combat exits."""
    ui=renderer.ui
    if command=='disconnect':
        if renderer.gamepad_active:ui.focus_lost(game)
        renderer.gamepad_active=False
        return True
    renderer.gamepad_active=True
    if command=='connected':return True
    if command=='help' and (game.state!='dead' or game.result_visible) and game.ending_left<=0:
        ui.open_help(game)
    elif command in ('back','pause'):
        if ui.page!='main':ui.back(game)
        elif command=='back' and ui.return_to_style(game):pass
        elif game.ending_left>0:ui.activate(game,renderer,0)
        elif game.state=='reward' and (game.practice_drill or game.gauntlet_round==0 and not game.gauntlet_kit):
            game.state='title';ui.focus=ui.reward_focus=0
        elif game.result_visible:
            if command=='back':game.state='title';ui.focus=0
        else:game.toggle_pause();ui.focus=0
    elif game.state=='reward' and ui.page=='main':
        if command in ('left','right'):
            ui.reward_focus=(ui.reward_focus+(1 if command=='right' else -1))%len(game.choices)
        elif command=='confirm':
            game.choose(ui.reward_focus)
            ui.reward_focus=0
    elif buttons:=ui.buttons(game):
        if command in ('up','down'):
            ui.focus=(ui.focus+(1 if command=='down' else -1))%len(buttons)
        elif command=='confirm':
            return ui.activate(game,renderer)
        elif command in ('left','right') and ui.page=='settings' and buttons[ui.focus][0]=='volume':
            ui.activate(game,renderer,adjust=1 if command=='right' else -1)
    elif game.state=='playing':
        action='jump' if command=='confirm' else command
        if action in ('jump','attack','parry','heal','skill'):setattr(controls,action,True)
    return True
