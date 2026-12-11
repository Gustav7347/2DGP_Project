"""Shared mouse/keyboard menu behavior; independent of SDL drawing."""
from . import config as C
from .preferences import BINDABLE_KEYS,DEFAULT_BINDINGS


class Interface:
    style_back_rect=(896,133,284,42)

    def __init__(self):
        self.page='main'
        self.focus=0
        self.reward_focus=0
        self.resume_after_help=False
        self.help_return=('main',0)
        self.checkpoint=None
        self.boss_practice_unlocked=False
        self.gauntlet_unlocked=False
        self.gauntlet_best_ms=0
        self.gauntlet_times_ms={}
        self.gauntlet_master_times_ms={}
        self.binding_target=None
        self.binding_status=''
        self.settings_status='설정은 다음 실행에도 유지됩니다.'

    @staticmethod
    def reward_cards(count):
        if count==4:return [(76+i*286,270) for i in range(count)]
        origin=100+(3-count)*185
        return [(origin+i*370,340) for i in range(count)]

    @staticmethod
    def card_at(x,y,count=3):
        if not 180<=y<=500:return -1
        for i,(left,width) in enumerate(Interface.reward_cards(count)):
            if left<=x<=left+width:return i
        return -1

    def return_to_style(self,game):
        if (self.page!='main' or game.state!='reward' or not game.choices or
                game.choices[0] not in C.ROUTES or game.player.style not in C.STYLES):
            return False
        game.choices=list(C.STYLES)
        self.reward_focus=game.choices.index(game.player.style)
        return True

    def click_reward(self,game,x,y):
        bx,by,w,h=self.style_back_rect
        if bx<=x<=bx+w and by<=y<=by+h and self.return_to_style(game):return
        if game.choose(self.card_at(x,y,len(game.choices))):self.reward_focus=0

    def buttons(self,game):
        if game.state=='dead' and not game.result_visible:return []
        if game.state=='clear' and not game.result_visible:
            return [('ending_result','기록 보기 · Enter',1002,40,222,48)]
        if self.page=='help':return [('back','돌아가기',440,88,400,52)]
        if self.page=='bindings':
            labels=[('left','왼쪽'),('right','오른쪽'),('jump','점프'),('attack','공격'),('parry','패링'),('heal','회복'),('skill','검기'),('reset_keys','기본값'),('back','돌아가기')]
            return [(a,b,390,500-i*49,500,43) for i,(a,b) in enumerate(labels)]
        if self.page=='settings':
            labels=[('volume','효과음'),('mute','음소거'),('shake','화면 흔들림'),('hints','처음 조작 안내'),
                    ('bindings','키 설정'),('help','조작과 전투'),('back','돌아가기')]
            return [(a,b,390,440-i*56,500,48) for i,(a,b) in enumerate(labels)]
        if game.state=='title':
            if self.page=='modes':
                labels=[('chaos','난장 · 프리즘'),('practice','검술 연습')]
                if self.boss_practice_unlocked:labels.append(('boss_practice','도장주 대련'))
                if self.gauntlet_unlocked:labels.append(('gauntlet','삼연전'))
                if self.gauntlet_best_ms:labels.append(('gauntlet_master','심화 삼연전'))
                labels.append(('back','돌아가기'))
                return [(a,b,100,331-i*48,490,40) for i,(a,b) in enumerate(labels)]
            labels=([('continue_run','이어서 하기 · 구역 시작'),('start','새로 시작')]
                    if self.checkpoint else [('start','정규 시작')])
            labels.extend([('modes','다른 모드'),('settings','설정'),('quit','게임 종료')])
            return [(a,b,100,306-i*52,490,44) for i,(a,b) in enumerate(labels)]
        if game.state=='paused':
            restart='연습 상대 다시 고르기' if getattr(game,'practice_drill','') else '처음부터'
            labels=[('resume','계속하기'),('help','조작과 전투'),('settings','설정'),('restart',restart),('title','제목 화면')]
            if getattr(game,'boss_practice',False):labels.insert(1,('repeat_drill','이 대련 처음부터 · R'))
        elif game.state in ('dead','clear'):
            labels=[('start','다시 도전'),('title','제목 화면')]
            if game.state=='dead' and game.stage_index==C.FINAL_STAGE and game.gauntlet_round is None:
                labels.insert(1,('boss_rematch','방금 도장주 패턴 연습'))
            if game.state=='clear' and game.gauntlet_round is None and self.gauntlet_unlocked:
                labels.insert(0,('gauntlet','삼연전 · 회복약 하나로 세 전투'))
            if game.state=='clear' and game.mode=='gauntlet' and self.gauntlet_best_ms:
                labels.insert(0,('gauntlet_master','심화 삼연전 · 회복약 없이'))
        else:return []
        top=390 if game.state=='paused' else 205
        return [(a,b,430,top-i*62,420,50) for i,(a,b) in enumerate(labels)]

    def button_at(self,game,x,y):
        for i,(_,_,bx,by,w,h) in enumerate(self.buttons(game)):
            if bx<=x<=bx+w and by<=y<=by+h:return i
        return -1

    def hover(self,game,x,y):
        if game.state=='reward' and self.page=='main':
            index=self.card_at(x,y,len(game.choices))
            if 0<=index<len(game.choices):self.reward_focus=index
        else:
            index=self.button_at(game,x,y)
            if index>=0:self.focus=index

    def open_help(self,game):
        if self.page=='help':self.back(game);return
        self.help_return=(self.page,self.focus)
        self.resume_after_help=game.state=='playing'
        if self.resume_after_help:game.toggle_pause()
        self.page='help';self.focus=0

    def back(self,game):
        if self.page=='help':
            self.page,self.focus=self.help_return
            if self.resume_after_help and game.state=='paused':game.toggle_pause()
            self.resume_after_help=False
            return
        if self.page=='bindings':
            self.binding_target=None;self.page='settings';self.focus=0
            return
        if self.page=='modes':
            self.page='main';self.focus=2 if self.checkpoint else 1
            return
        self.page='main';self.focus=0
        if self.resume_after_help and game.state=='paused':game.toggle_pause()
        self.resume_after_help=False

    def activate(self,game,renderer,index=None,adjust=1):
        buttons=self.buttons(game)
        if not buttons:return True
        index=self.focus if index is None else index
        if not 0<=index<len(buttons):return True
        if not getattr(renderer,'muted',True) and 'reward' in getattr(renderer,'sounds',{}):
            renderer.play_sound('reward')
        action=buttons[index][0]
        if action in ('start','restart','chaos','practice','boss_practice',*C.GAUNTLET_COURSES):
            mode=action if action not in ('start','restart') else 'normal' if game.state=='title' else None
            game.start(mode);self.page='main';self.focus=self.reward_focus=0
        elif action=='boss_rematch':
            game.start_boss_rematch();self.page='main';self.focus=self.reward_focus=0
        elif action=='repeat_drill':
            game.restart();self.page='main';self.focus=0
        elif action=='continue_run':
            if not game.resume_checkpoint(self.checkpoint):self.checkpoint=None
            self.focus=self.reward_focus=0
        elif action=='ending_result':game.ending_left=0.;self.focus=0
        elif action=='bindings':self.page='bindings';self.binding_target=None;self.focus=0;self.binding_status=''
        elif action=='reset_keys':renderer.bindings=DEFAULT_BINDINGS.copy();self.binding_target=None;self.binding_status='기본 키로 복원했습니다.'
        elif self.page=='bindings' and action in DEFAULT_BINDINGS:self.binding_target=action;self.binding_status='쓸 키를 누르세요 · ESC 취소'
        elif action=='resume':game.toggle_pause();self.focus=0
        elif action=='title':game.state='title';self.page='main';self.focus=0
        elif action=='help':self.open_help(game)
        elif action=='modes':self.page='modes';self.focus=0
        elif action=='settings':self.page='settings';self.focus=0
        elif action=='back':self.back(game)
        elif action=='volume':renderer.set_volume(.05*adjust)
        elif action=='mute':renderer.toggle_mute()
        elif action=='shake':renderer.shake_enabled=not renderer.shake_enabled
        elif action=='hints':renderer.hints_enabled=not renderer.hints_enabled
        return action!='quit'

    def load_records(self,data):
        elapsed=data.get('gauntlet_best_ms',0)
        self.gauntlet_best_ms=elapsed if type(elapsed) is int and 0<elapsed<=86400000 else 0
        for field in ('gauntlet_times_ms','gauntlet_master_times_ms'):
            times=data.get(field)
            valid={key:time for key,time in times.items() if key in C.GAUNTLET_KITS
                   and type(time) is int and 0<time<=86400000} if isinstance(times,dict) else {}
            setattr(self,field,valid)
        recorded=min(self.gauntlet_times_ms.values(),default=0)
        if recorded:self.gauntlet_best_ms=min(self.gauntlet_best_ms or recorded,recorded)
        self.gauntlet_unlocked=data.get('gauntlet_unlocked') is True or self.gauntlet_best_ms>0
        self.boss_practice_unlocked=data.get('boss_practice_unlocked') is True or self.gauntlet_unlocked

    def record_boss_visit(self,game):
        if (not self.boss_practice_unlocked and game.state=='playing'
                and game.stage_index==C.FINAL_STAGE and not game.practice_drill and game.gauntlet_round is None
                and any(e.boss for e in game.living)):
            self.boss_practice_unlocked=True

    def record_result(self,game):
        if game.state!='clear':return
        if game.gauntlet_round is None:
            self.gauntlet_unlocked=True
            self.boss_practice_unlocked=True
        else:
            elapsed=max(1,round(game.time*1000))
            if game.mode=='gauntlet':self.gauntlet_best_ms=min(self.gauntlet_best_ms or elapsed,elapsed)
            times=self.gauntlet_scores(game.mode)
            key=game.gauntlet_kit
            if key:times[key]=min(times.get(key,elapsed),elapsed)

    def gauntlet_scores(self,mode):
        return self.gauntlet_master_times_ms if mode=='gauntlet_master' else self.gauntlet_times_ms

    def records(self):
        return dict(boss_practice_unlocked=self.boss_practice_unlocked,
                    gauntlet_unlocked=self.gauntlet_unlocked,gauntlet_best_ms=self.gauntlet_best_ms,
                    gauntlet_times_ms=self.gauntlet_times_ms.copy(),
                    gauntlet_master_times_ms=self.gauntlet_master_times_ms.copy())

    def bind_key(self,renderer,key):
        if not self.binding_target:return False
        if key==27:
            self.binding_target=None;self.binding_status='변경 취소'
        elif key not in BINDABLE_KEYS or any(k!=self.binding_target and v==key for k,v in renderer.bindings.items()):
            self.binding_status='쓸 수 없는 키입니다 · 다른 키를 누르세요'
        else:
            renderer.bindings[self.binding_target]=key
            self.binding_target=None;self.binding_status='키를 변경했습니다.'
        return True

    def focus_lost(self,game):
        if game.state=='playing':game.toggle_pause();self.page='main';self.focus=0


def combat_status(player):
    """Keep the expiring survival timer visible alongside a prepared attack."""
    if player.counter_ready:
        ready='육참골단 준비'+(' · 간파' if player.insight else '')
        return f'불굴 {player.unyielding_left:.1f}초 · '+ready if player.unyielding_left>0 else ready
    if player.unyielding_left>0:
        timer=f'불굴 {player.unyielding_left:.1f}초'
        return timer+' · 간파' if player.insight else timer
    if player.insight:return '간파 준비'
    return '사용함' if not player.heals else ''


def choice_detail(key,player):
    """Player-facing numbers and tradeoffs derived from actual game balance."""
    if key=='blood':return [f'최대 피해 ×{1+C.BLOOD_BONUS:.1f}', '체력이 낮을수록 강해진다', '위험을 감수하는 전투']
    if key=='moon':return [f'패링마다 체력 +{C.MOON_HEAL:g}',f'일반 적 기절 · 보스 {C.BOSS_PARRIES}회 누적','타이밍으로 흐름을 되찾는다']
    if key=='chain':return [f'적중마다 +{C.CHAIN_BONUS*100:g}% · 최대 {C.CHAIN_CAP}중첩',f'{C.CHAIN_GRACE:g}초 미적중 후 초당 {C.CHAIN_DECAY:g} 감소','공격을 이어갈수록 강해진다']
    if key=='counter':return [f'피해를 받고 다음 공격 ×{C.COUNTER_DAMAGE:g}','강화 1회 저장 · 공격 시작 시 소모','반월 회복보다 피해가 먼저 적용']
    if key=='flow':return ['패링 다음 베기 · 적을 향해 이동','상대 반대편으로 지나가 돌아서 벤다','지상에서 가까운 적에게 발동']
    if key=='echo':return [f'본타·잔영 각각 원래 피해의 {C.ECHO_DAMAGE*100:g}%',f'{C.ECHO_DELAY:g}초 뒤 같은 위치에 재타격','혈흔과 연결: 두 번의 출혈 갱신' if 'bleed' in player.augments else '연참과 연결: 적중 중첩을 두 번' if player.style=='chain' else '패링한 자리에서 다음 잔영 검격 발동']
    if key=='bleed':return [f'{C.BLEED_TIME:g}초 출혈 · 초당 피해 {C.BLEED_DPS:g}','패링 시 남은 출혈 피해 즉시 적용','패링과 적중을 함께 활용']
    if key=='insight':return [f'다음 공격 피해 ×{C.INSIGHT_DAMAGE:g}',f'패링 후 공격 범위 ×{C.INSIGHT_RANGE:g}','다음 한 번의 공격에 소모']
    if key=='unyielding':return [f'체력 1로 {C.UNYIELDING_TIME:g}초 버티기',f'버티는 동안 피해 +{C.UNYIELDING_BONUS*100:g}%','한 판 1회 · 회생보다 먼저 발동']
    if key=='revive':return ['치명상 무시 · 전체 체력 회복','한 판 1회 · 스테이지 간 소모 유지','불굴의 보호가 끝난 뒤 발동']
    if key=='backcut':return [f'뒤쪽 {C.BACKCUT_REACH:g}px에 추가 검격',f'본타 피해의 {C.BACKCUT_DAMAGE*100:g}%','패링 후 다음 베기에서 1회']
    if key=='vault':return ['높은 난간으로 한 번에 오를 수 있다','패링 후 바닥에서 첫 점프','공중에서 추가 점프는 불가']
    if key=='retreat':return [f'최대 {C.RETREAT_DISTANCE:g}px 뒤로 이동','지상에서 패링한 직후 반대 방향 입력','적이나 벽에 닿으면 멈춘다']
    if key=='stomp':return [f'주변 지상 적에 기본 피해 {C.STOMP_DAMAGE:g}',f'착지 위치 양옆 {C.STOMP_RADIUS:g}px','패링으로 준비 · 첫 착지에 소모']
    if key=='reprisal':return [f'패링 뒤 첫 반격 ×{C.OPENING_DAMAGE:g}에 ×{C.REPRISAL_DAMAGE:g} 추가',f'반격으로 쓰러뜨리면 체력 +{C.REPRISAL_HEAL:g}','패링이 많을수록 오래 버틴다']
    if key=='breaker':return ['받아치기 자세의 적을 정면으로 베면 기절',f'일반 적 {C.BREAKER_STUN:g}초 · 보스 {C.BOSS_STUN:g}초','튕겨 나가지 않고 공세를 잇는다']
    if key=='crush':return [f'공격으로 쌓는 기세 ×{C.CRUSH_POSTURE:g}','패링 기세는 그대로','연참과 겹치면 더 빠르다']
    if key=='steady':return [f'내 기세 한도 {C.PLAYER_POSTURE_MAX+C.STEADY_POSTURE:g}','막기로 쌓이는 기세 절반','늦은 패링을 버틴다']
    if key in C.SKILLS:return [C.AUGMENTS[key][1].split(' · ',1)[1],f'검기 {C.SKILLS[key]} 소모 · E / LB','다른 검기 기술과 바꿔 낀다']
    return []


def tag_line(key,player):
    """Tag and set progress shown on reward cards and tooltips."""
    tag=C.AUGMENT_TAGS.get(key)
    if not tag:return ''
    if tag=='검기':return '검기 기술'
    owned=player.tag_count(tag)+(0 if key in player.augments else 1)
    return f'{tag} {min(owned,2)}/2 · {C.TAG_BONUS[tag]}'


def reward_sections(key,player):
    """Short comparable card copy; F1 keeps the fuller choice_detail numbers."""
    values={
        'blood':(f'피해 최대 ×{1+C.BLOOD_BONUS:.1f}','잃은 체력에 비례해 강화','회복하면 증가량도 감소'),
        'moon':(f'패링 성공 시 체력 +{C.MOON_HEAL:g}','일반 적은 즉시 기절',f'보스는 패링 {C.BOSS_PARRIES}회에 기절'),
        'chain':(f'적중마다 피해 +{C.CHAIN_BONUS*100:g}%',f'최대 {C.CHAIN_CAP}중첩까지 누적',f'{C.CHAIN_GRACE:g}초 미적중 후 점차 감소'),
        'counter':(f'다음 공격 피해 ×{C.COUNTER_DAMAGE:g}','패링 성공 시 1회 저장','패링해도 피해를 받음'),
        'flow':('적 반대편에서 베기','패링 후 전진하며 베기','지상 · 가까운 적'),
        'echo':(f'본타·잔영 각각 {C.ECHO_DAMAGE*100:g}%',f'공격 후 {C.ECHO_DELAY:g}초 뒤 재타격','패링한 자리에 잔영'),
        'bleed':(f'{C.BLEED_TIME:g}초간 초당 피해 {C.BLEED_DPS:g}','공격 적중 시 출혈 부여','패링하면 남은 출혈 정산'),
        'insight':(f'다음 공격 피해 ×{C.INSIGHT_DAMAGE:g}','정면 패링 성공 시 준비',f'1회 소모 · 범위 ×{C.INSIGHT_RANGE:g}'),
        'unyielding':(f'체력 1로 {C.UNYIELDING_TIME:g}초 생존','치명상에서 발동 · 피해 증가','한 판 1회 · 회생보다 우선'),
        'revive':('치명상 무시 · 전체 회복','치명상에서 발동','한 판 1회 · 불굴보다 나중'),
        'backcut':('앞과 뒤를 한 번에 벤다','패링 뒤 다음 공격','뒤쪽 검격 피해 60%'),
        'vault':('다음 점프 높이 증가','패링 뒤 지상에서 점프','첫 점프에 충전 소모'),
        'retreat':('검을 든 채 빠르게 후퇴','지상 패링 직후 뒤로 이동','패링 성공마다 한 번'),
        'stomp':('착지하며 양옆을 벤다','패링 뒤 첫 착지','낮은 범위에만 적중'),
        'reprisal':(f'패링 뒤 반격 피해 ×{C.REPRISAL_DAMAGE:g} 추가',f'반격으로 처치 시 체력 +{C.REPRISAL_HEAL:g}','패링 뒤 첫 공격에만'),
        'breaker':('받아치기 자세를 무너뜨린다',f'자세를 잡은 적을 정면으로 베기',f'일반 적 {C.BREAKER_STUN:g}초 · 보스 {C.BOSS_STUN:g}초 기절'),
        'crush':(f'공격 기세 ×{C.CRUSH_POSTURE:g}','모든 공격 적중','붕괴가 빨라진다'),
        'steady':(f'내 기세 한도 +{C.STEADY_POSTURE:g}','막기로 쌓이는 기세 절반','휘청임이 늦어진다'),
        'skill_spin':('앞뒤를 동시에 벤다',f'검기 {C.SKILLS["skill_spin"]} 소모',f'양쪽 피해 ×{C.SPIN_DAMAGE:g} · 기본 기술 대체'),
        'skill_mirror':(f'{C.MIRROR_TIME:g}초간 모든 막기가 정확',f'검기 {C.SKILLS["skill_mirror"]} 소모','틈과 기세를 확실히 · 기본 기술 대체'),
        'skill_wake':(f'다음 공격 {C.WAKE_CHARGES}번에 잔영',f'검기 {C.SKILLS["skill_wake"]} 소모','지연 검격이 한 번 더 · 기본 기술 대체')}
    if key not in values and key in {**C.PRISMS,**C.FINAL_FORMS}:
        # Big powers: their two description lines become effect / condition; the third says what kind it is.
        first,_,second=(C.PRISMS.get(key) or C.FINAL_FORMS[key])[1].partition('\n')
        values[key]=(first,second or '항상',('프리즘' if key in C.PRISMS else '비기')+' · 큰 힘은 한 갈래에 하나')
    return list(zip(('효과','조건','제약'),values.get(key,())))


def last_hit_text(hit):
    names={'sword':'검사','spear':'창병','boss':'도장주'}
    if not hit or hit['enemy_kind'] not in names:return '마지막 피격 정보 없음'
    tips={'behind':'뒤쪽 적에게 피격 · 적을 바라보고 패링',
          'window_ended':'패링 유효시간이 지난 뒤 피격 · 타격 직전에 입력',
          'spent':'이번 패링을 이미 사용한 뒤 피격 · 다음 예고 확인',
          'counter_cost':'육참골단은 패링해도 피해를 받음 · 남은 체력 확인',
          'riposte':'받아치기 자세를 베었다가 반격당함 · 연속으로 베기보다 패링으로 틈을 만들 것',
          'unblocked':'공격을 받아내지 못함'}
    attack={'slash':'베기','thrust':'찌르기','sweep':'횡창','drop':'낙창'}.get(hit['attack'],'공격')
    reason=tips.get(hit['reason'])
    return f'마지막 피격 · {names[hit["enemy_kind"]]} {attack}'+(f' / {reason}' if reason else '')
