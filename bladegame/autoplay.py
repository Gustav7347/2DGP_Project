"""Verification controller: uses normal controls, no damage or health overrides."""
from . import config as C
from .core import Controls


def control(game):
    p=game.player
    c=Controls()
    if game.state!='playing': return c
    if not game.living:
        if game.next_encounter:c.move=1 if p.x<game.next_encounter['trigger'] else 0
        return c
    enemy=min(game.living,key=lambda e:abs(e.x-p.x))
    delta=enemy.x-p.x
    direction=1 if delta>0 else -1
    attacker=next((e for e in game.living if e.uid==game.attack_owner),None)
    if (attacker and attacker.pattern=='drop' and attacker.state=='windup' and attacker.timer<.10
            and attacker.attack_reaches(p) and p.parry_cooldown<=0):
        facing=1 if attacker.x>=p.x else -1
        return Controls(move=facing if p.facing!=facing else 0,parry=True)
    if enemy.perch and p.y<enemy.y-36:
        platform=next(((x,y,w) for x,y,w in game.stage['platforms']
                       if y<enemy.y and 0<enemy.perch[0]-(x+w)<100),None)
        if game.route=='water' and platform and p.y<platform[1]:
            launch_speed=C.JUMP_SPEED if p.grounded else p.vy
            apex=p.y+launch_speed**2/(2*C.GRAVITY)
            left,top,_=platform
            if top>apex-4:
                platform=next(((x,y,w) for x,y,w in game.stage['platforms']
                               if y<top and 0<left-(x+w)<100),platform)
            target=platform[0]+platform[2]/2
            c.move=1 if target>p.x+8 else -1 if target<p.x-8 else 0
            c.jump=p.grounded and abs(target-p.x)<150
            return c
        base=platform[0]+platform[2]/2 if platform else None
        if p.grounded and p.y<enemy.y-115 and base is not None:
            c.move=1 if p.x<base-8 else -1 if p.x>base+8 else 0
            c.jump=abs(p.x-base)<=42
        else:
            target=enemy.x-direction*68 if p.y>enemy.y-104 else base
            if target is None:target=enemy.x
            c.move=1 if target>p.x+8 else -1 if target<p.x-8 else 0
            c.jump=p.grounded
        return c
    ranged=p.prism=='wave' and enemy.boss
    if abs(delta)>(238 if ranged else 94) or (p.facing!=direction and p.action=='idle'):
        c.move=direction
    elif ranged and abs(delta)<160 and enemy.state not in ('windup','active'):
        c.move=-direction
    imminent=attacker and attacker.state=='windup' and attacker.timer<.105
    in_reach=attacker and abs(attacker.x-p.x)<attacker.reach+22
    if attacker and attacker.pattern=='drop' and attacker.drop_blocked:
        in_reach=attacker.attack_reaches(p)
    needs_boss_heal=(enemy.boss and 'counter' in p.augments and p.heals
                     and p.hp<=2*C.ENEMIES['boss']['damage'])
    jump_sweep=(attacker and attacker.duel=='floodguard' and attacker.current_attack=='sweep'
                and attacker.state=='windup' and attacker.timer<.17 and in_reach
                and 'counter' in p.augments)
    c.heal=(p.hp<45 or bool(needs_boss_heal)) and bool(p.heals)
    if jump_sweep:
        c.jump=p.grounded
    elif imminent and in_reach and p.parry_cooldown<=0:
        c.parry=True
        if p.prism=='seal':
            attack_direction=1 if attacker.x>=p.x else -1
            c.move=attack_direction if p.facing!=attack_direction else 0
    elif p.seals and not needs_boss_heal and seal_control(game,c,enemy):
        return c
    elif (not needs_boss_heal and abs(delta)<(255 if ranged else 155) and p.action in ('idle','attack')
          and p.facing==direction and not (attacker and (attacker.state=='guard' or attacker.state=='windup' and attacker.timer<.25))):
        c.attack=True
    return c


def seal_control(game,controls,enemy):
    """Try a retreat that leaves an armed mark between the swordsman and the pursuer."""
    player=game.player
    seal=player.seals[-1]
    retreat=-1 if enemy.x>seal.x else 1
    rest=seal.x+retreat*(C.SEAL_ARM_DISTANCE+28.)
    if (seal.life<1.45 or seal.fuse is not None or not 40.<=rest<=game.stage['width']-40.
            or not seal.y-12<=enemy.y<=seal.y+seal.height or abs(enemy.x-seal.x)>260):
        return False
    if any(foe is not enemy and abs(foe.y-player.y)<85
           and 0<(foe.x-player.x)*retreat<abs(rest-player.x)+C.ENEMIES[foe.kind]['reach']
           for foe in game.living):
        return False
    if (seal.armed and player.prism_fusion=='seal_slash' and 0<(enemy.x-seal.x)*-retreat<=seal.radius+48
            and abs(player.x-seal.x)<C.ATTACKS[0]['reach'] and player.action=='idle'):
        controls.move=-retreat
        controls.attack=True
    elif (rest-player.x)*retreat>5:
        controls.move=retreat
        controls.jump=not seal.armed and player.grounded and player.prism_fusion=='seal_leap'
    else:
        controls.move=0
    return True


def choose(game):
    if 'moon' in game.choices: return game.choices.index('moon')
    for key in ('bleed','echo','insight','revive','unyielding','counter'):
        if key in game.choices: return game.choices.index(key)
    return 0
