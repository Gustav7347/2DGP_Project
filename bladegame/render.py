"""pico2d presentation. Simulation never depends on rendering."""
from pathlib import Path
import ctypes, json, math, os, struct, zlib
from pico2d import pico2d as p2
from . import config as C
from .motion import blade_edge,run_contact,run_touchdown,run_weight,grip_travel,sample_frame,blade_angle,blade_ribbon,attack_pose_time,counter_pose_time,parry_pose_time,parry_contact,deflect_frame,held_blade_angle
from .motion import run_footfall,run_footfall_clock
from .artset import overlay, hero_overlay
from . import smooth as smoothsheets
from .vfx import Effects as VfxEffects, crescent as vfx_crescent
from .motion import plant_shift,plant_leg
from .motion import augment_player_pose,breathing,deflected_reach,falling_death_pose,run_feet,run_knee,smooth,walk_contact,landing_squash
from .motion import enemy_sprite_family, rebuilt_enemy_pose, sword_carry_pose, attack_recover_pose
from .interface import Interface,choice_detail,combat_status,last_hit_text
from .presentation import GameUI

ROOT=Path(__file__).resolve().parents[1]
ASSETS=ROOT/'assets'
INK=(224,226,222)
MUTED=(157,173,182)
GOLD=(222,180,108)
RED=(185,66,65)
TEAL=(91,205,193)
WARNING_CHANNEL=10
SLUICE_CHANNEL=11
MIN_FOOTFALL_GAP=.12


def wooden_floor(game,height):
    return (getattr(game,'stage_index',0)>=C.FINAL_STAGE-1 and height<=C.GROUND+.5
            and not getattr(game,'stage',{}).get('stone_floor'))


def box(x,y,w,h,color,alpha=255,outline=False):
    p2.draw_rectangle(x,y,x+w,y+h,*color,alpha,filled=not outline)


class Renderer:
    def __init__(self):
        font_root=ASSETS/'fonts'
        sizes={15:20,16:16,18:20,20:20,21:24,24:24,25:24,32:36,36:36,44:48,48:48,62:72,72:72,96:96}
        self.fonts={size:p2.load_font(str(font_root/'Galmuri11.ttf'),actual) for size,actual in sizes.items()}
        self.display_fonts={size:p2.load_font(str(font_root/'Galmuri11-Bold.ttf'),actual if actual!=20 else 24) for size,actual in sizes.items()}
        art=lambda data,kind,name:overlay(data,kind,name,C.ART_SET,ASSETS)
        self.hero_data=art(json.loads((ASSETS/'player'/'animations.json').read_text('utf-8')),'player','animations.json')
        self.hero_data['animations'].update(art(json.loads((ASSETS/'player'/'air-cuts.json').read_text('utf-8')),'player','air-cuts.json'))
        if C.ART_SET=='v14':hero_overlay(self.hero_data['animations'],ASSETS,C.HERO_ART)
        # The art is matched in a 148 px basis; growing every referenceBodyHeight shrinks the hero as one piece,
        # so grip/tip, foot plants and effects (all divided by it) stay on the drawn body.
        for clip in {id(a):a for a in self.hero_data['animations'].values()}.values():
            clip['referenceBodyHeight']*=148/C.HERO_HEIGHT
        self.run_parts=json.loads((ASSETS/'player'/'run-parts.json').read_text('utf-8'))
        self.duel_atlases=json.loads((ASSETS/'player'/'augment-poses.json').read_text('utf-8'))
        self.duel_images={key:p2.load_image(str(ASSETS/data['file'])) for key,data in self.duel_atlases.items()}
        self.enemy_deflected_sword=p2.load_image(str(ASSETS/'player'/'sword.png'))
        hero_images={v['file'] for v in self.hero_data['animations'].values()}
        hero_scales=smoothsheets.sheet_scales([('player',self.hero_data['animations'])])
        sheets={file:smoothsheets.load(p2,'player',file,hero_scales.get(('player',file)),C.SMOOTH_SPRITES) for file in hero_images}
        self.hero={name:sheets[a['file']] for name,a in self.hero_data['animations'].items()}
        self.enemy_data=art(json.loads((ASSETS/'enemies'/'animations.json').read_text('utf-8')),'enemies','animations.json')
        self.enemy_data.update(art(json.loads((ASSETS/'enemies'/'sentinel-registration.json').read_text('utf-8')),'enemies','sentinel-registration.json'))
        self.enemy_data.update(art(json.loads((ASSETS/'enemies'/'floodguard-registration.json').read_text('utf-8')),'enemies','floodguard-registration.json'))
        self.rebuilt_enemies=art(json.loads((ASSETS/'enemies'/'rebuilt-animations.json').read_text('utf-8')),'enemies','rebuilt-animations.json')
        self.enemy_data.update(self.rebuilt_enemies)
        enemy_scales=smoothsheets.sheet_scales([('enemies',self.enemy_data)])
        enemy_images={name:smoothsheets.load(p2,'enemies',name,enemy_scales.get(('enemies',name)),C.SMOOTH_SPRITES)
                      for name in {v['file'] for v in self.enemy_data.values()}}
        self.enemies={k:enemy_images[v['file']] for k,v in self.enemy_data.items()}
        self.enemy_weapons=json.loads((ASSETS/'enemies'/'weapons-v11.json').read_text('utf8'))
        self.enemy_weapon_image=p2.load_image(str(ASSETS/'enemies'/self.enemy_weapons['file']))
        self.backgrounds={k:p2.load_image(str(ASSETS/'backgrounds'/f'{k}.png'))
                          for k in C.SCENE_BACKGROUNDS}
        self.terrain=p2.load_image(str(ASSETS/'environment'/'terrain.png'))
        self.terrain_data=json.loads((ASSETS/'environment'/'terrain.json').read_text('utf-8'))
        self.support_data=json.loads((ASSETS/'environment'/'supports-v10.json').read_text('utf8'))
        self.supports=p2.load_image(str(ASSETS/'environment'/self.support_data['file']))
        self.fx_data={k:json.loads((ASSETS/'fx'/f'{k}.json').read_text('utf-8')) for k in ('sword-slash','parry','hit-spark')}
        self.fx_images={k:p2.load_image(str(ASSETS/'fx'/f'{k}.png')) for k in self.fx_data}
        self.combat_fx=json.loads((ASSETS/'fx'/'rebuilt-combat.json').read_text('utf-8'))
        self.combat_fx_image=p2.load_image(str(ASSETS/'fx'/'rebuilt-combat.png'))
        self.vfx=VfxEffects();self.vfx_dt=1/60
        self.art_fx=ArtFx(ASSETS/'fx'/'v3') if C.FX_ART and (ASSETS/'fx'/'v3'/'fx-v3.json').exists() else None
        if self.art_fx:self.vfx.art={'hit','parry'}
        self.clock=0.
        self.last_hero_pose=None
        self.pose_link=None
        self.hover=-1
        self.muted=False
        self.shake_enabled=True
        self.hints_enabled=True
        self.ui=Interface()
        self.skin=GameUI(self)
        self.geometry_supported=hasattr(p2,'SDL_RenderGeometry')
        self.audio_counter=0
        self.volume=.15
        self.channel_levels=[.65,.85,1.,.45,.25,.28,.28,0.,0.,0.,.52,0.]
        self.last_step=None
        self.step_clock=run_footfall_clock(self.hero_data['animations']['run'])
        self.footfall_delay=0.
        self.hp_trail=C.MAX_HP
        self.hp_seen=C.MAX_HP
        self.hp_delay=0.
        self.sounds={}
        self.ambience=None
        self.ambience_active=False
        self.music=()
        self.sluice_ambience=None
        self.music_active=set()
        self.music_duck=0.
        if p2.audio_on:
            p2.Mix_AllocateChannels(max(len(self.channel_levels),p2.Mix_AllocateChannels(-1)))
            for k,file in C.SOUND_FILES.items():
                self.sounds[k]=p2.load_wav(str(ASSETS/'audio'/file))
                self.sounds[k].set_volume(128)
            self.ambience=p2.load_wav(str(ASSETS/'audio'/C.AMBIENCE_FILE))
            self.ambience.set_volume(128)
            self.music=tuple(p2.load_wav(str(ASSETS/'audio'/file)) for file in C.DOJO_MUSIC)
            for track in self.music:track.set_volume(128)
            self.sluice_ambience=p2.load_wav(str(ASSETS/'audio'/C.SLUICE_AMBIENCE_FILE))
            self.sluice_ambience.set_volume(128)
        self.last_event=None
        self.last_state=None
        self.warning_source=None

    def text(self, text, x, y, size=18, color=INK, center=False, display=False):
        text=str(text)
        font=(self.display_fonts if display else self.fonts)[size]
        if center:
            width,height=ctypes.c_int(),ctypes.c_int()
            p2.TTF_SizeUTF8(font.font,text.encode('utf-8'),ctypes.byref(width),ctypes.byref(height))
            x-=width.value/2
        if display:font.draw(round(x)+2,round(y)-2,text,(8,11,16))
        font.draw(round(x),round(y),text,color)

    def text_width(self,text,size=20,display=False):
        font=(self.display_fonts if display else self.fonts)[size]
        width,height=ctypes.c_int(),ctypes.c_int()
        p2.TTF_SizeUTF8(font.font,str(text).encode('utf-8'),ctypes.byref(width),ctypes.byref(height))
        return width.value

    def wrap_text(self,text,size,width,display=False):
        if width<=0:raise ValueError('Text width must be positive')
        lines=[];line=''
        for word in str(text).split():
            candidate=(line+' '+word).strip()
            if self.text_width(candidate,size,display)<=width:line=candidate;continue
            if line:lines.append(line);line=''
            for char in word:
                if line and self.text_width(line+char,size,display)>width:
                    lines.append(line);line=''
                line+=char
        if line:lines.append(line)
        return lines

    def sound(self, game, dt=1/60):
        self.update_ambience(game)
        player=getattr(game,'player',None);step=None
        stage=getattr(game,'stage_index',0)
        if player and game.state=='playing':
            self.footfall_delay=max(0.,self.footfall_delay-dt)
        if player and game.state=='playing' and player.grounded and player.moving and player.action=='idle':
            lap,contact=run_footfall(self.step_clock,player.run_time)
            marker=(id(player),stage,getattr(player,'facing',1),lap,contact)
            if marker!=self.last_step and contact>=0 and not self.footfall_delay:
                material='_wood' if wooden_floor(game,getattr(player,'y',C.GROUND)) else ''
                step=f'footstep{material}{1+contact%2}'
            self.last_step=marker
        elif game.state!='paused':
            self.last_step=None
        if self.muted:
            self.last_event=game.events[-1] if game.events else None
            self.last_state=game.state
            return
        fresh=[]
        for event in reversed(game.events):
            if event is self.last_event: break
            fresh.append(event)
        names={'player_hit':'hurt','player_died':'fatal_hit','reward_selected':'reward','jumped':'jump','landed':'land'}
        clashes=('parry','boss_parry','sword_parry')
        self.update_music(game,dt,any(e['kind'] in (*clashes,'enemy_release','enemy_warning') for e in fresh))
        released={e.get('enemy') for e in fresh if e['kind']=='enemy_release'}
        source=getattr(self,'warning_source',None)
        if source is not None:
            enemy_id=source[1]
            if (source[0]!=id(player) or game.state!='playing' or enemy_id in released
                    or hasattr(game,'enemies') and not any(
                        getattr(e,'uid',None)==enemy_id and e.alive and e.state=='windup' for e in game.enemies)):
                self.stop_sound(WARNING_CHANNEL)
                self.warning_source=None
        parried=any(event['kind']=='parry' for event in fresh)
        countered=any(event['kind']=='counter' for event in fresh)
        played=set()
        if step in self.sounds and not any(e['kind'] in ('jumped','landed') for e in fresh):
            self.play_sound(step);played.add(step)
            self.footfall_delay=MIN_FOOTFALL_GAP
        clash_pending=any(event['kind'] in clashes for event in fresh)
        clash_played=False
        for event in reversed(fresh):
            k=names.get(event['kind'])
            pan=None
            if event['kind']=='swing': k=f'swing{event.get("combo",1)}'
            elif event['kind'] in ('landed','death_settled'):
                self.footfall_delay=MIN_FOOTFALL_GAP
                k='land_wood' if wooden_floor(game,event.get('y',C.GROUND)) else 'land'
            elif event['kind']=='enemy_release':
                k='enemy_thrust' if event['attack'] in ('thrust','drop') else 'enemy_swing'
                if player and 'x' in event:pan=event['x']-player.x
            elif event['kind']=='roof_blocked':
                k='land'
                if player:pan=event['x']-player.x
            elif event['kind']=='enemy_warning':
                warning=C.ATTACK_WARNINGS.get(event['pattern'])
                if game.state=='playing' and player and warning and event['enemy'] not in released:
                    k=warning[1]
                    if k in self.sounds and k not in played:
                        self.play_sound(k,pan=event['x']-player.x);played.add(k)
                        self.warning_source=(id(player),event['enemy'])
                continue
            elif event['kind']=='enemy_hit':
                impact=event.get('impact')
                if event.get('braced'):k='enemy_clash'
                elif impact in ('fall_edge','stomp','seal'):k='impact3'
                else:k='echo' if impact=='prism' else impact if impact in ('echo','counter') else f'impact{min(3,max(1,event.get("combo",1)))}'
            elif event['kind']=='seal_burst':
                k='echo'
            elif event['kind'] in clashes:
                if clash_played:continue
                self.stop_sound(0)
                if 'enemy_swing' in self.sounds:self.stop_sound(6)
                clash_played=True
                if event['kind']=='parry' and not event.get('perfect',True):
                    k='parry_block'   # a late block sounds short and dull; only a perfect parry rings
                elif event['kind']=='parry':
                    self.audio_counter+=1
                    k=('parry1','parry3')[self.audio_counter%2]
                else:
                    k='enemy_clash'
            if (countered or (parried and event.get('hit',{}).get('reason')=='counter_cost')) and k=='hurt':continue
            if clash_pending and k and (k.startswith('swing') or k in ('enemy_swing','enemy_thrust')):continue
            if k in self.sounds and k not in played:
                if pan is None:self.play_sound(k)
                else:self.play_sound(k,pan=pan)
                played.add(k)
        if game.state=='reward' and self.last_state!='reward' and 'reward' in self.sounds:
            self.play_sound('reward')
        self.last_event=game.events[-1] if game.events else None
        self.last_state=game.state

    def update_ambience(self,game):
        if not getattr(self,'ambience',None) or self.muted:return
        stage=getattr(game,'stage_index',C.FINAL_STAGE)
        # without the indoor score the wind carries on through the hall and the dojo, a little quieter
        outdoor=game.state=='playing' and stage<(3 if C.INDOOR_SCORE else len(C.STAGES))
        channel=7
        if not outdoor:
            if self.ambience_active and not p2.Mix_FadeOutChannel(channel,220):
                self.stop_sound(channel)
            self.ambience_active=False
            return
        levels=(.34,.60,.45 if getattr(game,'route','')=='upper' else .24,.22,.20)
        level=levels[min(stage,len(levels)-1)]
        if not self.ambience_active or self.channel_levels[channel]!=level:
            self.channel_levels[channel]=level
            p2.Mix_Volume(channel,int(128*self.volume*level))
        if not self.ambience_active:
            self.ambience_active=p2.Mix_FadeInChannel(channel,self.ambience.wav,-1,200)>=0

    def update_music(self,game,dt,combat_cue):
        if not getattr(self,'music',()) or not C.INDOOR_SCORE:return
        dt=max(0.,min(dt,.1))
        if combat_cue:self.music_duck=.18
        else:self.music_duck=max(0.,self.music_duck-dt)
        stage=getattr(game,'stage_index',-1)
        inside=C.FINAL_STAGE-1<=stage<=C.FINAL_STAGE
        scene_level={'playing':1.,'reward':.42,'paused':.25}.get(game.state,0.) if inside else 0.
        if self.music_duck:scene_level*=.32
        second_phase=stage==C.FINAL_STAGE and any(e.alive and e.boss and e.phase==2 for e in getattr(game,'enemies',()))
        targets=(.40*scene_level,.43*scene_level if second_phase else 0.)
        tracks=list(zip((8,9),self.music,targets))
        sluice=getattr(self,'sluice_ambience',None)
        if sluice is not None:
            in_sluice=getattr(game,'stage',{}).get('background')=='watergate-hall'
            tracks.append((SLUICE_CHANNEL,sluice,.55*scene_level if in_sluice else 0.))
        for channel,track,target in tracks:
            current=self.channel_levels[channel]
            fall_rate=9. if self.music_duck and target else 1.6
            level=max(current-fall_rate*dt,min(current+1.4*dt,target))
            if channel not in self.music_active and level>0:
                p2.Mix_Volume(channel,0)
                if p2.Mix_PlayChannel(channel,track.wav,-1)<0:continue
                self.music_active.add(channel)
            if level!=current:
                self.channel_levels[channel]=level
                p2.Mix_Volume(channel,round(128*self.volume*level))
            if level==0 and channel in self.music_active:
                self.stop_sound(channel)
                self.music_active.remove(channel)

    @staticmethod
    def sound_channel(name):
        if name in ('sweep_ready','drop_ready'):return WARNING_CHANNEL,.52
        if name=='rear_ready':return WARNING_CHANNEL,.46
        if name=='return_ready':return WARNING_CHANNEL,.40
        if name.startswith('footstep') or name in ('jump','land','land_wood'):
            return 5,{'jump':.23,'land':.35,'land_wood':.35}.get(name,.28)
        if name=='enemy_clash':
            return 2,.78
        if name in ('enemy_swing','enemy_thrust'):
            return 6,.28
        channel=0 if name.startswith('swing') else 2 if name.startswith('parry') else 3 if name=='reward' else 4 if name=='echo' else 1
        level=.65 if channel==0 or name=='counter' else .45 if channel==3 else .25 if channel==4 else .85 if channel==1 else 1.
        return channel,level

    def play_sound(self, name, *, pan=None):
        channel,level=self.sound_channel(name)
        if pan is not None:
            self.stop_sound(channel)
            spread=round(140*min(1.,abs(pan)/260))
            p2.Mix_SetPanning(channel,255-spread if pan>0 else 255,255-spread if pan<0 else 255)
        self.channel_levels[channel]=level
        p2.Mix_Volume(channel,int(128*self.volume*level))
        p2.Mix_PlayChannel(channel,self.sounds[name].wav,0)

    def stop_sound(self,channel):
        if p2.audio_on:p2.Mix_HaltChannel(channel)

    def set_volume(self, delta):
        self.volume=max(0.,min(.5,self.volume+delta))
        if self.volume>0: self.muted=False
        if p2.audio_on:
            for channel,level in enumerate(getattr(self,'channel_levels',(.65,.85,1.,.45,.25,.28))):
                p2.Mix_Volume(channel,int(128*self.volume*level))

    def toggle_mute(self):
        self.muted=not self.muted
        if self.muted and p2.audio_on:
            self.ambience_active=False
            self.warning_source=None
            if getattr(self,'music',()):
                for channel in self.music_active:self.channel_levels[channel]=0.
                self.music_active.clear()
                self.music_duck=0.
            p2.Mix_HaltChannel(-1)

    @staticmethod
    def frame_at(animation, seconds):
        return sample_frame(animation,seconds)[0]

    def link_hand(self,player,name,facing,grip,angle,dt,allow):
        """Release the previous guard or recovery into the next pose before contact."""
        previous=self.last_hero_pose
        valid=previous and previous[0] is player and previous[2]==facing
        if not valid or not allow:
            self.pose_link=None
        elif previous[1]!=name:
            duration=.033 if name=='parry' else .060
            dx=previous[3][0]-grip[0];dy=previous[3][1]-grip[1]
            gain=min(1.,12/max(1.,math.hypot(dx,dy)))
            turn=(previous[4]-angle+180)%360-180
            self.pose_link=(dx*gain,dy*gain,turn,duration,0.)
        dx=dy=0.
        if self.pose_link:
            sx,sy,turn,duration,elapsed=self.pose_link
            elapsed=min(duration,elapsed+dt)
            t=elapsed/duration
            remaining=1-t*t*(3-2*t)
            dx,dy=sx*remaining,sy*remaining
            angle+=turn*remaining
            self.pose_link=(sx,sy,turn,duration,elapsed) if elapsed<duration else None
        self.last_hero_pose=(player,name,facing,(grip[0]+dx,grip[1]+dy),angle)
        return dx,dy,angle

    def draw_hero(self, name, seconds, x, y, facing=1, height=148, frame=None, alpha=1., weapon=True, player=None, dt=0.,
                  ground_weight=(0.,0.),tilt=0.,settle=0.,squash=(1.,1.)):
        anim=self.hero_data['animations'][name]
        i=(0 if name=='idle' else self.frame_at(anim,seconds)) if frame is None else frame
        f=anim['frames'][i]
        image=self.hero[name]
        scale=height/anim['referenceBodyHeight']
        left,top,w,h=f['rect']; ax,ay=f['anchor']
        load_x,load_y=ground_weight
        if name=='idle' and frame is None:
            breath_x,breath_y=breathing(seconds,height/148)
            image.opacify(alpha)
            self.draw_weighted_pose(image,f,x,y,facing,scale,load_x+breath_x,load_y+breath_y,0.,ay-anim['referenceBodyHeight']*.35)
            image.opacify(1.)
            return
        if name=='run' and frame is None and len(anim['frames'])==4:
            if (self.geometry_supported and self.run_parts['file']==anim['file']
                    and self.draw_grounded_run(image,anim,f,seconds,x,y,facing,height,alpha,load_x,load_y,settle)):
                return
            _,phase=sample_frame(anim,seconds)
            ratio=height/148
            if 'supportLeg' in f:
                own,target=run_touchdown(anim,f,148/anim['referenceBodyHeight'])
                shift,drop,lift=run_contact(phase,C.MOVE_SPEED*f['durationMs']/1000,target-own)
                self.draw_planted_pose(image,f,x,y+lift*ratio,facing,scale,shift*ratio,
                                       anim['referenceBodyHeight'],alpha,torso_x=load_x,torso_y=drop*ratio+load_y)
                return
            y+=(3*(1-phase)+math.sin(math.pi*phase)*5)*ratio
        elif name=='run' and frame is None and C.FOOT_PLANT and 'plantLink' in f:
            # Hold the supporting sole on the ground while the pelvis travels over it.
            _,phase=sample_frame(anim,seconds)
            ratio=height/148
            shift=plant_shift(anim['frames'],i,phase,scale,
                              lambda k:C.MOVE_SPEED*anim['frames'][k]['durationMs']/1000*ratio)
            self.draw_planted_pose(image,{**f,'supportLeg':plant_leg(f)},x,y,facing,scale,shift,
                                   anim['referenceBodyHeight'],alpha,torso_x=load_x,torso_y=load_y)
            return
        elif name=='run' and settle and 'plantX' not in f:
            y-=4.*settle*height/148
        image.opacify(alpha)
        if load_x or load_y:
            self.draw_weighted_pose(image,f,x,y,facing,scale,load_x,load_y,0.,ay-anim['referenceBodyHeight']*.35)
        else:
            sx,sy=squash
            dx=facing*(w/2-ax)*scale*sx
            dy=(ay-h/2)*scale*sy
            angle=facing*tilt
            sine,cosine=math.sin(angle),math.cos(angle)
            image.clip_composite_draw(left,image.h-top-h,w,h,angle,'h' if facing<0 else '',
                x+dx*cosine-dy*sine,y+dx*sine+dy*cosine,w*scale*sx,h*scale*sy)
        if name=='parry' and i in (3,6) and weapon:
            # The short exposed edge stays attached to the original grip
            # during the draw preparation, where the steel is easily lost.
            gx,gy=f['grip'];tx,ty=f['tip']
            p2.draw_line(x+facing*(gx+(tx-gx)*.26-ax)*scale,
                         y+(ay-gy-(ty-gy)*.26)*scale,
                         x+facing*(tx-ax)*scale,y+(ay-ty)*scale,
                         189,201,209,round(165*alpha))
        image.opacify(1.)

    def draw_grounded_run(self,image,animation,pose,seconds,x,y,facing,height,alpha,load_x,load_y,settle):
        ratio=height/148
        phase=(seconds/.28)%1.
        compression=math.sin(math.pi*min(1.,phase/.82))
        drive=math.sin(math.pi*max(0.,(phase-.42)/.58))
        hip=(2.+3.*compression+4.*drive+load_x*.45,62.-4.8*compression+3.2*drive+load_y*.35-4.*settle)
        vertices=[]
        triangles=[]
        for side,(foot_x,foot_y,pitch) in reversed(tuple(enumerate(run_feet(seconds,C.MOVE_SPEED)))):
            foot_y*=1.-settle
            pitch*=1.-settle
            depth=1. if side==0 else .82
            root=(hip[0]+(2. if side==0 else -3.),hip[1]+(0. if side==0 else 1.5))
            ankle=(foot_x-8.*math.sin(pitch),foot_y+8.*math.cos(pitch))
            knee=run_knee(root,ankle)
            for name,start,end in (
                ('shoes',(foot_x,foot_y),(foot_x+math.cos(pitch),foot_y+math.sin(pitch))),
                ('shin',knee,ankle),('thigh',root,knee),
            ):
                part=self.run_parts[name]
                ax,ay=part['start']
                bx,by=part['end']
                source_x,source_y=bx-ax,ay-by
                source_length=math.hypot(source_x,source_y)
                tx,ty=end[0]-start[0],end[1]-start[1]
                length=math.hypot(tx,ty)
                if not length:continue
                offset=len(vertices)
                for u,v in part['polygon']:
                    sx,sy=u-ax,ay-v
                    parallel=(sx*source_x+sy*source_y)/source_length**2
                    if name=='shoes':parallel*=source_length*148/animation['referenceBodyHeight']
                    width=(sy*source_x-sx*source_y)/source_length*148/animation['referenceBodyHeight']
                    local_x=start[0]+tx*parallel-ty/length*width
                    local_y=start[1]+ty*parallel+tx/length*width
                    shade=round(255*depth)
                    vertices.append(p2.SDL_Vertex((x+facing*local_x*ratio,C.HEIGHT-y-local_y*ratio),
                                                  self.vertex_colour(shade,alpha),
                                                  ((part['origin'][0]+u)/image.w,(part['origin'][1]+v)/image.h)))
                for k in range(1,len(part['polygon'])-1):triangles.extend((offset,offset+k,offset+k+1))
        points=(p2.SDL_Vertex*len(vertices))(*vertices)
        indices=(ctypes.c_int*len(triangles))(*triangles)
        if p2.SDL_RenderGeometry(p2.renderer,image.texture,points,len(points),indices,len(indices))<0:
            self.geometry_supported=False
            return False
        left,top,width,_=pose['rect']
        anchor_x,_=pose['anchor']
        # In the tucked poses, keep the painted knee below the torso cut.
        height_px=130 if 'supportLeg' in pose else 118
        scale=height/animation['referenceBodyHeight']
        # Pivot the integrated coat, sword and hand around the same hip as both legs.
        pitch=facing*(-.10-compression*.10+drive*.12+settle*.10)
        body_x=(width/2-anchor_x)*scale*facing
        body_y=(min(121,height_px)-height_px/2)*scale
        sine,cosine=math.sin(pitch),math.cos(pitch)
        image.opacify(alpha)
        image.clip_composite_draw(left,image.h-top-height_px,width,height_px,pitch,'h' if facing<0 else '',
            x+facing*hip[0]*ratio+body_x*cosine-body_y*sine,
            y+hip[1]*ratio+body_x*sine+body_y*cosine,width*scale,height_px*scale)
        image.opacify(1.)
        return True

    def draw_planted_run(self,image,anim,index,seconds,x,y,facing,height,alpha,lx,ly):
        f=anim['frames'][index]
        leg=f['supportLeg']; ax,ay=f['anchor']
        scale=height/anim['referenceBodyHeight']
        _,phase=sample_frame(anim,seconds)
        contact=max(c['frame'] for c in anim['footContacts'] if c['frame']<=index)
        elapsed=(sum(p['durationMs'] for p in anim['frames'][contact:index])+phase*f['durationMs'])/1000
        # The planted sole stays on the same stone while the pelvis advances.
        shift=46*height/148-C.MOVE_SPEED*elapsed*height/148-(leg['sole']-ax)*scale
        next_contact=next((c['frame'] for c in anim['footContacts'] if c['frame']>index),len(anim['frames']))
        step_time=sum(p['durationMs'] for p in anim['frames'][contact:next_contact])/1000
        step=elapsed/step_time
        dx,dy,lift=(v*height/148 for v in run_weight(step))
        travel_x,travel_y=grip_travel(anim,index,phase,scale)
        dx+=lx+travel_x;dy+=ly+travel_y
        if step>.72:
            flight=(step-.72)/.28
            shift*=1-flight*flight*(3-2*flight)
        self.draw_planted_pose(image,f,x,y+lift,facing,scale,shift,anim['referenceBodyHeight'],alpha,
                               torso_x=dx,torso_y=dy-lift)
        grip_weight=min(1.,max(0.,(ay-30*anim['referenceBodyHeight']/355-f['grip'][1])/(146*anim['referenceBodyHeight']/355)))
        return dx*grip_weight,lift+(dy-lift)*grip_weight

    def brake_alignment(self,player,face,name,seconds):
        if not player.brake_origin:return 0.
        start,run_seconds,direction=player.brake_origin
        if direction!=face:return 0.
        run=self.hero_data['animations']['run']
        if self.geometry_supported and self.run_parts['file']==run['file']:
            plant=next((x for x,y,_ in run_feet(run_seconds,C.MOVE_SPEED) if y==0.),None)
            if plant is None:return 0.
        else:
            index,phase=sample_frame(run,run_seconds)
            frame=run['frames'][index]
            scale=148/run['referenceBodyHeight']
            if 'plantX' in frame:
                plant=(frame['plantX']-frame['anchor'][0])*scale
                if C.FOOT_PLANT and 'plantLink' in frame:
                    plant+=plant_shift(run['frames'],index,phase,scale,
                                       lambda k:C.MOVE_SPEED*run['frames'][k]['durationMs']/1000)
            elif 'supportLeg' in frame and phase<=.72:
                own,target=run_touchdown(run,frame,scale)
                shift,_,_=run_contact(phase,C.MOVE_SPEED*frame['durationMs']/1000,target-own)
                plant=own+shift
            else:
                return 0.
        animation=self.hero_data['animations'][name]
        pose=animation['frames'][self.frame_at(animation,seconds)]
        sole=(pose['plantX']-pose['anchor'][0])*148/animation['referenceBodyHeight']
        offset=start-player.x+face*(plant-sole)
        return max(-22.,min(22.,offset))

    GHOST_PAIRS={('attack2','attack2-recover'),('attack2-recover','idle'),('attack2','idle')}
    GHOST_TIME=.07

    def draw_recover_ghost(self,player,name,seconds,frame,x,face,alpha):
        """Codex sprite review #6: after the second cut the blade jumps -155 -> -49 -> -7 degrees between
        single drawings. For 70 ms the previous drawing stays under the new one and fades, so the steel reads
        as travelling down instead of teleporting."""
        anim=self.hero_data['animations'].get(name)
        index=(frame if frame is not None else 0 if name=='idle' else self.frame_at(anim,seconds)) if anim else None
        previous=getattr(self,'hero_previous',None)
        if previous and previous[0] is player and (previous[1],name) in self.GHOST_PAIRS and previous[3]==face:
            self.hero_ghost=(player,previous[1],previous[2],face,self.clock)
        self.hero_previous=(player,name,index,face)
        ghost=getattr(self,'hero_ghost',None)
        if not ghost or ghost[0] is not player or ghost[3]!=face:return
        t=(self.clock-ghost[4])/self.GHOST_TIME
        if t>=1. or player.action not in ('idle',):
            self.hero_ghost=None;return
        self.draw_hero(ghost[1],0.,x,player.y,face,alpha=alpha*.55*(1.-t)**2,frame=ghost[2])

    def draw_planted_pose(self,image,f,x,y,facing,scale,shift,body_height,alpha,torso_x=0.,torso_y=0.):
        left,top,w,h=f['rect']; ax,ay=f['anchor'];leg=f['supportLeg']
        ratio=body_height/355
        # Weights follow only the support leg. The shoe translates as a single
        # piece, the knee shares the load, and the free leg passes independently.
        rows=[(0,leg['hip'],0),(ay-round(176*ratio),leg['hip'],0),
              (ay-round(127*ratio),leg['knee'],.18),(ay-round(87*ratio),leg['knee'],.48),
              (ay-round(40*ratio),leg['sole'],.82),(ay-round(26*ratio),leg['sole'],1),
              (ay,leg['sole'],1),(h,leg['sole'],1)]
        outer,inner=round(112*ratio),round(49*ratio)
        def columns(center):
            return (0,max(0,center-outer),max(0,center-inner),min(w,center+inner),min(w,center+outer),w)
        def torso(v):
            return max(0.,min(1.,(ay-30*ratio-v)/(146*ratio)))
        points=[];indices=[]
        for row,(v,center,load) in enumerate(rows):
            cuts=columns(center)
            for col,(u,influence) in enumerate(zip(cuts,(0,0,1,1,0,0))):
                px=x+facing*((u-ax)*scale+shift*load*influence+torso_x*torso(v))
                py=C.HEIGHT-y-(ay-v)*scale-torso_y*torso(v)
                points.append((px,py,(left+u)/image.w,(top+v)/image.h))
                if row and col:
                    n=len(points)-1
                    indices.extend((n-7,n-6,n,n-7,n,n-1))
        if self.geometry_supported:
            vertices=(p2.SDL_Vertex*len(points))(*(p2.SDL_Vertex((px,py),self.vertex_colour(255,alpha),(u,v))
                                                   for px,py,u,v in points))
            triangles=(ctypes.c_int*len(indices))(*indices)
            if p2.SDL_RenderGeometry(p2.renderer,image.texture,vertices,len(points),triangles,len(indices))==0:
                return True
        # Older SDL renderers use the same weights on narrow scan bands.
        for (v0,c0,l0),(v1,c1,l1) in zip(rows,rows[1:]):
            for v in range(v0,v1,8):
                stop=min(v1,v+8);t=((v+stop)/2-v0)/(v1-v0)
                center=round(c0+(c1-c0)*t);load=l0+(l1-l0)*t
                cuts=columns(center)
                edges=[round(x+facing*((u-ax)*scale+shift*load*j+torso_x*torso((v+stop)/2))) for u,j in zip(cuts,(0,0,1,1,0,0))]
                upper=round(y+(ay-v)*scale+torso_y*torso(v));lower=round(y+(ay-stop)*scale+torso_y*torso(stop))
                for col,(lo,hi) in enumerate(zip(cuts,cuts[1:])):
                    a,b=edges[col:col+2]
                    if hi>lo and a!=b and upper>lower:
                        image.clip_composite_draw(left+lo,image.h-top-stop,hi-lo,stop-v,0,'h' if facing<0 else '',
                                                  (a+b)/2,(upper+lower)/2,abs(b-a),upper-lower)
        return True

    @staticmethod
    def draw_weighted_pose(image,frame,x,y,facing,scale,dx,dy,shoe_shift,hinge):
        left,top,w,h=frame['rect'];ax,ay=frame['anchor']
        hinge=int(min(ay-1,hinge))
        edges=[0,*range(hinge,int(ay),10),int(ay)]
        if h>ay:edges.append(h)
        def weight(row):
            return min(1.,max(0.,(ay-row)/(ay-hinge)))
        def screen_y(row):
            return round(y+(ay-row)*scale+dy*weight(row))
        for a,b in zip(edges,edges[1:]):
            upper,lower=screen_y(a),screen_y(b)
            if upper<=lower:continue
            t=weight((a+b)/2)
            center=x+facing*((w/2-ax)*scale+dx*t+shoe_shift*(1-t))
            image.clip_composite_draw(left,image.h-top-b,w,b-a,0,'h' if facing<0 else '',
                                      center,(upper+lower)/2,w*scale,upper-lower)

    @staticmethod
    def enemy_weight(enemy):
        if enemy.state=='windup':
            t=max(0.,min(1.,1-enemy.timer/ enemy.windup_total))
            load=math.sin(t*math.pi/2)
            if enemy.pattern=='rush':return -13*load,-12*load,0.
            return -7*load,-5*load,0.
        if enemy.state=='active':
            t=max(0.,min(1.,1-enemy.timer/C.ENEMY_ACTIVE))
            push=1-(1-t)**3
            return -7+18*push,-5+3*push,0.
        if enemy.state=='recovery' and enemy.elapsed<.20:
            release=max(0.,1-enemy.elapsed/.20)
            return 11*release,-2*release,0.
        return 0.,0.,0.

    def additive(self,on):
        p2.SDL_SetRenderDrawBlendMode(p2.renderer,p2.SDL_BLENDMODE_ADD if on else p2.SDL_BLENDMODE_BLEND)

    def mesh(self,points,indices):
        if not self.geometry_supported:return False
        vertices=(p2.SDL_Vertex*len(points))(*(p2.SDL_Vertex((x,C.HEIGHT-y),color) for x,y,color in points))
        triangles=(ctypes.c_int*len(indices))(*indices)
        if p2.SDL_RenderGeometry(p2.renderer,None,vertices,len(vertices),triangles,len(triangles))<0:
            self.geometry_supported=False
            return False
        return True

    def backlight(self,actor,game,camera):
        """Faint cool halo behind each fighter so dark figures separate from dark rooms."""
        colour,alpha=C.ACTOR_BACKLIGHT
        if not alpha:return
        boss=getattr(actor,'boss',False)
        x=actor.x-camera;y=actor.y+(92 if boss else 76);rx,ry=(118,132) if boss else (100,112)
        points=[(x,y,(*colour,alpha))]+[(x+math.cos(n*math.tau/32)*rx,y+math.sin(n*math.tau/32)*ry,(*colour,0)) for n in range(32)]
        self.mesh(points,[j for n in range(32) for j in (0,n+1,(n+1)%32+1)])

    def shadow(self,actor,game,camera):
        ground=max([C.GROUND]+[top for x,top,width in game.stage['platforms'] if x-15<actor.x<x+width+15 and top<=actor.y+.1])
        distance=max(0.,actor.y-ground)
        opacity=round(C.SHADOW_OPACITY*max(.15,1-distance/380))
        radius=(47 if actor is game.player else 53 if actor.boss else 40)*max(.55,1-distance/600)
        x=actor.x-camera;y=ground+2
        points=[(x,y,(3,5,8,opacity))]+[(x+math.cos(n*math.tau/24)*radius,y+math.sin(n*math.tau/24)*9,(3,5,8,0)) for n in range(24)]
        indices=[j for n in range(24) for j in (0,n+1,(n+1)%24+1)]
        self.mesh(points,indices)

    @staticmethod
    def enemy_pose(enemy):
        if enemy.boss and enemy.state=='dead' and not enemy.alive:
            if enemy.elapsed<.11:return 'boss',4
            if enemy.elapsed<.34:return 'boss-extra',1
        if enemy.duel=='floodguard':
            if not enemy.alive:return 'floodguard',7 if enemy.elapsed<.10 else 8
            if enemy.deflect_left>0:
                if enemy.deflect_left>=.219:
                    return 'floodguard',2 if enemy.current_attack=='sweep' else 4
                return 'floodguard',6
            if enemy.state=='guard' or (enemy.pattern=='riposte' and enemy.state=='windup' and enemy.elapsed<.09):
                return 'floodguard',5
            if enemy.state=='stunned' or enemy.hurt>0:return 'floodguard',7
            chamber=1 if enemy.current_attack=='sweep' else 3
            if enemy.state=='windup':return 'floodguard',chamber
            if enemy.state=='active':return 'floodguard',chamber+1
            if enemy.state=='recovery' and enemy.attack_recovery and enemy.elapsed<.20:
                return 'floodguard',chamber+1 if enemy.elapsed<.065 else chamber
            if enemy.state=='approach' and enemy.moving:
                distance=enemy.walk_time*C.ENEMIES['spear']['speed']
                return 'floodguard-gait',math.floor(distance*4/110)%4
            return 'floodguard',0
        if enemy.duel=='sentinel':
            if not enemy.alive:return 'sentinel',5
            if enemy.state=='guard' or (enemy.pattern=='riposte' and enemy.state=='windup' and enemy.elapsed<.09):
                return 'sentinel',6
            if enemy.deflect_left>0:return 'sentinel',7
            if enemy.rising_cut:
                if enemy.state=='windup':return 'sentinel-followup',0
                if enemy.state=='active':return 'sentinel-followup',1
                if enemy.attack_recovery and enemy.state=='recovery' and enemy.elapsed<.22 and enemy.hurt<=0:
                    return 'sentinel-followup',1 if enemy.elapsed<.065 else 2
            if enemy.current_attack=='sweep':
                if enemy.state=='windup':return 'sentinel',4
                if enemy.state=='active':return 'sentinel',8
                if enemy.attack_recovery and enemy.state=='recovery' and enemy.elapsed<.18 and enemy.hurt<=0:
                    return 'sentinel',8
            if enemy.state=='windup':return 'sentinel',8 if enemy.pattern in ('rush','rush_sweep') else 2
            if enemy.state=='active':return 'sentinel',3
            if enemy.state=='stunned' or enemy.hurt>0:return 'sentinel',4
            if enemy.attack_recovery and enemy.state=='recovery' and enemy.elapsed<.22:
                return 'sentinel',3 if enemy.elapsed<.065 else 8
            if enemy.state=='approach' and enemy.moving:
                distance=enemy.walk_time*C.ENEMIES['sword']['speed']
                return 'sentinel-gait',math.floor(distance*6/110)%6
            return 'sentinel',0
        if (enemy.kind=='sword' and enemy.alive and enemy.deflect_context
                and enemy.state in ('active','recovery','stunned')
                and enemy.deflect_left<=.105):
            settling=enemy.state in ('stunned','recovery') and enemy.timer<.46
            return 'sword-parried',4 if settling else 3
        if enemy.alive and enemy.state!='transition' and enemy.deflect_left>0:
            if not (enemy.boss and enemy.state=='stunned' and enemy.deflect_left<=.15):
                return enemy.kind+'-parried',deflect_frame(enemy.deflect_left)
        if enemy.alive and enemy.pattern in ('sweep','drop') and enemy.state in ('windup','active'):
            if enemy.pattern=='drop':return 'spear-parried',2 if enemy.state=='windup' else 3
            return 'spear-parried',4 if enemy.state=='windup' else 0
        if enemy.alive and enemy.pattern=='sweep' and enemy.state=='recovery' and enemy.attack_recovery and enemy.elapsed<.13:
            return 'spear-parried',0
        if enemy.boss and enemy.alive and (enemy.pattern=='rush' or enemy.current_attack=='sweep'):
            if enemy.state=='windup':return 'boss-attack-links',0
            if enemy.state=='active':return 'boss-attack-links',1
            if enemy.state=='recovery' and enemy.attack_recovery and enemy.hurt<=0 and enemy.elapsed<.24:
                return 'boss-attack-links',1 if enemy.elapsed<.062 else 2
        if enemy.alive and enemy.state=='recovery' and enemy.attack_recovery and enemy.hurt<=0:
            if enemy.current_attack=='thrust' and enemy.elapsed<.18:
                if enemy.boss:
                    if enemy.elapsed<.065:return 'boss-thrust',0
                    return ('boss-attack-links',3) if enemy.pattern in ('double_thrust','return_thrust') else ('boss-extra',0)
                return 'spear',3 if enemy.elapsed<.065 else 2
            if enemy.elapsed<.065:
                return ('boss-extra',4) if enemy.boss and enemy.phase==2 else (enemy.kind,3)
        if enemy.boss and enemy.alive:
            if enemy.state=='guard': return 'boss-parried',3
            if enemy.pattern=='riposte' and enemy.state=='windup' and enemy.elapsed<.09:
                return 'boss-parried',3
            if enemy.state=='stunned': return 'boss-extra',1
            if enemy.state=='transition': return 'boss-extra',2
            if enemy.state=='windup' and enemy.returning_thrust:
                if enemy.moving:
                    distance=enemy.walk_time*C.ENEMIES['boss']['speed']
                    return 'boss-gait',math.floor(distance*6/144)%6
                return 'boss-attack-links',3
            if enemy.state=='windup' and enemy.pattern=='double_thrust' and enemy.combo_index>0:
                return 'boss-attack-links',3
            if enemy.state=='windup' and enemy.current_attack=='thrust': return 'boss-extra',0
            if enemy.state=='active' and enemy.current_attack=='thrust': return 'boss-thrust',0
            if enemy.phase==2 and enemy.state in ('windup','active','recovery'):
                return 'boss-extra',{'windup':3,'active':4,'recovery':2}[enemy.state]
        if not enemy.alive: i=5
        elif enemy.state=='stunned': i=4
        elif enemy.state=='windup': i=2
        elif enemy.state=='active': i=3
        elif enemy.state=='guard' and enemy.kind=='sword': return 'sword-parried',3
        elif enemy.hurt>0: i=4
        elif enemy.state=='approach' and enemy.moving:
            distance=enemy.walk_time*C.ENEMIES[enemy.kind]['speed']
            stride=144 if enemy.boss else 110
            return enemy.kind+'-gait',math.floor(distance*6/stride)%6
        else: i=0
        return enemy.kind,i

    def visible_enemy_pose(self,enemy):
        # Preserve the calibrated blade crossing on the contact tick, unless the
        # parried clip was redrawn (v14): then its first frame is the contact pose.
        if (enemy.alive and enemy.deflect_left>=.219 and enemy.state!='transition'
                and not self.rebuilt_enemies.get(f'rebuilt-{enemy_sprite_family(enemy)}-parried',{}).get('redrawn')):
            return self.enemy_pose(enemy)
        return rebuilt_enemy_pose(enemy,self.rebuilt_enemies) or self.enemy_pose(enemy)

    def draw_enemy(self, enemy, camera):
        asset,i=self.visible_enemy_pose(enemy)
        data=self.enemy_data[asset]
        image=self.enemies[asset]
        f=data['frames'][i]
        left,top,w,h=f['rect']; ax,ay=f['anchor']
        scale=(182 if enemy.boss else 152 if enemy.gatekeeper else 144)/data['referenceBodyHeight']
        alpha=1.
        if not enemy.alive:
            duration=data.get('durationMs',1000)/1000 if asset in self.rebuilt_enemies else 1.
            if enemy.elapsed>duration+.15:return
            fade_start=max(0.,duration-.33)
            alpha=max(.12,1-max(0.,enemy.elapsed-fade_start)/.48)
        image.opacify(alpha)
        x=enemy.x-camera
        uses_weight=enemy.alive and enemy.deflect_left<=0 and not asset.endswith('-parried') and not data.get('authoredWeight')
        dx,dy,shoe=self.enemy_weight(enemy) if uses_weight else (0.,0.,0.)
        if uses_weight and enemy.state=='approach' and not enemy.moving and i==0 and not asset.endswith('-gait'):
            settle=smooth(enemy.walk_settle/C.ENEMY_WALK_SETTLE)
            dx,dy=breathing(self.clock+enemy.uid*.27,.62 if enemy.boss else .86)
            dx+=5.*settle*enemy.walk_direction
            dy-=4.*settle
        if asset=='floodguard' and i==4 and enemy.deflect_left>=.219 and enemy.deflect_context:
            # Keep the boots fixed as the blocked spear rides up the player's guard.
            context=enemy.deflect_context
            guard_x,guard_y=self.contact_point(context,context['hint'])
            tip_x,tip_y=f['tip']
            dx=max(-44.,min(8.,enemy.facing*(guard_x-enemy.x)-(tip_x-ax)*scale))
            dy=max(-8.,min(48.,guard_y-enemy.y-(ay-tip_y)*scale+6.))
        if (asset=='rebuilt-floodguard-thrust' and enemy.alive and enemy.state=='windup'
                and not enemy.returning_thrust and enemy.deflect_left<=0):
            # The drawn windup (F2, 510 ms) already holds the spear near full reach. Draw the weight and the
            # spear back over the planted boots through F2, then release it over F3-F4 so the tip visibly
            # travels into the F5 strike.
            progress=1-enemy.timer/max(.001,enemy.windup_total)
            load=smooth(progress/.75)*(1-smooth((progress-.86)/.14))
            dx,dy,shoe=-18.*load,-4.*load,0.
        def draw_body(opacity):
            if asset.endswith('-gait'):
                stride=144 if enemy.boss else 110
                distance=enemy.walk_time*C.ENEMIES[enemy.kind]['speed']
                direction=-1 if enemy.returning_thrust else enemy.walk_direction
                shift,lean,sink=walk_contact(distance,stride,direction,(f['supportLeg']['sole']-ax)*scale)
                if enemy.state=='approach':
                    push=1.-smooth(enemy.walk_start/C.ENEMY_WALK_START)
                    lean-=7.*direction*push
                    sink+=2.5*push
                self.draw_planted_pose(image,f,x,enemy.y,enemy.facing,scale,shift,data['referenceBodyHeight'],opacity,
                                       torso_x=lean,torso_y=sink)
            elif C.FOOT_PLANT and 'plantLink' in f and asset.endswith('-walk') and enemy.state=='approach' and enemy.moving:
                # Approach steps keep the supporting sole on one spot (frames carry plantX / plantLink).
                stride=144 if enemy.boss else 110
                total=data['durationMs']/1000
                _,phase=sample_frame(data,(enemy.walk_time*C.ENEMIES[enemy.kind]['speed']%stride)/stride*total)
                shift=plant_shift(data['frames'],i,phase,scale,
                                  lambda k:stride*data['frames'][k]['durationMs']/1000/total)
                # The walk art moves its planted boot up to ~28 px between frames; bending the leg that far
                # drags the passing boot with it. A soft 16 px limit keeps both boots whole.
                shift=16.*math.tanh(shift/16.)
                self.draw_planted_pose(image,{**f,'supportLeg':plant_leg(f)},x,enemy.y,enemy.facing,scale,shift,
                                       data['referenceBodyHeight'],opacity)
            elif dx or dy or shoe:
                self.draw_weighted_pose(image,f,x,enemy.y,enemy.facing,scale,dx,dy,shoe,ay-data['referenceBodyHeight']*.28)
            else:
                image.clip_composite_draw(left,image.h-top-h,w,h,0,'h' if enemy.facing<0 else '',
                    x+enemy.facing*(w/2-ax)*scale,enemy.y+(ay-h/2)*scale,w*scale,h*scale)
        base_x=x
        def draw_lit(offset,k):
            nonlocal x
            x=base_x+offset
            image.opacify(alpha*k)
            draw_body(alpha*k)
            x=base_x
        self.lit(image,draw_lit,1.)
        image.opacify(alpha)
        if asset.endswith('-parried') and asset not in self.rebuilt_enemies:
            self.deflected_weapon(enemy,f,data,camera)
        if enemy.alive and enemy.hit_flash>0:
            flash=.8*enemy.hit_flash/C.HIT_FLASH
            p2.SDL_SetTextureBlendMode(image.texture,p2.SDL_BLENDMODE_ADD)
            image.opacify(flash)
            draw_body(flash)
            p2.SDL_SetTextureBlendMode(image.texture,p2.SDL_BLENDMODE_BLEND)
        image.opacify(1.)
        if not enemy.alive: return
        if not enemy.boss and not enemy.gatekeeper:
            box(x-27,enemy.y+155,54,5,(15,19,25))
            box(x-26,enemy.y+156,52*enemy.hp/enemy.max_hp,3,RED)
            if enemy.posture>0:
                box(x-27,enemy.y+150,54,4,(15,19,25))
                box(x-26,enemy.y+151,52*enemy.posture/enemy.posture_cap,2,GOLD)
        if enemy.broken:self.text('일섬',x,enemy.y+(255 if enemy.boss else 225),24,GOLD,True)
        self.skin.enemy_cue(enemy,x)
        if enemy.state=='guard':self.text('받아치기 준비',x,enemy.y+(242 if enemy.boss else 217),18,GOLD,True)

    def draw_duel_pose(self,group,pose,x,y,face,height,alpha=1.,rotation=0.,floor=None):
        atlas=self.duel_atlases[group]
        data=atlas['frames'][pose]
        image=self.duel_images[group]
        left,top,w,h=data['rect']
        ax,ay=data['anchor']
        scale=height/atlas['referenceBodyHeight']
        if floor is not None:
            h=min(h,int(ay+(y-floor)/scale))
        image.opacify(alpha)
        if pose=='idle':
            dx,dy=breathing(self.clock+(0.27 if group=='enemy' else 0.),.8)
            self.draw_weighted_pose(image,data,x,y,face,scale,dx,dy,0.,ay-atlas['referenceBodyHeight']*.35)
            image.opacify(1.)
            return
        dx=face*(w/2-ax)*scale
        dy=(ay-h/2)*scale
        sine,cosine=math.sin(rotation),math.cos(rotation)
        image.clip_composite_draw(left,image.h-top-h,w,h,rotation,'h' if face<0 else '',
            x+dx*cosine-dy*sine,y+dx*sine+dy*cosine,w*scale,h*scale)
        image.opacify(1.)

    def duel_blade(self,group,pose,x,y,face,height):
        data=self.duel_atlases[group]
        frame=data['frames'][pose]
        scale=height/data['referenceBodyHeight']
        ax,ay=frame['anchor']
        return tuple((x+face*(px-ax)*scale,y+(ay-py)*scale) for px,py in (frame['grip'],frame['tip']))

    def contact_point(self,context,hint):
        return parry_contact(self.hero_data['animations']['parry'],self.hero_data['weapon'],
                             *context['origin'],context['facing'],hint,
                             seconds=context.get('pose_time',0.),feedback=context.get('pose_feedback',.22))

    def deflected_weapon(self,enemy,frame,data,camera):
        scale=(182 if enemy.boss else 144)/data['referenceBodyHeight'];ax,ay=frame['anchor'];hx,hy=frame['grip']
        gx=enemy.x+enemy.facing*(hx-ax)*scale;gy=enemy.y+(ay-hy)*scale
        sweep=enemy.pattern=='sweep' and not enemy.deflect_context
        if sweep:
            if enemy.state=='windup':tip_x,tip_y=gx-enemy.facing*100,enemy.y+56
            else:
                recovery=min(1.,enemy.elapsed/.13) if enemy.state=='recovery' else 0.
                tip_x=enemy.x+enemy.facing*(C.SWEEP_REACH-35*recovery)
                tip_y=enemy.y+56+38*recovery
            angle=math.atan2(tip_y-gy,tip_x-gx)
        elif not enemy.deflect_context:
            angle=math.atan2(104,enemy.facing*15)
        else:
            contact=self.contact_point(enemy.deflect_context,enemy.deflect_context['hint'])
            elapsed=.22-enemy.deflect_left;u=max(0.,min(1.,(elapsed-.035)/.09));u=u*u*(3-2*u)
            # Boss keeps a compact forward guard; lifting behind its head silhouettes
            # the blade across the face instead of showing a controlled brace.
            raised_x=gx+enemy.facing*20 if enemy.boss else enemy.x-enemy.facing*80
            if enemy.kind=='sword' and enemy.deflect_left<=.105 and enemy.state in ('stunned','recovery'):
                # The grip follows the shoulder drawing. Let the tip turn outward as balance returns.
                recovery=max(0.,min(1.,(.62-enemy.timer)/.45))
                raised_x-=enemy.facing*85*recovery
            tx=contact[0]*(1-u)+raised_x*u
            ty=contact[1]*(1-u)+(enemy.y+(225 if enemy.boss else 200))*u
            settle=0. if enemy.kind=='sword' else max(0.,min(1.,(elapsed-.16)/.06))
            tx=tx*(1-settle)+(gx+enemy.facing*100)*settle
            ty=ty*(1-settle)+(gy-45)*settle
            angle=math.atan2(ty-gy,tx-gx)
        if enemy.kind=='sword':
            weapon=self.hero_data['weapon'];image=self.enemy_deflected_sword
            rect=[0,0,image.w,image.h];ws=112/weapon['bladeLength']
        else:
            weapon=self.enemy_weapons[enemy.kind];image=self.enemy_weapon_image
            rect=weapon['rect'];ws=weapon['forwardLength']/(weapon['tip'][0]-weapon['grip'][0])
            if sweep and enemy.state!='windup':ws*=math.hypot(tip_x-gx,tip_y-gy)/weapon['forwardLength']
        left,top,w,h=rect
        longitudinal=ws
        if enemy.kind=='spear' and enemy.deflect_context:
            length=weapon['forwardLength']
            longitudinal*=deflected_reach(length,(gx,gy),contact,enemy.deflect_left)/length
        dx=(w/2-weapon['grip'][0])*longitudinal;dy=(weapon['grip'][1]-h/2)*ws
        image.clip_composite_draw(left,image.h-top-h,w,h,angle,'',
                                  gx-camera+dx*math.cos(angle)-dy*math.sin(angle),
                                  gy+dx*math.sin(angle)+dy*math.cos(angle),w*longitudinal,h*ws)
        # Keep the original hand pixels in front of the handle.
        image=self.enemies[enemy.kind+'-parried'];left,top,_,_=frame['rect'];ox,oy,ow,oh=frame['handOverlay']
        image.clip_composite_draw(left+ox,image.h-(top+oy+oh),ow,oh,0,'h' if enemy.facing<0 else '',
            enemy.x-camera+enemy.facing*(ox+ow/2-ax)*scale,enemy.y+(ay-oy-oh/2)*scale,ow*scale,oh*scale)

    def draw_quickdraw_arc(self, x, y, face, elapsed):
        if not .10<=elapsed<.21:return
        age=(elapsed-.10)/.11
        extent=min(1.,age*5+.12)
        fade=(1-age)**.8
        points=[];indices=[]
        for i in range(37):
            t=i/36
            angle=-2.95+t*extent*3.55
            width=(1+9*math.sin(math.pi*t))*fade
            px=x+face*(8+math.cos(angle)*151)
            py=y+math.sin(angle)*24
            for offset in (0,width):
                points.append((px,py+offset,(194,229,244,round(230*fade*(.2+.8*t)))))
            if i:
                j=2*i;indices.extend((j-2,j-1,j,j-1,j+1,j))
        if not self.mesh(points,indices):
            for i in range(2,len(points),2):
                p2.draw_line(*map(round,points[i-2][:2]),*map(round,points[i][:2]),176,205,222)

    @staticmethod
    def scene_name(game):
        backgrounds=('mountain','mountain-trail-v1','dojo-courtyard-v1','dojo-inner-hall','dojo')
        eaves=game.stage_index==2 and game.route=='upper'
        return game.stage.get('background','dojo-eaves' if eaves else backgrounds[game.stage_index])

    def actor_tint(self,game):
        return C.ACTOR_TINT.get(self.scene_name(game),(255,255,255))

    def vertex_colour(self,shade,alpha):
        """Vertex RGBA for textured geometry: SDL_RenderGeometry ignores texture colour mod,
        so the scene tint set by `lit` is multiplied in here."""
        r,g,b=getattr(self,'draw_tint',(255,255,255))
        return (round(r*shade/255),round(g*shade/255),round(b*shade/255),round(255*alpha))

    def lit(self,image,draw,shift):
        """Draw an actor in the scene's light: an additive rim copy shifted toward the light, then the tinted body.
        `draw(offset_x, opacity_scale)` must draw the actor once."""
        tint=getattr(self,'frame_tint',(255,255,255))
        if tint==(255,255,255):
            draw(0.,1.);return
        p2.SDL_SetTextureColorMod(image.texture,*tint)
        self.draw_tint=tint
        p2.SDL_SetTextureBlendMode(image.texture,p2.SDL_BLENDMODE_ADD)
        draw(C.ACTOR_RIM_SIDE*C.ACTOR_RIM_OFFSET*shift,C.ACTOR_RIM_ALPHA)
        p2.SDL_SetTextureBlendMode(image.texture,p2.SDL_BLENDMODE_BLEND)
        draw(0.,1.)
        self.draw_tint=(255,255,255)
        p2.SDL_SetTextureColorMod(image.texture,255,255,255)

    def environment(self, game, camera):
        boss=game.stage_index==C.FINAL_STAGE
        indoor=game.stage_index>=C.FINAL_STAGE-1
        eaves=game.stage_index==2 and game.route=='upper'
        stage=game.stage
        scene=self.scene_name(game)
        sluice=scene=='watergate-hall'
        bg=self.backgrounds[scene]
        if indoor or scene=='dojo-bell-court':
            padding=(stage['width']-C.WIDTH)*.28
            width=C.WIDTH+padding
            left=-camera*.28
            bg.draw(left+width/2,360,width,C.HEIGHT)
            if sluice:self.sluice_falls(left,width)
        else:
            bg.draw(640-camera*.10,390,1500,845)
            if camera>900: bg.draw(2140-camera*.10,390,1500,845)
        tint=[(17,26,39),(16,34,37),(35,22,29),(34,25,21),(13,20,28)][game.stage_index]
        if eaves:tint=(16,30,42)
        if scene in ('mountain-waterway','watergate-courtyard','watergate-hall'):tint=(17,37,43)
        if scene=='dojo-upper-gallery':tint=(21,33,43)
        box(0,0,C.WIDTH,C.HEIGHT,tint,55 if not boss else 45)
        haze=C.GROUND_HAZE.get(scene)
        if haze:
            # Fade the scene's own dark colour up from the floor line so actors stand in the place, not in front of it.
            low=(*haze,C.GROUND_HAZE_ALPHA);high=(*haze,0)
            top=C.GROUND+C.GROUND_HAZE_HEIGHT
            self.mesh([(0,C.GROUND,low),(C.WIDTH,C.GROUND,low),(C.WIDTH,top,high),(0,top,high)],[0,1,2,0,2,3])
        if not boss:
            if game.stage_index==1 or scene=='watergate-courtyard':
                for n in range(44):
                    x=(n*137-self.clock*72-camera*.18)%C.WIDTH
                    y=130+(n*83-self.clock*275)%440
                    p2.draw_line(x,y,x-4,y-17,111,143,148,60)
        covered=stage.get('cover_platforms',())
        for index,(x,top,w) in enumerate(stage['platforms']):
            self.platform_supports(game.stage_index,x-camera,top,w,roof=index in covered)
        # Collision surfaces and their top edges use exactly the simulation coordinates.
        box(0,0,C.WIDTH,C.GROUND,(29,32,40))
        tile=3 if stage.get('stone_floor') else 2 if indoor else 0
        rect=self.terrain_data['frames'][tile]['rect']
        width=int(C.GROUND*rect[2]/rect[3])
        offset=int(camera)%width
        for x in range(-offset,C.WIDTH,width): self.draw_terrain(tile,x,0,width,C.GROUND)
        if sluice:
            box(0,0,C.WIDTH,C.GROUND-16,(12,22,27),104)
        for index,(x,top,w) in enumerate(stage['platforms']):
            sx=x-camera
            is_cover=index in covered
            self.draw_terrain(3 if game.stage_index in (2,C.FINAL_STAGE-1) and index not in covered else 1,
                              sx,top-(18 if is_cover else 38),w,18 if is_cover else 38)
            if is_cover:
                for edge,sign in ((sx,1),(sx+w,-1)):
                    p2.draw_line(edge,top-17,edge+sign*24,top-17,*GOLD,180)
        if not sluice:
            for n in range(12):
                x=(n*137+self.clock*(12+n%4*5)-camera*.18)%C.WIDTH
                y=155+(n*71)%360+math.sin(self.clock+n)*12
                box(x,y,3,2,(167,91,70),95)

    def sluice_falls(self,left,width):
        # Animated highlights stay between the two grilles' horizontal rails.
        for start,top in ((.197,.177),(.527,.207)):
            for n in range(5):
                x=left+width*(start+n*.0056)
                height=top+(n*.069+self.clock*(.36+n*.027))%.219
                if .263<height<.309 or .368<height<.407:continue
                y=C.HEIGHT*(1-height)
                p2.draw_line(x,y,x,y-7,127,188,180,48)

    def draw_terrain(self, index, x, y, width, height):
        left,top,w,h=self.terrain_data['frames'][index]['rect']
        self.terrain.clip_draw(left,self.terrain.h-top-h,w,h,x+width/2,y+height/2,width,height)

    def support_piece(self,index,x,y,width,height,alpha=.65,flip=False):
        left,top,w,h=self.support_data['frames'][index]['rect'];image=self.supports
        image.opacify(alpha)
        image.clip_composite_draw(left,image.h-top-h,w,h,0,'h' if flip else '',x+width/2,y+height/2,width,height)
        image.opacify(1.)

    def platform_supports(self,stage,x,top,width,roof=False):
        # Back structures share no collision; their narrow, subdued posts stay behind actors.
        if x+width<0 or x>C.WIDTH:return
        height=max(12.,top-16-C.GROUND)
        if roof:
            for sx in (x+10,x+width-36):
                self.support_piece(0,sx,C.GROUND,26,height,.62)
        elif stage in (2,C.FINAL_STAGE-1):
            beam_y=top-49
            self.draw_terrain(2,x+5,beam_y,width-10,19)
            for sx,flip in ((x+16,False),(x+width-62,True)):
                self.support_piece(1,sx,C.GROUND+18,46,height-20,.9)
                self.support_piece(2,sx if not flip else sx-28,beam_y-34,74,48,.9,flip)
                self.draw_terrain(3,sx-5,C.GROUND,56,22)
            self.draw_terrain(2,x+28,C.GROUND+32,width-56,12)
        else:
            for sx in (x+20,x+width-44):self.support_piece(0,sx,C.GROUND,24,height,.42)
            self.support_piece(3,x+width*.28,top-74,width*.44,62,.48)

    def effects(self, game, camera):
        pending=game.player.fall_edge_impact
        if pending:
            x=(pending.rect.left+pending.rect.right)/2-camera
            y=pending.rect.bottom
            tip=max(y+8,game.player.y)
            box(x-3,tip+7,6,48,GOLD,147)
            box(x-1,tip+1,2,37,INK,228)
            for side in (-1,1):
                edge=x+side*C.FALL_EDGE_RADIUS
                p2.draw_line(edge,y+3,edge-side*22,y+3,*GOLD,207)
                p2.draw_line(edge,y+3,edge,y+11,*GOLD,207)
        for wave in game.waves_in_flight:
            x=wave['x']-camera;y=wave['y']
            if wave.get('form'):
                self.form_wave(x,y,wave['facing'])
                continue
            radius=58 if wave['large'] else 34
            fall_speed=wave.get('fall_speed',0.)
            angle=-wave['facing']*math.atan2(fall_speed,wave.get('speed',680.))
            color=GOLD if wave.get('fusion') or fall_speed else TEAL
            if C.VFX_V2 and hasattr(self,'vfx'):
                self.additive(True)
                vfx_crescent(self.mesh,x,y+radius*.3,radius*1.05,wave['facing'],color,235 if wave['large'] else 190,angle)
                self.additive(False)
            else:
                self.draw_fx('sword-slash',.22,x,y,radius/45,wave['facing'],alpha=.71 if wave['large'] else .49,
                             color=color,angle=angle)
        if 'echo' in game.player.augments and game.player.opening_mark:
            x,y,facing,_,_=game.player.opening_mark
            self.draw_hero('parry',0,x-camera,y,facing,frame=1,alpha=.23,weapon=False)
        for x,y,facing in game.player.prism_marks:
            if game.player.prism=='shades':
                self.draw_hero('parry',0,x-camera,y,facing,frame=1,alpha=.28,weapon=False)
        for seal in game.player.seals:
            x,y=seal.x-camera,seal.y+5
            radius=seal.radius+(C.SEAL_DELAY_RADIUS if seal.fuse is not None else 0.)
            color=INK if seal.fuse is not None else TEAL if seal.armed else MUTED
            alpha=round(225*min(1.,seal.life/.6)) if seal.fuse is None else 245
            for side in (-1,1):
                edge=x+side*radius
                p2.draw_line(x+side*10,y+3,edge-side*8,y+3,*color,alpha)
                p2.draw_line(edge-side*9,y+4,edge+side*2,y+13,*color,alpha)
                p2.draw_line(edge+side*2,y+13,edge-side*9,y+22,*color,alpha)
                p2.draw_line(edge-side*9,y+22,edge-side*15,y+13,*color,alpha)
                p2.draw_line(edge-side*15,y+13,edge-side*9,y+4,*color,alpha)
                if seal.armed:
                    box(edge-side*6-2,y+10,4,6,color,alpha)
                p2.draw_line(x+side*10,y+3,x,y+11,*color,alpha)
                p2.draw_line(x,y+11,x+side*10,y+18,*color,alpha)
        v2=C.VFX_V2 and hasattr(self,'vfx')
        if v2 and getattr(self,'_vfx_stage',None)!=(id(game),game.stage_index):
            self._vfx_stage=(id(game),game.stage_index);self.vfx.clear()
        for e in game.effects:
            x=e['x']-camera; y=e['y']; t=1-e['life']/e['max_life']
            age=e['max_life']-e['life']
            a=round((1-t)*235)
            fresh=v2 and not e.get('_vfx')
            if fresh:
                e['_vfx']=True
                self.vfx.spawn(e)
            if e['kind']=='retreat':
                self.draw_duel_pose('augment-retreat','guard',x,y,e['facing'],C.HERO_HEIGHT,alpha=.18*(1-t))
            elif e['kind']=='stomp':
                half=C.STOMP_RADIUS*min(1.,t*3.8+.16)
                p2.draw_line(x-half,y+8,x+half,y+8,*TEAL,a)
                if v2:
                    if fresh:self.vfx.ground_wave(e['x'],e['y'],TEAL,C.STOMP_RADIUS,e['max_life'])
                else:
                    for direction in (-1,1):
                        self.draw_fx('sword-slash',.11+t*.35,x+direction*half*.57,y+19,.95,direction,alpha=a/255,color=TEAL)
            elif e['kind']=='fall_edge_impact':
                radius=C.FALL_EDGE_RADIUS*(.28+.72*min(1.,t*3))
                p2.draw_line(x-radius,y+5,x+radius,y+5,*GOLD,a)
                if v2:
                    if fresh:self.vfx.burst(e['x'],y+12,GOLD,1.3,up=True);self.vfx.dust(e['x'],y,1.5)
                else:self.draw_fx('hit-spark',.07+t*.29,x,y+12,1.6,1,alpha=a/255,color=GOLD)
            elif e['kind']=='seal_burst':
                rise=e['height']*min(1.,.40+t*3.4)
                span=e['radius']*(.55+.45*min(1.,t*5.))
                p2.draw_line(x-span,y+6,x+span,y+6,*TEAL,a)
                for side in (-1,1):
                    points=[(x,y+5),(x+side*span*.78,y+rise*.36),
                            (x+side*span*.34,y+rise),(x+side*span*.18,y+rise*.36)]
                    self.mesh([(*point,(*TEAL,round(a*.50))) for point in points],(0,1,3,1,2,3))
                    p2.draw_line(*points[1],*points[2],*INK,a)
                if v2:
                    if fresh:self.vfx.burst(e['x'],y+30,TEAL,1.1,up=True)
                else:self.draw_fx('hit-spark',.16+t*.38,x,y+rise*.33,1.25,1,alpha=a/255,color=TEAL)
            elif e['kind']=='prism_rain':
                elapsed=e['max_life']-e['life']
                fall=max(0.,min(1.,1-(e['impact']-elapsed)/.15))
                tip=y+e.get('height',180)*(1-fall**2)
                box(x-25,y+2,50,2,GOLD,a)
                box(x-1,tip,2,72,GOLD,a)
                box(x-2,tip+12,4,31,INK,a)
                box(x-5,tip+45,10,2,GOLD,a)
                if fall>=1.:
                    if v2:
                        if not e.get('_landed'):e['_landed']=True;self.vfx.burst(e['x'],y+30,GOLD,.8,ring=False,up=True)
                    else:self.draw_fx('sword-slash',.1+t*.35,x,y+35,.85,1,alpha=a/255,color=GOLD)
            elif e['kind']=='prism_shade':
                if e['life']>.26:continue
                t=1-e['life']/.26
                self.draw_hero('attack',.25,x,y,e['facing'],frame=4,alpha=.64*(1-t))
                if v2:
                    if not e.get('_shade'):
                        e['_shade']=True
                        self.vfx.slash(e['x']+e['facing']*40,y+90,e['facing'],2,0.,1.3,GOLD if e.get('fusion') else TEAL,.26)
                else:self.draw_fx('sword-slash',.07+t*.48,x+e['facing']*40,y+90,1.65,e['facing'],alpha=.56,
                                  color=GOLD if e.get('fusion') else TEAL)
            elif e['kind']=='roof_reflect':
                contact_x,y=self.contact_point(e,(e['x'],e['y']))
                x=contact_x-camera
                tx,ty=e['to'];tx-=camera
                flight=min(1.,t*.25/.16)
                px=x+(tx-x)*flight;py=y+(ty-y)*flight
                if flight<1:self.roof_spear(px,py,math.atan2(ty-y,tx-x),TEAL,a)
            elif e['kind']=='slash':
                # Baked sword poses use the authored slash FX at contact.
                face=e.get('facing',1)
                combo=e.get('combo',0)
                angle=0.
                height_ratio=1.
                scale=1.06 if e.get('finisher') else .93
                pin_tip=False
                if e.get('augment_pose'):
                    grip,tip=self.duel_blade(*e['augment_pose'],x-face*43,y-85,face,C.HERO_HEIGHT)
                    floor=e.get('art_floor')
                    if floor is not None and tip[1]<floor<grip[1]:
                        fraction=(grip[1]-floor)/(grip[1]-tip[1])
                        tip=(grip[0]+fraction*(tip[0]-grip[0]),floor)
                    x,y=tip
                    angle=face*math.atan2(tip[1]-grip[1],face*(tip[0]-grip[0]))
                    scale=min(1.,math.dist(grip,tip)/79)
                    pin_tip=True
                elif e.get('airborne'):
                    art=self.hero_data['animations'][f'air-cut-{combo+1}']
                    pose=art['frames'][art['impactFrame']]
                    ax,ay=pose['anchor'];gx,gy=pose['grip'];tx,ty=pose['tip']
                    art_scale=148/art['referenceBodyHeight']
                    x+=face*((tx-ax)*art_scale-43)
                    y+=(ay-ty)*art_scale-85
                    angle=face*math.atan2(gy-ty,tx-gx)
                    height_ratio=.76
                    pin_tip=True
                color=GOLD if e.get('enhanced') else TEAL if e.get('echo') or e.get('backcut') else None
                if v2:
                    if fresh and self.art_fx and not e.get('echo'):
                        name='counter' if e.get('counter') else f'slash-{min(2,combo)+1}'
                        k=scale*(1.12 if pin_tip else 1.)*(.80 if name=='counter' else .68 if combo==2 else .60)
                        lift=0. if pin_tip or name=='counter' else 10.
                        self.art_fx.spawn(name,x+camera+face*(28 if name=='counter' else 6),y+lift,face,angle,k)
                    elif fresh:
                        self.vfx.slash(x+camera,y,face,combo,angle,scale*(1.12 if pin_tip else 1.),color,e['max_life'])
                else:
                    self.draw_combat_fx('slash',age,x,y,face,scale,
                                        .52 if e.get('echo') else .92,angle,height_ratio,color,pin_tip=pin_tip)
            elif e['kind']=='number':
                color=RED if e.get('bleed') else INK if e.get('braced') else GOLD
                self.text(e['text'],x,y+t*32,21 if e.get('finisher') else 18,color,True)
            elif e['kind']=='parry':
                if 'origin' in e:
                    contact=self.contact_point(e,(e['x'],e['y']))
                    x,y=contact[0]-camera,contact[1]
                if v2:
                    strong=e.get('perfect',True) and not e.get('counter')
                    if fresh:self.vfx.parry(x+camera,y,e.get('facing',1),strong=strong)
                    if fresh and strong and self.art_fx:self.art_fx.spawn('parry',x+camera,y,e.get('facing',1),0.,.55)
                else:
                    self.draw_combat_fx('parry',age,x,y,e.get('facing',1),.89)
            elif e['kind']=='brace':
                if not v2:self.draw_fx('parry',t*.28,x,y,.65,e.get('facing',1),alpha=.78)
            elif e['kind']=='heal':
                p2.draw_circle(int(x),int(y),int(25+t*30),*TEAL,a)
                self.text('+ 회복',x,y+35+t*40,18,TEAL,True)
            elif e['kind'] in ('hit','hurt'):
                if v2:
                    if fresh and e['kind']=='hit' and self.art_fx:
                        self.art_fx.spawn('hit',x+camera,y,e.get('facing',1),0.,.62 if e.get('finisher') else .50)
                    continue
                self.draw_combat_fx('hit',age,x,y,e.get('facing',1),1.12 if e.get('finisher') else .92)
                color=RED if e['kind']=='hurt' else GOLD
                facing=e.get('facing',1)
                for i in range(5):
                    angle=(i-2)*.34;distance=t*(32+i*5)
                    sx=x+facing*math.cos(angle)*distance;sy=y+math.sin(angle)*distance
                    p2.draw_line(int(sx),int(sy),int(sx+facing*(3+(1-t)*4)),int(sy+math.sin(angle)*3),*color,a)
            elif e['kind']=='land':
                if not v2:self.draw_combat_fx('landing',age,x,y+2,scale=.67+.16*min(e['power'],1.5))
            elif e['kind']=='combat_label':
                self.skin.toast(e['text'],x,y+t*14,130)
            elif e['kind']=='enemy_slash':
                self.draw_enemy_swing_fx(game,e,age,camera,fresh if v2 else None)
        for enemy in game.living:
            if enemy.boss and enemy.state=='transition':
                if v2:
                    if not getattr(enemy,'_vfx_phase',False):
                        enemy._vfx_phase=True;self.vfx.phase(enemy.x,enemy.y)
                else:self.draw_combat_fx('phase',enemy.elapsed-.095,enemy.x-camera,enemy.y+8,enemy.facing,alpha=.70)
        if v2 and self.art_fx:
            self.art_fx.update(self.vfx_dt);self.art_fx.draw(camera,self.additive)
        if v2:
            self.vfx.update(self.vfx_dt)
            self.vfx.draw(self.mesh,camera,screen=lambda a:box(0,0,C.WIDTH,C.HEIGHT,(255,255,255),a),additive=self.additive)

    def draw_enemy_swing_fx(self,game,e,age,camera,fresh=None):
        face=e.get('facing',1)
        name='thrust' if e.get('thrust') else 'low' if e.get('attack')=='sweep' or e.get('low_cut') else 'slash'
        scale={'thrust':.87,'low':.78,'slash':.98}[name]
        x,y=e['x']-camera,e['y']
        angle=face*.42 if e.get('rising') else 0.
        pin_tip=False
        clip=self.rebuilt_enemies.get(e.get('art'))
        if clip:
            frame=clip['frames'][clip['impactFrame']]
            if 'tip' in frame:
                enemy=next((actor for actor in game.enemies if actor.uid==e.get('enemy')),None)
                ox,oy=(enemy.x,enemy.y) if enemy else e['art_origin']
                ax,ay=frame['anchor']
                tx,ty=frame['tip']
                gain=clip['displayBodyHeight']/clip['referenceBodyHeight']
                x,y=ox-camera+face*(tx-ax)*gain,oy+(ay-ty)*gain
                pin_tip=True
                if 'grip' in frame:
                    gx,gy=frame['grip']
                    angle=face*math.atan2(gy-ty,tx-gx)
        if fresh is not None:
            # v2: the enemy's cut is drawn in warm steel so it reads apart from the player's white arcs.
            if fresh:
                wx=x+camera
                if self.art_fx and 'enemy-'+name in self.art_fx.clips:
                    self.art_fx.spawn('enemy-'+name,wx,y,face,angle,ENEMY_FX_SCALE[name]*scale)
                elif name=='thrust':self.vfx.thrust(wx,y,face,face*angle if pin_tip else 0.,(255,170,140),170*scale,e['max_life'])
                else:self.vfx.slash(wx,y,face,2 if name=='low' else 0,angle,scale*(.9 if name=='low' else 1.),(255,176,150),e['max_life'])
            return
        self.draw_combat_fx(name,age,x,y,face,scale,.86,angle,pin_tip=pin_tip)

    def draw_combat_fx(self,name,age,x,y,face=1,scale=1.,alpha=1.,angle=0.,height_ratio=1.,color=None,*,pin_tip=False):
        data=self.combat_fx[name]
        if not 0<=age*1000<data['durationMs']:return
        index,_=sample_frame(data,age)
        frame=data['frames'][index]
        left,top,w,h=frame['rect']
        ax,ay=frame['anchor']
        size=data['projectScale']*scale
        dx,dy=face*(w/2-ax)*size,(ay-h/2)*size*height_ratio
        if pin_tip and 'leadOffset' in frame:
            lead_x,lead_y=frame['leadOffset']
            dx-=face*lead_x*size
            dy-=lead_y*size*height_ratio
        sine,cosine=math.sin(angle),math.cos(angle)
        image=self.combat_fx_image
        image.opacify(alpha)
        if color:p2.SDL_SetTextureColorMod(image.texture,*color)
        image.clip_composite_draw(left,image.h-top-h,w,h,angle,'h' if face<0 else '',
            x+dx*cosine-dy*sine,y+dx*sine+dy*cosine,w*size,h*size*height_ratio)
        if color:p2.SDL_SetTextureColorMod(image.texture,255,255,255)
        image.opacify(1.)

    def form_wave(self,x,y,facing):
        # A low, swept edge distinguishes this cut from the tall prism crescent.
        points=[]
        for dx,dy,width,alpha in ((-36,-12,0,0),(-8,-8,8,180),(10,0,9,235),(15,11,5,245),(10,23,0,35)):
            points.extend(((x+dx*facing,y+dy,(249,218,145,alpha)),
                           (x+(dx-width)*facing,y+dy+width,(166,104,44,alpha//2))))
        indices=[j for n in range(0,8,2) for j in (n,n+1,n+2,n+1,n+3,n+2)]
        if not self.mesh(points,indices):
            for i in range(0,8,2):
                p2.draw_line(*points[i][:2],*points[i+2][:2],*GOLD,240)

    def draw_fx(self, name, seconds, x, y, scale, facing=1, reverse=False, alpha=1., color=None, height_ratio=1., angle=0.):
        data=self.fx_data[name]; image=self.fx_images[name]
        meta=data['meta']['pixelfx']
        i=min(len(data['frames'])-1,int(max(0,seconds)*meta['fps']))
        f=data['frames'][i]['frame']
        px,py=meta['pivot']
        # Pin the visible centre of the effect, not the stock actor's feet.
        py-=20 if name=='hit-spark' else 26 if name=='sword-slash' else 0
        if name=='sword-slash': px+=6
        dx=(f['w']/2-px)*scale*facing
        height_scale=scale*height_ratio
        dy=(py-f['h']/2)*height_scale*(-1 if reverse else 1)
        if angle:
            cosine,sine=math.cos(angle),math.sin(angle)
            dx,dy=dx*cosine-dy*sine,dx*sine+dy*cosine
        flip=('h' if facing<0 else '')+('v' if reverse else '')
        image.opacify(alpha)
        if color is not None:p2.SDL_SetTextureColorMod(image.texture,*color)
        image.clip_composite_draw(f['x'],image.h-f['y']-f['h'],f['w'],f['h'],angle,flip,x+dx,y+dy,f['w']*scale,f['h']*height_scale)
        if color is not None:p2.SDL_SetTextureColorMod(image.texture,255,255,255)
        image.opacify(1.)

    def roof_spear(self,x,y,angle,color,alpha):
        weapon=self.enemy_weapons['spear'];image=self.enemy_weapon_image
        left,top,w,h=weapon['rect'];tip_x,tip_y=weapon['tip']
        scale=weapon['forwardLength']/(tip_x-weapon['grip'][0])
        dx=(w/2-tip_x)*scale;dy=(tip_y-h/2)*scale
        p2.SDL_SetTextureColorMod(image.texture,*color)
        image.opacify(alpha/255)
        image.clip_composite_draw(left,image.h-top-h,w,h,angle,'',x+dx*math.cos(angle)-dy*math.sin(angle),
                                  y+dx*math.sin(angle)+dy*math.cos(angle),w*scale,h*scale)
        image.opacify(1.);p2.SDL_SetTextureColorMod(image.texture,255,255,255)
        c,s=math.cos(angle),math.sin(angle)
        for offset in (-1,0,1):
            p2.draw_line(x-s*offset,y+c*offset,x-c*25-s*offset,y-s*25+c*offset,*color,alpha)

    def enemy_threat(self,enemy,camera):
        bounds=enemy.attack_bounds
        active=enemy.state=='active'
        urgent=enemy.timer<.18
        color=INK if urgent and not active else (199,105,71)
        y=enemy.aim_y+3 if enemy.pattern=='drop' else enemy.y+3
        left,right=bounds.left-camera,bounds.right-camera
        box(left,y,right-left,8,color,80 if urgent else 43)
        box(left,y,right-left,2,color,230 if urgent else 145)
        if enemy.pattern=='drop':
            x=(left+right)/2
            if urgent or active:
                progress=1. if active else 1.-enemy.timer/.18
                # The tip passes through the player-height zone as the attack activates.
                tip=y+(7 if enemy.drop_blocked else 42)+(1.-progress**2)*206
                self.roof_spear(x,tip,-math.pi/2,INK,220)
        else:
            for x,direction in ((left,1),(right,-1)):
                p2.draw_line(x,y+2,x,y+11,*color,225)
                p2.draw_line(x,y+11,x+direction*7,y+11,*color,225)

    @staticmethod
    def drop_zone_edges(enemy,camera):
        bounds=enemy.attack_bounds
        y=enemy.aim_y+3
        color=INK if enemy.timer<.18 else (234,164,106)
        # Keep the sides of the marked landing zone legible beside the player's feet.
        for edge,direction in ((bounds.left-camera,1),(bounds.right-camera,-1)):
            box(edge-3,y,6,20,(27,20,19),220)
            box(edge-2,y+2,4,17,color,245)
            box(min(edge,edge+direction*11),y+2,11,3,color,245)

    def hud(self,game,camera,mouse=(0,0)):
        self.skin.hud(game,camera,mouse)

    @staticmethod
    def card_at(x,y,count=3):
        return Interface.card_at(x,y,count)

    def reward(self,game,mouse):
        self.hover=self.ui.reward_focus
        self.skin.reward(game)

    def title(self):
        self.skin.title()

    def menu(self,game,mouse):
        ui=self.ui
        if ui.page not in ('main','modes'):
            box(0,0,1280,720,(7,13,21),246)
            self.skin.frame('card',100,24,1080,666)
            self.text({'help':'조작과 전투','bindings':'키 설정'}.get(ui.page,'설정'),640,640,44,INK,True,display=True)
            if ui.page=='bindings':
                self.text(ui.binding_status or '동작을 선택하고 새 키를 누르세요',640,568,20,TEAL,True)
                self.text('좌클릭 공격 · 우클릭 패링',640,78,18,MUTED,True)
            elif ui.page=='help':
                if hasattr(self,'bindings'):
                    keys={action:p2.SDL_GetKeyName(key).decode('utf8') for action,key in self.bindings.items()}
                else:
                    keys={'left':'A','right':'D','jump':'SPACE','attack':'Z','parry':'X','heal':'Q','skill':'E'}
                practice=getattr(game,'practice_drill','')
                heal_help=('연습에서는 대련을 다시 시작할 때 체력 회복' if practice else
                           '심화 삼연전에는 회복약이 없다' if getattr(game,'mode','')=='gauntlet_master' else
                           '삼연전 전체에서 회복약 하나' if game.gauntlet_round is not None else '제자리 회복 · 완료 시 소모 · 돌파마다 충전')
                rows=[(keys['left']+' / '+keys['right'],'좌우 이동'),
                      (keys['jump'],'점프 · 공중에서도 베기와 패링'),
                      ('좌클릭 / '+keys['attack'],'베기 · 이어 누르면 연격'),
                      ('우클릭 / '+keys['parry'],'타격 직전 정면 패링 · 빠를수록 정확'),
                      (keys['heal'],heal_help),
                      (keys.get('skill','E'),f'검기 {C.KI_SKILL_COST} 소모 · 넓고 강한 검기베기')]
                if getattr(self,'gamepad_active',False):
                    rows=[('스틱·십자키','좌우 이동'),('A','점프 · 메뉴 확인'),
                          ('X','베기 · 이어 누르면 연격'),('RB','타격 직전 정면 패링 · 빠를수록 정확'),('Y',heal_help),
                          ('LB',f'검기 {C.KI_SKILL_COST} 소모 · 넓고 강한 검기베기')]
                    self.text('Start 일시정지 · B 돌아가기',145,140,18,MUTED)
                for i,(key,desc) in enumerate(rows):
                    y=550-i*52;self.text(key,145,y,21,TEAL);self.text(desc,310,y,18,INK)
                self.text('검사: 짧은 베기 · 창병: 긴 찌르기',145,232,18,GOLD)
                self.text('도장주: 2페이즈 · 사망 시 처음부터',145,202,18,INK)
                if game.gauntlet_round is not None:
                    self.text('남은 체력으로 다음 전투를 시작',145,172,18,MUTED)
                self.skin.frame('card',748,150,410,443)
                self.text('내 검술과 증강',953,560,25,GOLD,True,display=True)
                player=game.player
                if player.prism_fusion:
                    name,description=C.PRISM_FUSIONS[player.prism][player.prism_fusion]
                    self.text(name,145,131,21,GOLD,display=True)
                    self.skin.block(description,145,103,550,18,INK)
                # only what the player has: empty 'not chosen yet' slots were three rows of noise
                keys=([player.style] if player.style else [])+[k for k in C.AUGMENTS if k in player.augments]
                condensed=len(keys)>3
                if not keys:
                    self.text('아직 없음',953,500,21,MUTED,True)
                    self.text('전투를 넘길 때마다 하나씩 고른다',953,466,18,MUTED,True)
                for i,key in enumerate(keys):
                    y=510-i*(72 if condensed else 116);catalog=C.STYLES if key in C.STYLES else C.AUGMENTS
                    if key:
                        spent=(key=='revive' and player.revive_used) or (key=='unyielding' and player.unyielding_used)
                        active=key=='unyielding' and player.unyielding_left>0
                        title=catalog[key][0]+(' · 발동 중' if active else ' · 소모' if spent else '')
                        self.skin.seal(key,780,y+7,32,MUTED if spent and not active else GOLD)
                        self.text(title,810,y,21,MUTED if spent and not active else GOLD,display=True)
                        for j,line in enumerate(choice_detail(key,player)):
                            self.text(line,780,y-(24 if condensed else 34)-j*(15 if condensed else 22),15 if condensed else 18,INK if j<2 else MUTED)
                self.text('아이콘: Lorc / Game-icons.net · CC BY 3.0',640,46,15,MUTED,True)
            else:
                self.text(ui.settings_status,640,565,18,MUTED,True)
                if getattr(self,'gamepad_active',False):
                    self.text('← → 음량 조절 · A 변경',640,565 if not ui.settings_status else 526,18,MUTED,True)
                    self.text('B 돌아가기   Back 조작 안내',640,78,18,MUTED,True)
                else:
                    self.text('← → 음량 조절 · Enter 또는 클릭으로 변경',640,565 if not ui.settings_status else 526,18,MUTED,True)
                    self.text('M 음소거   F7/F8 음량   F6 흔들림   F1 조작 안내',640,78,18,MUTED,True)
        for i,(action,label,x,y,w,h) in enumerate(ui.buttons(game)):
            if action=='ending_result' and getattr(self,'gamepad_active',False):label='기록 보기 · A'
            selected=i==ui.focus
            value={'volume':f'{round(self.volume*100)}%','mute':'켜짐' if self.muted else '꺼짐',
                   'shake':'켜짐' if self.shake_enabled else '꺼짐','hints':'켜짐' if self.hints_enabled else '꺼짐'}.get(action,'')
            if ui.page=='bindings' and action in self.bindings:
                value=p2.SDL_GetKeyName(self.bindings[action]).decode('utf8')
                if action==ui.binding_target:value='…'
            self.skin.button(label,x,y,w,h,selected,value)

    def epilogue(self,game,mouse):
        elapsed=C.ENDING_DURATION-game.ending_left
        scale=1.+min(.025,elapsed*.007)
        self.backgrounds['dojo-epilogue'].draw(C.WIDTH/2,C.HEIGHT/2,C.WIDTH*scale,C.HEIGHT*scale)
        fade=min(1.,elapsed/.55)
        box(0,0,C.WIDTH,C.HEIGHT,(8,11,16),round(230*(1-fade)))
        if elapsed>=.55:
            self.text('사형의 검이 멎었다.',640,152,25,INK,True,display=True)
        self.menu(game,mouse)

    def result(self,game):
        p=game.player
        self.skin.frame('card',165,252,950,400)
        clear=game.state=='clear'
        gauntlet=game.gauntlet_round is not None
        if gauntlet:
            title=f'{C.GAUNTLET_TITLES[game.mode]} {"돌파" if clear else "중단"}'
            scores=self.ui.gauntlet_scores(game.mode)
            best=scores.get(game.gauntlet_kit)
            if not scores and game.mode=='gauntlet':best=self.ui.gauntlet_best_ms
            subtitle=f'최고 기록 {best/1000:.2f}초' if best else ''
        else:
            title='도장에 돌아왔다' if clear else '패배'
            subtitle=('난장 완주' if game.mode=='chaos' else '정규 완주') if clear else f'쓰러진 곳 · {game.stage["name"]}'
        self.text(title,640,574,44,GOLD if clear else INK,True,display=True)
        if subtitle:self.text(subtitle,640,514,21,MUTED,True)
        stages=C.GAUNTLET_COURSES[game.mode] if gauntlet else C.STAGES
        current=game.gauntlet_round if gauntlet else game.stage_index
        step=534/(len(stages)-1)
        for i,stage in enumerate(stages):
            x=373+i*step;complete=clear or i<current
            if i<len(stages)-1:box(x,449,step,2,(72,85,98))
            p2.draw_circle(x,450,9,*(GOLD if complete else RED if i==current else MUTED))
            if gauntlet:
                self.text(stage['name'],x,411,18,GOLD if complete else MUTED,True)
                continue
            name=C.ROUTES[game.route][0] if i==1 and game.route in C.ROUTES else stage['name']
            if i==0 and game.opening_path:name=C.OPENING_PATHS[game.opening_path][0]
            if i==2 and game.route in C.COURTYARDS:name=C.COURTYARDS[game.route]['name']
            if i==C.FINAL_STAGE-1 and game.route in C.INNER_HALLS:name=C.INNER_HALLS[game.route]['name']
            self.text(name,x,411,18,GOLD if complete else MUTED,True)
        self.text(f'처치 {p.kills}     패링 {p.parries}회     {int(game.time)//60:02d}:{int(game.time)%60:02d}',640,367,25,TEAL,True)
        names=[C.STYLES[p.style][0]] if p.style else []
        names += [C.AUGMENTS[k][0] for k in C.AUGMENTS if k in p.augments]
        if p.prism:
            prism=C.PRISMS[p.prism][0]
            if p.prism_upgrade:prism+=' → '+C.PRISM_UPGRADES[p.prism][p.prism_upgrade][0]
            names.append(prism)
            if p.prism_fusion:names.append(C.PRISM_FUSIONS[p.prism][p.prism_fusion][0])
        if p.form:names.append(C.FINAL_FORMS[p.form][0])
        if names:self.text(' · '.join(names),640,329,21,GOLD,True)
        if not clear and game.last_hit:self.text(last_hit_text(game.last_hit),640,292,18,INK,True)

    def draw(self, game, dt, mouse=(0,0), gallery=None):
        self.clock+=dt;self.vfx_dt=dt
        hp=game.player.hp
        if game.state=='dead':self.hp_delay=self.hp_trail=0.
        elif hp<self.hp_seen:self.hp_delay=.22
        elif hp>self.hp_seen:self.hp_trail=hp
        self.hp_delay=max(0.,self.hp_delay-dt)
        if self.hp_delay==0:self.hp_trail=max(hp,self.hp_trail-dt*C.MAX_HP*.9)
        self.hp_seen=hp
        p2.clear_canvas()
        if gallery is not None:
            self.gallery(gallery)
            return
        if game.state=='title': self.title(); self.menu(game,mouse); return
        if game.ending_left>0:self.epilogue(game,mouse);return
        # Negative native viewports can discard the world on SDL/D3D drivers.
        # Shake world coordinates instead, leaving the HUD and viewport intact.
        kick_dir,kick_left=getattr(game,'kick',(1,0.))
        kick=kick_dir*C.EXECUTE_KICK*(kick_left/C.EXECUTE_KICK_TIME)**2
        camera=game.camera+(math.sin(self.clock*111)*game.shake+kick if self.shake_enabled else 0.)
        self.frame_tint=self.actor_tint(game)
        self.environment(game,camera)
        for enemy in game.living:
            if enemy.state in ('windup','active') and enemy.current_attack in ('sweep','drop'):
                self.enemy_threat(enemy,camera)
        for actor in [*game.enemies,game.player]:
            if actor is game.player or actor.alive or actor.elapsed<.5:self.shadow(actor,game,camera)
        for actor in [*game.living,game.player]:self.backlight(actor,game,camera)
        p=game.player
        name=('attack' if p.combo_index==0 else f'attack{p.combo_index+1}') if p.action=='attack' else p.action if p.action in ('parry','hurt','death') else 'jump' if not p.grounded else 'run' if p.moving else 'idle'
        if p.action=='idle' and p.grounded and p.landing_left>0:
            name='jump'
        elif p.action=='idle' and p.grounded and p.brake_left>0:
            name='brake' if p.brake_left>C.RUN_STOP_TIME*.4 else 'idle'
        seconds=p.action_time if p.action in ('attack','parry','hurt','death') else self.clock
        tilt=0.
        settle=0.
        if p.action=='death' and not p.grounded:
            name,seconds,tilt=falling_death_pose(p.vy)
        if name=='run': seconds=p.run_time
        if p.action=='idle' and not p.moving and p.parry_feedback>0:
            name='parry';seconds=p.action_time
        if p.action=='idle' and p.attack_lock>0 and p.recoil_left>0:
            name='hurt';seconds=p.recoil_time-p.recoil_left
        if name=='parry':seconds=parry_pose_time(self.hero_data['animations']['parry'],seconds,p.parry_feedback)
        if p.action=='attack' and not p.grounded:
            name=f'air-cut-{p.combo_index+1}'
            seconds+=1e-8
        elif p.action=='attack':
            run_entry=0.
            bridge=self.hero_data['animations'].get('run-slash')
            if p.attack_from_run and p.grounded:
                ready=bridge or self.hero_data['animations']['run-ready']
                run_entry=(0. if bridge else C.RUN_ATTACK_BRAKE)+sum(f['durationMs'] for f in ready['frames'])/1000
            landing_beat=p.landing_left>0 and p.attack_fired and seconds>C.ATTACKS[p.combo_index]['impact']+.065
            if seconds<p.attack_landing_entry or landing_beat:
                name='jump'
            elif run_entry and bridge and seconds<run_entry:
                name='run-slash'  # drawn bridge: the runner plants and raises the sword in one motion
            elif run_entry and bridge:
                seconds=attack_pose_time(self.hero_data['animations'][name],seconds,p.combo_index,run_entry,0.,3)
            elif run_entry and seconds<C.RUN_ATTACK_BRAKE:
                name='brake'
            elif run_entry and seconds<run_entry:
                name='run-ready';seconds-=C.RUN_ATTACK_BRAKE
            else:seconds=attack_pose_time(self.hero_data['animations'][name],seconds,p.combo_index,run_entry,p.attack_landing_entry)
        face=p.facing
        if p.counter_left>0 and p.action in ('hurt','idle'):
            name='attack3'
            seconds=counter_pose_time(self.hero_data['animations'][name],1-p.counter_left/C.COUNTER_DISPLAY)
            face=p.counter_facing
        brake_elapsed=C.RUN_STOP_TIME-p.brake_left
        if (name=='brake' and p.action=='idle' and brake_elapsed<.036 and p.brake_origin
                and p.brake_origin[2]==face and self.geometry_supported
                and 'carry' not in self.hero_data['animations']):  # with carry art, carry is the first beat
            # Finish dropping the free boot before committing to the full-body brake drawing.
            name,seconds='run',p.brake_origin[1]
            settle=smooth(brake_elapsed/.036)
        frame=None
        if name=='jump':
            frame=5 if p.grounded else 0 if p.vy>585 else 1 if p.vy>300 else 2 if p.vy>0 else 3 if p.vy>-300 else 4
        name=sword_carry_pose(name,action=p.action,grounded=p.grounded,moving=p.moving,run_time=p.run_time,
                              brake_elapsed=brake_elapsed,jump_frame=frame if name=='jump' else None,
                              available='carry' in self.hero_data['animations'])
        if name=='carry':frame=0
        if p.action=='idle' and p.counter_left<=0:
            name=attack_recover_pose(name,recover_left=p.recover_left,grounded=p.grounded,
                                     available='attack2-recover' in self.hero_data['animations'])
            if name=='attack2-recover':frame=0
        damage_flash=p.invulnerable>0 and (game.stage_time>=C.STAGE_ENTRY_GRACE or p.action=='hurt')
        alpha=.45 if damage_flash and int(self.clock*16)%2 else 1.
        if p.counter_left>C.COUNTER_DISPLAY-.12:alpha=1.
        # The successful sweep passes on the far side of the opponent. Keeping
        # it on the foreground layer makes a non-damaging parry look like a stab.
        for enemy in sorted(game.enemies,key=lambda e:e.alive):self.draw_enemy(enemy,camera)
        draw_x=p.x-camera
        ground_weight=(0.,0.)
        if name in ('brake','run-ready','carry'):
            align=self.brake_alignment(p,face,name,seconds)
            if p.action=='idle':
                align*=smooth((p.brake_left/C.RUN_STOP_TIME-.4)/.6)
            draw_x+=align
        if name=='run' and p.brake_left<=0.:
            push=1.-smooth(p.run_time/.095)
            ground_weight=(-13.*push,7.*push)
        elif p.action=='idle' and p.brake_left>0 and name in ('brake','idle'):
            settle=smooth(p.brake_left/C.RUN_STOP_TIME)
            ground_weight=(7.*settle,-7.*settle)
        augment_pose=augment_player_pose(p,self.duel_atlases)
        if augment_pose:
            group,pose=augment_pose
            floor=game._landing_surface(p.x,p.y,C.GROUND) if pose=='plunge' else None
            self.draw_duel_pose(group,pose,p.x-camera,p.y,p.facing,C.HERO_HEIGHT,alpha,floor=floor)
        else:
            squash=landing_squash(p.landing_left,C.LANDING_POSE) if name=='jump' and p.grounded else (1.,1.)
            self.draw_recover_ghost(p,name,seconds,frame,draw_x,face,alpha)
            self.lit(self.hero[name],lambda dx,k:self.draw_hero(name,seconds,draw_x+dx,p.y,face,alpha=alpha*k,frame=frame,
                           ground_weight=ground_weight,tilt=tilt,settle=settle,squash=squash),1.)
        if name=='parry' and p.parry_feedback>0 and not augment_pose:
            self.draw_quickdraw_arc(p.x-camera,p.y+77,face,.22-p.parry_feedback)
        # The readied thrust runs in front of the coat at close range.
        for enemy in game.enemies:
            if self.visible_enemy_pose(enemy)==('boss-extra',0):
                data=self.enemy_data['boss-extra']; ax,ay=data['frames'][0]['anchor']
                scale=182/data['referenceBodyHeight']; image=self.enemies['boss-extra']
                dx,dy,_=self.enemy_weight(enemy)
                image.clip_composite_draw(224,image.h-269,177,14,0,'h' if enemy.facing<0 else '',
                    enemy.x-camera+enemy.facing*((312.5-ax)*scale+dx),enemy.y+(ay-262)*scale+dy,177*scale,14*scale)
        if p.counter_ready:
            # Ready charge follows the body; clash sparks remain at the contact.
            for i in range(4):
                phase=(self.clock*1.6+i*.25)%1
                sx=p.x-camera+(i%2*2-1)*(20+phase*8)
                sy=p.y+45+phase*43
                box(sx,sy,2,6,RED,round(160*math.sin(phase*math.pi)))
        if p.action=='heal':
            progress=min(1.,p.action_time/C.HEAL_TIME)
            box(p.x-camera-24,p.y+158,48,4,(25,35,40),220)
            box(p.x-camera-24,p.y+158,48*progress,4,TEAL,230)
        if p.prism_marks and game.state=='playing':
            count=1 if p.prism=='wave' and p.prism_fusion!='wave_rhythm' else len(p.prism_marks)
            for i in range(count):
                box(p.x-camera+(i-(count-1)/2)*12-3,p.y+168,6,9,GOLD)
        self.effects(game,camera)
        for enemy in game.living:
            if enemy.state=='windup' and enemy.current_attack=='drop':
                self.drop_zone_edges(enemy,camera)
        if game.state!='reward' and not game.result_visible:
            self.hud(game,camera,mouse)
        if game.state=='reward':self.reward(game,mouse);self.menu(game,mouse)
        elif game.state=='paused' or game.result_visible:
            box(0,0,1280,720,(7,12,19),210)
            if game.state=='paused':
                self.skin.frame('band',380,470,520,135)
                self.text('일시정지',640,551,44,INK,True,display=True)
                self.text('B 계속하기 · 방향 패드 선택 · A 확인' if getattr(self,'gamepad_active',False) else
                          'ESC 계속하기 · 방향키 선택 · ENTER 확인',640,493,18,MUTED,True)
            else:
                self.result(game)
            self.menu(game,mouse)

    def gallery(self, index):
        box(0,0,1280,720,(14,22,31))
        labels=[('idle','대기'),('run','이동'),('jump','점프'),('attack','내려베기'),('attack2','올려베기'),('attack3','마무리 베기'),('parry','패링'),('hurt','피격'),('death','사망')]
        name,label=labels[index%len(labels)]
        self.text('주인공 모션 보기',640,655,32,GOLD,True)
        self.text(f'{index%9+1} / 9   {label}',640,597,25,INK,True)
        box(140,169,1000,2,(90,101,108))
        self.draw_hero(name,self.clock,300,170,1,240)
        self.draw_hero(name,self.clock,980,170,-1,240)
        self.text('오른쪽 / 왼쪽 방향',640,123,18,MUTED,True)
        self.text('← → 모션 변경   ·   ENTER 게임 시작   ·   ESC 종료',640,65,21,TEAL,True)


def capture(path):
    """Capture the real SDL renderer to PNG; no image dependency at runtime."""
    width,height=C.WIDTH,C.HEIGHT
    pixels=(ctypes.c_ubyte*(width*height*4))()
    result=p2.SDL_RenderReadPixels(p2.renderer,None,p2.SDL_PIXELFORMAT_ABGR8888,pixels,width*4)
    if result: raise RuntimeError('SDL screenshot failed')
    raw=bytes(pixels)
    rows=b''.join(b'\0'+raw[y*width*4:(y+1)*width*4] for y in range(height))
    def chunk(kind,data):
        return struct.pack('>I',len(data))+kind+data+struct.pack('>I',zlib.crc32(kind+data)&0xffffffff)
    png=b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>2I5B',width,height,8,6,0,0,0))+chunk(b'IDAT',zlib.compress(rows))+chunk(b'IEND',b'')
    path=Path(path); path.parent.mkdir(parents=True,exist_ok=True); path.write_bytes(png)


ENEMY_FX_SCALE={'thrust':.70,'low':.70,'slash':.70}  # enemy trails stay smaller than the player's cuts


class ArtFx:
    """Hand-painted effect strips (assets/fx/v3, ink-brush blade energy drawn by Codex). Each spawn plays one strip
    in world space, starting one frame before its impact frame because the game spawns effects on contact."""
    def __init__(self,root):
        self.clips={};self.live=[]
        # fx-v3-enemy.json holds the enemies' rust-ink trails; optional so the player set works alone
        for sheet in ('fx-v3.json','fx-v3-enemy.json'):
            if not (root/sheet).exists():continue
            for name,c in json.loads((root/sheet).read_text('utf-8'))['effects'].items():
                self.clips[name]=dict(c,image=p2.load_image(str(root/c['file'])))

    def spawn(self,name,x,y,face,angle=0.,scale=1.):
        c=self.clips[name];start=max(0,c['impactFrame']-2)
        self.live.append({'c':c,'x':x,'y':y,'face':1 if face>=0 else -1,'angle':angle,'scale':scale,
                          'time':sum(c['frameMs'][:start])/1000,'impact':sum(c['frameMs'][:c['impactFrame']-1])/1000})

    def update(self,dt):
        for f in self.live:f['time']+=dt
        self.live=[f for f in self.live if f['time']<sum(f['c']['frameMs'])/1000]

    def draw(self,camera,additive=None):
        for f in self.live:
            c=f['c'];t=f['time']*1000;i=0
            while i<len(c['frameMs'])-1 and t>=c['frameMs'][i]:t-=c['frameMs'][i];i+=1
            w,h=c['cellSize'];img=c['image'];size=w*f['scale']
            args=(i*w,0,w,h,f['face']*f['angle'],'h' if f['face']<0 else '',f['x']-camera,f['y'],size,size*h/w)
            img.opacify(1.);img.clip_composite_draw(*args)
            # around the impact the brush core blooms: a light additive copy makes the white edge flare
            glow=max(0.,1-abs(f['time']-f['impact'])/.06)
            if glow>0 and additive:
                additive(True);img.opacify(.55*glow);img.clip_composite_draw(*args);additive(False);img.opacify(1.)
