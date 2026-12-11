"""Deterministic game simulation, independent of SDL and assets."""
from __future__ import annotations
from dataclasses import dataclass, field
import math
import random
from . import config as C
from .motion import enemy_attack_sprite


@dataclass(frozen=True)
class Rect:
    left: float
    bottom: float
    right: float
    top: float

    def overlaps(self, other: Rect) -> bool:
        return self.left < other.right and self.right > other.left and self.bottom < other.top and self.top > other.bottom


@dataclass
class Controls:
    move: int = 0
    jump: bool = False
    attack: bool = False
    parry: bool = False
    heal: bool = False
    attack_held: bool = False
    skill: bool = False

    def held(self):
        return Controls(move=self.move,attack_held=self.attack_held)


@dataclass
class Seal:
    x: float
    y: float
    radius: float
    height: float
    life: float = C.SEAL_LIFE
    armed: bool = False
    fuse: float | None = None

    def bounds(self, extra=0.):
        radius=self.radius+extra
        return Rect(self.x-radius,self.y+3,self.x+radius,self.y+self.height)


@dataclass
class Player:
    x: float = 160.0
    y: float = C.GROUND
    vy: float = 0.0
    facing: int = 1
    hp: float = C.MAX_HP
    heals: int = 1
    grounded: bool = True
    moving: bool = False
    run_time: float = 0.
    landing_left: float = 0.
    attack_landing_entry: float = 0.
    attack_from_run: bool = False
    brake_left: float = 0.
    recover_left: float = 0.
    attack_grounded: bool = True
    brake_origin: tuple | None = None
    jump_buffer: float = 0.
    coyote: float = 0.
    action: str = 'idle'
    action_time: float = 0.0
    invulnerable: float = 0.0
    parry_cooldown: float = 0.0
    parry_ready: bool = False
    parry_feedback: float = 0.
    counter_left: float = 0.
    counter_facing: int = 1
    counter_ready: bool = False
    parry_perfect: bool = False  # the stored parry was perfect: its counter may start right after the freeze
    attack_counter: bool = False
    parry_rewarded: bool = False
    parried_targets: set[int] = field(default_factory=set)
    attack_fired: bool = False
    attack_enhanced: bool = False
    combo_index: int = 0
    attack_queue: float = 0.
    attack_lock: float = 0.
    prism: str = ""
    prism_marks: list = field(default_factory=list)
    seals: list[Seal] = field(default_factory=list)
    prism_upgrade: str = ""
    prism_fusion: str = ""
    form: str = ""
    form_ready: bool = False
    fall_edge_impact: Strike | None = None
    fall_edge_landing_left: float = 0.
    vault_ready: bool = False
    stomp_ready: bool = False
    retreat_spent: bool = False
    opening_mark: tuple | None = None
    flow_pose: str = ""
    attack_sounded: bool = False
    lunge_applied: float = 0.
    recoil_left: float = 0.
    recoil_time: float = .16
    recoil_distance: float = 0.
    style: str | None = None
    augments: set[str] = field(default_factory=set)
    stacks: int = 0
    since_hit: float = 0.0
    decay_fraction: float = 0.0
    insight: bool = False
    unyielding_left: float = 0.0
    unyielding_used: bool = False
    revive_used: bool = False
    kills: int = 0
    parries: int = 0
    posture: float = 0.
    posture_idle: float = 0.
    break_time: float = 0.  # a posture break keeps the hurt pose this long
    ki: int = 0             # sword energy (geomgi)
    attack_skill: str = ''   # which energy skill this attack is ('' for none)
    mirror_left: float = 0.
    wake_charges: int = 0

    @property
    def bounds(self):
        return Rect(self.x-23,self.y+5,self.x+23,self.y+126)

    @property
    def retreat_available(self):
        return ('retreat' in self.augments and not self.retreat_spent and self.grounded
                and self.action=='parry' and self.parry_rewarded and self.parry_feedback>.025)

    def tag_count(self, tag):
        return sum(1 for key in self.augments if C.AUGMENT_TAGS.get(key)==tag)

    def tag_bonus(self, tag):
        return self.tag_count(tag)>=2

    @property
    def skill(self):
        return next((key for key in C.SKILLS if key in self.augments),'skill_cut')

    @property
    def perfect_window(self):
        window=C.PERFECT_WINDOW
        if self.style=='moon':window+=C.MOON_PERFECT_BONUS
        if self.tag_bonus('반격'):window+=C.TAG_PERFECT
        return window

    @property
    def posture_max(self):
        return C.PLAYER_POSTURE_MAX+(C.STEADY_POSTURE if 'steady' in self.augments else 0.)

    def skill_affordable(self):
        missing=C.SKILLS[self.skill]-self.ki
        return missing<=0 or self.style=='blood' and self.hp>missing*C.BLOOD_KI_HP

    @property
    def multiplier(self):
        value = 1.0
        if self.style == 'blood': value += (1.0-self.hp/C.MAX_HP)*C.BLOOD_BONUS
        if self.style == 'chain': value += self.stacks*C.CHAIN_BONUS
        if self.unyielding_left > 0: value += C.UNYIELDING_BONUS
        return value


@dataclass
class Enemy:
    uid: int
    kind: str
    x: float
    y: float = C.GROUND
    facing: int = -1
    hp: float = 44.0
    max_hp: float = 44.0
    state: str = 'approach'
    timer: float = 0.0
    elapsed: float = 0.0
    hurt: float = 0.0
    hit_flash: float = 0.0
    bleed_left: float = 0.0
    parry_count: int = 0
    phase: int = 1
    transitioned: bool = False
    pattern: str = 'slash'
    pattern_count: int = 0
    duel: str = ""
    guard_used: bool = False
    combo_index: int = 0
    strike_spent: bool = False
    attack_recovery: bool = False
    riposte_open: bool = False
    windup_total: float = .65
    hurt_duration: float = .18
    parry_push_delay: float = 0.
    recoil_left: float = 0.
    recoil_time: float = .14
    recoil_distance: float = 0.
    hit_serial: int = 0
    moving: bool = False
    walk_time: float = 0.
    walk_direction: int = 1
    walk_start: float = 0.
    walk_settle: float = 0.
    deflect_left: float = 0.
    deflect_context: dict = field(default_factory=dict)
    perch: tuple | None = None
    aim_x: float = 0.
    aim_y: float = 0.
    drop_blocked: bool = False
    pressure: int = 0  # hits taken in a row outside an opening; see GUARD_AFTER_HITS
    posture: float = 0.
    posture_idle: float = 0.
    broken: bool = False  # posture broke; the next strike executes

    @property
    def alive(self): return self.hp > 0

    @property
    def boss(self): return self.kind == 'boss'

    @property
    def posture_cap(self):
        return C.POSTURE_MAX['boss' if self.boss else 'gatekeeper' if self.gatekeeper else self.kind]

    @property
    def gatekeeper(self): return self.duel in ('sentinel','floodguard')

    @property
    def bounds(self):
        return Rect(self.x-27,self.y+4,self.x+27,self.y+(161 if self.boss else 123))

    @property
    def reach(self):
        if self.duel=='sentinel' and self.current_attack=='sweep':return 106.
        if self.duel=='floodguard' and self.current_attack=='sweep':return 120.
        if self.returning_thrust:return C.BOSS_RETURN_REACH
        if self.current_attack=='sweep':return C.SWEEP_REACH
        if self.duel=='floodguard' and self.current_attack=='thrust':return C.FLOODGUARD_REACH
        if self.boss and self.current_attack=='thrust': return C.BOSS_THRUST_REACH
        if self.boss and self.pattern=='rush': return C.BOSS_RUSH_REACH
        return C.ENEMIES[self.kind]['reach']

    @property
    def current_attack(self):
        if self.pattern in ('sweep','drop'):return self.pattern
        if self.pattern=='sweep_thrust':return 'thrust' if self.combo_index else 'sweep'
        if self.pattern=='riposte' and (self.duel=='floodguard' or self.kind=='spear'):return 'thrust'
        if self.pattern=='pierce_sweep':return 'sweep' if self.combo_index else 'thrust'
        if self.pattern=='rush_sweep' and self.combo_index:return 'sweep'
        return 'thrust' if self.pattern in ('thrust','double_thrust','return_thrust') or (self.pattern=='chain' and self.combo_index==1) else 'slash'

    @property
    def returning_thrust(self):
        return self.pattern=='return_thrust' and self.combo_index==1

    @property
    def rising_cut(self):
        return self.duel=='sentinel' and self.pattern=='combo' and self.combo_index==1

    @property
    def followups(self):
        if self.boss:
            return {'combo':2,'chain':1,'double_thrust':1,'pierce_sweep':1,'return_thrust':1}.get(self.pattern,0)
        return int(self.gatekeeper and self.pattern in ('combo','rush_sweep','sweep_thrust'))

    @property
    def trial_braced(self):
        return self.duel in ('trial_spear','brace_sweep') and self.pattern_count==0 and self.state in ('arriving','approach','windup')

    @property
    def attack_bounds(self):
        if self.pattern=='drop':
            return Rect(self.aim_x-C.DROP_RADIUS,self.aim_y,self.aim_x+C.DROP_RADIUS,self.aim_y+C.DROP_HEIGHT)
        end = self.x+self.facing*self.reach
        height=C.SWEEP_HEIGHT if self.current_attack=='sweep' else 176 if self.rising_cut or self.duel=='floodguard' else 155 if self.boss else 115
        return Rect(min(self.x,end),self.y+30,max(self.x,end),self.y+height)

    def attack_reaches(self, player):
        if self.pattern=='drop' and self.drop_blocked and player.y<self.aim_y:return False
        return self.attack_bounds.overlaps(player.bounds)


@dataclass
class Strike:
    rect: Rect
    damage: float
    delay: float = 0.0
    kind: str = 'normal'
    enhanced: bool = False
    combo_index: int = 0
    facing: int = 0
    target: int | None = None
    skill: bool = False


class Game:
    def __init__(self, seed=None):
        self.rng = random.Random(seed)
        self.state = 'title'
        self.player = Player()
        self.stage_index = 0
        self.route = ''
        self.opening_path = ''
        self.courtyard_layout = None
        self.inner_hall_layout = None
        self.gauntlet_round = None
        self.gauntlet_kit = ''
        self.practice_drill=''
        self.practice_phase=2
        self.wave_index = 0
        self.enemies: list[Enemy] = []
        self.choices: list[str] = []
        self.strikes: list[Strike] = []
        self.effects: list[dict] = []
        self.notices: list[tuple[str,float]] = []
        self.events: list[dict] = []
        self.milestones: list[dict] = []
        self.last_hit: dict | None = None
        self.time = 0.0
        self.stage_time = 0.0
        self.clear_wait = 0.0
        self.camera = 0.0
        self.attack_owner: int | None = None
        self.next_uid = 1
        self.transition_banner = 0.0
        self.ending_left = 0.
        self.hit_stop = 0.
        self.slow_left = 0.
        self.shake = 0.
        self.pending=Controls()
        self.practiced=set()

    @property
    def stage(self):
        if self.boss_practice:return C.STAGES[C.FINAL_STAGE]
        if self.practice_drill:return C.PRACTICE_ARENAS[self.practice_drill]
        if self.gauntlet_round is not None:return C.GAUNTLET_COURSES[self.mode][self.gauntlet_round]
        if self.stage_index==0 and self.opening_path=='opening_trial':return C.OPENING_TRIAL
        if self.stage_index==1:
            route=getattr(self,'route','')
            if route in C.TRAILS:return C.TRAILS[route]
        if self.stage_index==2 and self.route in C.COURTYARDS:
            layouts=C.COURTYARD_ALTERNATES if self.courtyard_layout==1 else C.COURTYARDS
            return layouts[self.route]
        if self.stage_index==C.FINAL_STAGE-1 and self.route in C.INNER_HALLS:
            halls=C.INNER_HALL_ALTERNATES if self.inner_hall_layout==1 else C.INNER_HALLS
            return halls[self.route]
        return C.STAGES[self.stage_index]

    @property
    def boss_practice(self):return self.practice_drill in C.BOSS_PRACTICE

    @property
    def result_visible(self):
        if self.practice_drill:return False
        return (self.state=='clear' and self.ending_left<=0) or (
            self.state=='dead' and self.player.grounded and self.player.action_time>C.DEATH_RESULT)

    @property
    def living(self): return [e for e in self.enemies if e.alive]

    @property
    def next_encounter(self):
        index=self.wave_index+1
        return self.stage['encounters'][index] if not self.living and index<len(self.stage['waves']) else None

    @property
    def encounter(self): return self.stage['encounters'][self.wave_index]

    def event(self, kind, **values):
        event={'kind':kind,'time':round(self.time,3),**values}
        self.events.append(event)
        self.events = self.events[-300:]
        if kind in ('run_started','stage_entered','wave_spawned','stage_cleared','reward_selected','route_selected','opening_path_selected','opening_path_reward','prism_selected','prism_upgraded','prism_fused','seal_burst','boss_phase','run_cleared','player_died'):
            self.milestones.append(event)

    def notice(self, text, seconds=2.0):
        self.notices.append((text,seconds))
        self.notices = self.notices[-4:]

    def effect(self, kind, x, y, seconds=.35, **values):
        self.effects.append({'kind':kind,'x':x,'y':y,'life':seconds,'max_life':seconds,**values})

    def start(self, mode=None):
        self.mode=mode or getattr(self,"mode","normal")
        self.player = Player()
        self.gauntlet_round=0 if self.mode in C.GAUNTLET_COURSES else None
        if self.mode=='gauntlet_master':self.player.heals=0
        self.gauntlet_kit=''
        self.ending_left=0.
        drills=C.BOSS_PRACTICE if self.mode=='boss_practice' else C.PRACTICE_DRILLS if self.mode=='practice' else {}
        self.practice_drill=next(iter(drills),'')
        self.practice_phase=2
        self.practice_ripostes=0
        self.practice_feedback=''
        self.route='upper' if self.gauntlet_round is not None else ''
        self.opening_path=''
        self.courtyard_layout=None
        self.inner_hall_layout=None
        self.early_chosen=False
        self.time = 0.0
        self.events = []
        self.milestones=[]
        self.last_hit=None
        self.next_uid = 1
        self.practiced=set()
        start_stage=(C.FINAL_STAGE if self.boss_practice else C.FINAL_STAGE-1 if self.practice_drill
                     else C.GAUNTLET_STAGE_INDICES[0] if self.gauntlet_round is not None else 0)
        self._enter_stage(start_stage)
        self.event('run_started')
        if self.practice_drill:
            self.state='reward';self.choices=list(drills)
        elif self.mode=='chaos' or self.gauntlet_round is not None:
            self.state='reward'
            self.choices=list(C.GAUNTLET_KITS if self.gauntlet_round is not None else C.PRISMS)

    def checkpoint(self):
        p=self.player
        return dict(version=2,stage=self.stage_index,route=self.route,mode=self.mode,time=self.time,
                    rng=self.rng.getstate(),hp=p.hp,style=p.style,augments=sorted(p.augments),
                    prism=p.prism,upgrade=p.prism_upgrade,fusion=p.prism_fusion,kills=p.kills,parries=p.parries,
                    revive_used=p.revive_used,unyielding_used=p.unyielding_used,
                    courtyard_layout=self.courtyard_layout,inner_hall_layout=self.inner_hall_layout,
                    form=p.form,opening_path=self.opening_path)

    def resume_checkpoint(self,data):
        try:
            version=data['version']
            stage=data['stage']
            limit=3 if version==1 else C.FINAL_STAGE
            layout=data.get('courtyard_layout',0)
            hall_layout=data.get('inner_hall_layout',layout)
            form=data.get('form','')
            opening_path=data.get('opening_path','')
            fusion=data.get('fusion','')
            if (version not in (1,2) or type(stage) is not int or not 1<=stage<=limit
                    or any(v is not None and (type(v) is not int or v not in (0,1))
                           for v in (layout,hall_layout))
                    or form not in ('',*C.FINAL_FORMS)
                    or opening_path not in ('',*C.OPENING_PATHS)
                    or data['mode'] not in ('normal','chaos') or data['route'] not in C.ROUTES
                    or data['style'] not in C.STYLES or not set(data['augments'])<=C.AUGMENTS.keys()
                    or not 0<data['hp']<=C.MAX_HP or not math.isfinite(data['time']) or data['time']<0
                    or data['prism'] not in ('',*C.PRISMS)
                    or data['upgrade'] not in ('',*C.PRISM_UPGRADES.get(data['prism'],{}))
                    or fusion not in ('',*C.PRISM_FUSIONS.get(data['prism'],{}))
                    or any(type(data[k]) is not int or data[k]<0 for k in ('kills','parries'))
                    or any(type(data[k]) is not bool for k in ('revive_used','unyielding_used'))):
                return False
            if version==1 and stage==3:stage=C.FINAL_STAGE
            rng_version,state,gauss=data['rng']
            random.Random().setstate((rng_version,tuple(state),gauss))
        except (KeyError,TypeError,ValueError,OverflowError):
            return False
        self.start(data['mode'])
        self.rng.setstate((rng_version,tuple(state),gauss))
        self.route=data['route']
        self.opening_path=opening_path
        self.courtyard_layout=layout
        self.inner_hall_layout=hall_layout
        self.early_chosen=True
        self.time=data['time']
        p=self.player
        p.hp=data['hp'];p.style=data['style'];p.augments=set(data['augments'])
        p.prism=data['prism'];p.prism_upgrade=data['upgrade']
        p.prism_fusion=fusion
        p.form=form
        p.kills=data['kills'];p.parries=data['parries']
        p.revive_used=data['revive_used'];p.unyielding_used=data['unyielding_used']
        self._enter_stage(stage)
        return True

    def _enter_stage(self, index):
        self.stage_index = index
        if index==2 and self.route in C.COURTYARDS and None in (self.courtyard_layout,self.inner_hall_layout):
            layouts=self.rng.getrandbits(2)
            if self.courtyard_layout is None:self.courtyard_layout=layouts>>1
            if self.inner_hall_layout is None:self.inner_hall_layout=layouts&1
        self.wave_index = 0
        self.state = 'playing'
        self.choices = []
        self.enemies = []
        self.strikes = []
        self.waves_in_flight = []
        self.player.prism_marks.clear()
        self.player.seals.clear()
        self.player.opening_mark=None
        self.effects = []
        self.notices = []
        self.attack_owner = None
        self.camera = 0.0
        self.stage_time = self.clear_wait = 0.0
        self.transition_banner = 2.5
        self.hit_stop=self.shake=self.slow_left=0.
        self.kick=(1,0.)
        self.pending=Controls()
        if self.practice_drill:
            self.practice_guard_at=None
            self.practice_hit_at=None
            self.practice_chain_target=None
            self.practice_counter_target=None
            self.practice_counter_until=0.
        p = self.player
        p.x,p.y,p.vy,p.facing = self.stage.get('entry_x',160.),C.GROUND,0.,1
        p.grounded,p.action,p.action_time = True,'idle',0.
        p.parry_ready = False
        p.parry_feedback=0.
        p.counter_left=0.
        p.counter_ready=p.attack_counter=p.parry_rewarded=p.parry_perfect=False
        p.form_ready=False
        p.fall_edge_impact=None
        p.fall_edge_landing_left=0.
        p.flow_pose=''
        p.vault_ready=False
        p.stomp_ready=p.retreat_spent=False
        p.parried_targets.clear()
        p.jump_buffer=p.coyote=p.run_time=0.
        p.landing_left=0.
        p.attack_landing_entry=0.
        p.brake_left=0.;p.brake_origin=None
        p.attack_queue=p.attack_lock=0.
        p.combo_index=0
        p.recoil_left=p.lunge_applied=0.
        p.stacks,p.since_hit,p.decay_fraction = 0,0.,0.
        p.posture=p.posture_idle=p.break_time=0.
        p.invulnerable = C.STAGE_ENTRY_GRACE
        self._spawn_wave()
        if self.boss_practice:
            boss,=self.living
            p.x=boss.x-C.BOSS_PRACTICE_GAP
            p.parry_cooldown=0.
            p.invulnerable=0.
            p.heals=0
            if self.practice_phase==2:
                boss.phase,boss.transitioned=2,True
                boss.hp=boss.max_hp*C.BOSS_PHASE_THRESHOLD
        if index==2 and self.route:
            self.event('stage_entered',stage=index+1,route=self.route,layout=self.courtyard_layout)
        elif index==C.FINAL_STAGE-1 and self.route in C.INNER_HALLS and self.gauntlet_round is None:
            self.event('stage_entered',stage=index+1,route=self.route,layout=self.inner_hall_layout)
        else:
            self.event('stage_entered',stage=index+1)

    def _spawn_wave(self):
        kinds = self.stage['waves'][self.wave_index]
        positions = self.encounter['positions']
        health = self.encounter.get('health',{})
        duel=self.encounter.get('duel','')
        if self.stage_index==0 and self.mode=='chaos' and self.wave_index<2:duel=''
        for index,(kind,x) in enumerate(zip(kinds,positions)):
            hp = C.ENEMIES[kind]['hp']
            variant=self.encounter.get('variants',{}).get(index,duel if index==0 else '')
            if variant=='lesson':hp=60.
            if variant=='sentinel':hp=132.
            if variant=='floodguard':hp=C.FLOODGUARD_HEALTH
            hp=health.get(index,hp)
            enemy=Enemy(self.next_uid,kind,float(x),hp=hp,max_hp=hp,duel=variant)
            platform_index=self.encounter.get('perches',{}).get(index)
            if platform_index is not None:
                left,top,width=self.stage['platforms'][platform_index]
                enemy.y=top
                enemy.perch=(left+20,left+width-20)
            if self.wave_index>0:
                enemy.state,enemy.timer='arriving',C.ARRIVAL_TIME
                self.effect('land',enemy.x,enemy.y+2,C.ARRIVAL_TIME,power=1.)
            self.next_uid += 1
            self.enemies.append(enemy)
        if self.gauntlet_round is not None:
            uses_hint=self.encounter.get('perches') or duel in ('trial_spear','sweep_spear','brace_sweep') or (
                duel=='riposte' and self.stage_index==C.FINAL_STAGE-1) or (duel in ('sentinel','floodguard') and self.wave_index>0)
            self.notice(self.encounter['hint'] if uses_hint else self.encounter['name'])
        self.event('wave_spawned',stage=self.stage_index+1,wave=self.wave_index+1,encounter=self.encounter['name'])

    def choose(self, index):
        if self.state != 'reward' or not 0 <= index < len(self.choices): return False
        choice = self.choices[index]
        if choice in C.BOSS_PRACTICE:
            self._start_boss_drill(choice,2)
            return True
        if choice in C.PRACTICE_DRILLS:
            self.practice_drill=choice
            self.player.heals=0
            self.practice_feedback='공격 예고를 보고 패링한다'
            self._enter_stage(C.FINAL_STAGE-1)
            return True
        if choice in C.GAUNTLET_KITS:
            self.gauntlet_kit=choice
            for key,value in C.GAUNTLET_KITS[choice][2].items():
                setattr(self.player,key,value.copy() if isinstance(value,set) else value)
            self.state='playing'
            self.choices=[]
            self.event('reward_selected',choice=choice)
            return True
        if choice in C.OPENING_PATHS:
            self.opening_path=choice
            self.choices=[]
            self.state='playing'
            self.event('opening_path_selected',choice=choice)
            self._check_progress(0.)
            return True
        if choice in C.FINAL_FORMS:
            self.player.form=choice
            self.event('reward_selected',choice=choice)
            self._enter_stage(self.stage_index+1)
            return True
        if choice in C.ROUTES:
            self.route=choice
            self.event('route_selected',choice=choice)
            self._enter_stage(1)
            return True
        if choice in C.PRISM_UPGRADES.get(self.player.prism,{}):
            self.player.prism_upgrade=choice
            self.event('prism_upgraded',choice=choice)
            self._enter_stage(self.stage_index+1)
            return True
        if choice in C.PRISM_FUSIONS.get(self.player.prism,{}):
            self.player.prism_fusion=choice
            self.event('prism_fused',choice=choice)
            self._enter_stage(self.stage_index+1)
            return True
        if self.stage_index==0 and not self.early_chosen and choice in C.OPENING_AUGMENTS:
            self.player.augments.add(choice)
            self.early_chosen=True
            self.choices=[]
            self.state='playing'
            self.event('reward_selected',choice=choice)
            return True
        if choice in C.PRISMS:
            self.player.prism=choice
            self.choices=[]
            self.event('prism_selected',choice=choice)
            if self.stage_index==0:self.state='playing'      # chaos opens with a prism before the first fight
            else:self._enter_stage(self.stage_index+1)
            return True
        if self.stage_index == 0:
            self.player.style = choice
            self.event('reward_selected',choice=choice)
            self._enter_stage(1)
            return True
        else:
            if choice in C.SKILLS:self.player.augments-=set(C.SKILLS)
            self.player.augments.add(choice)
        self.event('reward_selected',choice=choice)
        self._enter_stage(self.stage_index+1)
        return True

    def toggle_pause(self):
        if self.state=='playing': self.state='paused'
        elif self.state=='paused': self.state='playing'

    def tick(self, dt, controls=None):
        if self.state=='clear':
            self.ending_left=max(0.,self.ending_left-max(0.,min(float(dt),.25)))
            return
        if self.state not in ('playing','dead'): return
        controls = controls or Controls()
        controls=Controls(controls.move,controls.jump or self.pending.jump,controls.attack or self.pending.attack,
                          controls.parry or self.pending.parry,controls.heal or self.pending.heal,controls.attack_held,
                          controls.skill or self.pending.skill)
        self.pending=Controls()
        remaining=max(0.,min(float(dt),.25))
        # The hit flash is presentation: it fades on wall time, also while hit-stop freezes the simulation.
        for enemy in self.enemies:enemy.hit_flash=max(0.,enemy.hit_flash-remaining)
        while remaining > 1e-8:
            step=min(remaining,1/120)
            if self.hit_stop>0:
                frozen=min(step,self.hit_stop)
                self.hit_stop-=frozen
                remaining-=frozen
                # Keep edge inputs until simulation resumes; held state is separate.
                continue
            if self.slow_left>0:
                # Parry slow-down: wall time passes at full rate, the world at PARRY_SLOW_SCALE.
                step=min(step,self.slow_left)
                self.slow_left-=step
                self._step(step*C.PARRY_SLOW_SCALE,controls)
            else:
                self._step(step,controls)
            controls=controls.held()
            remaining-=step
            if self.hit_stop>0:
                # Always present a new contact before retaliation/recovery. Do not
                # carry a slow frame's excess time into a catch-up movement burst.
                self.hit_stop=max(0.,self.hit_stop-remaining)
                break
            if self.state not in ('playing','dead'): break
        self.pending=Controls(jump=controls.jump,attack=controls.attack,parry=controls.parry,heal=controls.heal,
                              skill=controls.skill)

    def _step(self, dt, c):
        for effect in self.effects: effect['life']-=dt
        self.effects=[e for e in self.effects if e['life']>0]
        self.notices=[(text,t-dt) for text,t in self.notices if t>dt]
        if self.state=='dead':
            self._advance_death(dt)
            return
        self.time+=dt
        self.shake=max(0.,self.shake-dt*28)
        self.kick=(self.kick[0],max(0.,self.kick[1]-dt))
        self.stage_time+=dt
        self.transition_banner=max(0.,self.transition_banner-dt)
        self._update_player(dt,c)
        if self.hit_stop>0:return
        if self.player.seals:self._advance_seals(dt)
        for strike in list(self.strikes):
            if strike not in self.strikes: continue
            strike.delay-=dt
            if strike.delay<=0:
                self.strikes.remove(strike)
                self._resolve_strike(strike)
                if self.hit_stop>0:return
        self._advance_prism_waves(dt)
        for enemy in self.enemies:
            self._update_enemy(enemy,dt)
            if self.state=='dead' or self.hit_stop>0: break
        if self.state!='playing' or self.hit_stop>0: return
        self._check_progress(dt)
        target=max(0.,min(self.stage['width']-C.WIDTH,self.player.x-C.WIDTH*(.5-.12*self.player.facing)))
        self.camera+=(target-self.camera)*(1-math.exp(-dt*5.))

    def _landing_surface(self, x, previous_y, next_y):
        return max([C.GROUND]+[top for left,top,width in self.stage['platforms']
                               if left-15<x<left+width+15 and previous_y>=top>=next_y])

    def _advance_death(self, dt):
        p=self.player
        self.shake=max(0.,self.shake-dt*28)
        self._advance_recoil(p,dt)
        if p.grounded and p.y>C.GROUND and self._landing_surface(p.x,p.y,p.y)!=p.y:
            p.grounded=False
        if not p.grounded:
            p.vy-=C.GRAVITY*dt
            next_y=p.y+p.vy*dt
            floor=self._landing_surface(p.x,p.y,next_y)
            p.y=max(floor,next_y)
            if p.y<=floor:
                # Skip the upright impact poses when a fall ends on the floor.
                p.vy,p.grounded,p.action_time=0.,True,.19
        else:
            previous_time=p.action_time
            p.action_time+=dt
            if previous_time<C.DEATH_SETTLE<=p.action_time:
                self.effect('land',p.x,p.y+2,.22,power=.65)
                self.event('death_settled',y=p.y)
        for enemy in self.living:
            if enemy.state=='recovery' and enemy.attack_recovery:
                enemy.elapsed+=dt
                enemy.timer-=dt
                if enemy.timer<=0:
                    enemy.state,enemy.moving='approach',False
        if self.practice_drill and p.grounded and p.action_time>C.DEATH_RESULT:
            self._repeat_practice()

    def _update_player(self, dt, c):
        p=self.player
        p.invulnerable=max(0.,p.invulnerable-dt)
        p.parry_cooldown=max(0.,p.parry_cooldown-dt)
        p.parry_feedback=max(0.,p.parry_feedback-dt)
        p.landing_left=max(0.,p.landing_left-dt)
        p.fall_edge_landing_left=max(0.,p.fall_edge_landing_left-dt)
        p.brake_left=max(0.,p.brake_left-dt)
        p.recover_left=max(0.,p.recover_left-dt) if p.action=='idle' else 0.
        p.counter_left=max(0.,p.counter_left-dt)
        p.jump_buffer=max(0.,p.jump_buffer-dt)
        if c.jump:p.jump_buffer=C.JUMP_BUFFER
        p.coyote=C.COYOTE_TIME if p.grounded else max(0.,p.coyote-dt)
        p.unyielding_left=max(0.,p.unyielding_left-dt)
        p.mirror_left=max(0.,p.mirror_left-dt)
        p.posture_idle+=dt
        if p.posture_idle>C.PLAYER_POSTURE_DELAY:p.posture=max(0.,p.posture-C.PLAYER_POSTURE_DECAY*dt)
        p.since_hit+=dt
        if p.since_hit>C.CHAIN_GRACE:
            p.decay_fraction+=dt*C.CHAIN_DECAY
            loss=int(p.decay_fraction)
            p.stacks=max(0,p.stacks-loss)
            p.decay_fraction-=loss
        p.action_time+=dt
        p.attack_lock=max(0.,p.attack_lock-dt)
        self._advance_recoil(p,dt)
        # An accepted final-recovery click stays latched until recovery completes.
        if p.action!='attack' or p.combo_index!=2:
            p.attack_queue=max(0.,p.attack_queue-dt)
        if c.move*p.facing<0 and p.grounded and p.action=='idle':
            p.run_time=0.
        transition=any(e.alive and e.state=='transition' for e in self.enemies)
        if c.parry and self.practice_drill:
            if not transition and p.parry_cooldown<=0 and p.action!='hurt':
                self.practice_guard_at=self.time
            elif self.practice_hit_at is not None and self.time-self.practice_hit_at<=C.HURT_TIME and p.action=='hurt':
                self.practice_feedback='늦음 · 충돌 뒤에 눌렀다'
        # Accepted cancellation owns this step before an old action can hit/finish.
        if not transition and c.parry and p.parry_cooldown<=0 and p.action!='hurt':
            if c.move:p.facing=1 if c.move>0 else -1
            p.action,p.action_time,p.parry_ready='parry',0.,True
            p.parry_rewarded=False
            p.retreat_spent=False
            p.parried_targets.clear()
            p.parry_feedback=0.
            p.attack_queue=0.
            p.counter_left=p.run_time=0.
            p.parry_cooldown=C.PARRY_COOLDOWN
        if (not transition and c.skill and p.skill_affordable() and p.attack_lock<=0
                and (p.action=='idle' or p.action=='attack' and p.attack_fired)):
            self._use_skill(c)
        if p.action=='attack':
            attack=C.ATTACKS[p.combo_index]
            if p.combo_index<2 and c.attack:
                p.attack_queue=C.COMBO_BUFFER
            elif p.combo_index==2 and c.attack and p.action_time>=attack['time']-C.COMBO_BUFFER:
                p.attack_queue=C.COMBO_BUFFER
            u=max(0.,min(1.,(p.action_time-attack['impact']+C.LUNGE_LEAD)/C.LUNGE_TIME))
            displacement=attack['step']*(u*u*(3-2*u))
            self._move_combatant(p,p.facing*(displacement-p.lunge_applied))
            p.lunge_applied=displacement
            if not p.attack_sounded and p.action_time>=attack['impact']-.075:
                p.attack_sounded=True
                self.event('swing',combo=p.combo_index+1)
            mark=p.opening_mark
            flow_target=None
            flow_landing=0.
            if not p.attack_fired:
                if mark and 'flow' in p.augments and c.move==p.facing and p.grounded:
                    target=next((e for e in self.living if e.uid==mark[3]),None)
                    if target and 0<(target.x-p.x)*p.facing<132:
                        landing=target.x+p.facing*(C.BOSS_BODY_GAP if target.boss else C.BODY_GAP)
                        if 40.<=landing<=self.stage['width']-40:
                            flow_target,flow_landing=target,landing
                p.flow_pose='approach' if flow_target else ''
            if not p.attack_fired and p.action_time>=attack['impact']:
                p.attack_fired=True
                if flow_target:
                    p.x=flow_landing
                    p.facing*=-1
                    p.flow_pose='crossed'
                    self.event('flow_step',enemy=flow_target.uid)
                p.opening_mark=None
                finisher=p.form_ready and p.form=='final_cut' and p.combo_index==2
                reach=attack['reach']*(C.INSIGHT_RANGE if p.attack_enhanced else 1.)*(C.SKILL_RANGE if p.attack_skill=='skill_cut' else 1.)
                if finisher:reach+=55.
                end=p.x+p.facing*reach
                bottom=C.GROUND_SLASH_BOTTOM if p.grounded else C.AIR_SLASH_BOTTOM
                rect=Rect(min(p.x,end),p.y+bottom,max(p.x,end),p.y+C.SLASH_TOP)
                damage=C.BASE_DAMAGE*p.multiplier*attack['damage']*(C.INSIGHT_DAMAGE if p.attack_enhanced else 1.)
                if finisher:damage*=1.30
                if p.attack_skill=='skill_cut':damage*=C.SKILL_DAMAGE
                elif p.attack_skill=='skill_spin':damage*=C.SPIN_DAMAGE
                waking=p.wake_charges>0 and not p.attack_skill
                if waking:p.wake_charges-=1
                if p.attack_counter:
                    damage*=C.COUNTER_DAMAGE
                    self.event('counter')
                if 'echo' in p.augments or waking:
                    self._resolve_strike(Strike(rect,damage*C.ECHO_DAMAGE,kind='counter' if p.attack_counter else 'normal',enhanced=p.attack_enhanced,combo_index=p.combo_index,facing=p.facing,skill=p.attack_skill))
                    if p.attack_lock<=0:
                        echo_rect,echo_face=rect,p.facing
                        if mark:
                            x,y,echo_face,_,echo_bottom=mark
                            end=x+echo_face*reach
                            echo_rect=Rect(min(x,end),y+echo_bottom,max(x,end),y+C.SLASH_TOP)
                        self.strikes.append(Strike(echo_rect,damage*C.ECHO_DAMAGE,C.ECHO_DELAY,'echo',p.attack_enhanced,p.combo_index,echo_face))
                else: self._resolve_strike(Strike(rect,damage,kind='counter' if p.attack_counter else 'normal',enhanced=p.attack_enhanced,combo_index=p.combo_index,facing=p.facing,skill=p.attack_skill))
                if p.attack_lock>0:return
                slash_art={}
                if flow_target:
                    slash_art['augment_pose']=('augment-flow','turn-slash')
                elif p.form_ready and p.form=='fall_edge' and not p.grounded:
                    slash_art['augment_pose']=('augment-fall','plunge')
                    slash_art['art_floor']=self._landing_surface(p.x,p.y,C.GROUND)
                self.effect('slash',p.x+p.facing*43,p.y+85,.30 if p.combo_index==2 else .25,facing=p.facing,reach=reach,
                            enhanced=p.attack_enhanced or p.attack_counter or finisher or p.attack_skill,combo=p.combo_index,counter=p.attack_counter,
                            finisher=finisher,airborne=not p.grounded,**slash_art)
                if p.attack_skill=='skill_spin':
                    back=p.x-p.facing*reach
                    area=Rect(min(p.x,back),p.y+bottom,max(p.x,back),p.y+C.SLASH_TOP)
                    self.strikes.append(Strike(area,damage,.045,'normal',combo_index=p.combo_index,facing=-p.facing,skill=True))
                    self.effect('slash',p.x-p.facing*43,p.y+85,.28,facing=-p.facing,
                                reach=reach,backcut=True,combo=p.combo_index)
                if mark and 'backcut' in p.augments:
                    back=p.x-p.facing*C.BACKCUT_REACH
                    area=Rect(min(p.x,back),p.y+bottom,max(p.x,back),p.y+C.SLASH_TOP)
                    self.strikes.append(Strike(area,damage*C.BACKCUT_DAMAGE,.045,'prism',facing=-p.facing))
                    self.effect('slash',p.x-p.facing*43,p.y+85,.25,facing=-p.facing,
                                reach=C.BACKCUT_REACH,backcut=True,combo=p.combo_index)
                    self.event('backcut')
                self._prism_attack(damage,c.move)
                if p.prism_fusion=='seal_slash':
                    for seal in p.seals[:]:
                        if seal.armed and seal.bounds().overlaps(rect):
                            self._burst_seal(seal,38.)
                if p.form_ready:self._release_form(damage,finisher,reach)
                self.event('attack',combo=p.combo_index+1)
            if p.attack_fired and p.combo_index<2 and p.attack_queue>0 and p.action_time>=attack['link']:
                if c.move: p.facing=1 if c.move>0 else -1
                self._begin_attack(p.combo_index+1)
            elif p.action_time>=attack['time']:
                p.action='idle'
                if p.combo_index==1 and p.grounded and p.attack_grounded:p.recover_left=C.ATTACK2_RECOVER
                if p.combo_index==2 and p.attack_queue>0:
                    if c.move:p.facing=1 if c.move>0 else -1
                    self._begin_attack()
        elif p.action=='parry':
            if p.action_time>C.PARRY_WINDOW: p.parry_ready=False
            if (p.prism_fusion=='rain_retreat' and p.prism_marks and p.grounded and not p.retreat_spent
                    and p.parry_feedback>.025 and c.move==-p.facing):
                target=next((e for e in self.living if e.uid in p.parried_targets),None)
                if target:
                    p.prism_marks.pop(0)
                    self._rain_blade(target.x,target.y,p.facing,C.BASE_DAMAGE*p.multiplier*.65,.15)
                    self.event('rain_retreat',enemy=target.uid)
                    if not p.retreat_available:p.retreat_spent=True
            if p.retreat_available and c.move==-p.facing:
                p.retreat_spent=True
                p.recoil_time=p.recoil_left=C.RETREAT_TIME
                p.recoil_distance=-p.facing*C.RETREAT_DISTANCE
                self.effect('retreat',p.x,p.y,.22,facing=p.facing)
                self.event('retreat')
            if p.parry_rewarded and c.attack and p.attack_lock<=0:
                p.attack_queue=C.COMBO_BUFFER
            # A perfect parry already paid its weight in the freeze: the counter starts on the first free step
            # and cuts the slow-motion short, so a well-timed parry answers faster than a late block.
            ready=p.parry_feedback<=.025 or (p.parry_perfect and self.hit_stop<=0)
            if p.parry_rewarded and p.attack_queue>0 and ready and p.attack_lock<=0:
                if p.parry_perfect:self.slow_left=0.
                self._begin_attack()
            elif p.action_time>=C.PARRY_TIME:
                p.action='idle'
        elif p.action=='hurt' and p.action_time>=max(C.HURT_TIME,p.break_time):
            p.action='idle'
            p.break_time=0.
        elif p.action=='heal' and p.action_time>=C.HEAL_TIME:
            p.hp=min(C.MAX_HP,p.hp+C.HEAL_AMOUNT+(C.TAG_HEAL if p.tag_bonus('생존') else 0.))
            p.heals=0
            p.action='idle'
            self.effect('heal',p.x,p.y+75,.7)
            self.notice(f'회복약 사용 · 체력 {round(C.HEAL_AMOUNT)} 회복')
            self.event('healed')
        if c.move and p.action=='idle' and not transition: p.facing=1 if c.move>0 else -1
        if c.heal and self.can_heal():
            p.action,p.action_time='heal',0.
            p.jump_buffer=p.attack_queue=0.
            self.event('heal_started')
        if not transition:
            if c.attack and p.action=='idle' and p.attack_lock<=0:
                self._begin_attack()
        run_before_stop=p.run_time if p.action=='idle' and p.grounded else 0.
        p.moving=bool(c.move) and not transition and p.action!='heal'
        if p.moving:
            if p.action=='idle':p.counter_left=0.
            self.practiced.add('move')
            if p.action=='idle': p.facing=1 if c.move>0 else -1
            speed=C.MOVE_SPEED*(C.ATTACK_MOVE_FACTOR if p.action in ('attack','parry') else 1.)
            if p.action=='hurt': speed*=C.HURT_MOVE_FACTOR
            previous_x=p.x
            self._move_combatant(p,c.move*speed*dt)
            if p.action=='idle' and p.grounded:
                distance=abs(p.x-previous_x)
                p.moving=distance>1e-6
                p.run_time=p.run_time+distance/C.MOVE_SPEED if p.moving else 0.
        else: p.run_time=0.
        if run_before_stop and not p.moving:
            p.brake_left=C.RUN_STOP_TIME
            p.brake_origin=(p.x,run_before_stop,p.facing)
        elif p.moving and p.action=='idle':
            p.brake_left=0.;p.brake_origin=None
        if p.action=='heal':p.jump_buffer=0.
        if p.jump_buffer>0 and (p.grounded or p.coyote>0) and not transition:
            p.vy=C.VAULT_SPEED if p.vault_ready else C.JUMP_SPEED
            if p.vault_ready:
                self.effect('land',p.x,p.y+2,.26,power=1.4)
                self.event('vault')
            p.vault_ready=False
            p.grounded=False
            p.brake_left=0.;p.brake_origin=None
            p.jump_buffer=p.coyote=0.
            self.practiced.add('jump')
            self.event('jumped')
        previous_y=p.y
        if not p.grounded:
            p.vy-=C.GRAVITY*dt
            p.y+=p.vy*dt
        if p.vy<=0:
            landing=self._landing_surface(p.x,previous_y,p.y)
            if p.y<=landing:
                if not p.grounded:
                    fall_speed=-p.vy
                    p.run_time=0.
                    p.landing_left=C.LANDING_POSE
                    if (p.action=='attack' and p.combo_index==0 and not p.attack_fired
                            and p.action_time<.09):
                        p.attack_landing_entry=p.action_time+C.LANDING_ATTACK_ENTRY
                    self.effect('land',p.x,landing+2,.22,power=min(1.,max(.25,fall_speed/C.JUMP_SPEED)))
                    self.event('landed',y=landing)
                    if p.fall_edge_impact:
                        strike=p.fall_edge_impact
                        p.fall_edge_landing_left=C.FALL_EDGE_LANDING_POSE
                        target_x=(strike.rect.left+strike.rect.right)/2
                        self.effect('fall_edge_impact',target_x,strike.rect.bottom,.25)
                        self.strikes.append(strike)
                        p.fall_edge_impact=None
                    if p.stomp_ready:
                        p.stomp_ready=False
                        radius=C.STOMP_RADIUS
                        self.strikes.append(Strike(Rect(p.x-radius,landing,p.x+radius,landing+C.STOMP_HEIGHT),
                                                  C.STOMP_DAMAGE*p.multiplier,kind='stomp'))
                        self.effect('stomp',p.x,landing,.28)
                        self.event('stomp')
                    if p.prism_fusion=='rain_landing' and p.prism_marks:
                        p.prism_marks.pop(0)
                        self._rain_blade(p.x,landing,p.facing,C.BASE_DAMAGE*p.multiplier*.65,.15)
                p.y,p.vy,p.grounded=landing,0.,True
        if p.grounded and p.y>C.GROUND:
            if not any(x-15<p.x<x+w+15 and abs(p.y-y)<.1 for x,y,w in self.stage['platforms']):
                p.grounded=False

    def _begin_attack(self, index=0):
        p=self.player
        p.flow_pose=''
        p.fall_edge_landing_left=0.
        self.practiced.add('attack')
        p.attack_landing_entry=C.LANDING_ATTACK_ENTRY if index==0 and p.grounded and p.landing_left>0 else 0.
        p.attack_from_run=index==0 and p.grounded and p.run_time>0 and not p.attack_landing_entry
        p.brake_origin=(p.x,p.run_time,p.facing) if p.attack_from_run else None
        p.brake_left=0.
        p.counter_left=p.run_time=0.
        p.combo_index=index
        p.attack_grounded=p.grounded
        p.action,p.action_time,p.attack_fired,p.attack_sounded='attack',0.,False,False
        p.attack_enhanced,p.insight=p.insight,False
        p.attack_counter,p.counter_ready=p.counter_ready,False
        p.attack_skill=''
        if p.attack_counter:self.effect('combat_label',p.x-p.facing*38,p.y+180,.35,text='육참골단')
        if p.attack_enhanced:self.effect('combat_label',p.x-p.facing*38,p.y+155,.35,text='간파')
        p.attack_queue=0.
        p.lunge_applied=0.

    def can_heal(self):
        p=self.player
        return (p.heals>0 and p.hp<C.MAX_HP and p.action=='idle' and p.grounded
                and not any(e.alive and e.state=='transition' for e in self.enemies))

    def _move_combatant(self, actor, dx):
        """Stop the inward part of a step at torso distance on the same elevation."""
        player=actor is self.player
        if not dx:return
        if player:
            opponents=self.living
        else:
            opponents=(self.player,) if actor.alive and actor.state!='arriving' else ()
        direction=1 if dx>0 else -1
        distance=abs(dx)
        for other in opponents:
            if (player and other.state=='arriving') or abs(actor.y-other.y)>=C.BODY_HEIGHT:continue
            ahead=(other.x-actor.x)*direction
            if ahead<=0:continue
            enemy=other if player else actor
            gap=C.BOSS_BODY_GAP if enemy.boss else C.BODY_GAP
            distance=min(distance,max(0.,ahead-gap))
        left,right=(actor.perch if not player and actor.perch else (40.,self.stage['width']-40))
        actor.x=max(left,min(right,actor.x+distance*direction))

    def _advance_recoil(self, actor, dt):
        old=actor.recoil_left
        if old<=0: return
        actor.recoil_left=max(0.,old-dt)
        fraction=(old/actor.recoil_time)**2-(actor.recoil_left/actor.recoil_time)**2
        self._move_combatant(actor,actor.recoil_distance*fraction)

    def _rain_blade(self,x,y,facing,damage,impact):
        self.effect('prism_rain',x,y,impact+.09,impact=impact)
        self.strikes.append(Strike(Rect(x-27,y,x+27,y+155),damage,impact,'prism',facing=facing))

    def _shade_slash(self,x,y,facing,damage,*,fusion=False,delay=.04):
        end=x+facing*155
        self.effect('prism_shade',x,y,.26+delay-.04,facing=facing,fusion=fusion)
        self.strikes.append(Strike(Rect(min(x,end),y,max(x,end),y+151),damage,delay,'prism',facing=facing))

    def _release_shade(self,mark,damage,*,fusion=False,delay=.04):
        x,y,facing=mark
        upgrade=self.player.prism_upgrade
        if upgrade=='advance':
            x=max(40.,min(self.stage['width']-40,x+facing*90))
        self._shade_slash(x,y,facing,damage,fusion=fusion,delay=delay)
        if upgrade=='cross':self._shade_slash(x,y,-facing,damage,fusion=fusion,delay=delay)

    def _prism_attack(self, damage, move=0):
        p=self.player
        if p.prism=='wave':
            large=bool(p.prism_marks)
            diving=large and not p.grounded and p.prism_fusion=='wave_dive'
            self.waves_in_flight.append(dict(x=p.x+p.facing*55,y=p.y+86,
                facing=p.facing,life=.95 if large and p.prism_upgrade=='long' else .62,
                returning=large and p.prism_upgrade=='return',large=large,
                damage=damage*(.85 if large else .55),hit=set(),
                fall_speed=520. if diving else 0.))
            if large and p.prism_upgrade=='split':
                for offset in (-45,65):
                    self.waves_in_flight.append(dict(x=p.x+p.facing*55,y=p.y+86+offset,
                        facing=p.facing,life=.48,large=False,damage=damage*.36,hit=set()))
            if large and p.prism_fusion=='wave_crosswind':
                self.waves_in_flight.append(dict(x=p.x-p.facing*55,y=p.y+86,facing=-p.facing,
                    life=.48,large=False,damage=damage*.55,hit=set(),fusion=True))
            if large and p.prism_fusion=='wave_rhythm':
                p.prism_marks.pop(0)
                return
        elif p.prism=='rain':
            count=1 if p.prism_fusion=='rain_hold' and p.grounded else len(p.prism_marks)
            for i,(mark_x,mark_y,mark_facing) in enumerate(p.prism_marks[:count]):
                spacing={'focus':0,'spread':102}.get(p.prism_upgrade,66)
                x,y,facing=p.x+p.facing*(90+i*spacing),p.y,p.facing
                if p.prism_upgrade=='trace':
                    x,y,facing=mark_x+mark_facing*52,mark_y,mark_facing
                impact=.15+i*.035
                self._rain_blade(x,y,facing,damage*.65,impact)
            del p.prism_marks[:count]
            return
        elif p.prism=='shades':
            relay=p.prism_fusion=='shade_relay'
            if relay and p.combo_index<2:return
            for mark in p.prism_marks:self._release_shade(mark,damage*.6)
            if relay:
                for mark in p.prism_marks:self._release_shade(mark,damage*.35,fusion=True,delay=.22)
            if p.prism_marks and p.prism_fusion=='shade_trail' and move==p.facing:
                self._shade_slash(p.x-p.facing*42,p.y,-p.facing,damage*.6,fusion=True)
        p.prism_marks.clear()

    def _place_seal(self):
        p=self.player
        floor=self._landing_surface(p.x,p.y,C.GROUND)
        radius=76. if p.prism_upgrade=='seal_wide' else C.SEAL_RADIUS
        height=226. if p.prism_upgrade=='seal_high' else C.SEAL_HEIGHT
        limit=2 if p.prism_upgrade=='seal_pair' else 1
        p.seals.append(Seal(p.x,floor,radius,height))
        del p.seals[:-limit]
        self.event('seal_placed',x=p.x,y=floor)

    def _advance_seals(self,dt):
        p=self.player
        for seal in p.seals[:]:
            if seal.fuse is not None:
                seal.fuse-=dt
                if seal.fuse<=0:self._burst_seal(seal,C.SEAL_DELAY_RADIUS,8.)
                continue
            seal.life-=dt
            if seal.life<=0:
                p.seals.remove(seal)
                continue
            gap=abs(p.x-seal.x)
            leap=p.prism_fusion=='seal_leap' and not p.grounded and p.vy>0 and p.y>=seal.y+35 and gap<80
            if not seal.armed and (gap>=C.SEAL_ARM_DISTANCE or leap):
                seal.armed=True
                self.event('seal_armed',x=seal.x)
            if not seal.armed:
                continue
            bounds=seal.bounds()
            if any(e.state!='transition' and e.y>=seal.y-12 and bounds.overlaps(e.bounds) for e in self.living):
                if p.prism_fusion=='seal_delay':
                    seal.fuse=C.SEAL_DELAY
                    self.event('seal_triggered',x=seal.x)
                else:self._burst_seal(seal)

    def _burst_seal(self,seal,extra=0.,bonus=0.):
        p=self.player
        p.seals.remove(seal)
        self.strikes.append(Strike(seal.bounds(extra),(C.SEAL_DAMAGE+bonus)*p.multiplier,kind='seal'))
        self.effect('seal_burst',seal.x,seal.y,.34,radius=seal.radius+extra,height=seal.height)
        self.event('seal_burst',x=seal.x,stage=self.stage_index+1)

    def _release_form(self,damage,finisher,reach):
        p=self.player
        if p.form=='rip_wave' and p.grounded:
            self.waves_in_flight.append(dict(x=p.x+p.facing*58,y=p.y+59,facing=p.facing,
                                             life=.42,speed=900.,large=False,damage=damage*.50,hit=set(),form=True))
        elif p.form=='fall_edge' and not p.grounded:
            target=min((enemy for enemy in self.living if enemy.state!='transition' and enemy.y<p.y
                        and 0<(enemy.x-p.x)*p.facing<=reach+(enemy.bounds.right-enemy.x)),
                       key=lambda enemy:abs(enemy.x-p.x),default=None)
            if target:
                x,ground=target.x,target.y
            else:
                x=p.x+p.facing*64
                ground=max([C.GROUND]+[top for left,top,width in self.stage['platforms'] if left<x<left+width and top<=p.y])
            p.vy=min(p.vy,-760.)
            radius=C.FALL_EDGE_RADIUS
            p.fall_edge_impact=Strike(Rect(x-radius,ground,x+radius,ground+151),
                                      damage*C.FALL_EDGE_DAMAGE,kind='fall_edge',facing=p.facing)
        elif not finisher:
            return
        p.form_ready=False
        self.event('form_released',form=p.form)

    def _advance_prism_waves(self, dt):
        for wave in self.waves_in_flight[:]:
            wave['life']-=dt
            speed=wave.get('speed',680.)
            x=wave['x']+wave['facing']*speed*dt
            if wave.get('returning') and wave['life']<=.35:
                x-=wave['facing']*2*speed*(.35-wave['life'])
                wave['facing']*=-1
                wave['returning']=False
                wave['hit'].clear()
            wave['x']=x
            y=wave['y']
            if wave.get('fall_speed'):
                previous_y=y
                y-=wave['fall_speed']*dt
                ground=max([C.GROUND]+[top for left,top,width in self.stage['platforms']
                                      if left<=x<=left+width and top<=previous_y])
                if y<=ground:
                    wave['life']=0
                    y=ground
                wave['y']=y
            radius=55 if wave['large'] else 30
            for e in self.living:
                if e.uid not in wave['hit'] and e.state!='transition' and Rect(x-12,y-radius,x+12,y+radius).overlaps(e.bounds):
                    wave['hit'].add(e.uid)
                    self._hit_enemy(e,wave['damage'],facing=wave['facing'],impact_kind='prism')
                    if not wave['large']:
                        wave['life']=0
                        break
            if wave['life']<=0:self.waves_in_flight.remove(wave)

    def _resolve_strike(self, strike):
        if self.state!='playing': return
        for enemy in self.enemies:
            if strike.target is not None and strike.target!=enemy.uid:continue
            if strike.kind=='stomp' and abs(enemy.y-strike.rect.bottom)>C.STOMP_HEIGHT:continue
            if enemy.alive and enemy.state!='transition' and strike.rect.overlaps(enemy.bounds):
                direction=strike.facing or self.player.facing
                if strike.kind=='seal':
                    direction=1 if enemy.x>=(strike.rect.left+strike.rect.right)*.5 else -1
                if (enemy.state=='guard' and strike.kind in ('normal','counter')
                        and direction==-enemy.facing and 'breaker' in self.player.augments):
                    enemy.pressure=0
                    enemy.state,enemy.timer,enemy.elapsed='stunned',C.BOSS_STUN if enemy.boss else C.BREAKER_STUN,0.
                    if self.attack_owner==enemy.uid:self.attack_owner=None
                    self.effect('stun',enemy.x,enemy.y+165,enemy.timer)
                    self.effect('combat_label',enemy.x,enemy.y+200,.48,text='파세')
                    self.event('guard_broken',enemy=enemy.uid)
                elif (enemy.state=='guard' and strike.kind in ('normal','counter')
                        and direction==-enemy.facing):
                    p=self.player
                    p.action,p.action_time='idle',0.
                    p.attack_lock=C.BOSS_PARRY_LOCK
                    p.attack_queue=0.
                    if enemy.duel=='riposte' or enemy.gatekeeper:
                        if enemy.gatekeeper:enemy.pattern='riposte'
                        self._windup(enemy)
                    else:
                        enemy.pattern='riposte'
                        enemy.combo_index=0
                        p.recoil_left=p.recoil_time=C.PLAYER_RECOIL_TIME
                        p.recoil_distance=enemy.facing*16.
                        self._windup(enemy)
                    self.hit_stop=max(self.hit_stop,.055)
                    self._add_player_posture(C.PLAYER_POSTURE_BOUNCE)
                    self.effect('parry',(enemy.x+p.x)/2,enemy.y+96,.24,facing=enemy.facing)
                    self.effect('combat_label',p.x,p.y+180,.48,text='받아쳐짐')
                    self.event('boss_parry' if enemy.boss else 'sword_parry',enemy=enemy.uid)
                    return
                edge=enemy.bounds.left if direction>0 else enemy.bounds.right
                contact_x=max(strike.rect.left,min(strike.rect.right,edge))
                lesson_riposte=enemy.duel=='lesson' and enemy.state=='stunned' and strike.kind=='normal'
                impact_kind='counter' if lesson_riposte else strike.kind
                damage=enemy.hp if lesson_riposte else strike.damage
                # Openings: a parried enemy, a stunned one, or one recovering from its own attack.
                opened=lesson_riposte or enemy.state=='stunned' or (enemy.state=='recovery' and enemy.attack_recovery)
                reprisal=False
                if (enemy.riposte_open and enemy.state in ('active','recovery','stunned')
                        and strike.kind in ('normal','counter')):
                    enemy.riposte_open=False
                    opened=True
                    if strike.kind=='normal' and not strike.enhanced:
                        damage*=C.OPENING_DAMAGE
                        impact_kind='counter'
                    if 'reprisal' in self.player.augments:
                        damage*=C.REPRISAL_DAMAGE
                        reprisal=True
                if (enemy.boss or enemy.gatekeeper) and not opened and strike.kind in ('normal','counter','echo'):
                    damage*=C.ARMORED_DAMAGE
                executed=enemy.broken and strike.kind in ('normal','counter')
                if executed:
                    enemy.broken=False
                    kind='boss' if enemy.boss else 'gatekeeper' if enemy.gatekeeper else None
                    damage=max(damage,C.EXECUTE_DAMAGE[kind]) if kind else enemy.hp
                    impact_kind='counter'
                self._hit_enemy(enemy,damage,combo_index=strike.combo_index,
                                facing=direction,impact_kind=impact_kind,contact_x=contact_x)
                if executed:
                    p=self.player
                    p.ki=min(C.KI_MAX,p.ki+C.KI_EXECUTE+(C.TAG_EXECUTE_KI if p.tag_bonus('기세') else 0))
                    if p.style=='blood':p.hp=min(C.MAX_HP,p.hp+C.BLOOD_EXECUTE_HEAL)
                    self.hit_stop=max(self.hit_stop,C.EXECUTE_HIT_STOP)
                    self.shake=max(self.shake,6.)
                    self.kick=(direction or p.facing,C.EXECUTE_KICK_TIME)
                    self.effect('combat_label',enemy.x,enemy.y+215,.6,text='일섬')
                    self.event('execute',enemy=enemy.uid)
                    if enemy.alive and enemy.state=='stunned':
                        enemy.state,enemy.timer,enemy.elapsed,enemy.attack_recovery='recovery',.45,0.,False
                elif strike.kind in ('normal','counter','echo') and enemy.alive:
                    gain=C.POSTURE_HIT*C.ATTACKS[strike.combo_index]['damage']
                    if opened:gain+=C.POSTURE_OPENING
                    if strike.skill:gain+=C.SKILL_POSTURE
                    if strike.kind=='echo':gain*=.5
                    attacker=self.player
                    if attacker.style=='chain':gain*=C.CHAIN_POSTURE
                    if 'crush' in attacker.augments:gain*=C.CRUSH_POSTURE
                    if enemy.bleed_left>0 and attacker.tag_bonus('잔혈'):gain*=C.TAG_BLEED_POSTURE
                    self._add_posture(enemy,gain)
                if reprisal and not enemy.alive:
                    p=self.player
                    p.hp=min(C.MAX_HP,p.hp+C.REPRISAL_HEAL)
                    self.effect('combat_label',p.x,p.y+180,.48,text=f'역습 +{round(C.REPRISAL_HEAL)}')
                if strike.kind=='normal' and enemy.alive:
                    if opened:enemy.pressure=0
                    else:self._press_enemy(enemy,direction)
                if (self.practice_drill and strike.kind=='normal' and enemy.uid==self.practice_counter_target
                        and self.time<=self.practice_counter_until):
                    self.practice_counter_target=None
                    self.practice_ripostes+=1
                    self.practice_feedback='반격 적중'
                if (enemy.alive and enemy.duel=='riposte' and not enemy.guard_used
                        and enemy.state in ('approach','windup','recovery')
                        and self.attack_owner in (None,enemy.uid) and strike.kind=='normal'):
                    enemy.guard_used=True
                    enemy.facing=-direction
                    enemy.state,enemy.timer,enemy.elapsed='guard',.68,0.
                    self.attack_owner=enemy.uid
                    self.event('sword_guard',enemy=enemy.uid)
                if strike.kind in ('normal','echo','counter'):
                    p=self.player
                    p.stacks=min(C.CHAIN_CAP,p.stacks+1)
                    p.since_hit=p.decay_fraction=0.
                    if 'bleed' in p.augments and enemy.alive: enemy.bleed_left=C.BLEED_TIME
        if strike.kind=='echo':
            facing=strike.facing or self.player.facing
            origin=strike.rect.left if facing>0 else strike.rect.right
            self.effect('slash',origin+facing*43,strike.rect.bottom+77,.23,
                        facing=facing,reach=strike.rect.right-strike.rect.left,echo=True,combo=strike.combo_index)

    def _add_posture(self, enemy, gain):
        """Fill the enemy's posture; when it is full the enemy breaks and the next strike executes."""
        # A parry stun (moon) still lets the counter build posture; only an existing break blocks more.
        if (not enemy.alive or enemy.broken or enemy.state in ('transition','dead')
                or enemy.duel=='lesson' or self.practice_drill):
            return
        enemy.posture_idle=0.
        enemy.posture=min(enemy.posture_cap,enemy.posture+gain)
        if enemy.posture<enemy.posture_cap:return
        enemy.posture=0.
        enemy.broken=True
        enemy.pressure=0
        enemy.riposte_open=False
        enemy.state,enemy.timer,enemy.elapsed='stunned',C.BOSS_BREAK_TIME if enemy.boss else C.BREAK_TIME,0.
        if self.attack_owner==enemy.uid:self.attack_owner=None
        self.effects=[e for e in self.effects if not (e['kind']=='enemy_slash' and e.get('enemy')==enemy.uid)]
        self.hit_stop=max(self.hit_stop,.10)
        self.effect('stun',enemy.x,enemy.y+165,enemy.timer)
        self.effect('combat_label',enemy.x,enemy.y+215,.6,text='붕괴')
        self.event('posture_break',enemy=enemy.uid)
        if self.player.style=='chain':
            for other in self.living:
                if other is not enemy and abs(other.x-enemy.x)<=C.CHAIN_SPREAD_RANGE:
                    self.effect('combat_label',other.x,other.y+200,.45,text='연쇄')
                    self._add_posture(other,C.CHAIN_SPREAD)

    def _use_skill(self, c):
        p=self.player
        skill=p.skill
        cost=C.SKILLS[skill]
        missing=max(0,cost-p.ki)
        p.ki-=cost-missing
        if missing:
            p.hp-=missing*C.BLOOD_KI_HP
            self.effect('combat_label',p.x,p.y+205,.45,text=f'혈검 -{round(missing*C.BLOOD_KI_HP)}')
        if c.move:p.facing=1 if c.move>0 else -1
        name=C.SKILL_NAMES[skill]
        if skill=='skill_mirror':
            p.mirror_left=C.MIRROR_TIME
        elif skill=='skill_wake':
            p.wake_charges=C.WAKE_CHARGES
        else:
            self._begin_attack(2)
            p.attack_skill=skill
        self.effect('combat_label',p.x-p.facing*38,p.y+180,.4,text=name)
        self.event('skill',skill=skill)

    def _add_player_posture(self, gain):
        p=self.player
        if self.state!='playing' or p.hp<=0 or p.action=='death':return
        p.posture_idle=0.
        p.posture=min(p.posture_max,p.posture+gain)
        if p.posture<p.posture_max:return
        p.posture=0.
        p.action,p.action_time,p.parry_ready='hurt',0.,False
        p.break_time=C.PLAYER_BREAK_TIME
        p.attack_queue=0.
        self.effect('combat_label',p.x,p.y+180,.6,text='휘청')
        self.event('player_posture_break')

    def _press_enemy(self, enemy, direction):
        """Count a hit that found no opening; enough in a row and the enemy guards."""
        limit=C.GUARD_AFTER_HITS.get(enemy.kind)
        if (not limit or enemy.gatekeeper or enemy.perch or self.practice_drill
                or enemy.duel in ('lesson','trial_spear','brace_sweep','riposte')):
            return
        enemy.pressure+=1
        if (enemy.pressure<limit or enemy.state not in ('approach','recovery')
                or self.attack_owner not in (None,enemy.uid) or self.state!='playing'):
            return
        enemy.pressure=0
        enemy.facing=-direction
        enemy.attack_recovery=False
        enemy.state,enemy.timer,enemy.elapsed='guard',C.PRESSURE_GUARD_TIME,0.
        self.attack_owner=enemy.uid
        if 'pressure_guard' not in self.practiced:
            self.practiced.add('pressure_guard')
            self.notice('연달아 베면 적이 받아치기 자세를 잡는다 · 패링으로 틈을 만들어라',2.6)
        self.event('pressure_guard',enemy=enemy.uid)
        self.event('boss_guard' if enemy.boss else 'sword_guard',enemy=enemy.uid)

    def _hit_enemy(self, enemy, damage, bleed=False, *, combo_index=0, facing=None, impact_kind='normal', contact_x=None):
        if not enemy.alive or enemy.state=='transition': return
        direction=facing or self.player.facing
        braced=not bleed and enemy.trial_braced and direction==-enemy.facing
        if braced:
            damage*=.25
            opening_reach=C.SWEEP_REACH if enemy.duel=='brace_sweep' else enemy.reach
            if (enemy.state=='approach' and self.attack_owner is None
                    and abs(enemy.x-self.player.x)<opening_reach+24):
                enemy.pattern='sweep' if enemy.duel=='brace_sweep' else 'thrust'
                self._windup(enemy)
        enemy.hp=max(0.,enemy.hp-damage)
        if not bleed:
            if enemy.kind=='sword' and impact_kind in ('normal','counter','echo'):
                enemy.deflect_left=0.
                enemy.deflect_context.clear()
            impact=C.IMPACTS[combo_index]
            factor=C.ECHO_IMPACT_SCALE if impact_kind=='echo' else .45 if impact_kind=='bleed_release' else 1.
            if braced:
                factor*=.45
            else:
                enemy.hurt=enemy.hurt_duration=impact['hurt']*factor
                enemy.hit_flash=C.HIT_FLASH
                enemy.recoil_time=enemy.recoil_left=impact['recoil']
                enemy.recoil_distance=direction*impact['push']*factor*(C.BOSS_PUSH_SCALE if enemy.boss else 1.)
            self.hit_stop=max(self.hit_stop,impact['stop']*factor)
            self.shake=max(self.shake,impact['shake']*factor)
            enemy.hit_serial+=1
            self.effect('number',enemy.x+(enemy.hit_serial%3-1)*15,enemy.y+120+(enemy.hit_serial%2)*17,.52,
                        text=f'방어 · {round(damage)}' if braced else str(round(damage)),
                        bleed=False,finisher=combo_index==2,braced=braced)
            self.effect('brace' if braced else 'hit',enemy.x if contact_x is None else contact_x,enemy.y+80,
                        .18 if braced else .26,
                        finisher=combo_index==2,combo=combo_index,facing=facing or self.player.facing)
            self.event('enemy_hit',enemy=enemy.uid,damage=round(damage,2),combo=combo_index+1,
                       impact=impact_kind,braced=braced)
        if enemy.hp<=0:
            enemy.state,enemy.elapsed,enemy.bleed_left='dead',0.,0.
            enemy.hit_flash=0.
            self.player.kills+=1
            if self.attack_owner==enemy.uid: self.attack_owner=None
            self.event('enemy_defeated',enemy=enemy.uid,boss=enemy.boss)
        elif enemy.boss and enemy.hp<=enemy.max_hp*C.BOSS_PHASE_THRESHOLD and not enemy.transitioned:
            enemy.transitioned=True
            enemy.phase=2
            enemy.pattern_count=0
            enemy.state,enemy.timer,enemy.elapsed='transition',C.BOSS_TRANSITION,0.
            enemy.posture,enemy.broken=0.,False
            enemy.bleed_left=0.
            enemy.recoil_left=0.
            self.strikes=[]
            self.attack_owner=None
            self.player.action,self.player.action_time='idle',0.
            self.player.parry_ready=False
            self.event('boss_phase',phase=2)

    def _hurt_player(self, damage, *, ignore_invulnerability=False, direction=0, enemy=None, reason='unblocked'):
        p=self.player
        if self.state!='playing' or (p.invulnerable>0 and not ignore_invulnerability): return False
        if self.practice_drill and enemy:
            self.practice_hit_at=self.time
            self.practice_chain_target=None
            self.practice_counter_target=None
            if reason=='behind':self.practice_feedback='방향 · 적을 바라보고 패링'
            elif (self.practice_guard_at is not None and
                  C.PARRY_WINDOW<=self.time-self.practice_guard_at<=enemy.windup_total+.10):
                self.practice_feedback='빠름 · 적 무기가 움직일 때까지 기다린다'
            else:self.practice_feedback='피격 · 충돌 직전에 우클릭'
            self.practice_guard_at=None
        p.attack_queue=0.
        self.last_hit={'enemy_kind':enemy.kind if enemy else None,'attack':enemy.current_attack if enemy else None,
                       'reason':reason if enemy else 'unknown','stage':self.stage_index+1}
        if p.unyielding_left>0:
            p.hp=max(1.,p.hp-damage)
        elif damage>=p.hp:
            if 'unyielding' in p.augments and not p.unyielding_used:
                p.hp=1.
                p.unyielding_used=True
                p.unyielding_left=C.UNYIELDING_TIME
                self.notice('불굴 · 3초 동안 버틴다')
                self.event('unyielding_used')
            elif 'revive' in p.augments and not p.revive_used:
                p.hp=C.MAX_HP
                p.revive_used=True
                self.notice('회생 · 치명상 무효, 전체 회복')
                self.event('revive_used')
            else:
                p.hp=0.
                p.action,p.action_time,p.parry_ready='death',0.,False
                self.state='dead'
                p.counter_ready=p.form_ready=False
                p.recoil_time=p.recoil_left=.18
                p.recoil_distance=(direction or -p.facing)*18.
                if not p.grounded:p.vy=min(p.vy,-180.)
                p.fall_edge_impact=None
                p.seals.clear()
                self.strikes=[]
                self.attack_owner=None
                if enemy and enemy.state=='active':
                    enemy.state,enemy.elapsed='recovery',0.
                    enemy.timer=C.BOSS_RECOVERY if enemy.boss else C.ENEMY_RECOVERY
                    enemy.attack_recovery=True
                self.hit_stop=max(self.hit_stop,C.DEATH_HIT_STOP)
                self.shake=max(self.shake,4.)
                self.effect('hurt',p.x,p.y+70,.25,facing=direction or -p.facing)
                self.event('player_died',stage=self.stage_index+1,hit=self.last_hit.copy())
                return True
        else: p.hp-=damage
        p.invulnerable=C.INVULNERABILITY
        p.recoil_time=p.recoil_left=C.PLAYER_RECOIL_TIME
        p.recoil_distance=(direction or -p.facing)*C.PLAYER_HIT_PUSH
        self.hit_stop=max(self.hit_stop,.045)
        self.shake=max(self.shake,3.)
        if p.action=='heal':
            self.effect('heal_interrupted',p.x,p.y,1.1)
        p.action,p.action_time,p.parry_ready='hurt',0.,False
        p.run_time=0.
        self._add_player_posture(damage*C.PLAYER_POSTURE_HURT)
        self.effect('hurt',p.x,p.y+70,.25,facing=direction or -p.facing)
        self.event('player_hit',damage=damage,hp=round(p.hp,2),hit=self.last_hit.copy())
        return True

    def _push_parry_area(self, attacker):
        p=self.player
        for target in self.living:
            dx=target.x-p.x
            distance=math.hypot(dx,target.y-p.y)
            if target is not attacker and distance>C.PARRY_PUSH_RADIUS:
                continue
            strength=1.-.5*min(distance/C.PARRY_PUSH_RADIUS,1.)
            push=C.PARRY_PUSH*strength*(C.BOSS_PUSH_SCALE if target.boss else 1.)
            direction=(1 if dx>0 else -1) if dx else p.facing
            target.recoil_time=target.recoil_left=C.PARRY_PUSH_TIME
            target.recoil_distance=direction*push
            target.parry_push_delay=.10

    def _enemy_strike(self, enemy):
        p=self.player
        if not enemy.attack_reaches(p): return
        damage=7. if enemy.duel=='lesson' else C.ENEMIES[enemy.kind]['damage']
        if enemy.pattern=='riposte' and not enemy.gatekeeper:damage*=C.RIPOSTE_DAMAGE
        facing_enemy=(enemy.x-p.x)*p.facing>=-18
        if p.parry_ready and p.action=='parry' and p.action_time<=C.PARRY_WINDOW and facing_enemy:
            perfect=p.action_time<=p.perfect_window or p.mirror_left>0
            first=not p.parry_rewarded
            new_target=enemy.uid not in p.parried_targets
            p.parry_rewarded=True
            p.parried_targets.add(enemy.uid)
            counter='counter' in p.augments
            falling=enemy.pattern=='drop'
            if first:
                p.parry_feedback=.22
                p.parry_perfect=perfect
                p.parries+=1
                self.practiced.add('parry')
                if self.practice_drill:
                    self.practice_guard_at=None
                    stuns=p.style=='moon' and (not enemy.boss or enemy.parry_count+1>=C.BOSS_PARRIES)
                    if enemy.combo_index<enemy.followups and not stuns:
                        self.practice_chain_target=enemy.uid
                        self.practice_counter_target=None
                        self.practice_feedback='연계 남음 · 다음 공격을 읽어라'
                    else:
                        self._practice_opening(enemy,'패링 성공 · 지금 좌클릭')
                p.form_ready=bool(p.form)
                p.vault_ready='vault' in p.augments
                p.stomp_ready='stomp' in p.augments
                if p.augments.intersection(('flow','echo','backcut')):
                    bottom=C.GROUND_SLASH_BOTTOM if p.grounded else C.AIR_SLASH_BOTTOM
                    p.opening_mark=(p.x,p.y,p.facing,enemy.uid,bottom)
            contact=dict(origin=(p.x,p.y),facing=p.facing,pose_time=p.action_time,pose_feedback=p.parry_feedback,
                         grounded=p.grounded)
            # Ground contacts belong below the hat; airborne guards still project
            # this hint onto their actual blade rather than inventing a fixed point.
            contact_height=55 if enemy.current_attack=='sweep' and enemy.gatekeeper else 100
            if enemy.duel=='floodguard' and enemy.current_attack=='thrust':contact_height=138
            hint=(enemy.aim_x,p.y+103) if falling else (p.x+p.facing*54,min(p.y+120,enemy.y+contact_height))
            self.effect('parry',*hint,.28,counter=counter,perfect=perfect,**contact)
            if not counter and new_target and not falling:
                enemy.deflect_left=.22
                enemy.deflect_context=dict(**contact,hint=hint)
                enemy.riposte_open=perfect or enemy.duel in ('trial_spear','brace_sweep')
            if perfect:
                self.hit_stop=max(self.hit_stop,C.PARRY_HIT_STOP)
                self.slow_left=max(self.slow_left,C.PARRY_SLOW_TIME)
                self.shake=max(self.shake,5.)
            else:
                self.hit_stop=max(self.hit_stop,.075)
                self.shake=max(self.shake,3.)
            if first:
                p.ki=min(C.KI_MAX,p.ki+(C.KI_PERFECT if perfect else C.KI_LATE))
                # no '정확'/'막기' word: the clash, hit stop and spark already say how the parry landed
                self.event('parry',enemy=enemy.uid,perfect=perfect)
                if not perfect:self._add_player_posture(C.PLAYER_POSTURE_LATE*(.5 if 'steady' in p.augments else 1.))
            # Damage remains the cost of storing a counter; death wins over rewards.
            if counter:
                action_time=p.action_time
                self._hurt_player(damage,ignore_invulnerability=True,direction=enemy.facing,enemy=enemy,reason='counter_cost')
                if self.state=='dead': return
                p.action,p.action_time,p.parry_ready='parry',action_time,True
                p.recoil_left=0.
                p.counter_ready=True
            if first:
                if p.prism=='seal':
                    self._place_seal()
                elif p.prism:
                    mark=(p.x,p.y,p.facing)
                    cap=4 if p.prism_upgrade=='four' else 3
                    if p.prism_fusion=='wave_rhythm':
                        p.prism_marks=[mark,mark]
                    else:
                        if p.prism_fusion=='shade_watch' and len(p.prism_marks)==cap:
                            self._release_shade(p.prism_marks.pop(0),C.BASE_DAMAGE*p.multiplier*.6,fusion=True)
                        p.prism_marks.append(mark)
                        p.prism_marks=p.prism_marks[-cap:]
                if falling:
                    enemy.state,enemy.timer,enemy.elapsed='recovery',C.ENEMY_RECOVERY,0.
                    if not counter:
                        self.effect('roof_reflect',*hint,.25,to=(enemy.x,enemy.y+80),**contact)
                        self.strikes.append(Strike(enemy.bounds,C.DROP_REFLECT_DAMAGE,.16,'prism',
                                                   facing=p.facing,target=enemy.uid))
                else:self._push_parry_area(enemy)
            if not counter:
                self.effects=[e for e in self.effects if not (e['kind']=='enemy_slash' and e.get('enemy')==enemy.uid)]
            if p.style=='moon' and first:
                p.hp=min(C.MAX_HP,p.hp+C.MOON_HEAL)
            if new_target and not falling:
                self._add_posture(enemy,C.POSTURE_PERFECT*(C.MOON_POSTURE if p.style=='moon' else 1.) if perfect else C.POSTURE_LATE)
            if (p.style=='moon' or enemy.duel=='lesson') and new_target and not falling and not enemy.broken:
                enemy.parry_count+=1
                if not enemy.boss or enemy.parry_count>=C.BOSS_PARRIES:
                    enemy.parry_count=0
                    enemy.state,enemy.timer,enemy.elapsed='stunned',C.BOSS_STUN if enemy.boss else .65 if enemy.duel=='lesson' else C.NORMAL_STUN,0.
                    if self.attack_owner==enemy.uid: self.attack_owner=None
                    self.effect('stun',enemy.x,enemy.y+165,enemy.timer)
                    self.event('enemy_stunned',enemy=enemy.uid)
            if 'insight' in p.augments and first: p.insight=True
            if 'bleed' in p.augments and new_target and enemy.bleed_left>0:
                remaining=enemy.bleed_left*C.BLEED_DPS
                enemy.bleed_left=0.
                self._hit_enemy(enemy,remaining,impact_kind='bleed_release')
                self.effect('number',enemy.x,enemy.y+175,.65,text=f'출혈 {round(remaining)}',bleed=True)
        else:
            reason='unblocked'
            if not facing_enemy:reason='behind'
            elif p.action=='parry' and p.action_time>C.PARRY_WINDOW:reason='window_ended'
            elif p.action=='parry' and not p.parry_ready:reason='spent'
            elif enemy.pattern=='riposte' and not enemy.gatekeeper:reason='riposte'
            self._hurt_player(damage,direction=enemy.facing,enemy=enemy,reason=reason)

    def _windup(self, enemy, followup=False):
        # A new committed attack must show its own preparation, never old recoil.
        enemy.deflect_left=0.
        enemy.deflect_context={}
        enemy.riposte_open=False
        enemy.pressure=0
        enemy.state,enemy.elapsed,enemy.strike_spent='windup',0.,False
        enemy.facing=1 if self.player.x>enemy.x else -1
        if enemy.pattern=='drop':
            p=self.player
            enemy.aim_x=p.x
            enemy.aim_y=max([C.GROUND]+[top for left,top,width in self.stage['platforms']
                                        if left-15<p.x<left+width+15 and top<=p.y])
            roof=max([enemy.aim_y]+[
                top for index,(left,top,width) in enumerate(self.stage['platforms'])
                if index in self.stage.get('cover_platforms',()) and left<=p.x<=left+width and p.y<top<enemy.y])
            enemy.drop_blocked=roof>enemy.aim_y
            enemy.aim_y=roof
        enemy.timer=C.BOSS_FOLLOWUP_WINDUP if enemy.boss and followup else C.ENEMIES[enemy.kind]['windup']
        if enemy.boss and enemy.phase==2: enemy.timer*=C.BOSS_PHASE2_WINDUP
        if enemy.returning_thrust:
            enemy.timer=C.BOSS_RETURN_WINDUP
            enemy.walk_time=0.
        if enemy.boss and enemy.pattern=='riposte':enemy.timer=C.BOSS_RIPOSTE_WINDUP
        if enemy.duel=='sentinel':
            enemy.timer=.56 if followup else .60 if enemy.pattern=='riposte' else .72
            if followup and enemy.current_attack=='sweep':
                enemy.timer=.48
        elif enemy.duel=='floodguard':
            enemy.timer=.48 if followup else .56 if enemy.pattern=='riposte' else .74
        elif enemy.duel:enemy.timer=.76
        enemy.windup_total=enemy.timer
        self.attack_owner=enemy.uid
        self.event('enemy_windup',enemy=enemy.uid,pattern=enemy.pattern)

    def _update_enemy(self, enemy, dt):
        was_moving,previous_facing=enemy.moving,enemy.facing
        if not was_moving or enemy.state!='approach':
            enemy.walk_start=0.
        if enemy.state!='approach':
            enemy.walk_settle=0.
        elif enemy.moving:
            enemy.walk_settle=C.ENEMY_WALK_SETTLE
        else:
            enemy.walk_settle=max(0.,enemy.walk_settle-dt)
        enemy.moving=False
        enemy.deflect_left=max(0.,enemy.deflect_left-dt)
        enemy.elapsed+=dt
        enemy.hurt=max(0.,enemy.hurt-dt)
        if enemy.state!='stunned':
            enemy.posture_idle+=dt
            if enemy.posture_idle>C.POSTURE_DELAY:enemy.posture=max(0.,enemy.posture-C.POSTURE_DECAY*dt)
        # On a deflection let contact register before the blade drives the target back.
        delay=min(dt,enemy.parry_push_delay)
        enemy.parry_push_delay-=delay
        self._advance_recoil(enemy,dt-delay)
        if enemy.perch:enemy.x=max(enemy.perch[0],min(enemy.perch[1],enemy.x))
        if not enemy.alive: return
        if enemy.state=='arriving':
            enemy.timer-=dt
            if enemy.timer<=0:enemy.state='approach'
            return
        if enemy.bleed_left>0 and enemy.state!='transition':
            duration=min(dt,enemy.bleed_left)
            enemy.bleed_left-=duration
            self._hit_enemy(enemy,C.BLEED_DPS*duration,bleed=True)
            if not enemy.alive: return
        if enemy.state=='transition':
            enemy.attack_recovery=False
            enemy.timer-=dt
            if enemy.timer<=0: enemy.state,enemy.timer='recovery',C.BOSS_PHASE_RECOVERY
            return
        if enemy.state=='stunned':
            enemy.timer-=dt
            if enemy.timer<=0:
                enemy.state='approach'
                enemy.broken=False
            return
        if enemy.hurt>0 and not enemy.boss and enemy.state in ('approach','recovery'): return
        if enemy.state=='guard':
            enemy.timer-=dt
            if enemy.timer<=0:enemy.state,enemy.timer,enemy.elapsed='recovery',.30,0.
            return
        if enemy.state=='windup':
            previous_timer=enemy.timer
            enemy.timer-=dt
            if enemy.returning_thrust and previous_timer>C.BOSS_RETURN_BRACE:
                retreat_time=min(dt,previous_timer-C.BOSS_RETURN_BRACE)
                previous_x=enemy.x
                self._move_combatant(enemy,-enemy.facing*C.BOSS_RETURN_RETREAT_SPEED*retreat_time)
                enemy.moving=enemy.x!=previous_x
                enemy.walk_time+=(enemy.x-previous_x)*enemy.facing/C.ENEMIES[enemy.kind]['speed']
            attack=enemy.current_attack
            cue='return_thrust' if enemy.returning_thrust else attack
            warning=C.ATTACK_WARNINGS.get(cue)
            if warning is None and (enemy.x-self.player.x)*self.player.facing<-24 and enemy.attack_bounds.overlaps(self.player.bounds):
                cue='rear'
                warning=C.ATTACK_WARNINGS[cue]
            if warning and enemy.timer<=warning[0]<previous_timer:
                self.event('enemy_warning',enemy=enemy.uid,pattern=cue,x=enemy.x)
            if enemy.timer<=0:
                if enemy.trial_braced:enemy.pattern_count+=1
                enemy.state,enemy.timer,enemy.elapsed='active',C.ENEMY_ACTIVE,0.
                self.event('enemy_release',enemy=enemy.uid,attack=enemy.current_attack,x=enemy.x)
                if attack=='drop' and enemy.drop_blocked:
                    self.effect('land',enemy.aim_x,enemy.aim_y,.22,power=.8)
                    self.event('roof_blocked',enemy=enemy.uid,x=enemy.aim_x)
                if enemy.pattern!='drop':
                    low_cut=enemy.gatekeeper and attack=='sweep'
                    height=33 if low_cut else 54 if attack=='sweep' else 103 if enemy.rising_cut else 85
                    if enemy.duel=='floodguard' and attack=='thrust':height=105
                    offset=57 if low_cut else 40
                    self.effect('enemy_slash',enemy.x+enemy.facing*offset,enemy.y+height,.32,
                                facing=enemy.facing,thrust=attack=='thrust',rising=enemy.rising_cut,
                                low_cut=low_cut,enemy=enemy.uid,art=enemy_attack_sprite(enemy),
                                attack=attack,art_origin=(enemy.x,enemy.y))
        if enemy.state=='active':
            rushing=enemy.pattern in ('rush','rush_sweep') and enemy.combo_index==0
            if enemy.current_attack=='thrust' or rushing:
                speed=C.BOSS_RUSH_SPEED if rushing else C.ENEMIES[enemy.kind]['thrust_speed']
                if enemy.returning_thrust:speed=C.BOSS_RETURN_DASH_SPEED
                if enemy.duel=='floodguard':speed=C.FLOODGUARD_THRUST_SPEED
                self._move_combatant(enemy,enemy.facing*speed*dt)
            if not enemy.strike_spent and enemy.attack_reaches(self.player):
                enemy.strike_spent=True
                self._enemy_strike(enemy)
                if enemy.state!='active' or self.state!='playing': return
            enemy.timer-=dt
            if enemy.timer<=0:
                if enemy.combo_index<enemy.followups:
                    enemy.combo_index+=1
                    self._windup(enemy,True)
                else:
                    enemy.state,enemy.timer,enemy.elapsed='recovery',C.BOSS_RECOVERY if enemy.boss else C.ENEMY_RECOVERY,0.
                    enemy.attack_recovery=True
                    if self.practice_drill and self.practice_chain_target==enemy.uid:
                        cue='지금 좌클릭' if self.player.grounded else '내려오며 좌클릭'
                        self._practice_opening(enemy,f'연계를 피했다 · {cue}')
            return
        if enemy.state=='recovery':
            enemy.timer-=dt
            if not enemy.boss and enemy.elapsed>=C.GROUP_HANDOFF and self.attack_owner==enemy.uid:
                self.attack_owner=None
            if enemy.timer<=0:
                enemy.state='approach'
                if self.attack_owner==enemy.uid: self.attack_owner=None
            return
        if enemy.state!='approach': return
        p=self.player
        below=enemy.perch and p.y<enemy.y-96
        visible=self.camera+30<enemy.x<self.camera+C.WIDTH-30
        if below and enemy.duel=='drop_spear' and visible and abs(p.x-enemy.x)<C.DROP_RANGE and self.attack_owner is None:
            enemy.pattern='drop'
            self._windup(enemy)
            return
        if enemy.perch and p.bounds.top<=enemy.y+30:
            return
        delta=p.x-enemy.x
        enemy.facing=1 if delta>0 else -1
        distance=abs(delta)
        stop=C.ENEMIES[enemy.kind]['stop']
        waiting=sum(1 for e in self.enemies if e is not enemy and e.alive and
                    (e.x-p.x)*(enemy.x-p.x)>0 and abs(e.x-p.x)<distance)
        approach_stop=stop+waiting*C.WAITING_DISTANCE
        previous_x=enemy.x
        if distance>approach_stop:
            self._move_combatant(enemy,enemy.facing*C.ENEMIES[enemy.kind]['speed']*dt)
        elif distance<(C.BOSS_BODY_GAP if enemy.boss else C.BODY_GAP):
            self._move_combatant(enemy,-enemy.facing*60*dt)
        if enemy.perch:enemy.x=max(enemy.perch[0],min(enemy.perch[1],enemy.x))
        enemy.moving=abs(enemy.x-previous_x)>1e-6
        if enemy.moving:
            travel=(enemy.x-previous_x)*enemy.facing
            direction=1 if travel>0 else -1
            if direction!=enemy.walk_direction or previous_facing!=enemy.facing:
                enemy.walk_start=0.
            enemy.walk_direction=direction
            enemy.walk_start=min(C.ENEMY_WALK_START,enemy.walk_start+dt)
            enemy.walk_time+=travel/C.ENEMIES[enemy.kind]['speed']
        else:
            enemy.walk_start=0.
        if self.attack_owner is None and visible and distance<stop+20 and p.y<enemy.y+110:
            if enemy.boss:
                patterns=(self.stage.get('boss_patterns',C.GAUNTLET_BOSS_PATTERNS) if self.gauntlet_round is not None else
                          C.DOJO_PATTERNS[self.route] if self.route in C.DOJO_PATTERNS else
                          self.stage.get('boss_patterns',C.BOSS_PATTERNS))[enemy.phase]
                enemy.pattern=patterns[enemy.pattern_count%len(patterns)]
                enemy.pattern_count+=1
            elif enemy.duel=='sentinel':
                patterns=self.stage.get('sentinel_patterns',C.SENTINEL_PATTERNS.get(self.route,C.SENTINEL_PATTERNS['lower']))
                enemy.pattern=patterns[enemy.pattern_count%len(patterns)]
                enemy.pattern_count+=1
            elif enemy.duel=='floodguard':
                enemy.pattern=C.FLOODGUARD_PATTERNS[enemy.pattern_count%len(C.FLOODGUARD_PATTERNS)]
                enemy.pattern_count+=1
            elif enemy.duel in ('sweep_spear','brace_sweep'):
                enemy.pattern='thrust' if enemy.pattern=='sweep' else 'sweep'
            else: enemy.pattern='thrust' if enemy.kind=='spear' else 'slash'
            enemy.combo_index=0
            if enemy.pattern=='guard':
                enemy.attack_recovery=False
                enemy.state,enemy.timer,enemy.elapsed='guard',C.BOSS_GUARD_TIME,0.
                self.attack_owner=enemy.uid
                self.event('boss_guard' if enemy.boss else 'sword_guard',enemy=enemy.uid)
            else:self._windup(enemy)

    def _check_progress(self, dt):
        if self.living:
            self.clear_wait=0.
            return
        self.clear_wait+=dt
        if self.clear_wait<C.CLEAR_WAIT: return
        if self.practice_drill:
            self._repeat_practice()
            return
        if self.wave_index+1<len(self.stage['waves']):
            if self.player.x<self.next_encounter['trigger']:return
            self.clear_wait=0.
            self.wave_index+=1
            self._spawn_wave()
            return
        self.clear_wait=0.
        if self.gauntlet_round is not None:
            self.event('stage_cleared',stage=self.stage_index+1)
            if self.gauntlet_round==len(C.GAUNTLET_COURSES[self.mode])-1:
                self.state='clear'
                self.event('run_cleared')
            else:
                self.gauntlet_round+=1
                self._enter_stage(C.GAUNTLET_STAGE_INDICES[self.gauntlet_round])
            return
        self.player.heals=1
        self.strikes=[]
        self.attack_owner=None
        self.event('stage_cleared',stage=self.stage_index+1)
        if self.stage_index==0:
            if self.opening_path=='opening_rest':
                before=self.player.hp
                self.player.hp=min(C.MAX_HP,before+C.OPENING_REST_HEAL)
                self.event('opening_path_reward',choice=self.opening_path,healed=self.player.hp-before)
            elif self.opening_path=='opening_trial':
                self.player.augments.add('insight')
                self.event('opening_path_reward',choice=self.opening_path,augment='insight')
        if self.stage_index==C.FINAL_STAGE:
            self.state='clear'
            self.ending_left=C.ENDING_DURATION
            self.event('run_cleared')
        elif self.stage_index==0:
            self.state='reward'
            self.choices=list(C.STYLES)
        else:
            self.state='reward'
            self.choices=self.reward_offer()

    def reward_offer(self):
        """Two augments from different lines, then one big power from a kind the swordsman lacks."""
        p=self.player
        lines=list(C.REWARD_LINES);self.rng.shuffle(lines)
        picks=[]
        for line in lines:
            free=[key for key in C.REWARD_LINES[line] if key not in p.augments and C.REWARD_EXCLUSIVE.get(key) not in p.augments]
            if free and len(picks)<2:picks.append(self.rng.choice(free))
        rest=[key for key in C.REWARD_AUGMENTS if key not in p.augments and key not in picks
              and C.REWARD_EXCLUSIVE.get(key) not in p.augments]
        while len(picks)<2 and rest:
            key=self.rng.choice(rest);picks.append(key);rest.remove(key)
        owned={'prism':bool(p.prism),'form':bool(p.form),'skill':bool(p.augments.intersection(C.SKILLS))}
        kinds=[kind for kind in C.REWARD_BIG if not owned[kind]]
        if kinds:
            kind=self.rng.choice(kinds)
            picks.append(self.rng.choice([key for key in C.REWARD_BIG[kind]
                                          if C.REWARD_EXCLUSIVE.get(key) not in p.augments|set(picks)] or C.REWARD_BIG[kind]))
        while len(picks)<3 and rest:
            key=self.rng.choice(rest);picks.append(key);rest.remove(key)
        return picks

    def _repeat_practice(self):
        self.player.hp=C.MAX_HP
        self.practice_feedback='같은 상대와 다시 대련'
        if self.boss_practice:
            p=self.player
            p.insight=p.revive_used=p.unyielding_used=False
            p.unyielding_left=0.
            self._enter_stage(C.FINAL_STAGE)
        else:self._enter_stage(C.FINAL_STAGE-1)

    def _practice_opening(self,enemy,feedback):
        self.practice_chain_target=None
        self.practice_counter_target=enemy.uid
        self.practice_counter_until=self.time+.70
        self.practice_feedback=feedback

    def _start_boss_drill(self,choice,phase):
        self.practice_drill=choice
        self.practice_phase=phase
        self.route=C.BOSS_PRACTICE[choice][2]
        self._repeat_practice()
        self.practice_feedback='첫 공격의 예고를 읽어라'

    def restart(self):
        if self.boss_practice:self._repeat_practice()
        else:self.start()

    def start_boss_rematch(self):
        route=self.route if self.route in C.ROUTES else 'lower'
        phase=next((e.phase for e in self.enemies if e.boss),1)
        previous=self.player
        self.start('boss_practice')
        self._start_boss_drill('practice_boss_'+route,phase)
        for key in ('style','prism','prism_upgrade','prism_fusion','form'):
            setattr(self.player,key,getattr(previous,key))
        self.player.augments=previous.augments.copy()
