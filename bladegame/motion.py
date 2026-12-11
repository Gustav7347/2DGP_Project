"""Pose timing and continuous blade rotation; body pixels stay on authored frames."""

import math
from bisect import bisect_right
from .config import (ATTACKS,BOSS_RETURN_BRACE,ENEMY_ACTIVE,ENEMIES,ENEMY_WALK_SETTLE,
                     FALL_EDGE_LANDING_POSE,PARRY_WINDOW,RETREAT_DISTANCE,SWORD_CARRY_TIME)


def parry_pose_time(animation,seconds,feedback=0.):
    ready=animation['frames'][0]['durationMs']/1000+1e-8
    guard=sum(f['durationMs'] for f in animation['frames'][:2])/1000+1e-8
    contact=sum(f['durationMs'] for f in animation['frames'][:3])/1000+1e-8
    followthrough=sum(f['durationMs'] for f in animation['frames'][:4])/1000+1e-8
    neutral=sum(f['durationMs'] for f in animation['frames'][:5])/1000+1e-8
    if feedback>0:
        elapsed=max(0.,.22-feedback)
        if elapsed<.025:return guard
        if elapsed<.085:return contact
        # Shove out once (F4 -> F7 at full reach), then bring the hilt home in one direction:
        # F8 -> F5 -> F6. The old F7 -> F5 -> F8 -> F6 order pulled the hilt back and pushed it out again.
        extra=sum(f['durationMs'] for f in animation['frames'][:6])/1000+1e-8
        if elapsed<.103:return extra
        if elapsed<.135:return extra+animation['frames'][6]['durationMs']/1000
        if elapsed<.175:return followthrough
        return neutral
    if seconds<=PARRY_WINDOW:
        return ready if seconds<.035 else guard
    return neutral


def counter_pose_time(animation,progress):
    start=sum(f['durationMs'] for f in animation['frames'][:4])/1000
    end=sum(f['durationMs'] for f in animation['frames'])/1000
    return start+(end-start)*max(0.,min(1.,progress))


def deflect_frame(left):
    elapsed=max(0.,.22-left)
    for i,end in enumerate((.035,.07,.115,.16,.19,.22)):
        if elapsed<end:return i
    return 5


def attack_pose_time(animation, seconds, combo_index, run_entry=0., landing_entry=0., entry_frame=1):
    """`entry_frame`: the attack frame the wind-up resumes from after a run entry. The running-slash
    bridge art already raises the sword, so it resumes at frame 3 instead of the ready pose."""
    if combo_index: return seconds
    attack=ATTACKS[0]
    ready=sum(f['durationMs'] for f in animation['frames'][:entry_frame])/1000
    contact=sum(f['durationMs'] for f in animation['frames'][:4])/1000
    end=sum(f['durationMs'] for f in animation['frames'])/1000
    time=max(0.,min(seconds,attack['time']))
    if time<=attack['impact']:
        entry=max(run_entry,landing_entry)
        phase=max(0.,(time-entry)/(attack['impact']-entry))
        start=0. if landing_entry else ready
        return start+(contact-start)*phase
    return contact+(end-contact)*(time-attack['impact'])/(attack['time']-attack['impact'])


def run_weight(step):
    """Torso lead, torso elevation, and sole clearance in pixels at gameplay scale."""
    toe_off=.72
    if step<toe_off:
        stance=step/toe_off
        bend=math.sin(math.pi*stance)
        return 3*bend,-8*bend,0.
    flight=(step-toe_off)/(1-toe_off)
    lift=4*flight*(1-flight)
    return -2*lift,5*lift,5*lift


def run_contact(phase, frame_travel, contact_bias=0.):
    """Hold the supporting sole, lower the body, then release into flight."""
    ease=smooth((phase-.72)/.28)
    shift=(contact_bias-frame_travel*phase)*(1.-ease)
    body_drop=-3.5*math.sin(math.pi*phase)
    return shift,body_drop,3.*ease


def plant_shift(frames, index, phase, scale, travel):
    """Screen-px shift that keeps the planted sole on one spot of ground.

    Frames carry `plantX` (sprite x of the supporting sole) and `plantLink` (the same foot is still
    planted in the next frame). Across a linked chain the sole stays where it touched down, so neither
    the body's travel inside a held frame nor the artwork's frame-to-frame jitter drags it. The last
    frame of a chain eases the hold off so the lifting foot leaves without a jump.
    `travel(k)` is how far the body moves (screen px) while frame k is shown.
    """
    frame=frames[index]
    if 'plantX' not in frame:return 0.
    n=len(frames);start=index
    for _ in range(n-1):
        previous=frames[(start-1)%n]
        if not previous.get('plantLink') or (start-1)%n==index:break
        start=(start-1)%n
    advance=0.;k=start
    while k!=index:
        advance+=travel(k);k=(k+1)%n
    advance+=phase*travel(index)
    first=frames[start]
    target=(first['plantX']-first['anchor'][0])*scale
    own=(frame['plantX']-frame['anchor'][0])*scale
    shift=target-advance-own
    if not frame.get('plantLink'):
        shift*=1.-smooth((phase-.7)/.3)
    return shift


def plant_leg(frame):
    """Support-leg columns for draw_planted_pose, from the registered pelvis and sole."""
    ax=frame['anchor'][0];sole=frame['plantX']
    return {'hip':round(ax),'knee':round((ax+sole)/2),'sole':round(sole)}


def run_feet(seconds,speed):
    """Frontal reach, sole clearance and foot pitch for near and far feet."""
    phase=(seconds/.56)%1.
    planted=.455
    reach=34.
    trail=reach-speed*.56*planted
    feet=[]
    for offset in (0.,.5):
        step=(phase-offset)%1.
        if step<planted:
            feet.append((reach-speed*step*.56,0.,0.))
        else:
            air=(step-planted)/(1.-planted)
            lift=math.sin(math.pi*air)
            feet.append((trail+(reach-trail)*smooth(air),32.*lift,-.64*lift*math.cos(math.pi*air)))
    return tuple(feet)


def duel_player_pose(action,seconds,feedback,hit):
    if action=='run':
        if seconds<.062:return 'hero','push'
        phase=seconds%.28
        lead='near' if seconds%.56<.28 else 'far'
        beat='contact' if phase<.095 else 'pass' if phase<.22 else 'push'
        return 'run',f'{lead}_{beat}'
    if action=='parry':
        if feedback<=0:return 'hero','ready' if seconds<=PARRY_WINDOW else 'guard_return'
        if feedback>.185:return 'hero','contact'
        if feedback>.075:return 'hero','shove'
        return 'hero','guard_return'
    if action in ('attack','run-ready'):
        return 'hero','attack_ready' if not hit else 'attack' if seconds<.27 else 'recover'
    if action in ('idle','brake'):return 'hero',action
    return None


def blade_intersection(first,second):
    """World point where the two registered blade segments meet, if they do."""
    (ax,ay),(bx,by)=first
    (cx,cy),(dx,dy)=second
    ux,uy=bx-ax,by-ay
    vx,vy=dx-cx,dy-cy
    determinant=ux*vy-uy*vx
    if abs(determinant)<1e-8:return None
    ox,oy=cx-ax,cy-ay
    along=(ox*vy-oy*vx)/determinant
    across=(ox*uy-oy*ux)/determinant
    if 0.<=along<=1. and 0.<=across<=1.:
        return ax+along*ux,ay+along*uy
    return None


def run_knee(hip,ankle,thigh=35.,shin=32.):
    """Bend the knee forward while keeping both segment lengths uniform."""
    dx,dy=ankle[0]-hip[0],ankle[1]-hip[1]
    distance=math.hypot(dx,dy)
    if distance<1e-6:return hip[0]+thigh,hip[1]
    reach=min(distance,thigh+shin)
    along=(thigh*thigh-shin*shin+reach*reach)/(2*reach)
    bend=math.sqrt(max(0.,thigh*thigh-along*along))
    return hip[0]+(dx*along-dy*bend)/distance,hip[1]+(dy*along+dx*bend)/distance


def landing_squash(landing_left, landing_total):
    """(width, height) scale for the landing beat: (1.08, .90) on touchdown, back to 1 linearly."""
    k=max(0.,min(1.,landing_left/landing_total)) if landing_total>0 else 0.
    return 1.+.08*k, 1.-.10*k


def smooth(progress):
    t=max(0.,min(1.,progress))
    return t*t*(3.-2.*t)


def breathing(seconds, size=1.):
    """Keep the floor anchor still and move the chest through one breath."""
    phase=math.sin(math.tau*seconds/.96)
    return size*.85*phase,size*1.55*phase


def walk_contact(distance,stride,direction,sole):
    """Plant until the trailing foot unloads, including backward steps."""
    half=stride/2
    travel=distance%half if direction>0 else (-distance)%half
    phase=travel/half
    release=smooth((phase-.76)/.24)
    shift=(direction*(stride*.32-travel)-sole)*(1.-release)
    load=math.sin(math.pi*phase)
    return shift,direction*2.4*load,-2.8*load


def deflected_reach(length,grip,guard,left):
    """Shorten the spear's on-screen projection at contact as the shaft turns."""
    contact=min(length,math.dist(grip,guard))
    release=smooth((.185-left)/.09)
    return contact+(length-contact)*release


def falling_death_pose(velocity):
    if velocity>=-140.:
        return 'hurt',.065,0.
    return 'death',.19,-.22*smooth((-velocity-140.)/430.)


def run_touchdown(animation, frame, scale):
    """Return the authored sole offset and the common touchdown offset."""
    frames=animation['frames']
    offsets=[(pose['supportLeg']['sole']-pose['anchor'][0])*scale for pose in frames if 'supportLeg' in pose]
    own=(frame['supportLeg']['sole']-frame['anchor'][0])*scale
    return own,sum(offsets)/len(offsets)


def run_footfall_clock(animation):
    contact_frames={contact['frame'] for contact in animation['footContacts']}
    elapsed=0.
    offsets=[]
    for index,frame in enumerate(animation['frames']):
        if index in contact_frames:
            offsets.append(elapsed)
        elapsed+=frame['durationMs']/1000
    return elapsed,tuple(offsets)


def run_footfall(clock,seconds):
    period,offsets=clock
    lap=int(seconds/period)
    return lap,bisect_right(offsets,seconds-lap*period)-1


def sample_frame(animation, seconds):
    durations=[f['durationMs']/1000 for f in animation['frames']]
    total=sum(durations)
    time=seconds%total if animation['loop'] else min(max(0.,seconds),total-1e-8)
    for i,duration in enumerate(durations):
        if time<duration: return i,time/duration
        time-=duration
    return len(durations)-1,1.


def enemy_sprite_family(enemy):
    return enemy.duel if enemy.gatekeeper else enemy.kind


def enemy_attack_sprite(enemy):
    family=enemy_sprite_family(enemy)
    attack=enemy.current_attack
    if enemy.returning_thrust:
        return 'rebuilt-boss-return-thrust'
    if attack in ('thrust','sweep','drop'):
        return f'rebuilt-{family}-{attack}'
    if enemy.rising_cut:
        action='rising'
    elif enemy.pattern in ('rush','rush_sweep') and not enemy.combo_index:
        action='rush'
    elif enemy.boss and enemy.phase==2:
        action='secondcut'
    else:
        action='chop'
    return f'rebuilt-{family}-{action}'


def rebuilt_enemy_pose(enemy, clips):
    prefix=f'rebuilt-{enemy_sprite_family(enemy)}-'
    elapsed=enemy.elapsed
    if not enemy.alive:
        action='death'
    elif enemy.state=='transition':
        action='phase'
    elif enemy.deflect_left>0:
        action='parried'
        elapsed=.22-enemy.deflect_left
    elif enemy.boss and enemy.state=='stunned':
        action='stagger'
    elif enemy.state=='stunned' or enemy.hurt>0 and enemy.state not in ('windup','active'):
        action='hurt'
        if enemy.hurt>0:
            elapsed=enemy.hurt_duration-enemy.hurt
    elif enemy.state=='guard':
        action='guard'
    elif enemy.state=='windup' and enemy.returning_thrust and enemy.timer>BOSS_RETURN_BRACE:
        action='retreat'
    elif enemy.state in ('windup','active') or enemy.state=='recovery' and enemy.attack_recovery:
        key=enemy_attack_sprite(enemy)
        clip=clips.get(key)
        if clip is None:
            return None
        impact=clip['impactTimeMs']/1000
        active_end=clip['activeEndsMs']/1000
        if enemy.state=='windup':
            if enemy.returning_thrust:
                progress=1-enemy.timer/BOSS_RETURN_BRACE
            else:
                progress=1-enemy.timer/max(.001,enemy.windup_total)
            elapsed=min(impact-1e-6,impact*max(0.,progress))
        elif enemy.state=='active':
            elapsed=impact+min(1.,enemy.elapsed/ENEMY_ACTIVE)*(active_end-impact)
        else:
            elapsed=active_end+enemy.elapsed
            regrip=clips.get(prefix+'regrip')
            if regrip and key.endswith('-drop'):
                # Codex sprite review #7: the throw ends empty-handed; reach back for the spare spear
                # and bring it forward over the last moments of recovery instead of popping into idle.
                start=clip['durationMs']/1000-regrip['durationMs']/1000
                if elapsed>=start:
                    return prefix+'regrip',sample_frame(regrip,elapsed-start)[0]
        return key,sample_frame(clip,elapsed+1e-8)[0]
    elif enemy.state=='approach' and enemy.moving:
        action='walk'
        stride=144 if enemy.boss else 110
        elapsed=(enemy.walk_time*ENEMIES[enemy.kind]['speed']%stride)/stride*clips[prefix+action]['durationMs']/1000
    elif enemy.state=='approach' and enemy.walk_settle>0:
        action='stop'
        elapsed=(1-enemy.walk_settle/ENEMY_WALK_SETTLE)*clips[prefix+action]['durationMs']/1000
    else:
        action='idle'
    key=prefix+action
    return (key,sample_frame(clips[key],max(0.,elapsed))[0]) if key in clips else None


def augment_player_pose(player, atlases):
    if player.action not in ('idle', 'attack', 'parry'):
        return None
    if not player.grounded and player.action in ('idle', 'attack'):
        if player.fall_edge_impact:
            return 'augment-fall', 'plunge'
        if (player.action=='attack' and player.form=='fall_edge' and player.form_ready
                and not player.attack_fired and ATTACKS[player.combo_index]['impact']-player.action_time<=.050):
            return 'augment-fall', 'aerial-chamber'
    if player.grounded and player.fall_edge_landing_left>0 and player.action!='parry':
        group='augment-fall'
        seconds=.150+FALL_EDGE_LANDING_POSE-player.fall_edge_landing_left
    elif (player.grounded and player.action in ('idle', 'parry') and player.recoil_left>0
            and player.recoil_distance==-player.facing*RETREAT_DISTANCE):
        group='augment-retreat'
        seconds=player.recoil_time-player.recoil_left
    elif player.grounded and player.action=='attack' and player.flow_pose:
        group='augment-flow'
        seconds=.110+player.action_time-ATTACKS[player.combo_index]['impact']
        if not 0.<=seconds<.250:
            return None
        if player.flow_pose=='crossed':
            seconds=max(.110,seconds)
    else:
        return None
    frames=atlases[group]['frames']
    index,_=sample_frame({'frames':list(frames.values()),'loop':False},seconds+1e-8)
    return group,list(frames)[index]


def blade_angle(animation, seconds):
    index,phase=sample_frame(animation,seconds)
    start=animation['frames'][index]['swordAngleDeg']
    end=animation['frames'][min(index+1,len(animation['frames'])-1)]['swordAngleDeg']
    if index not in (2,3,4):
        phase=phase*phase*(3-2*phase)
    return start+(end-start)*phase


def held_blade_angle(animation, seconds):
    index, phase = sample_frame(animation, seconds)
    frame = animation['frames'][index]
    if animation.get('poseRoles') is not None and index == 3:
        ease = phase * phase * (3 - 2 * phase)
        return -90 * (1 - ease)
    return frame['swordAngleDeg']


def grip_travel(animation, index, phase, scale):
    frames=animation['frames']
    current=frames[index]
    following=frames[min(index+1,len(frames)-1)]
    ease=phase*phase*(3-2*phase)
    dx,dy=[(following['grip'][k]-following['anchor'][k])-
           (current['grip'][k]-current['anchor'][k]) for k in (0,1)]
    # Only the torso contribution is continuous; the arm extension is drawn.
    distance=math.hypot(dx,dy)
    gain=min(1.,animation['referenceBodyHeight']*.065/max(1.,distance))
    return dx*scale*ease*gain,-dy*scale*ease*gain


def blade_edge(animation,weapon,seconds,x,y,facing,height,continuous=True):
    frame=animation['frames'][sample_frame(animation,seconds)[0]]
    scale=height/animation['referenceBodyHeight']
    gx=x+facing*(frame['grip'][0]-frame['anchor'][0])*scale
    gy=y+(frame['anchor'][1]-frame['grip'][1])*scale
    if 'tip' in frame:
        tx,ty=frame['tip']
        return (gx,gy),(x+facing*(tx-frame['anchor'][0])*scale,y+(frame['anchor'][1]-ty)*scale)
    if continuous:
        index,phase=sample_frame(animation,seconds)
        dx,dy=grip_travel(animation,index,phase,scale)
        gx+=facing*dx
        gy+=dy
    length=height*weapon['bladeToBodyRatio']*(weapon['opaqueBounds'][2]-weapon['grip'][0])/weapon['bladeLength']
    angle=math.radians(blade_angle(animation,seconds) if continuous else held_blade_angle(animation, seconds))
    return (gx,gy),(gx+facing*math.cos(angle)*length,gy-math.sin(angle)*length)


def parry_contact(animation,weapon,x,y,facing,hint,height=148,*,seconds=0.,feedback=.22):
    pose=parry_pose_time(animation,seconds,feedback)
    frame=animation['frames'][sample_frame(animation,pose)[0]]
    scale=height/animation['referenceBodyHeight']
    def world(point):
        return x+facing*(point[0]-frame['anchor'][0])*scale,y+(frame['anchor'][1]-point[1])*scale
    grip,tip=world(frame['grip']),world(frame['tip'])
    dx,dy=tip[0]-grip[0],tip[1]-grip[1]
    along=max(0.,min(1.,((hint[0]-grip[0])*dx+(hint[1]-grip[1])*dy)/(dx*dx+dy*dy)))
    return grip[0]+dx*along,grip[1]+dy*along


def blade_ribbon(animation,weapon,seconds,x,y,facing,height):
    if animation.get("integratedWeapon"):return []
    index,phase=sample_frame(animation,seconds)
    if index<2 or (index==2 and phase<.55) or index>5 or (index==5 and phase>=.35):return []
    fade=1-phase/.35 if index==5 else 1.
    # Draw the recent sweep around the current hand. Discrete wrist poses
    # otherwise leave a kink where two sprite frames meet in a single trail.
    hand,_=blade_edge(animation,weapon,seconds,x,y,facing,height)
    points=[]
    for n in range(25):
        u=n/24
        t=max(0.,seconds-(1-u)*.033)
        old_index,old_phase=sample_frame(animation,t)
        if old_index<2 or (old_index==2 and old_phase<.55):continue
        grip,tip=blade_edge(animation,weapon,t,x,y,facing,height)
        dx,dy=tip[0]-grip[0],tip[1]-grip[1]
        belly=math.sin(math.pi*u)**1.3
        outer=.98+.02*u
        inner=outer-.19*belly-.012*u
        opacity=round(240*fade*u**.65)
        points.extend(((hand[0]+dx*inner,hand[1]+dy*inner,round(opacity*.16*belly)),
                       (hand[0]+dx*outer,hand[1]+dy*outer,opacity)))
    return points


def sword_carry_pose(name,*,action,grounded,moving,run_time,brake_elapsed,jump_frame,available):
    """Swap in the carry pose while the sword moves between the trailing run grip and a front grip.
    Stopping (brake), attacking out of a run (its whole brake beat), the first moment of a run and the
    take-off of a running jump. `available` is False for art without a carry drawing."""
    if not available:return name
    if name=='brake' and (action=='attack' or brake_elapsed<SWORD_CARRY_TIME):return 'carry'
    if name=='run' and moving and run_time<SWORD_CARRY_TIME:return 'carry'
    if name=='jump' and jump_frame==0 and not grounded and moving:return 'carry'
    return name


def attack_recover_pose(name,*,recover_left,grounded,available):
    """After the second cut ends without a third, show the sword coming down before the guard."""
    if available and name=='idle' and grounded and recover_left>0:return 'attack2-recover'
    return name
