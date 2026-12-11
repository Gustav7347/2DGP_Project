"""Ink, red cord and pixel lettering. Presentation never owns combat input."""
from pathlib import Path
import math
from pico2d import pico2d as p2
from . import config as C
from .interface import Interface,choice_detail,combat_status,reward_sections,tag_line

PALE=(235,231,211);GOLD=(211,183,126);MUTED=(179,187,188)
RED=(170,57,64);TEAL=(120,193,181);DARK=(12,18,24)
GLYPHS={'flow':'crossed-swords','blood':'bloody-sword','moon':'moon','chain':'crossed-swords','counter':'blade-bite',
        'echo':'crossed-slashes','bleed':'bleeding-wound','insight':'eye-shield',
        'backcut':'crossed-slashes','vault':'mountaintop','retreat':'run','stomp':'pointy-sword',
        'unyielding':'ninja-mask','revive':'ankh','reprisal':'blade-bite','breaker':'pointy-sword',
        'crush':'crossed-swords','steady':'eye-shield','skill_spin':'crossed-slashes','skill_mirror':'moon',
        'skill_wake':'crossed-slashes','wave':'crossed-slashes','rain':'pointy-sword','shades':'ninja-mask','seal':'eye-shield',
        'rip_wave':'crossed-slashes','fall_edge':'mountaintop','final_cut':'blade-bite'}


def rect(x,y,w,h,color,alpha=255):
    p2.draw_rectangle(x,y,x+w,y+h,*color,alpha,filled=True)


class GameUI:
    kit={}  # painted UI pieces; empty means the code-drawn frames (also for GameUI.__new__ in tests)

    def __init__(self,renderer):
        self.r=renderer
        root=Path(__file__).resolve().parents[1]/'assets/ui'
        names=sorted(set(GLYPHS.values())|{'potion-ball','vignette'})
        self.images={name:p2.load_image(str(root/f'{name}.png')) for name in names}
        # hand-painted UI kit (assets/ui/v2, drawn by Codex): lacquer panels, brass corners, nine-slice
        self.kit={}
        kit=root/'v2'/'ui-v2.json'
        if C.UI_ART and kit.exists():
            import json
            for item in json.loads(kit.read_text('utf-8'))['assets']:
                self.kit[item['file'][:-4]]=(p2.load_image(str(root/'v2'/item['file'])),item['slice_insets'])

    def nine(self,piece,x,y,w,h,alpha=1.):
        """Draw a kit piece stretched to (x,y,w,h), y-up. Corners keep their size, shrinking only when the box is
        smaller than two corners; edges stretch along one axis, the middle along both."""
        image,(l,t,rr,b)=self.kit[piece]
        k=min(1.,w/max(1,l+rr),h/max(1,t+b))
        L,T,R,B=l*k,t*k,rr*k,b*k
        iw,ih=image.w,image.h
        cols=((0,l,x,L),(l,iw-l-rr,x+L,w-L-R),(iw-rr,rr,x+w-R,R))
        rows=((0,t,y+h-T,T),(t,ih-t-b,y+B,h-T-B),(ih-b,b,y,B))   # source rows from the top, screen rows y-up
        image.opacify(alpha)
        for sx,sw,dx,dw in cols:
            if sw<=0 or dw<=0:continue
            for sy,sh,dy,dh in rows:
                if sh<=0 or dh<=0:continue
                image.clip_draw_to_origin(sx,ih-sy-sh,sw,sh,dx,dy,dw,dh)
        image.opacify(1.)

    def frame(self,name,x,y,w,h,alpha=1.):
        if name=='vignette':
            image=self.images[name];image.opacify(alpha);image.draw(x+w/2,y+h/2,w,h);image.opacify(1.)
            return
        if self.kit:
            piece={'reward':'card','reward-selected':'card-selected'}.get(name,'panel')
            self.nine(piece,x,y,w,h,alpha)
            return
        rect(x,y,w,h,DARK,round(239*alpha))
        edge=(91,86,70)
        rect(x+12,y+h-2,w-24,1,edge,round(190*alpha))
        rect(x,y+12,1,h-24,edge,round(150*alpha))
        rect(x+w-1,y+12,1,h-24,edge,round(150*alpha))
        for sx,sy,sign in ((x,y+h,1),(x+w,y+h,-1),(x,y,1),(x+w,y,-1)):
            rect(sx if sign==1 else sx-12,sy-2 if sy==y+h else sy,12,2,GOLD,round(150*alpha))
        rect(x+5,y+h-24,3,16,RED,round(255*alpha))

    def icon(self,name,x,y,size,color=PALE,alpha=1.):
        image=self.images[name];image.opacify(alpha)
        p2.SDL_SetTextureColorMod(image.texture,*color);image.draw(x,y,size,size)
        p2.SDL_SetTextureColorMod(image.texture,255,255,255);image.opacify(1.)

    def seal(self,key,x,y,size=48,color=GOLD,alpha=1.):
        half=size/2
        if self.kit:self.nine('seal',x-half,y-half,size,size,alpha)
        else:
            rect(x-half,y-half,size,size,DARK,round(210*alpha))
            p2.draw_rectangle(x-half,y-half,x+half,y+half,*color,round(110*alpha))
        if key in ('pointy-sword','eye-shield'):self.action_glyph(key,x,y,size*.65,color)
        else:self.icon(GLYPHS.get(key,key),x,y,size*.65,color,alpha)

    def action_glyph(self,key,x,y,size,color):
        scale=size/28
        lines=([(-8,-9,9,10),(-6,-2,0,-8),(-10,-12,-5,-7)] if key=='pointy-sword' else
               [(0,-9,0,12),(-6,-4,6,-4),(0,-13,0,-6),(-12,10,9,0),(-8,10,-12,4)])
        for x0,y0,x1,y1 in lines:
            for ox,oy in ((0,0),(1,0),(0,1)):
                p2.draw_line(x+x0*scale+ox,y+y0*scale+oy,x+x1*scale+ox,y+y1*scale+oy,*color,255)

    def key(self,label,x,y,width=38):
        width=max(width,self.r.text_width(label,20)+14)
        if self.kit:self.nine('keycap',x-width/2,y-14,width,30)
        else:rect(x-width/2,y-13,width,28,(29,38,44));rect(x-width/2,y-13,width,2,(92,109,113))
        self.r.text(label,x,y,20,PALE,True)

    def bar(self,x,y,w,h,value,trail=None):
        rect(x-2,y-2,w+4,h+4,(7,10,15));rect(x,y,w,h,(55,29,35))
        if trail is not None:rect(x,y,w*max(0,min(1,trail)),h,GOLD,180)
        width=w*max(0,min(1,value))
        if width:rect(x,y,width,h,RED);rect(x,y+h-3,width,3,(220,109,105))
        if self.kit:self.nine('bar-frame',x-4,y-4,w+8,h+8)

    def block(self,text,x,y,width,size=20,color=PALE,display=False):
        for line in self.r.wrap_text(text,size,width,display):
            self.r.text(line,x,y,size,color,display=display);y-=26
        return y

    def toast(self,text,x,y,width=330,alpha=1.):
        x=max(width/2+8,min(C.WIDTH-width/2-8,x))
        self.frame('band',x-width/2,y-17,width,43,alpha);self.r.text(text,x,y+2,20,PALE,True)

    def enemy_cue(self,e,x):
        y=e.y+(206 if e.boss else 187)
        if e.state=='arriving':self.seal('crossed-swords',x,y,28,MUTED,.65)
        if e.trial_braced and e.state=='approach':self.icon('eye-shield',x,y,24,GOLD)
        if e.bleed_left>0:self.icon('bleeding-wound',x+35,e.y+164,19,RED)
        if e.state=='stunned':
            for n in range(3):
                angle=self.r.clock*3+n*math.tau/3;rect(x+math.cos(angle)*20-2,y+math.sin(angle)*5,4,4,TEAL)
        if e.state!='windup' or (e.pattern=='riposte' and e.elapsed<.09):return
        color=PALE if e.timer<=.18 else GOLD
        if e.current_attack=='sweep':
            rect(x-11,y-1,22,3,color)
            rect(x-12,y-4,3,9,color)
            rect(x+9,y-4,3,9,color)
        elif e.pattern=='drop':
            rect(x-1,y-6,3,17,color)
            for offset in (-1,0,1):
                p2.draw_line(x-7,y+offset,x,y-7+offset,*color,255)
                p2.draw_line(x,y-7+offset,x+7,y+offset,*color,255)
        else:
            self.icon('pointy-sword' if e.current_attack=='thrust' else 'crossed-swords',x,y,25,color)
        progress=1-e.timer/max(.001,e.windup_total)
        for n in range(max(0,min(24,round(progress*24)))):
            a=math.pi/2-n*math.tau/24;b=a-math.tau/24
            p2.draw_line(x+math.cos(a)*21,y+math.sin(a)*21,x+math.cos(b)*21,y+math.sin(b)*21,*color,255)
        if e.rising_cut:
            p2.draw_line(x+26,y+4,x+32,y+11,*color,255)
            p2.draw_line(x+32,y+11,x+38,y+4,*color,255)
        elif e.pattern in ('combo','chain','double_thrust'):
            self.icon('crossed-slashes' if e.pattern=='combo' else 'pointy-sword',x+28,y+11,17,color)
        elif e.pattern=='rush':
            self.icon('crossed-slashes',x+28*e.facing,y+8,17,color)

    @staticmethod
    def show_input_hints(g):
        """Key names under the attack/parry seals teach the controls: first stage and practice only (F1 keeps them)."""
        return bool(g.practice_drill) or (g.stage_index==0 and g.gauntlet_round is None)

    def hud(self,g,camera,mouse):
        r=self.r;p=g.player
        keys=[k for k in C.AUGMENTS if k in p.augments]
        compact=len(keys)>3
        # The swordsman's portrait anchors the vitality strip.
        # the painted kit has a thicker top rim than the old line frame: give the name row room under it
        self.frame('panel',22,16,506 if compact else 480,88 if self.kit else 78)
        image=r.hero['idle']
        # Read the standing pose from the active atlas, including its local anchor.
        left,top,_,_=r.hero_data['animations']['idle']['frames'][0]['rect']
        anchor_x=r.hero_data['animations']['idle']['frames'][0]['anchor'][0]
        crop=116
        image.clip_draw(left+round(anchor_x)-crop//2,image.h-top-crop,crop,crop,64,56,76,76)
        if not self.kit:
            p2.draw_line(101,18,101,91,*GOLD,210)
            p2.draw_line(105,91,406,91,*GOLD,155)
        else:p2.draw_line(101,22,101,92,*GOLD,150)
        style=C.STYLES[p.style][0] if p.style else '검객'
        detail=f'  {p.stacks}중첩' if p.style=='chain' else f'  ×{p.multiplier:.2f}' if p.style=='blood' else ''
        r.text(style+detail,108,77,24,PALE,display=True)
        self.bar(108,49,252,15,p.hp/C.MAX_HP,r.hp_trail/C.MAX_HP)
        if p.posture>0:
            rect(108,41,252,4,(30,30,34));rect(108,41,252*p.posture/C.PLAYER_POSTURE_MAX,4,GOLD)
        cost=C.SKILLS[p.skill]
        for i in range(C.KI_MAX):
            lit=i<p.ki
            x=278+i*17
            rect(x,77,11,11,(7,10,15));rect(x+1,78,9,9,TEAL if lit else (44,56,62))
            if lit and p.ki>=cost:rect(x+3,80,5,5,PALE)
        r.text(C.SKILL_NAMES[p.skill],278+C.KI_MAX*17+4,82,16,TEAL if p.ki>=cost else MUTED)
        r.text(f'{math.ceil(p.hp)}',392,58,24,PALE,True,display=True)
        spacing=86 if compact else 146
        for i,key in enumerate(keys):
            x=(115 if compact else 120)+i*spacing
            spent=(key=='revive' and p.revive_used) or (key=='unyielding' and p.unyielding_used)
            charged=(key=='vault' and p.vault_ready) or (key=='backcut' and p.opening_mark is not None) or (
                key=='retreat' and p.retreat_available) or (key=='stomp' and p.stomp_ready)
            self.icon(GLYPHS[key],x,25,16 if compact else 20,TEAL if charged else MUTED if spent else GOLD,.45 if spent else 1.)
            r.text(C.AUGMENTS[key][0],x+(10 if compact else 20),25,16 if compact else 20,TEAL if charged else MUTED if spent else PALE)
            if x-10<=mouse[0]<x-10+spacing and 12<mouse[1]<40:self.tooltip(key,p,x+80,129,spent)
        if not keys:
            for slot in (122,151):
                p2.draw_line(slot-6,29,slot,35,*GOLD,150)
                p2.draw_line(slot,35,slot+6,29,*GOLD,150)
                p2.draw_line(slot+6,29,slot,23,*GOLD,150)
                p2.draw_line(slot,23,slot-6,29,*GOLD,150)
        available=g.can_heal()
        color=TEAL if available else MUTED
        potion_x=480 if compact else 457
        if not g.practice_drill:
            self.icon('potion-ball',potion_x,72,28,color,1. if available else .5)
            r.text(str(p.heals),potion_x+25,72,20,color,True)
        bindings=getattr(r,'bindings',None)
        keys={action:p2.SDL_GetKeyName(key).decode('utf8') for action,key in bindings.items()} if bindings else None
        pad=getattr(r,'gamepad_active',False)
        attack_key,parry_key=('X','RB') if pad else ('좌클릭','우클릭')
        heal_key='Y' if pad else (keys['heal'] if keys else 'Q')
        label=(heal_key+' 회복') if available else '회복 중' if p.action=='heal' else ''
        master=getattr(g,'mode','')=='gauntlet_master'
        if label and not g.practice_drill:r.text(label,potion_x,30,18,color,True)
        if any(effect['kind']=='heal_interrupted' for effect in g.effects):
            self.toast('회복 중단 · 회복약 유지',272,126,330)
        if p.unyielding_left>0 or p.insight or p.counter_ready:
            self.frame('band',530,18,350,50);r.text(combat_status(p),550,43,20,TEAL)
        if p.form:
            name=C.FINAL_FORMS[p.form][0]
            hint=C.FORM_READY_HINTS[p.form]
            r.text(f'{name} · {hint}' if p.form_ready else name,540,87,18,TEAL if p.form_ready else MUTED)
        if p.prism:
            self.frame('panel',24,635,350,66)
            r.text(C.PRISMS[p.prism][0],43,680,24,TEAL,display=True)
            if p.prism_upgrade:
                r.text(C.PRISM_UPGRADES[p.prism][p.prism_upgrade][0],137,680,20,PALE)
            if p.prism=='seal':
                ready=any(seal.armed for seal in p.seals)
                fusion=C.PRISM_FUSIONS[p.prism].get(p.prism_fusion)
                if not p.seals:hint='패링으로 설치'
                elif any(seal.fuse is not None for seal in p.seals):hint='곧 폭발'
                elif ready:hint='열림 · 베기로 격발' if p.prism_fusion=='seal_slash' else '열림 · 적을 유인'
                else:hint='점프 또는 물러나기' if p.prism_fusion=='seal_leap' else '진에서 물러나기'
                r.text(f'{fusion[0]} · {hint}' if fusion else hint,43,652,18,TEAL if ready else MUTED)
                for i in range(2 if p.prism_upgrade=='seal_pair' else 1):
                    occupied=i<len(p.seals)
                    color=TEAL if occupied and p.seals[i].armed else PALE if occupied else (57,69,75)
                    rect(326+i*15,648,10,8,color)
            else:
                if p.prism_fusion:
                    fusion=C.PRISM_FUSIONS[p.prism][p.prism_fusion][0]
                    trigger={'wave_dive':'공중 베기','rain_retreat':'패링 직후 뒤 방향','shade_relay':'세 번째 베기'}.get(p.prism_fusion)
                    r.text(f'{fusion} · {trigger}' if trigger else fusion,43,652,18,GOLD if p.prism_marks else MUTED)
                capacity=2 if p.prism_fusion=='wave_rhythm' else 1 if p.prism=='wave' else 4 if p.prism_upgrade=='four' else 3
                for i in range(capacity):
                    x=350-(capacity-i)*15
                    lit=i<len(p.prism_marks)
                    rect(x,647,10,8,TEAL if lit else (57,69,75))
        show_left=(g.state=='playing' and not g.practice_drill and not g.next_encounter and g.living
                   and not any(e.boss or e.gatekeeper for e in g.living))
        self.frame('panel',1010,612 if show_left else 636,248,92 if show_left else 68);r.text(g.stage['name'],1029,684,24,PALE,display=True)
        current=g.stage_index if g.gauntlet_round is None else g.gauntlet_round
        total=len(C.STAGES) if g.gauntlet_round is None else len(C.GAUNTLET_COURSES[g.mode])
        label='구역' if g.gauntlet_round is None else '심화' if master else '삼연전'
        if g.practice_drill:
            r.text(f'패링 {p.parries}   반격 {g.practice_ripostes}',1029,654,15,MUTED)
            if g.practice_feedback:
                feedback=g.practice_feedback.replace('우클릭','RB').replace('좌클릭','X') if pad else g.practice_feedback
                self.toast(feedback,640,579,460)
        else:
            r.text(f'{label} {current+1}/{total}',1029,654,15,MUTED)
            r.text(f'전투 {g.wave_index+1}/{len(g.stage["waves"])}',1205,654,15,MUTED,True)
            if show_left:  # remaining enemies live in the stage panel instead of floating over the sky
                r.text(f'남은 적 {len(g.living)}',1029,630,15,PALE)
        # The attack/parry seals exist to teach the keys; without their key caps they were bare icons
        # in the corner, so they show only while the key hints do.
        for x,key,label,remaining,duration in (
                (1110,'pointy-sword',attack_key,p.attack_lock,C.BOSS_PARRY_LOCK),
                (1210,'eye-shield',parry_key,p.parry_cooldown,C.PARRY_COOLDOWN)) if self.show_input_hints(g) else ():
            enabled=remaining<=0
            active=key=='eye-shield' and (p.parry_ready or p.parry_feedback>0)
            self.seal(key,x,91,42,TEAL if active else PALE if enabled else MUTED,1. if enabled or active else .45)
            self.key(label,x,43,76)
            if not enabled:
                rect(x-21,64,42,3,(39,48,53));rect(x-21,64,42*(1-remaining/duration),3,TEAL)
        if r.hints_enabled and g.stage_index==0 and g.wave_index==0:
            r.text('Back 조작 안내' if pad else 'F1 조작 안내',961,31,18,MUTED,True)
        boss=next((e for e in g.enemies if (e.boss or e.gatekeeper) and e.alive),None)
        if boss:
            self.frame('panel',392,633,496,72)
            name='도장주' if boss.boss else '장창 수문장' if boss.duel=='floodguard' else '내전 수문장'
            r.text(name,640,681,24,PALE,True,display=True)
            if boss.boss:
                color=GOLD if boss.state=='transition' else MUTED
                r.text(f'{boss.phase}페이즈',833,681,20,color,True)
            self.bar(412,644,456,13,boss.hp/boss.max_hp)
            rect(412,634,456,5,(30,30,34));rect(412,634,456*boss.posture/boss.posture_cap,5,GOLD)
            if boss.broken:r.text('일섬',640,612,20,GOLD,True)
            if boss.boss and p.style=='moon':
                for i in range(3):rect(617+i*18,624,10,5,TEAL if i<boss.parry_count else (51,66,73))
            if boss.state=='stunned':r.text('빈틈',640,598,18,TEAL,True)
        if g.state!='playing':return
        next_area=g.next_encounter
        if next_area:
            x=max(90,min(1190,next_area['trigger']-camera));y=C.GROUND+60
            p2.draw_line(x-7,y-5,x+7,y,*GOLD,255);p2.draw_line(x+7,y,x-7,y+5,*GOLD,255);r.text('다음 전투',x,y+35,20,PALE,True)
        if r.hints_enabled and g.stage_index==0 and g.wave_index==0:
            lesson=None
            move='왼쪽 스틱' if pad else (keys['left']+' / '+keys['right'] if keys else '← / →')
            threat=next((e for e in g.living if e.state=='windup' and
                         abs(e.x-p.x)<=C.ENEMIES[e.kind]['reach']+50),None)
            if threat and 'parry' not in g.practiced:
                lesson=(parry_key,'적이 베기 직전에 패링')
            elif p.seals:
                if not any(seal.armed for seal in p.seals):lesson=(move,'새긴 진에서 물러나 열기')
            elif any(e.duel=='lesson' and e.state=='stunned' for e in g.living):
                lesson=(attack_key,'빈틈에 한 번 베기')
            elif any(e.state=='stunned' for e in g.living):
                lesson=(attack_key,'빈틈에 반격')
            elif p.action=='idle' and not any(e.state=='active' for e in g.living):
                jump='A' if pad else (keys['jump'] if keys else 'SPACE')
                lessons=(('move',move,'이동'),('attack',attack_key,'눌러서 베기 · 이어 누르면 연격'),
                         ('jump',jump,'점프'))
                lesson=next(((key,label) for action,key,label in lessons
                             if action not in g.practiced and (action!='jump' or not g.living)),None)
            if lesson:
                key,label=lesson;self.frame('band',28,560,400,48);self.key(key,85,584,88);r.text(label,143,584,20,PALE)
        for direction in (-1,1):
            if any((e.x-camera<35 if direction<0 else e.x-camera>1245) for e in g.living):
                x=24 if direction<0 else 1256;y=255;self.icon('crossed-swords',x,y,25,RED)
                p2.draw_line(x,y-24,x+direction*9,y-15,*RED,230);p2.draw_line(x+direction*9,y-15,x,y-6,*RED,230)
        if g.notices and not boss:self.toast(g.notices[-1][0],640,531,600)
        if g.transition_banner>0 and g.gauntlet_round is None and not g.practice_drill:
            story_line={0:'절벽 아래에서 눈을 떴다.',C.FINAL_STAGE:'절벽에서 나를 떨어뜨린 사형이다.'}.get(g.stage_index)
            if story_line:r.text(story_line,640,541,20,PALE,True)

    def tooltip(self,key,player,x,y,spent=False):
        x=max(225,min(1055,x));self.frame('card',x-205,y,410,170)
        self.r.text(C.AUGMENTS[key][0]+(' · 소모' if spent else ''),x-180,y+135,24,GOLD,display=True)
        top=y+98
        for line in choice_detail(key,player):top=self.block(line,x-180,top,360,20,PALE)
        tag=tag_line(key,player)
        if tag:self.block(tag,x-180,top,360,18,TEAL)

    def reward(self,g):
        r=self.r;rect(0,0,1280,720,DARK,239)
        pad=getattr(r,'gamepad_active',False)
        first=g.choices[0]
        upgrades=C.PRISM_UPGRADES.get(g.player.prism,{})
        fusions=C.PRISM_FUSIONS.get(g.player.prism,{})
        special=(first in C.PRISMS and g.stage_index==0) or first in C.ROUTES or first in upgrades or first in C.FINAL_FORMS or first in C.OPENING_PATHS or first in fusions or first in C.GAUNTLET_KITS or first in C.PRACTICE_DRILLS or first in C.BOSS_PRACTICE
        if first in C.BOSS_PRACTICE:
            catalog={key:(name,hint) for key,(name,hint,_) in C.BOSS_PRACTICE.items()}
            title,prompt='도장주 대련','선택한 경로의 2페이즈부터 시작'
        elif first in C.PRACTICE_DRILLS:
            catalog={key:(name,hint.replace('우클릭','RB').replace('좌클릭','X') if pad else hint)
                     for key,(name,hint,*_) in C.PRACTICE_DRILLS.items()}
            title,prompt='검술 연습',''
        elif first in C.GAUNTLET_KITS:
            catalog,title=C.GAUNTLET_KITS,C.GAUNTLET_TITLES[g.mode]
            prompt=('회복약 없이 앞뒤의 창과 두 상대의 역습을 돌파한다' if g.mode=='gauntlet_master'
                    else '한 조합과 회복약 하나로 세 전투를 연달아 치른다')
        elif first in C.FINAL_FORMS:
            catalog,title,prompt=C.FINAL_FORMS,'도장 앞에서','도장주를 상대할 칼법'
        elif first in C.OPENING_PATHS:
            catalog,title,prompt=C.OPENING_PATHS,'절벽의 갈림길',f'현재 체력 {g.player.hp:.0f} / {C.MAX_HP:.0f}'
        elif first in fusions:
            catalog,title={**C.AUGMENTS,**fusions},'오의 융합'
            name=(upgrades[g.player.prism_upgrade] if g.player.prism_upgrade else C.PRISMS[g.player.prism])[0]
            prompt=f'현재 오의 · {name}'
        elif first in C.ROUTES:
            style=C.STYLES[g.player.style][0] if g.player.style else ''
            catalog,title,prompt=C.ROUTES,'산길에 오르다',f'길 선택 · {style}' if style else '길 선택'
        elif special:
            catalog,title,prompt=(C.PRISMS,'오의','') if first in C.PRISMS else (
                upgrades,'오의 변형',f'현재 오의 · {C.PRISMS[g.player.prism][0]}')
        elif first in C.STYLES:
            catalog,title,prompt=C.STYLES,'산길에 오르다','검술 선택'
            result='간파 획득' if g.opening_path=='opening_trial' else (
                f'쉼터 · 체력 {g.player.hp:.0f}/{C.MAX_HP:.0f}' if g.opening_path=='opening_rest' else '')
            if result:r.text(result,1174-r.text_width(result,20),574,20,TEAL)
        else:
            catalog,title,prompt={**C.AUGMENTS,**C.PRISMS,**C.FINAL_FORMS},'증강 선택','증강 둘 · 큰 힘 하나'
        r.text(title,100,630 if prompt else 599,48,PALE,display=True)
        if prompt:r.text(prompt,103,574,20,MUTED)
        if first in C.ROUTES:
            highest=max(top for trail in C.TRAILS.values() for _,top,_ in trail['platforms'])
            route_height_scale=50/(highest-C.GROUND)
        for i,(key,(x,width)) in enumerate(zip(g.choices,Interface.reward_cards(len(g.choices)))):
            selected=i==r.ui.reward_focus
            if self.kit:
                self.frame('reward-selected' if selected else 'reward',x,180,width,320)
                if selected:
                    # the painted red inner line alone is too quiet at a glance: brighten the brass and add the red cord
                    r.additive(True);self.nine('card-selected',x,180,width,320,.45);r.additive(False)
                    rect(x+16,489,width-32,4,RED)
            else:
                self.frame('card',x,180,width,320)
                if selected:
                    rect(x,180,7,320,RED);p2.draw_rectangle(x,180,x+width,500,*PALE,255);rect(x,490,width,10,RED)
            r.text(str(i+1),x+28,462,24,PALE if selected else MUTED,display=True)
            if special and key not in C.AUGMENTS:
                if key in C.PRISMS:
                    symbol={'wave':'crossed-slashes','rain':'pointy-sword','shades':'ninja-mask','seal':'eye-shield'}[key]
                    self.icon(symbol,x+width-51,444,38,TEAL)
                if key in fusions:
                    self.icon({'wave_crosswind':'crossed-slashes','wave_rhythm':'moon','rain_hold':'crossed-swords',
                               'rain_landing':'pointy-sword','shade_watch':'eye-shield','shade_trail':'ninja-mask',
                               'wave_dive':'pointy-sword','rain_retreat':'run','shade_relay':'crossed-slashes',
                               'seal_leap':'run','seal_slash':'blade-bite','seal_delay':'eye-shield'}[key],
                              x+width-51,444,38,TEAL)
                if key in C.OPENING_PATHS:
                    self.icon('eye-shield' if key=='opening_trial' else 'potion-ball',x+width-51,444,38,GOLD if key=='opening_trial' else TEAL)
                r.text(catalog[key][0],x+23,416,32 if width==270 else 36,PALE,display=True)
                spacing=48 if key in C.ROUTES else 60
                for line,text in enumerate(line for section in catalog[key][1:] if isinstance(section,str) for line in section.splitlines()):
                    self.block(text,x+28,351-line*spacing,width-56,20,PALE)
                if key=='opening_rest':
                    after=min(C.MAX_HP,g.player.hp+C.OPENING_REST_HEAL)
                    r.text(f'{g.player.hp:.0f} → {after:.0f}',x+28,231,24,TEAL)
                if key in C.GAUNTLET_KITS:
                    best=r.ui.gauntlet_scores(g.mode).get(key)
                    r.text(f'최고 기록 {best/1000:.2f}초' if best else '아직 돌파 기록 없음',x+28,231,18,MUTED)
                if key in C.ROUTES:
                    stage=C.TRAILS[key]
                    rect(x+28,220,284,2,MUTED)
                    for index,(left,top,width) in enumerate(stage['platforms']):
                        color=GOLD if index in stage.get('cover_platforms',()) else TEAL
                        rect(x+28+left*284/stage['width'],220+(top-C.GROUND)*route_height_scale,width*284/stage['width'],3,color)
                    for encounter in stage['encounters']:
                        for index,position in enumerate(encounter['positions']):
                            perch=encounter.get('perches',{}).get(index)
                            elevation=stage['platforms'][perch][1]-C.GROUND if perch is not None else 0
                            rect(x+28+position*284/stage['width'],227+elevation*route_height_scale,3,9,RED)
                continue
            # Each lesson pairs a drawn stance with its small school seal.
            pose,frame={'flow':('parry',3),'blood':('attack',4),'moon':('parry',3),'chain':('attack3',4),
                        'counter':('attack3',4),'echo':('attack2',4),'bleed':('attack',3),
                        'insight':('parry',1),'unyielding':('idle',2),'revive':('jump',4),
                        'backcut':('attack3',4),'vault':('jump',1),'retreat':('parry',2),'stomp':('jump',5),
                        'reprisal':('attack2',4),'breaker':('attack3',3),'crush':('attack',4),'steady':('idle',1),
                        'skill_spin':('attack3',4),'skill_mirror':('parry',3),'skill_wake':('attack2',4),
                        'wave':('attack',4),'rain':('attack3',4),'shades':('attack2',4),'seal':('parry',3),
                        'rip_wave':('attack',4),'fall_edge':('jump',5),'final_cut':('attack3',4)}[key]
            ink=TEAL if key in ('moon','echo','revive') else RED if key in ('blood','counter','bleed') else GOLD
            rect(x+17,389,width-34,2,ink,130)
            if key=='echo':r.draw_hero(pose,0,x+width-126,397,1,76,frame=2,alpha=.32)
            frames=r.hero_data['animations'][pose]['frames']
            beat=sum(f['durationMs'] for f in frames[:frame])/1000
            r.draw_hero(pose,beat,x+width-102,397,1,76,frame=frame)
            self.seal(key,x+width-37,467,30,ink)
            r.text(catalog[key][0],x+23,416,32 if width==270 else 36,PALE,display=True)
            y=361
            for j,(_,text) in enumerate(reward_sections(key,g.player)):
                y=self.block(text,x+28,y,width-56,24 if j==0 and width!=270 else 20,
                             PALE if j==0 else MUTED,display=j==0)-(22 if j==0 else 12)
            tag=tag_line(key,g.player)
            if tag:self.block(tag,x+28,206,width-56,18,TEAL)
        if first in C.ROUTES:
            for x,color,label in ((103,RED,'적'),(164,TEAL,'발판'),(251,GOLD,'엄폐')):
                rect(x,148,10,5,color);r.text(label,x+16,151,16,MUTED)
            if g.player.style in C.STYLES:
                x,y,w,h=r.ui.style_back_rect
                self.button('B 검술 다시 고르기' if pad else 'Esc 검술 다시 고르기',x,y,w,h,False)
        rect(100,107,1080,1,(64,79,84))
        controls='← → 선택 · A 확정' if pad else f'← → 선택 · Enter / 클릭 확정 · 1–{len(g.choices)} 바로 확정'
        r.text(controls,103,80,18,MUTED)
        help_key='Back 조작 안내' if pad else 'F1 조작 안내'
        r.text(help_key,1174-r.text_width(help_key,18),80,18,MUTED)

    def button(self,label,x,y,w,h,selected,value=''):
        if self.kit:
            # only the focused row gets the lacquer bar; idle rows stay a quiet wash so the list reads as one column
            if selected:self.nine('button-selected',x,y,w,h)
            else:rect(x,y,w,h,DARK,70)
        elif selected:
            rect(x,y,w,h,(33,42,48));rect(x,y,6,h,RED);rect(x+w-13,y+8,5,h-16,RED)
        else:rect(x,y,w,h,DARK,100)
        self.r.text(label,x+26,y+h/2,24,PALE if selected else MUTED,display=selected)
        if value:self.r.text(value,x+w-110,y+h/2,20,TEAL if selected else MUTED)

    def title(self):
        r=self.r;r.backgrounds['mountain'].draw(640,360,1280,720);self.frame('vignette',0,0,1280,720)
        rect(60,0,558,720,DARK,210);rect(60,450,6,182,RED);rect(66,449,48,5,RED)
        r.text('벼랑 아래',100,581,48,PALE,display=True);r.text('칼날',99,493,96,PALE,display=True)
        subpage=r.ui.page=='modes';pad=getattr(r,'gamepad_active',False)
        r.text('다른 모드' if subpage else '빼앗긴 도장으로 돌아간다.',103,409,20,MUTED)
        controls='↑ ↓ 선택 · A 확인' if pad else '↑ ↓ 선택 · Enter 확인'
        secondary=('B 돌아가기' if pad else 'Esc 돌아가기') if subpage else ('Back 조작 안내' if pad else 'F1 조작 안내')
        r.text(f'{controls}   ·   {secondary}',103,51,18,MUTED)
