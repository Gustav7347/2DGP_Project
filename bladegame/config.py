"""Initial playable balance. Times are seconds, distances are world pixels."""
WIDTH, HEIGHT = 1280, 720
# 전투 효과음 v23: tools/build_sfx_v23.py (녹음된 실제 칼 소리: Chequered Ink CC0 + Hove Audio). v21·v22 파일은 그대로 둔다.
SOUND_FILES = {**{f'swing{i}':f'sfx-v23-swing-{i}.wav' for i in range(1,4)},
               **{f'parry{i}':f'sfx-v23-parry-{i}.wav' for i in (1,3)},
               'enemy_clash':'sfx-v23-clash.wav',
               **{f'impact{i}':f'sfx-v23-hit-{i}.wav' for i in range(1,4)},
               'echo':'sfx-v23-hit-1.wav','counter':'sfx-v23-counter.wav',
               'hurt':'sfx-v23-hurt.wav','reward':'sfx-v23-reward.wav',
               'footstep1':'presentation-v2-footstep-1.wav','footstep2':'presentation-v2-footstep-2.wav',
               'footstep_wood1':'footstep-wood-1.wav','footstep_wood2':'footstep-wood-2.wav',
               'jump':'presentation-v2-jump.wav','land':'presentation-v2-land.wav','land_wood':'land-wood.wav'}
SOUND_FILES.update(enemy_swing='sfx-v23-swing-3.wav',enemy_thrust='sfx-v23-enemy-thrust.wav',parry_block='sfx-v23-block.wav')
SOUND_FILES['fatal_hit']=SOUND_FILES['hurt']
SOUND_FILES.update(sweep_ready='spear-sweep-cue.wav',drop_ready='roof-drop-cue.wav',rear_ready='rear-ready.wav',
                   return_ready='footstep-wood-2.wav')
# 캐릭터 시트를 미리 줄여 두고 선형 필터로 그린다(bladegame/smooth.py). False면 예전 최근접 축소.
SMOOTH_SPRITES = True
# 전투 이펙트 v2(bladegame/vfx.py: 불꽃·먹물·섬광·충격파·검호·먼지). False면 예전 스프라이트 이펙트.
VFX_V2 = True
# 달리기·적 보행에서 디딘 발을 바닥에 고정한다 (프레임의 plantX/plantLink, motion.plant_shift).
FOOT_PLANT = True
# 손그림 전투 이펙트(assets/fx/v3: 붓 획 베기·타격·패링·반격). False면 v2 절차적 호·섬광만 그린다.
FX_ART = True
# 손그림 UI 키트(assets/ui/v2: 옻칠 패널·놋쇠 모서리, 9분할). False면 코드로 그린 사각형.
UI_ART = True
# 전투원 뒤의 옅은 푸른 후광(색, 중심 불투명도 0~255). 0이면 끈다.
ACTOR_BACKLIGHT = ((96,112,148),48)
ATTACK_WARNINGS = {'sweep':(.34,'sweep_ready'), 'drop':(.43,'drop_ready'), 'rear':(.27,'rear_ready')}
AMBIENCE_FILE = 'courtyard-wind.wav'
SLUICE_AMBIENCE_FILE = 'sluice-drips.wav'
DOJO_MUSIC = ('dojo-whispers.wav', 'dojo-taiko.wav')
# 뒤쪽 구역(내전 회랑·도장)의 음악과 수문 물소리. 끄면 그 구역에도 바람 소리만 깔린다.
INDOOR_SCORE = False
GROUND = 112.0
MOVE_SPEED, JUMP_SPEED, GRAVITY = 280.0, 710.0, 1700.0
JUMP_BUFFER, COYOTE_TIME, ARRIVAL_TIME = .10, .08, .75
MAX_HP, BASE_DAMAGE = 100.0, 16.0
HURT_TIME, ATTACK_MOVE_FACTOR = .18, .38
DEATH_HIT_STOP, DEATH_SETTLE, DEATH_RESULT = .07, .45, .85
ATTACKS = [
    {'time':.47, 'impact':.21, 'link':.33, 'damage':1., 'reach':165., 'step':20.},
    {'time':.43, 'impact':.165, 'link':.30, 'damage':.95, 'reach':165., 'step':24.},
    {'time':.65, 'impact':.235, 'link':.65, 'damage':1.3, 'reach':185., 'step':32.},
]
COMBO_BUFFER, HOLD_CHAIN_LEAD = .32, .10
LUNGE_LEAD, LUNGE_TIME = .07, .11
RUN_STOP_TIME, RUN_ATTACK_BRAKE = .145, .050
# The run trails the sword behind and every pose it hands over to holds it in front: for this long the
# carry pose (sword hanging straight down) shows the blade passing between them.
SWORD_CARRY_TIME = .050
# The second cut ends overhead; finishing the combo there lowers the sword through a recovery pose for this long.
ATTACK2_RECOVER = .100
ENEMY_WALK_SETTLE = .12
ENEMY_WALK_START = .09
LANDING_ATTACK_ENTRY = .050
LANDING_POSE = .065  # seconds the landing pose (and squash) is shown
SHADOW_OPACITY = 150  # peak alpha of the foot shadow
BODY_GAP, BOSS_BODY_GAP, BODY_HEIGHT = 64., 76., 52.
GROUND_SLASH_BOTTOM, AIR_SLASH_BOTTOM, SLASH_TOP = 8., 48., 151.
IMPACTS = [
    {'stop':.06,'shake':2.,'push':13.,'hurt':.13,'recoil':.14},
    {'stop':.066,'shake':2.4,'push':17.,'hurt':.15,'recoil':.15},
    {'stop':.09,'shake':4.2,'push':28.,'hurt':.20,'recoil':.18},
]
ECHO_IMPACT_SCALE, BOSS_PUSH_SCALE = .5, .20
HIT_FLASH = .08  # seconds the struck enemy stays lit white
PLAYER_HIT_PUSH, PLAYER_RECOIL_TIME, HURT_MOVE_FACTOR = 12., .16, .30
PARRY_WINDOW, PARRY_TIME, PARRY_COOLDOWN = .18, .34, .39
PARRY_PUSH, PARRY_PUSH_TIME, HEAL_TIME = 64., .16, .85
PARRY_PUSH_RADIUS = 150.
# Presentation only (the input window and damage are above): a successful parry freezes the world,
# then runs it at PARRY_SLOW_SCALE for PARRY_SLOW_TIME seconds of wall time so the clash can be read.
PARRY_HIT_STOP, PARRY_SLOW_TIME, PARRY_SLOW_SCALE = .10, .22, .4  # 2026-12-11 .13→.10: 반격 입력 응답
INVULNERABILITY = .40
COUNTER_DISPLAY = .30
CHAIN_CAP, CHAIN_BONUS, CHAIN_GRACE, CHAIN_DECAY = 12, .045, 2.0, 3.0
BLEED_TIME, BLEED_DPS = 2.8, 4.0
UNYIELDING_TIME, UNYIELDING_BONUS = 3.0, .50
BLOOD_BONUS, MOON_HEAL = 1., 7.
NORMAL_STUN, BOSS_STUN, BOSS_PARRIES = 1., 1.15, 3
# Insight stays above OPENING_DAMAGE: every parry now opens the enemy for x1.75 on its own.
INSIGHT_DAMAGE, INSIGHT_RANGE = 2.4, 1.5
# Pressure: hits that land outside an opening (parry, stun, or the enemy's own attack recovery)
# make the enemy guard after this many in a row; striking the guard is turned back into a riposte.
GUARD_AFTER_HITS = {'sword':2, 'spear':2, 'boss':2}
PRESSURE_GUARD_TIME = .55
RIPOSTE_DAMAGE = 1.4  # an enemy riposte after its guard turned a strike back
HEAL_AMOUNT = 50.  # the potion; it used to restore everything, which made trading hits free
OPENING_DAMAGE = 1.75  # the first hit after a parry, for every style
REPRISAL_DAMAGE, REPRISAL_HEAL = 1.35, 10.
BREAKER_STUN = 1.1
ECHO_DAMAGE, ECHO_DELAY, COUNTER_DAMAGE = .65, .16, 2.6
BOSS_PHASE_THRESHOLD, BOSS_TRANSITION, BOSS_PHASE_RECOVERY = .5, 1.2, .6
ENEMY_ACTIVE, ENEMY_RECOVERY, BOSS_RECOVERY = .12, .70, .72
SWEEP_REACH, SWEEP_HEIGHT, DROP_RADIUS, DROP_HEIGHT = 143., 72., 38., 146.
DROP_RANGE, DROP_REFLECT_DAMAGE = 340., 18.
GROUP_HANDOFF = .20
BOSS_PHASE2_WINDUP, BOSS_FOLLOWUP_WINDUP = .85, .46
CLEAR_WAIT, WAITING_DISTANCE = .75, 72.
STAGE_ENTRY_GRACE = .5
ENDING_DURATION = 3.8
ENEMIES = {
    'sword': {'hp':56., 'damage':12., 'speed':111., 'windup':.65, 'reach':117., 'stop':90., 'thrust_speed':110.},
    # Active spear tip is about 124 world pixels from the body anchor.
    'spear': {'hp':60., 'damage':15., 'speed':88., 'windup':.78, 'reach':124., 'stop':110., 'thrust_speed':110.},
    'boss': {'hp':700., 'damage':24., 'speed':108., 'windup':.76, 'reach':175., 'stop':140., 'thrust_speed':340.},
}
BOSS_THRUST_REACH = 250.
BOSS_RUSH_REACH, BOSS_RUSH_SPEED = 136., 240.
BOSS_RETURN_WINDUP, BOSS_RETURN_BRACE = .68, .34
BOSS_RETURN_RETREAT_SPEED, BOSS_RETURN_DASH_SPEED, BOSS_RETURN_REACH = 320., 690., 175.
ATTACK_WARNINGS['return_thrust']=(BOSS_RETURN_BRACE,'return_ready')
BOSS_PATTERNS = {1:['slash','thrust'], 2:['combo','guard','chain','thrust','slash']}
STYLES = {
    'blood': ('혈인', '잃은 체력에 비례해 공격 피해 증가\n검기가 모자라면 체력으로 낸다'),
    'moon': ('반월', '패링 시 회복 · 일반 적 기절\n정확 패링이 넉넉하고 무겁다'),
    'chain': ('연참', '적중마다 공격력 중첩\n공격이 기세를 쌓고 붕괴가 번진다'),
}
AUGMENTS = {
    'counter': ('육참골단', '패링해도 피해를 받는 대신\n다음 베기를 강화'),
    'echo': ('잔영검', '첫 타격 피해 감소\n같은 위치에 지연 베기'),
    'bleed': ('혈흔', '공격 시 출혈\n패링한 적의 잔여 출혈 피해 적용'),
    'insight': ('간파', '패링 후 다음 베기를\n넓고 강하게'),
    'unyielding': ('불굴', '치명상에 체력 1로 3초 생존\n피해 증가 · 한 판 1회'),
    'revive': ('회생', '치명상 무시 후 전체 회복\n한 판 1회'),
    'backcut': ('쌍면', '패링 후 다음 베기에 뒤쪽 베기 추가'),
    'vault': ('비상', '패링 후 다음 점프가 높아진다'),
    'retreat': ('후퇴', '지상 패링 성공 직후 뒤로 빠르게 물러난다'),
    'stomp': ('진각', '패링 다음 착지 때 양옆의 지상 적을 벤다'),
    'reprisal': ('역습', '패링 뒤 첫 반격 피해 추가 증가\n반격으로 쓰러뜨리면 체력 회복'),
    'breaker': ('파세', '받아치기 자세의 적을 베면\n튕기지 않고 자세를 무너뜨린다'),
}
MANEUVER_AUGMENTS = ('backcut',)
COURTYARD_AUGMENTS = ('retreat',)
BACKCUT_DAMAGE, BACKCUT_REACH = .60, 135.
VAULT_SPEED = 835.
RETREAT_DISTANCE, RETREAT_TIME = 112., .16
STOMP_DAMAGE, STOMP_RADIUS, STOMP_HEIGHT = 12., 135., 45.
STAGES = [
    {'name':'절벽 아래', 'subtitle':'도장을 빼앗긴 검객이 절벽 아래에서 눈을 뜬다', 'width':2050,
     'waves':[['sword'],['spear','sword']],
     'encounters':[{'trigger':0,'positions':[720],'name':'첫 검', 'hint':'검이 내려올 때 우클릭', 'duel':'lesson'},
                   {'trigger':1080,'positions':[1390,1740],'name':'돌길의 창과 검',
                    'hint':'앞 창병의 첫 찌르기를 넘기면 뒤쪽 검병과 싸울 틈이 난다',
                    'duel':'trial_spear','health':{0:56.}}],
     'platforms':[(540,205,180),(900,300,185),(1210,205,185),(1570,230,190)]},
    {'name':'산길', 'subtitle':'긴 창의 사거리를 읽어라', 'width':2350,
     'waves':[['spear'],['sword','spear'],['spear','sword']],
     'encounters':[{'trigger':0,'positions':[720],'name':'창의 거리', 'hint':'긴 사거리를 넘거나 공격 뒤의 틈을 노려라'},
                   {'trigger':850,'positions':[1180,1440],'name':'검 뒤의 창', 'hint':'낮은 발판에서도 베기와 패링이 닿는다'},
                   {'trigger':1570,'positions':[1880,2150],'name':'산길의 끝', 'hint':'고른 검술로 검과 창을 함께 상대하라'}],
     'platforms':[(500,205,220),(850,300,200),(1180,205,200),(1510,300,200),(1830,205,220)]},
    {'name':'도장 앞', 'subtitle':'선택한 힘으로 길을 열어라', 'width':2450,
     'waves':[['sword','spear'],['sword','spear','sword'],['spear','sword','sword']],
     'encounters':[{'trigger':0,'positions':[690,970],'name':'문지기', 'hint':'증강과 검술의 연결을 시험하라'},
                   {'trigger':850,'positions':[610,1190,1490],'name':'협공', 'hint':'뒤에서도 적이 온다 · 보는 방향을 확인하라'},
                   {'trigger':1600,'positions':[1950,2240,1370],'name':'마지막 문턱', 'hint':'포위되기 전에 한쪽을 먼저 돌파하라'}],
     'platforms':[(450,205,200),(820,300,200),(1170,205,230),(1530,300,200),(1870,205,230)]},
    {'name':'내전 회랑', 'subtitle':'연격을 끝까지 읽고 문을 여는 마지막 결투', 'width':1280,
     'waves':[['sword']],
     'encounters':[{'trigger':0,'positions':[735],'name':'내전 수문장',
                    'hint':'이어 오는 올려베기는 공중까지 닿는다','duel':'sentinel'}],
     'platforms':[]},
    {'name':'도장', 'subtitle':'그날의 검을 든 사형과 다시 마주한다', 'width':1280,
     'waves':[['boss']],
     'encounters':[{'trigger':0,'positions':[850],'name':'도장주', 'hint':'공격의 끝을 읽어라 · 체력 절반에서 2페이즈'}], 'platforms':[]},
]
FINAL_STAGE = len(STAGES)-1
OPENING_REST_HEAL = 24
OPENING_PATHS = {
    'opening_rest': ('쉼터', f'추가 전투 없이 산길로\n체력 {OPENING_REST_HEAL} 회복'),
    'opening_trial': ('창문지기', '첫 찌르기 전 정면 피해 감소\n승리 보상 · 간파\n패링 후 넓고 강한 베기 1회'),
}
OPENING_TRIAL = {
    **STAGES[0],
    'width':2460,
    'platforms':[*STAGES[0]['platforms'],(1970,205,238)],
    'waves':[*STAGES[0]['waves'],['spear']],
    'encounters':[*STAGES[0]['encounters'],
                  {'trigger':1840,'positions':[2080],'name':'창문지기',
                   'hint':'첫 찌르기를 받아치거나 빗나가게 하라','duel':'trial_spear',
                   'perches':{0:len(STAGES[0]['platforms'])}}],
}
SENTINEL_PATTERNS = {'lower':('combo','guard','slash'), 'upper':('rush_sweep','guard','slash')}
FLOODGUARD_PATTERNS = ('sweep_thrust','guard','thrust')
FLOODGUARD_HEALTH, FLOODGUARD_REACH, FLOODGUARD_THRUST_SPEED = 144., 160., 260.
FINAL_FORMS = {
    'rip_wave': ('섬파', '패링 후 지상에서 베면\n낮고 빠른 금빛 검기를 보낸다'),
    'fall_edge': ('낙철', '패링 후 공중에서 베면 급강하\n착지할 때 표식 주변을 강하게 벤다'),
    'final_cut': ('절맥', '패링 후 세 번째 베기의 사거리와 피해 증가\n앞의 두 타는 충전을 소모하지 않는다'),
}
FORM_READY_HINTS = {'rip_wave':'지상 베기','fall_edge':'공중 베기','final_cut':'마무리 베기'}
FALL_EDGE_DAMAGE, FALL_EDGE_RADIUS = 1.45, 60.
FALL_EDGE_LANDING_POSE = .15

BOSS_GUARD_TIME = .65
BOSS_PARRY_LOCK = .40
BOSS_RIPOSTE_WINDUP = .57

PRISMS = {
    'wave': ('월파', '베기마다 전방에 검기 발사\n패링 직후 첫 검기는 커지고 관통'),
    'rain': ('검우', '패링마다 칼 한 자루 저장 · 최대 3\n다음 베기에 앞쪽으로 낙검'),
    'shades': ('잔영군', '패링한 자리에 잔영 저장 · 최대 3\n다음 베기에 잔영도 함께 공격'),
    'seal': ('진문', '패링한 발밑에 진을 새긴다\n물러난 뒤 적이 밟으면 폭발'),
}
SEAL_RADIUS, SEAL_HEIGHT, SEAL_DAMAGE = 48., 85., 18.
SEAL_ARM_DISTANCE, SEAL_LIFE = 92., 4.8
SEAL_DELAY, SEAL_DELAY_RADIUS = .28, 40.


OPENING_AUGMENTS = ('echo', 'flow', 'counter')
AUGMENTS['flow'] = ('흘려베기', '패링 뒤 이동하며 베면 적의 반대편으로 통과')

ROUTES = {
    'lower': ('아래 창길', '낮은 횡창과 뒤쪽 검', '정문·하층 / 보스 돌진'),
    'upper': ('위 발판길', '발판과 위쪽 낙창', '처마·상층 / 보스 연속 찌르기'),
    'water': ('수로길', '다리 아래 엄폐 · 발판 위 접근', '수문 회랑 · 보스 낮은 횡베기'),
}
LOWER_TRAIL = {
    **STAGES[1],
    'name': '아래 창길',
    'subtitle': ROUTES['lower'][1],
    'waves': [['spear'], ['spear', 'sword'], ['spear', 'spear']],
    'encounters': [
        {'trigger':0,'positions':[720],'name':'창의 거리','hint':'찌르기를 받아내거나 사거리 밖으로 물러나라'},
        {'trigger':1000,'positions':[1250,1480],'name':'낮은 돌길',
         'hint':'앞 창이 버틴다 · 찌르기 직전에 패링','duel':'trial_spear','health':{0:56.}},
        {'trigger':1610,'positions':[1860,2090],'name':'길목의 창',
         'hint':'낮게 휘두르는 창 · 점프 또는 패링','duel':'brace_sweep','health':{0:56.}},
    ],
    'platforms': [(550,185,160),(1100,185,165),(1700,185,170)],
}
UPPER_TRAIL = {
    **STAGES[1],
    'name': '위 발판길',
    'subtitle': ROUTES['upper'][1],
    'waves': [['sword', 'sword'], ['sword', 'spear'], ['sword', 'sword']],
    'encounters': [
        {'trigger':0,'positions':[640,850],'perches':{1:1},'name':'층계 입구','hint':'낮은 돌을 밟고 위 검병에게 접근'},
        {'trigger':1120,'positions':[1340,930],'perches':{0:3},'name':'층계의 협공','hint':'층계에 오르면 아래 창병과 거리를 벌릴 수 있다'},
        {'trigger':1680,'positions':[1510,2040],'name':'산길 위쪽',
         'hint':'뒤쪽 검의 되베기를 넘기고 앞쪽으로 길을 열어라','duel':'riposte','health':{0:56.}},
    ],
    'platforms': [(420,180,230),(670,274,260),(980,170,200),(1210,274,220),(1490,177,220),(1830,235,220)],
}
WATER_TRAIL = {
    **STAGES[1], 'name':'수로길', 'subtitle':ROUTES['water'][1], 'background':'mountain-waterway', 'engaged_entry':True,
    'waves':[['spear'],['spear','sword'],['spear','sword','sword']],
    'encounters':[
        {'trigger':0,'positions':[780],'name':'첫 돌다리',
         'hint':'돌다리 아래에서 낙창을 피하고 다리 밖에서 되받아라','duel':'drop_spear','perches':{0:1}},
        {'trigger':1000,'positions':[1160,1325],'name':'갈라진 수로',
         'hint':'바닥의 횡창과 돌 위의 검 · 높이를 나눠 상대하라','duel':'brace_sweep',
         'health':{0:56.},'perches':{1:2}},
        {'trigger':1565,'positions':[1910,1455,2090],'name':'물굽이의 망루',
         'hint':'뒤쪽 검을 확인하고 돌다리의 안팎을 오가라','duel':'drop_spear','perches':{0:4}},
    ],
    'platforms':[(440,278,230),(710,315,245),(1180,178,215),(1600,278,140),(1770,315,245),
                 (290,185,130),(1450,180,129)],
    'cover_platforms':(0,3),
}
TRAILS={'lower':LOWER_TRAIL,'upper':UPPER_TRAIL,'water':WATER_TRAIL}

COURTYARDS = {
    'lower': {
        **STAGES[2], 'name':'도장 정문',
        'subtitle':'좁은 문마다 다른 방향에서 검이 들어온다',
        'width':2940,
        'waves':[['spear','sword'],['sword'],['sword','spear','sword'],['spear','spear'],['sword','spear']],
        'encounters':[
            {'trigger':0,'positions':[560,700],'name':'정문 초병','hint':'선두 창을 받아내면 뒤의 검병이 열린다'},
            {'trigger':740,'positions':[1030],'name':'첫 번째 빗장','hint':'검이 올라가면 연타를 멈추고 되베기를 읽어라','duel':'riposte'},
            {'trigger':1190,'positions':[960,1450,1570],'name':'닫히는 통로','hint':'뒤에서 한 명이 들어온다'},
            {'trigger':1730,'positions':[2000,2150],'name':'낮은 횡창','hint':'낮게 휘두르는 창은 점프로 넘거나 패링','duel':'sweep_spear'},
            {'trigger':2260,'positions':[2520,2050],'name':'내문 탈환','hint':'정면 검병과 뒤에서 오는 창병을 번갈아 읽어라'},
        ],
        'platforms':[(820,181,180),(1510,182,170),(2330,181,190)],
    },
    'upper': {
        **STAGES[2], 'name':'도장 처마',
        'subtitle':'층계를 오르고 아래쪽의 추격을 끊어라',
        'width':2940,
        'waves':[['sword','spear'],['spear','sword'],['sword'],['spear','sword','sword'],['spear','spear']],
        'encounters':[
            {'trigger':0,'positions':[760,565],'perches':{0:1},'name':'기와 위 첫 검','hint':'낮은 디딤돌을 밟아 위의 검병과 교전'},
            {'trigger':790,'positions':[1090,1240],'name':'빗물길','hint':'창을 넘어 적의 순서를 뒤집어라'},
            {'trigger':1260,'positions':[1520],'perches':{0:3},'name':'두 번째 처마','hint':'아래에서 검을 휘두르면 닿지 않는다','duel':'riposte'},
            {'trigger':1670,'positions':[1410,1980,2150],'name':'아래에서 따라온 창','hint':'발판으로 올라 창을 떼어낼 수 있다'},
            {'trigger':2250,'positions':[2560,2350],'perches':{0:6},'name':'용마루 낙창','hint':'바닥에 찍힌 자리를 피하거나 낙창을 패링','duel':'drop_spear'},
        ],
        'platforms':[(430,179,205),(690,271,220),(1130,181,180),(1450,275,230),
                     (1810,192,185),(2210,180,230),(2490,273,235)],
    },
    'water': {
        **STAGES[2], 'name':'수문 마당', 'subtitle':'돌다리와 수문을 따라 올라라',
        'background':'watergate-courtyard', 'width':2940, 'engaged_entry':True,
        'waves':[['spear','sword'],['sword','spear','sword'],['spear','sword'],['spear','spear','sword']],
        'encounters':[
            {'trigger':0,'positions':[770,556],'name':'수문 바깥 다리',
             'hint':'다리 밑에서 창을 가리고 앞 검을 받아라','duel':'drop_spear','perches':{0:1}},
            {'trigger':790,'positions':[995,1180,678],'name':'고리문 초병',
             'hint':'정면의 검이 들어 올린 가드에 주의','duel':'riposte'},
            {'trigger':1690,'positions':[1810,1900],'name':'물길의 낮은 창',
             'hint':'첫 횡창을 점프로 넘거나 패링하라','duel':'brace_sweep'},
            {'trigger':2260,'positions':[2530,2680,2130],'name':'수문의 마지막 초병',
             'hint':'낮은 은신처를 지나 위 창에 접근하라','duel':'sweep_spear','perches':{0:6},
             'health':{1:64.}},
        ],
        'platforms':[(470,278,205),(710,315,235),(1120,278,200),(1350,315,215),
                     (1800,278,180),(2010,315,215),(2420,198,180),
                     (300,181,145),(960,178,130),(1630,185,140)],
        'cover_platforms':(0,2,4),
    },
}

COURTYARD_PATROLS = {
    'lower': {
        0: (['sword','sword'], {'trigger':0,'positions':[555,710],'name':'교대하는 문지기',
                               'hint':'첫 검을 막아도 뒤 검병이 이어받는다'}),
        3: (['spear','sword','spear'], {'trigger':1730,'positions':[1530,2000,2150],
                                       'name':'빗장 뒤 횡창','hint':'뒤에서 오는 낮은 창은 점프나 패링','duel':'sweep_spear'}),
    },
    'upper': {
        1: (['sword','spear'], {'trigger':790,'positions':[1195,1080],'perches':{0:2},
                                'name':'낮은 지붕의 척후','hint':'아래 창병과 위 검병의 높이를 나눠 상대하라'}),
        3: (['spear','sword','sword'], {'trigger':1670,'positions':[1850,1940,2140],'perches':{1:4},
                                       'name':'기와 아래 잠복','hint':'앞쪽 창병을 넘으면 위와 아래에서 검이 온다'}),
    },
    'water': {
        1: (['spear','sword','sword'],{'trigger':790,'positions':[1020,1190,678],'name':'고리문의 긴 창',
                              'hint':'찌르기를 받아낸 뒤 다음 검을 보아라','duel':'trial_spear'}),
        2: (['spear','sword'],{'trigger':1690,'positions':[2090,1575],'name':'수문 위의 낙창',
                              'hint':'다리가 가려 주는 동안 뒤 검을 처리하라','duel':'drop_spear','perches':{0:5}}),
    },
}
COURTYARD_ALTERNATES = {
    route: {**stage,
            'waves':[COURTYARD_PATROLS[route].get(i,(wave,None))[0] for i,wave in enumerate(stage['waves'])],
            'encounters':[COURTYARD_PATROLS[route].get(i,(None,area))[1] for i,area in enumerate(stage['encounters'])]}
    for route,stage in COURTYARDS.items()
}

DOJO_PATTERNS = {
    'lower': {1:['slash','rush','thrust'], 2:['rush','guard','combo','thrust','rush']},
    'upper': {1:['thrust','slash','double_thrust'], 2:['return_thrust','guard','chain','slash']},
    'water': {1:['sweep','slash','thrust'], 2:['pierce_sweep','guard','return_thrust','rush']},
}

INNER_HALLS = {
    'lower': {
        **STAGES[FINAL_STAGE-1], 'name':'내전 하층 회랑', 'width':2530,
        'subtitle':'창을 넘어 방향을 바꿔라',
        'waves':[['spear','sword'],['sword','spear'],['sword']],
        'encounters':[
            {'trigger':0,'positions':[600,800],'name':'기둥 사이의 횡창',
             'hint':'첫 횡창 전엔 베기를 버틴다 · 점프 또는 패링','duel':'brace_sweep'},
            {'trigger':1020,'positions':[805,1400],'name':'등 뒤의 빗장',
             'hint':'뒤쪽 검이 받아칠 때는 앞으로 길을 내라','duel':'riposte'},
            {**STAGES[FINAL_STAGE-1]['encounters'][0],'trigger':1780,'positions':[2130]},
        ],
        'platforms':[(1240,185,177)],
    },
    'upper': {
        **STAGES[FINAL_STAGE-1], 'name':'내전 상층 회랑', 'width':2530,
        'background':'dojo-upper-gallery',
        'subtitle':'높이를 바꾸고 창이 떨어지는 자리를 읽어라',
        'waves':[['sword','sword'],['spear','sword'],['sword']],
        'encounters':[
            {'trigger':0,'positions':[740,580],'name':'목조 난간',
             'hint':'아래 검과 거리를 벌리고 난간에서 위쪽 검을 받아라','perches':{0:1}},
            {'trigger':1110,'positions':[1590,930],'name':'층계 위의 낙창',
             'hint':'층계를 밟아 창병과 맞서거나 아래서 낙창을 받아쳐라',
             'duel':'drop_spear','perches':{0:3}},
            {**STAGES[FINAL_STAGE-1]['encounters'][0],'trigger':1840,'positions':[2180],
             'hint':'돌진 뒤 낮게 벤다 · 점프 또는 패링'},
        ],
        'platforms':[(450,181,190),(690,270,220),(1290,180,176),(1515,270,212)],
    },
    'water': {
        **STAGES[FINAL_STAGE-1], 'name':'수문 회랑', 'width':2530,
        'background':'watergate-hall', 'stone_floor':True,
        'subtitle':'다리 아래에서 위아래 공격을 읽어라', 'engaged_entry':True,
        'waves':[['spear','sword'],['spear','sword'],['spear']],
        'encounters':[
            {'trigger':0,'positions':[745,575],'name':'회랑 돌다리',
             'hint':'다리 아래에서 낙창을 가리고 검을 받아라','duel':'drop_spear','perches':{0:1}},
            {'trigger':1050,'positions':[1430,955],'name':'수문 빗장',
             'hint':'뒤에 남은 검을 먼저 보고 난간의 창에 접근하라','duel':'sweep_spear','perches':{0:3}},
            {**STAGES[FINAL_STAGE-1]['encounters'][0],'trigger':1780,'positions':[2120],
             'name':'장창 수문장','hint':'낮은 횡창 뒤에도 공중으로 찌른다','duel':'floodguard'},
        ],
        'platforms':[(440,278,210),(680,315,235),(1140,278,205),(1380,315,215),
                     (275,183,140),(970,180,145)],
        'cover_platforms':(0,2),
    },
}

INNER_HALL_ALTERNATES = {
    'lower': {
        **INNER_HALLS['lower'], 'entry_x':325., 'engaged_entry':True,
        'subtitle':'뒤에서 창이 들어오는 회랑',
        'waves':[['spear','sword'],['sword','spear','sword'],['sword']],
        'encounters':[
            {'trigger':0,'positions':[200,530],'name':'문 뒤의 횡창',
             'hint':'등 뒤의 횡창 · 돌아서 패링하거나 점프로 넘는다','duel':'brace_sweep'},
            {'trigger':1020,'positions':[1270,855,1510],'name':'닫힌 내문',
             'hint':'정면의 빗장을 읽고 뒤쪽 창과 거리를 벌려라','duel':'riposte'},
            INNER_HALLS['lower']['encounters'][-1],
        ],
    },
    'upper': {
        **INNER_HALLS['upper'], 'engaged_entry':True,
        'subtitle':'뒤의 횡창에서 벗어나 앞쪽 낙창을 읽어라',
        'waves':[['spear','sword'],['spear','spear'],['sword']],
        'encounters':[
            {'trigger':0,'positions':[760,610],'name':'난간의 낙창',
             'hint':'아래 검을 상대하며 떨어지는 창의 자리를 피해라',
             'duel':'drop_spear','perches':{0:1}},
            {'trigger':1110,'positions':[1055,1490],'name':'난간 아래 협공',
             'hint':'등 뒤 횡창을 넘고 발밑 낙창 표식에서 벗어나라',
             'variants':{0:'brace_sweep',1:'drop_spear'},'perches':{1:3}},
            INNER_HALLS['upper']['encounters'][-1],
        ],
        'platforms':[*INNER_HALLS['upper']['platforms'][:3],(1445,270,282)],
    },
    'water': {
        **INNER_HALLS['water'], 'engaged_entry':True,
        'waves':[['sword','spear'],['spear','sword'],['spear']],
        'encounters':[
            {'trigger':0,'positions':[745,500],'name':'회랑의 교대 초병',
             'hint':'바닥 창을 넘고 발판 위 검 앞으로 올라라','perches':{0:1}},
            {'trigger':1050,'positions':[1445,975],'name':'마지막 돌지붕',
             'hint':'뒤쪽 검을 처리하며 돌다리 아래서 낙창을 흘려라','duel':'drop_spear','perches':{0:3}},
            INNER_HALLS['water']['encounters'][-1],
        ],
    },
}

GAUNTLET_ARENAS = (
    {**COURTYARDS['upper'],'name':'엮인 두 창','subtitle':'횡창 너머로 낙창을 보아라','width':1280,
     'waves':[['spear','spear']], 'platforms':[(480,180,207),(755,273,255)],
     'encounters':[{'trigger':0,'positions':[583,872],'perches':{1:1},'name':'엮인 두 창',
                    'hint':'횡창은 점프로 · 낙창은 표식 밖이나 패링','variants':{0:'sweep_spear',1:'drop_spear'}}]},
    {**STAGES[FINAL_STAGE-1],'name':'회랑 결투','subtitle':'돌진이 끝나도 다음 검은 남아 있다',
     'sentinel_patterns':('rush','guard','combo')},
    {**STAGES[FINAL_STAGE],'name':'도장주 재전','subtitle':'두 길에서 배운 공방을 이어라'},
)
GAUNTLET_STAGE_INDICES = (2,FINAL_STAGE-1,FINAL_STAGE)
GAUNTLET_BOSS_PATTERNS = {1:('rush','double_thrust','slash'),2:('chain','guard','rush','double_thrust','combo')}
GAUNTLET_MASTER_ARENAS = (
    {**GAUNTLET_ARENAS[0],'name':'종루의 두 창','subtitle':'등 뒤의 낙창과 정면의 횡창','entry_x':545.,
     'background':'dojo-bell-court','engaged_entry':True,
     'platforms':[(290,260,175),(484,177,185)],
     'encounters':[{'trigger':0,'positions':[760,390],'perches':{1:0},'name':'앞뒤의 창',
                    'hint':'뒤의 낙창은 표식 밖으로 · 앞의 횡창은 점프 또는 패링',
                    'variants':{0:'brace_sweep',1:'drop_spear'}}]},
    {**GAUNTLET_ARENAS[1],'name':'수문장의 역습','subtitle':'가드 뒤 되베기와 공중까지 닿는 연격',
     'sentinel_patterns':('guard','combo','rush')},
    {**GAUNTLET_ARENAS[2],'name':'사형의 역습','subtitle':'먼저 검을 거둔다 · 받아쳐진 뒤의 검을 읽어라',
     'boss_patterns':{1:('guard','double_thrust','chain'),2:('pierce_sweep','rush','guard','chain')}},
)
GAUNTLET_COURSES = {'gauntlet':GAUNTLET_ARENAS,'gauntlet_master':GAUNTLET_MASTER_ARENAS}
GAUNTLET_TITLES = {'gauntlet':'삼연전','gauntlet_master':'심화 삼연전'}
GAUNTLET_KITS = {
    'gauntlet_moon': ('월하 반격','반월 · 간파 · 섬파\n정면 패링으로 회복하고 검기로 반격',
                      dict(style='moon',augments={'insight'},form='rip_wave')),
    'gauntlet_wave': ('되돌아오는 검','연참 · 회월 · 쌍맥\n강화 검기를 두 번 나눠 쏜다',
                      dict(style='chain',prism='wave',prism_upgrade='return',prism_fusion='wave_rhythm')),
    'gauntlet_rain': ('낙철 착검','혈인 · 흔적비 · 착검 · 낙철\n패링 뒤 공중 베기 또는 착지로 낙검',
                      dict(style='blood',prism='rain',prism_upgrade='trace',prism_fusion='rain_landing',form='fall_edge')),
}

PRACTICE_DRILLS = {
    'practice_sword': ('내려베기','검을 내리는 순간 우클릭\n칼을 쳐낸 뒤 좌클릭으로 반격','sword','lesson'),
    'practice_spear': ('창병의 찌르기','창이 뻗기 직전에 패링\n검사보다 멀리서 연습한다','spear',''),
    'practice_sentinel': ('수문장의 연격','첫 베기와 뒤따르는 올려베기\n두 타의 간격을 보고 각각 패링','sword','sentinel'),
    'practice_floodguard': ('장창 수문장','낮은 창은 점프 또는 패링\n뒤따르는 찌르기에는 공중 패링','spear','floodguard'),
}
PRACTICE_ARENAS = {
    key: dict(name='검술 연습',subtitle=name,width=WIDTH,waves=[[kind]],platforms=[],
              encounters=[dict(trigger=0,positions=[650],name=name,hint=hint,duel=duel)])
    for key,(name,hint,kind,duel) in PRACTICE_DRILLS.items()
}
BOSS_PRACTICE = {
    'practice_boss_lower': ('정문 도장주','돌진으로 거리를 좁힌다\n가드 뒤 되베기를 읽어라','lower'),
    'practice_boss_upper': ('처마 도장주','첫 찌르기 뒤 물러난다\n다시 파고드는 찌르기까지 받아라','upper'),
    'practice_boss_water': ('수로 도장주','찌르기 뒤 낮게 휘두른다\n두 번째 베기는 점프 또는 패링','water'),
}
BOSS_PRACTICE_GAP = 150.

PRISM_UPGRADES = {
    'wave': {
        'split': ('쌍월', '강화 검기와 함께 높이가 다른 검기 두 줄을 쏜다'),
        'long': ('천리월', '강화 검기의 비행 시간이 길어진다'),
        'return': ('회월', '강화 검기가 중간에서 돌아온다\n왕복 경로에서 각각 한 번 적중'),
    },
    'rain': {
        'focus': ('집우', '낙검을 앞쪽 한 지점에 집중한다'),
        'spread': ('폭우', '낙검 간격이 넓어져 흩어진 적을 노린다'),
        'trace': ('흔적비', '패링했던 곳마다 그때 바라본 쪽에 낙검\n지금 서 있는 위치와 무관'),
    },
    'shades': {
        'cross': ('교차 잔영', '잔영이 반대쪽으로도 한 번 더 벤다'),
        'four': ('네 번째 그림자', '잔영을 최대 네 명까지 남긴다'),
        'advance': ('앞선 잔영', '잔영이 패링했던 방향으로 더 앞에 나타나 벤다\n뒤에 있는 적까지 공략'),
    },
    'seal': {
        'seal_wide': ('광진', '진의 폭이 넓어져 적이 더 멀리서 밟는다'),
        'seal_high': ('승진', '진에서 높은 칼날이 솟는다\n바로 위 발판의 적도 맞힐 수 있다'),
        'seal_pair': ('쌍진', '진을 두 개까지 남긴다\n앞뒤의 추격 방향을 각각 막는다'),
    },
}

PRISM_FUSIONS = {
    'wave': {
        'wave_crosswind': ('역풍', '강화 검기를 쏠 때 뒤로도 검기 한 줄\n앞뒤에서 덤비는 적을 노린다'),
        'wave_rhythm': ('쌍맥', '패링하면 강화 검기 최대 2회 충전\n베기 한 번에 하나씩 사용'),
        'wave_dive': ('낙월', '패링 후 공중에서 베면\n강화 검기가 아래로 파고든다'),
    },
    'rain': {
        'rain_hold': ('우막', '지상 베기는 낙검 한 자루만 사용\n공중 베기는 모은 낙검을 모두 쓴다'),
        'rain_landing': ('착검', '착지한 곳에 낙검 한 자루가 떨어진다\n나머지 낙검은 베기에 쓸 수 있다'),
        'rain_retreat': ('퇴우', '지상 패링 직후 뒤 방향 입력\n받아낸 적 발밑에 낙검 한 자루'),
    },
    'shades': {
        'shade_watch': ('파수 잔영', '잔영이 가득 찬 뒤 다시 패링\n가장 오래된 잔영이 즉시 베고 교대'),
        'shade_trail': ('후위 잔영', '잔영이 있을 때 앞으로 이동하며 베기\n등 뒤에 잔영 하나가 더 나타나 벤다'),
        'shade_relay': ('잔영진', '세 번째 베기까지 잔영을 모은다\n모든 잔영이 간격을 두고 두 번 벤다'),
    },
    'seal': {
        'seal_leap': ('도약진', '진 근처에서 뛰면 바로 열린다\n물러나지 않고 적을 유인한다'),
        'seal_slash': ('격발진', '열린 진에 베기가 닿으면 즉시 터진다\n평소보다 넓게 벤다'),
        'seal_delay': ('파열진', '적이 밟고 0.28초 뒤 폭발\n더 넓은 범위에 높은 피해'),
    },
}

# Scene backgrounds the renderer can show behind combat.
SCENE_BACKGROUNDS = ('mountain','dojo','mountain-trail-v1','dojo-courtyard-v1','dojo-eaves',
                     'dojo-inner-hall','dojo-upper-gallery','dojo-epilogue','dojo-bell-court',
                     'mountain-waterway','watergate-courtyard','watergate-hall')
# Colour multiplied into every actor so characters take the scene's light.
ACTOR_TINT = {
    'mountain':(255,228,218), 'mountain-trail-v1':(214,232,236), 'dojo-courtyard-v1':(255,226,220),
    'dojo-inner-hall':(222,222,248), 'dojo':(206,216,255), 'dojo-eaves':(212,222,246),
    'dojo-bell-court':(214,222,244), 'dojo-upper-gallery':(220,226,244), 'dojo-epilogue':(255,236,222),
    'mountain-waterway':(210,230,236), 'watergate-courtyard':(210,230,236), 'watergate-hall':(206,226,232),
}
ACTOR_RIM_SIDE = -1      # light comes from screen left
ACTOR_RIM_OFFSET = 2.    # px the additive rim copy is shifted toward the light
ACTOR_RIM_ALPHA = .35
# Dark scene colour faded up from the floor so the combat floor meets the painted background.
GROUND_HAZE = {
    'mountain':(30,34,44), 'mountain-trail-v1':(24,36,40), 'dojo-courtyard-v1':(34,34,42),
    'dojo-inner-hall':(20,22,32), 'dojo':(16,18,28), 'dojo-eaves':(22,30,42),
    'dojo-bell-court':(22,30,42), 'dojo-upper-gallery':(22,28,38), 'dojo-epilogue':(30,28,32),
    'mountain-waterway':(22,36,42), 'watergate-courtyard':(22,36,42), 'watergate-hall':(18,32,38),
}
GROUND_HAZE_HEIGHT, GROUND_HAZE_ALPHA = 170., 170
# 주인공 그림. 'v14even': v14 그림에 프레임별 밝기만 맞춘 것(tools/hero_tone_even.py).
# '' = v14 원본. (설정화 A로 다시 그린 'v15'는 저장소에 넣지 않았다.)
HERO_ART = 'v14even'
# 주인공 화면 키(대기 자세, px). 그림은 148 기준으로 맞춰 두고 여기서 한 번에 줄인다. 적은 144.
HERO_HEIGHT = 138
ART_SET = 'v14'  # layers assets/<kind>/v14/*.json over the originals; 'legacy' shows the original art only

# Combat phase 1 (docs/superpowers/specs/2026-12-09-posture-phase1-design.md).
# Posture: enemies break when it fills; a strike on a broken enemy is an execution.
POSTURE_MAX = {'sword':100., 'spear':100., 'gatekeeper':120., 'boss':200.}
POSTURE_HIT, POSTURE_OPENING = 8., 28.     # per normal hit (x attack damage factor); extra on an opening
POSTURE_PERFECT, POSTURE_LATE = 40., 15.    # parry contact
POSTURE_DELAY, POSTURE_DECAY = 1.4, 18.     # seconds without gain, then points per second
BREAK_TIME, BOSS_BREAK_TIME = 1.5, 1.8
EXECUTE_DAMAGE = {'gatekeeper':60., 'boss':110.}  # ordinary enemies die outright
ARMORED_DAMAGE = .5  # bosses and gatekeepers shrug off hits that find no opening
EXECUTE_HIT_STOP = .16
# 일섬 카메라 킥: 베는 방향으로 EXECUTE_KICK px 밀었다가 EXECUTE_KICK_TIME 초에 걸쳐 돌아온다.
EXECUTE_KICK, EXECUTE_KICK_TIME = 4., .12
PERFECT_WINDOW = .10  # first part of PARRY_WINDOW; later contacts are plain blocks
# A late block costs posture instead of health: chain them and the swordsman staggers.
PLAYER_POSTURE_MAX, PLAYER_POSTURE_HURT, PLAYER_POSTURE_LATE, PLAYER_POSTURE_BOUNCE = 100., 1.6, 20., 25.
PLAYER_POSTURE_DELAY, PLAYER_POSTURE_DECAY, PLAYER_BREAK_TIME = 1.0, 25., .7
# Sword energy (geomgi): earned by parrying, spent on a wide finishing cut.
KI_MAX, KI_PERFECT, KI_LATE, KI_EXECUTE, KI_SKILL_COST = 5, 2, 1, 2, 3
SKILL_DAMAGE, SKILL_RANGE, SKILL_POSTURE = 1.8, 1.5, 45.

# Combat phase 2 (docs/superpowers/specs/2026-12-09-styles-augments-phase2-design.md).
# Each style keeps its old effect and adds one verb.
BLOOD_KI_HP, BLOOD_EXECUTE_HEAL = 10., 12.     # blood: pay missing energy with health; executions heal
MOON_PERFECT_BONUS, MOON_POSTURE = .03, 1.5     # moon: wider perfect parry, heavier perfect parries
CHAIN_POSTURE, CHAIN_SPREAD, CHAIN_SPREAD_RANGE = 1.6, 35., 420.  # chain: hits build posture; breaks spread
# Skill cards replace the default cut on the energy key. Cost in energy.
SKILLS = {'skill_cut':3, 'skill_spin':3, 'skill_mirror':2, 'skill_wake':2}
SPIN_DAMAGE, MIRROR_TIME, WAKE_CHARGES = 1.4, 4., 3
AUGMENTS.update({
    'crush': ('쇄골', '공격으로 쌓는 기세 증가'),
    'steady': ('부동심', '내 기세 한도 증가\n막기로 쌓이는 기세 절반'),
    'skill_spin': ('회천', '검기 기술 · 앞뒤를 동시에 벤다'),
    'skill_mirror': ('명경', '검기 기술 · 잠시 모든 막기가 정확 패링'),
    'skill_wake': ('잔월', '검기 기술 · 다음 베기 3번이 잔영을 남긴다'),
})
SKILL_NAMES = {'skill_cut':'검기베기','skill_spin':'회천','skill_mirror':'명경','skill_wake':'잔월'}
CRUSH_POSTURE, STEADY_POSTURE = 1.6, 50.
# Tags: owning two augments of one tag turns on its set bonus.
AUGMENT_TAGS = {'counter':'반격','insight':'반격','reprisal':'반격','flow':'반격','backcut':'반격',
                'breaker':'기세','crush':'기세','steady':'기세',
                'bleed':'잔혈','echo':'잔혈',
                'unyielding':'생존','revive':'생존','retreat':'생존',
                'skill_spin':'검기','skill_mirror':'검기','skill_wake':'검기'}
TAG_BONUS = {'반격':'정확 판정 +0.02초','기세':'일섬 시 검기 +1','잔혈':'출혈 적 기세 +30%','생존':'회복약 +20'}
TAG_PERFECT, TAG_EXECUTE_KI, TAG_BLEED_POSTURE, TAG_HEAL = .02, 1, 1.3, 20.

# ---- 2026-12-11 개편: 보상 한 층 + 주제별 스테이지 ----------------------------------------------------
# 본편(normal·chaos)은 갈림길·첫 증강·쉼터 선택 없이 한 길로 간다. 절벽을 넘으면 검술(스타일)을 고르고,
# 산길·마당·회랑을 넘을 때마다 증강 2장 + 큰 힘(프리즘·비기·검기 기술 중 아직 없는 갈래) 1장 중 하나를 고른다.
# 세트 보너스·프리즘 변형·융합은 본편에서 나오지 않는다. 옛 갈림길 데이터는 연습·삼연전이 그대로 쓴다.
REWARD_LINES = {
    '반격': ('reprisal','insight','backcut','flow'),
    '공세': ('bleed','echo','crush','breaker'),
    # 비상(점프 강화)은 '맛없음'(2026-12-02 사용자 평가), 진각은 착지 12회 적중 0회라 본편 신규 보상에서 뺀 채로 둔다.
    '생존': ('retreat','unyielding','revive','steady'),
}
REWARD_AUGMENTS = tuple(key for keys in REWARD_LINES.values() for key in keys)
REWARD_LINE_OF = {key:line for line,keys in REWARD_LINES.items() for key in keys}
# 같은 효과를 내는 짝: 하나를 가지면 다른 하나는 제안하지 않는다(잔영검과 잔월은 같은 지연 검격 분기를 쓴다).
REWARD_EXCLUSIVE = {'echo':'skill_wake','skill_wake':'echo'}
REWARD_BIG = {'prism':tuple(PRISMS), 'form':tuple(FINAL_FORMS), 'skill':('skill_spin','skill_mirror','skill_wake')}
AUGMENT_TAGS = {}  # 세트 보너스 없음

STAGES[:] = [
    # 1. 절벽 아래 — 한 명씩, 한 가지씩 읽는 법을 배운다.
    {'name':'절벽 아래', 'subtitle':'도장을 빼앗긴 검객이 절벽 아래에서 눈을 뜬다', 'width':2300,
     'waves':[['sword'],['spear'],['sword']],
     'encounters':[
         {'trigger':0,'positions':[720],'name':'첫 검','hint':'검이 내려올 때 우클릭','duel':'lesson'},
         {'trigger':1000,'positions':[1330],'name':'창의 거리','hint':'첫 찌르기를 받아내면 창이 열린다',
          'duel':'trial_spear','health':{0:56.}},
         {'trigger':1600,'positions':[1950],'name':'되베는 검','hint':'검을 들어 올린 적은 받아친다 · 연타를 멈춰라',
          'duel':'riposte','health':{0:56.}},
     ],
     'platforms':[(560,205,180),(1180,205,185),(1520,280,170)]},
    # 2. 산길 — 높이. 발판 위의 적과 위에서 떨어지는 창.
    {'name':'산길', 'subtitle':'발판을 오르고 위에서 떨어지는 창을 읽어라', 'width':2500,
     'waves':[['sword','sword'],['spear'],['spear','sword','sword']],
     'encounters':[
         {'trigger':0,'positions':[650,860],'perches':{1:1},'name':'층계 입구','hint':'낮은 돌을 밟고 위의 검병에게 접근'},
         {'trigger':1000,'positions':[1420],'perches':{0:3},'name':'층계 위의 낙창',
          'hint':'바닥에 찍힌 자리를 피하거나 낙창을 패링','duel':'drop_spear'},
         {'trigger':1700,'positions':[2050,1880,2260],'perches':{2:6},'name':'산마루',
          'hint':'앞 창의 횡베기를 넘고 위쪽 검으로 올라라','duel':'brace_sweep','health':{0:56.}},
     ],
     'platforms':[(420,180,230),(680,274,250),(1000,180,200),(1300,280,240),(1640,190,200),(1900,180,160),(2180,275,230)]},
    # 3. 도장 앞 마당 — 넓고 평평하다. 앞뒤에서 동시에 온다.
    {'name':'도장 앞 마당', 'subtitle':'넓은 마당 · 앞뒤에서 동시에 온다', 'width':2700,
     'background':'dojo-bell-court',
     'waves':[['sword','spear'],['sword','sword','spear'],['spear','sword','spear'],['spear']],
     'encounters':[
         {'trigger':0,'positions':[640,880],'name':'정문 초병','hint':'선두 검을 받아내면 뒤의 창이 열린다'},
         {'trigger':900,'positions':[1250,620,1460],'name':'등 뒤의 검','hint':'뒤에서 한 명이 들어온다 · 보는 방향을 바꿔라'},
         {'trigger':1600,'positions':[1950,1350,2150],'name':'낮은 횡창','hint':'낮게 휘두르는 창은 점프나 패링','duel':'sweep_spear'},
         {'trigger':2150,'positions':[2480],'name':'마당의 장창','hint':'낮은 횡창 뒤에도 공중으로 찌른다',
          'duel':'floodguard'},
     ],
     'platforms':[(900,190,190),(1700,190,190)]},
    # 4. 내전 회랑 — 좁고 낮다. 결투가 쉬지 않고 이어진다.
    {'name':'내전 회랑', 'subtitle':'좁은 회랑 · 쉬지 않고 이어지는 결투', 'width':2300,
     'background':'dojo-inner-hall',
     'waves':[['spear'],['sword','spear'],['sword']],
     'encounters':[
         {'trigger':0,'positions':[640],'name':'기둥 사이의 횡창','hint':'첫 횡창 전엔 베기를 버틴다 · 점프 또는 패링',
          'duel':'brace_sweep'},
         {'trigger':900,'positions':[1200,760],'name':'등 뒤의 빗장','hint':'앞의 검은 받아친다 · 뒤에서 창이 온다',
          'duel':'riposte'},
         {'trigger':1500,'positions':[1950],'name':'내전 수문장','hint':'이어 오는 올려베기는 공중까지 닿는다',
          'duel':'sentinel'},
     ],
     'platforms':[(1050,185,170)]},
    # 5. 도장 — 사형.
    {'name':'도장', 'subtitle':'그날의 검을 든 사형과 다시 마주한다', 'width':1280,
     'boss_patterns':{1:['slash','rush','thrust','sweep'],2:['rush','guard','combo','return_thrust','pierce_sweep']},
     'waves':[['boss']],
     'encounters':[{'trigger':0,'positions':[850],'name':'도장주','hint':'공격의 끝을 읽어라 · 체력 절반에서 2페이즈'}],
     'platforms':[]},
]
