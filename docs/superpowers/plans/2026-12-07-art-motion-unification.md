# 캐릭터 그림체·모션 통일 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 1주 안에 손맛·화면 연결을 개선하고, 모든 캐릭터 원화를 주인공 단순형 기준(크기·팔레트·외곽선)으로 통일하며, 주인공 핵심 동작과 검병·창병을 GPT 생성 + 자동 보정으로 다시 만든다.

**Architecture:** 1일차는 `core.py`/`render.py`/`presentation.py`의 코드만 바꾼다. 2일차에 오프라인 보정 도구(`tools/normalize_sprites.py`, Pillow)를 만들고, 런타임은 `config.ART_SET`으로 `legacy`/`v14` 등록 JSON 중 하나를 읽는다. 3~5일차는 `prompts/art-v14/*.md` → GPT가 `assets/incoming/*-raw.png` 저장 → 보정·등록·시트 검사 반복이다.

**Tech Stack:** Python 3.14, pico2d 1.5.1(SDL2), unittest. 보정 도구만 Pillow(개발용, 배포 제외).

**Spec:** `docs/superpowers/specs/2026-12-07-art-motion-unification-design.md`

## Global Constraints

- 판정 범위, 피해량, 공격 속도(타이밍 창), 패링 규칙, 스테이지 구성은 바꾸지 않는다.
- 기존 원본 PNG는 덮어쓰지 않는다. 새 파일은 `*-v14.png`, 생성 원본은 `assets/incoming/*-raw.png`로 보존.
- 런타임(`bladegame/`)은 pico2d 외 의존성을 추가하지 않는다. Pillow는 `tools/`에서만.
- 각 Task 끝에서 `py -3 -m unittest discover -s tests` 전부 통과(시작 기준 247개 OK).
- 모든 단계 끝에 게임이 실행 가능해야 한다. `ART_SET='legacy'`로 언제든 이전 원화로 돌아갈 수 있다.
- 커밋은 사용자 승인 후. 작업 트리에 사용자의 미커밋 변경이 많으므로 각 커밋은 해당 Task 파일만 `git add`한다.

## Review Focus

1. 왼쪽을 볼 때(좌우 반전) 보정된 프레임의 발 기준점과 칼 손잡이가 오른쪽과 대칭인지 — Task 7 테스트 `test_anchor_mirrors`.
2. v14로 다시 만들지 않은 동작(공중 3연격, 패링, 증강 자세)과 v14 동작이 섞일 때 크기가 튀지 않는지 — Task 8의 `test_v14_body_height_matches_legacy_reference`.
3. 적이 죽는 타격·보스 피격에서도 흰 번쩍임이 남지 않고 사망 연출을 가리지 않는지 — Task 1 `test_flash_cleared_on_death`.
4. HUD를 위로 옮긴 뒤 증강 4개 이상(compact)일 때 우상단 스테이지 박스·상단 중앙 보스 체력바와 겹치지 않는지 — Task 5 `test_hud_panel_clear_of_boss_and_stage_boxes`.
5. 게임패드 사용 시에도 조작 힌트 숨김 규칙이 같게 적용되는지 — Task 5 `test_input_hints_follow_same_rule_for_pad`.

---

## 1일차 — 코드만 (원화 무관)

### Task 1: 타격감 — 히트스톱 강화 + 적 흰 번쩍임

**Files:**
- Modify: `bladegame/config.py:39-42` (IMPACTS), 새 상수 `HIT_FLASH`
- Modify: `bladegame/core.py` (`Enemy` 필드, `_resolve_strike` ~1218-1228, 사망 처리 ~1302, 패링 히트스톱 1161, enemy 타이머 감소부)
- Modify: `bladegame/render.py` (`draw_enemy` 724)
- Test: `tests/test_action_feel.py`

**Interfaces:**
- Produces: `Enemy.hit_flash: float` (초, 0이면 없음), `C.HIT_FLASH = .08`

- [ ] **Step 1: 실패 테스트**
```python
def test_impact_stops_are_stronger(self):
    self.assertEqual([i['stop'] for i in C.IMPACTS], [.06, .066, .09])
def test_hit_sets_and_decays_flash(self):
    game=self.game();enemy=Enemy(20,'sword',240,hp=500,max_hp=500,state='recovery',timer=10)
    game.enemies=[enemy];game._resolve_strike(Strike(Rect(160,100,330,280),10))
    self.assertAlmostEqual(enemy.hit_flash,C.HIT_FLASH)
    for _ in range(30):game.tick(1/120,Controls())
    self.assertEqual(enemy.hit_flash,0.)
def test_flash_cleared_on_death(self):
    game=self.game();enemy=Enemy(20,'sword',240,hp=1,max_hp=44,state='recovery',timer=10)
    game.enemies=[enemy];game._resolve_strike(Strike(Rect(160,100,330,280),10))
    self.assertEqual(enemy.hit_flash,0.)
```
- [ ] **Step 2:** `py -3 -m unittest tests.test_action_feel -v` → 3개 FAIL
- [ ] **Step 3:** IMPACTS stop을 `.06/.066/.09`로, 패링 히트스톱(core.py:1161) `.055→.08`. `Enemy.hit_flash=0.`; 피해 적용 시 `C.HIT_FLASH`, 사망 확정 시 0. 히트스톱 중에는 줄지 않고 일반 틱에서 `max(0, -dt)`.
- [ ] **Step 4:** `draw_enemy`에서 `hit_flash>0`이면 같은 프레임을 `SDL_BLENDMODE_ADD` + 알파 `hit_flash/C.HIT_FLASH*.8`로 한 번 더 그린다(774행의 기존 ADD 사용 패턴 재사용).
- [ ] **Step 5:** 전체 테스트 PASS. 기존 테스트가 정확한 stop 값을 단정하면 새 값으로 갱신(판정 아님).
- [ ] **Step 6:** 커밋 `feat: 타격 히트스톱 강화와 적 피격 번쩍임`

### Task 2: 착지 스쿼시 + 그림자 진하게

**Files:**
- Modify: `bladegame/motion.py` (새 함수), `bladegame/render.py:605-613` (`shadow`), `draw_hero` 호출부(1404 이후)
- Test: `tests/test_run_motion.py`

**Interfaces:**
- Produces: `motion.landing_squash(landing_left: float, landing_total: float) -> tuple[float, float]` — (가로배율, 세로배율). 착지 직후 `(1.08, .90)`, 끝에서 `(1.0, 1.0)`, 선형 복귀.

- [ ] **Step 1: 실패 테스트**
```python
def test_landing_squash_curve(self):
    self.assertEqual(landing_squash(.1,.1),(1.08,.90))
    self.assertEqual(landing_squash(0.,.1),(1.,1.))
    sx,sy=landing_squash(.05,.1);self.assertAlmostEqual(sx,1.04);self.assertAlmostEqual(sy,.95)
def test_shadow_peak_opacity(self):
    self.assertEqual(C.SHADOW_OPACITY,150)
```
- [ ] **Step 2:** FAIL 확인
- [ ] **Step 3:** 함수 구현, `C.SHADOW_OPACITY=150`을 `shadow`의 95 대신 사용. 착지 총시간은 기존 `landing_left`를 세팅하는 상수를 사용. `draw_hero`의 `height`에 sy, 폭에 sx 적용(발 기준점 고정).
- [ ] **Step 4:** PASS, `tools/product_preview.py`로 stage-1 캡처해 그림자 확인
- [ ] **Step 5:** 커밋

### Task 3: 스테이지별 인물 색조 + 림라이트

**Files:**
- Modify: `bladegame/config.py` (새 `ACTOR_TINT` dict), `bladegame/render.py` (`draw_hero`, `draw_enemy`)
- Test: `tests/test_presentation_ui.py`

**Interfaces:**
- Produces: `C.ACTOR_TINT: dict[str, tuple[int,int,int]]` 키 = 배경 이름, `Renderer.actor_tint(game) -> tuple[int,int,int]` (없으면 `(255,255,255)`)

- [ ] **Step 1: 실패 테스트**
```python
def test_every_stage_background_has_tint(self):
    keys={s.get('background') for s in C.STAGES if s.get('background')}
    for k in keys:
        self.assertIn(k,C.ACTOR_TINT)
        self.assertTrue(all(170<=v<=255 for v in C.ACTOR_TINT[k]))
```
(STAGES 외 ROUTES/심화 스테이지 배경도 `backgrounds` 로드 목록 기준으로 전부 포함)
- [ ] **Step 2:** FAIL
- [ ] **Step 3:** 노을 산(mountain 계열) `(255,226,214)`, 안개 수로 `(214,228,240)`, 달밤 도장 `(200,212,255)`, 실내 등불 `(255,232,200)` 계열로 값 지정. 그리기 전 `SDL_SetTextureColorMod`, 후 복원(1177행 패턴). 림라이트: 같은 프레임을 ADD 모드, 알파 .18, 배경 광원 쪽으로 2px 오프셋해 한 번 더 그린다(광원 방향 `ACTOR_RIM_SIDE` = -1/1, 기본 -1).
- [ ] **Step 4:** PASS, stage-1/3/5 캡처 전후 비교
- [ ] **Step 5:** 커밋

### Task 4: 배경과 바닥 연결

**Files:**
- Modify: `bladegame/render.py` (`environment` — 배경 그린 직후, 발판·바닥 그리기 전)
- Test: 시각 확인 (캡처)

- [ ] **Step 1:** `C.GROUND` 위 160px 높이에 위로 갈수록 투명해지는 세로 그라데이션 메시(`self.mesh`, 바닥 윗선 알파 170 → 위쪽 0)를 그린다. 색은 배경 하단 평균색을 대신하는 `C.GROUND_HAZE[background]`(Task 3의 키와 동일 집합).
- [ ] **Step 2:** `tests/test_presentation_ui.py`에 `test_every_stage_background_has_ground_haze`(Task 3 테스트와 같은 키 집합) 추가 → FAIL → 구현 → PASS
- [ ] **Step 3:** stage-1/3/5 캡처로 안개 띠가 바닥과 이어지는지 확인
- [ ] **Step 4:** 커밋

### Task 5: HUD 정리

**Files:**
- Modify: `bladegame/presentation.py:112-160` (`hud`), `bladegame/render.py` (`hud` 1262 필요 시)
- Test: `tests/test_presentation_ui.py`

**Interfaces:**
- Produces: `UI.show_input_hints(game) -> bool` — 첫 스테이지(`game.stage_index==0`) 또는 검술 연습일 때만 True. 다른 곳은 F1 안내로.

- [ ] **Step 1: 실패 테스트**
```python
def test_input_hints_only_first_stage(self): ...  # stage 0 → True, stage 2 → False
def test_input_hints_follow_same_rule_for_pad(self): ...  # 패드 모드에서도 동일
def test_hud_panel_clear_of_boss_and_stage_boxes(self):
    # 증강 6개(compact) 상태로 hud 패널 사각형이 우상단 스테이지 박스(x>=1010)와
    # 보스바(394..888, y>=630) 어느 것과도 교차하지 않는다
```
- [ ] **Step 2:** FAIL
- [ ] **Step 3:** 패널을 좌상단(y = 720-16-64)으로 옮기고 높이 78→64. 보스바가 있을 때 패널 폭이 394를 넘으면 증강 줄을 패널 아래 두 번째 줄로 내린다. 툴팁 y도 패널 기준 상대값으로 바꾼다. 조작 힌트 아이콘 블록(presentation.py:155 부근)을 `show_input_hints`로 감싼다.
- [ ] **Step 4:** PASS + `product_preview.py` 전 화면 캡처로 잘림·겹침 확인 (title/stage-1~5/flanking-entry/pause)
- [ ] **Step 5:** 커밋. **1일차 끝: 기존 원화로 개선판 실행 가능**

---

## 2일차 — 규격과 보정 도구

### Task 6: 원화 세트 스위치

**Files:**
- Modify: `bladegame/config.py` (`ART_SET='legacy'`), `bladegame/render.py:40-55`
- Test: `tests/test_assets.py`

**Interfaces:**
- Produces: `render.art_path(kind: str, legacy_name: str) -> Path` — `ART_SET=='v14'`이고 `assets/<kind>/v14/<legacy_name>`이 있으면 그것, 아니면 legacy 경로. JSON 단위로 덮어쓰기(동작 이름 키가 같으면 v14가 이김).

- [ ] **Step 1:** 테스트 `test_legacy_set_loads_current_files`, `test_v14_overrides_only_present_animations`(임시 디렉터리에 `idle`만 있는 v14 JSON → idle만 교체, run은 legacy)
- [ ] **Step 2:** FAIL → 구현 → PASS
- [ ] **Step 3:** 커밋

### Task 7: 보정 도구

**Files:**
- Create: `tools/normalize_sprites.py`, `tools/requirements-dev.txt` (`Pillow>=11`)
- Test: `tests/test_normalize_sprites.py` (Pillow 없으면 `skipUnless`)

**Interfaces:**
- Produces (모두 `tools/normalize_sprites.py`):
  - `split_cells(img, cols:int, rows:int) -> list[Image]`
  - `opaque_bbox(img, alpha_min:int=16) -> tuple[int,int,int,int] | None`
  - `head_height(img) -> int` — 위에서부터 첫 불투명 행 ~ 폭이 최대 폭의 45% 아래로 처음 줄어드는 행(삿갓/머리 끝). 단순 규칙이며 동작별로 `--head-px` 수동값 허용.
  - `quantize(img, palette: list[tuple[int,int,int]]) -> Image` — 알파 보존, 디더 없음, 가장 가까운 색(RGB 유클리드)
  - `outline(img, color=(18,16,22), width=1) -> Image` — 불투명 영역 바깥 1px
  - `foot_anchor(img) -> tuple[int,int]` — 최하단 불투명 행의 불투명 픽셀 x 중앙, y=그 행
  - `normalize_sheet(src:Path, cols, rows, target_head_px:int, palette, durations_ms:list[int], name:str) -> tuple[Image, dict]` — 결과 시트와 `animations.json` 형식의 `{name:{file, size, referenceBodyHeight, loop, frames:[{rect, anchor, durationMs}]}}`
  - `check_sheet(frames) -> list[str]` — 경고: 머리 높이 편차 > 2px, 인접 프레임 픽셀 차이 < 3%(중복 그림), 배경 알파 잔존(가장자리 불투명 비율 > 5%)
  - CLI: `py -3 tools/normalize_sprites.py <raw.png> --grid 4x2 --name attack --head-px 38 --durations 55,72,... --out assets/player/v14/`

- [ ] **Step 1: 실패 테스트 (합성 이미지)**
```python
def test_scale_unifies_head_height(self):  # 머리 30px/40px 두 셀 → 둘 다 38±1
def test_quantize_uses_only_palette_colors(self):
def test_outline_adds_one_pixel_ring(self):
def test_foot_anchor_bottom_center(self):
def test_anchor_mirrors(self):  # 좌우 반전 이미지의 anchor.x == w-1-원래 x
def test_check_flags_duplicate_frames(self):
def test_check_flags_background_alpha(self):
```
- [ ] **Step 2:** `py -3 -m pip install -r tools/requirements-dev.txt` 후 FAIL 확인
- [ ] **Step 3:** 구현 (리샘플은 `Image.NEAREST`)
- [ ] **Step 4:** PASS
- [ ] **Step 5:** 커밋

### Task 8: 공통 팔레트 + 기존 원화 일괄 보정

**Files:**
- Create: `tools/extract_palette.py`, `assets/palette-v14.json`, `tools/anim_sheet.py`(스크래치패드 `sheets.py`를 정식 도구로: 행마다 단일 배율, 발 기준선 정렬)
- Modify: `ASSET_SPEC.md` (기준 원화·머리 px·팔레트·외곽선 규칙 절 추가)
- Create: `assets/player/v14/*`, `assets/enemies/v14/*` (보정 결과)
- Test: `tests/test_rebuilt_art.py`

- [ ] **Step 1:** `extract_palette.py`: 주인공 idle 프레임에서 빈도 상위 20색 + 적 대표색 4개(검병 갈색, 창병 청록, 파수꾼, 수문장 — 각 현 원화 최빈 의상색) = 24색을 `palette-v14.json`으로
- [ ] **Step 2:** 테스트 `test_v14_body_height_matches_legacy_reference` — v14 모든 동작의 `referenceBodyHeight`가 legacy idle과 같고, 모든 프레임 머리 높이 편차 ≤ 2px; `test_v14_uses_palette_only`
- [ ] **Step 3:** 모든 기존 캐릭터 시트(주인공 전 동작 + 공중 3연격 + 적 5종)에 `normalize_sheet` 적용, 기존 rect/duration은 유지하고 크기·팔레트·외곽선만 바꿔 `v14/`에 저장
- [ ] **Step 4:** PASS, `ART_SET='v14'`로 `product_preview.py` 캡처 + `anim_sheet.py` 시트로 크기 튐 제거 확인. 화면이 망가지면 그 동작만 v14에서 빼고 기록
- [ ] **Step 5:** 커밋. **2일차 끝: 크기 튐 제거판**

---

## 3~5일차 — GPT 협업 원화

### Task 9: 생성 요청 파일

**Files:**
- Create: `prompts/art-v14/README.md` (주고받는 규칙: 요청 md → GPT가 `assets/incoming/<id>-raw.png` 저장, 후처리 금지, 재요청 절 추가 방식)
- Create: `prompts/art-v14/player-attack1.md`, `player-attack2.md`, `player-attack3.md`, `player-run.md`, `player-jump.md`, `player-hurt.md`, `sword-{idle,walk,chop,hurt,parried,death}.md`, `spear-{idle,walk,thrust,sweep,hurt,parried,death}.md`

각 파일 고정 항목: 첨부 기준 이미지 경로(주인공 idle 원본 + 해당 동작의 legacy 시트), 격자(예: 4×2, 셀 크기), 투명 배경, 자세별 1줄 설명(내딛는 발·스미어·예비동작 2~3분할 등 spec 6.4 내용), 금지(배경 알파, 칼 방향 반전, 얼굴 디테일, 셀 밖으로 나간 칼), 저장 파일명, 보정 CLI 인자(`--grid --head-px --durations`).

- [ ] **Step 1:** 주인공 6개부터 작성 → 사용자가 GPT에 전달
- [ ] **Step 2:** 검병·창병 13개 작성
- [ ] **Step 3:** 커밋

### Task 10: 원화 받기 → 보정 → 등록 → 검사 (동작마다 반복)

- [ ] **Step 1:** `assets/incoming/<id>-raw.png` 도착 확인
- [ ] **Step 2:** `normalize_sprites.py` 실행, `check_sheet` 경고 0개여야 다음으로
- [ ] **Step 3:** `anim_sheet.py`로 legacy와 나란히 시트 → 사용자에게 보여주고 채택/재요청 (재요청은 요청 md에 "재요청 n: 사유" 추가)
- [ ] **Step 4:** 채택 시 v14 JSON 등록. 기존 grip/tip(칼 위치)은 새 프레임에서 다시 측정해 기록(칼은 지금처럼 별도 이미지)
- [ ] **Step 5:** 전체 테스트 PASS(좌표 기반 테스트는 새 기준점으로 갱신, 판정 수치 불변)
- [ ] **Step 6:** 커밋 (동작 단위)

순서: 주인공 attack1→2→3→run→jump→hurt, 그다음 검병, 창병. **5일차 종료 시점에 적 원화가 미완이면 해당 적은 Task 8의 보정판으로 확정**.

---

## 6일차 — 마감

### Task 11: 전체 검증과 문서

- [ ] **Step 1:** `py -3 -m unittest discover -s tests` 전부 PASS
- [ ] **Step 2:** `tools/product_preview.py --out verification/art-v14/after` 와 `ART_SET='legacy'` 전 캡처 `.../before` 생성, 같은 화면 비교
- [ ] **Step 3:** 실제 플레이 1판(정규) — 사용자 확인 필요(손맛·가독성은 자동 판정 불가)
- [ ] **Step 4:** `ART_DIRECTION.md`, `DEVLOG.md`, `IMPLEMENTATION_STATUS.md`, `.memoc/session-summary.md` 갱신. 보정만 적용된 캐릭터(파수꾼·수문장·보스)를 "부분 통일"로 명시
- [ ] **Step 5:** `ART_SET='v14'` 기본값 확정 후 커밋
