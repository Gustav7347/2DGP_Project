# 주인공 패링 (세워 막기 → 옆으로 쳐내기)

- 저장: `assets/incoming/player-parry-raw.png` (후처리 없이 원본 그대로)
- 첨부할 이미지: `prompts/art-v14/ref/hero-stand.png`, `prompts/art-v14/ref/legacy-hero-attacks.png`, `assets/incoming/player-attack2-raw.png`(크기·화풍 기준)
- 보정 명령(Claude가 실행, 인물 크기를 2타와 비교해 --scale 조정): `py -3 tools/normalize_sprites.py assets/incoming/player-parry-raw.png --grid 4x2 --name parry --scale 1 --body-height 278 --durations 35,35,50,70,65,85,35,45 --out assets/player/v14 --json animations.json` → `tools/register_grip.py`로 칼 등록 (부딪힘 불꽃이 3번 칸 칼 위치에 그려지므로 3번 칸은 반드시 눈으로 확인)

## 게임이 칸을 쓰는 순서 (`motion.parry_pose_time`)

- 막을 공격이 없을 때: 1 → 2(0.18초 유지) → 5
- 패링 성공: 2 → 3(부딪힘) → 6 → 4 → 7 → 5
- 8번 칸은 현재 어느 상황에서도 보이지 않는다(7과 5 사이 중간 자세로 채움).

## GPT에게 보낼 요청문

```
Create ONE sprite sheet: hero sword parry: raise the blade upright to block, then sweep the enemy blade aside.
Serious East Asian swordsman side-scrolling pixel art for the game '벼랑 아래 칼날'. SIMPLE style: large flat colour masses, 2-3 shades per material, faces hidden or shadowed (no detailed facial features, no muscle rendering), crisp hand-placed pixel clusters, dark 1px outline. Match the attached hero reference's pixel density, palette mood and level of detail exactly, and match the figure scale of the attached player-attack2-raw.png.

The character is the attached hero: conical straw hat hiding the face, navy martial outfit, red sash, grey travel cloak, wrapped forearms and shins, long straight sword.

HARD RULES
- Fully transparent background (real alpha). No white/grey backdrop, no ground shadow, no floor line, no text, no frame numbers, no borders.
- One sheet: 4 columns x 2 rows of equal square cells, poses in reading order (left→right, top→bottom). Every cell holds exactly one full figure; nothing (blade tip, cloak) crosses a cell edge.
- Same scale in every cell, identical to player-attack2-raw.png: about 290 px from hat top to boot sole when standing. Feet touch the bottom of the cell area at the same height in every cell.
- Character faces RIGHT in every cell. The sword is held in front of the body; blade edge/direction must not flip between cells.
- No two cells may be the same drawing: every cell shows a visibly different body position.
- Leave any unused trailing cells fully transparent. No stray coloured pixels outside the figure.
- Draw ONLY the character and the sword: NO sparks, NO flash, NO smear arcs, NO motion lines (the game draws the clash spark and effects itself).

IMPORTANT: the game does NOT play these cells left to right. On a successful parry it shows them in this order: 2 → 3 → 6 → 4 → 7 → 5. Each cell must therefore flow into the next one in THAT order. Without a hit it shows 1 → 2 → 5.

POSES (8 cells in reading order; timing in ms only for your understanding of rhythm):
1. [35 ms] READY: weight drops, both hands start pulling the sword up toward the chest, blade still angled forward
2. [35 ms] BLOCK (held up to 0.18 s, the most important pose): blade UPRIGHT in front of the face/chest, both hands on the hilt, edge facing forward, knees bent, back foot braced; solid and calm
3. [50 ms] CONTACT (the enemy blade hits here): same upright blade but pushed 6-10 px back toward the body, upper body rocks back slightly, back heel digs in; clearly different from cell 2
4. [70 ms] SWEEP: body twists forward, the sword sweeps OUT to the side and forward, blade now near horizontal, weight moving onto the front foot
5. [65 ms] RECOVER: return to the normal ready guard (sword low-forward, same height as the idle stance)
6. [85 ms] TURN ASIDE: from the contact pose the blade tilts outward (about 30-45 degrees from upright), pushing the enemy blade away; first moment of the sweep
7. [35 ms] FINISH: the sweep ends, blade stopped low in front, front knee bent, cloak swinging after the body
8. [45 ms] SETTLE: halfway between cell 7 and cell 5, weight coming back to centre
```

## 재요청 1 (2026-12-08, 교차검증)

사유: 사용자 플레이에서 동작이 부자연스럽다. 게임이 실제로 보여 주는 순서(성공 2→3→6→4→7→5, 실패 1→2→5)로 삿갓 중심 이동을 재면(화면 px, 키 148 기준) 2→3(부딪힘) 34, 3→6 38, 1→2 25다. 옛 원화는 8, 22, 10이고 요청문은 3번에서 6–10 px만 밀리라고 했다. 부딪힘 순간 몸 전체가 튀어 패링 정지(0.13초) 동안 어색한 자세가 보인다.

- 저장: `assets/incoming/player-parry-raw2.png`
- 첨부: `prompts/art-v14/ref/hero-stand.png`, `assets/incoming/player-parry-raw.png`(같은 인물·화풍·칸 순서), `assets/incoming/player-attack2-raw.png`(크기)
- 보정: 위 보정 명령에서 입력만 `player-parry-raw2.png`.
- 합격 기준(Claude 측정 + Codex 별도 검토 둘 다 통과): 성공 순서의 이웃한 두 칸 사이 삿갓 중심 이동 12 px 이하(화면), 2→3은 3–8 px 뒤로, 허리띠 중심 이동 8 px 이하, 3번 칸 칼은 세운 채 얼굴·가슴 앞.

```
Redo of the hero parry sheet. Same hero, same style, same 4x2 layout, same 8 poses in the same cell order as the attached player-parry-raw.png. Figure size like player-attack2-raw.png (about 290 px hat top to boot sole when standing; call it H).

The game plays the cells in this order on a successful parry: 2 → 3 → 6 → 4 → 7 → 5 (and 1 → 2 → 5 without a hit). In the previous sheet the whole body jumped between these cells (the hat moved about 0.23 H from cell 2 to cell 3). This time the parry is done with the ARMS and the SWORD while the body stays planted:
- ONE stance for all 8 cells: the same low, wide stance, feet in the same place in every cell (front foot and back foot do not move except the back heel lifting/digging in). Knees stay bent the same amount; the hero never stands up.
- Between any two cells that follow each other in the play order above, the hat moves at most 0.08 H and the red sash at most 0.05 H.
- Cell 2 → cell 3 (the clash, held on screen for a moment): the upright blade and both hands are pushed back toward the face by about 0.04 H, the shoulders rock back by the same small amount, the hat moves back only 0.02-0.05 H. Same blade angle (upright), same hand grip.
- Cell 3 → 6 → 4 → 7: the blade turns out and sweeps forward-down in steps (upright → about 40° out → near horizontal → low in front). The torso twists a little forward with it; the hips stay over the same spot.
- Cell 1: hands start rising from the low guard; cell 5 and cell 8: back in the low ready guard.
- No sparks, flashes, smear arcs or motion lines. Fully transparent background, nothing crosses a cell edge, no two cells the same drawing.
```

## 재요청 2 (2026-12-08, 교차검증 2회차)

1회차 `player-parry-raw2.png`: 발·자세는 8칸 모두 같아 몸이 잘 고정됐다. 하지만 2→3에서 상체가 뒤로 크게 젖혀(삿갓 이동 화면 27 px, Codex 자체 측정도 기준 초과) 3→6에서 다시 37 px 돌아온다. 2·3번만 다시 그리게 한다.

- 저장: `assets/incoming/player-parry-raw3.png`
- 첨부: `assets/incoming/player-parry-raw2.png`(그대로 유지할 기준), `prompts/art-v14/ref/hero-stand.png`

```
Edit of the attached player-parry-raw2.png. Keep the same sheet size, layout and cells 1, 4, 5, 6, 7, 8 EXACTLY as they are (pixel for pixel if possible). Redraw only cells 2 and 3:
- Cell 2 (BLOCK): same stance, feet, hips and torso as cell 6 of the attached sheet; head and hat in the SAME position as in cell 6. Only the arms and sword differ: blade upright in front of the face, both hands on the hilt at chest height.
- Cell 3 (CLASH): identical to the new cell 2 except the two hands and the upright blade are pushed back toward the face by about 10 px, and the hat moves back by at most 8 px. The torso does NOT lean back; hips, legs and feet do not move at all.
- Same style, colours, outline and scale. Fully transparent background, nothing crosses a cell edge, no sparks or effects.
```

## 재요청 3 (2026-12-08, 칸 단위 교체)

시트 전체를 다시 그리면 유지할 칸까지 바뀌므로, 2회차까지의 결과를 `assets/incoming/player-parry-raw2-edit.png`(raw2에서 3번 칸을 2번 상체를 뒤로 12 px 민 그림으로 만들고, 4·6번 칸을 맞바꾼 사본)로 정리했다. Codex 별도 검토 결과 발·삿갓·허리띠 이동은 통과, 남은 실패는 둘이다: 3번 칸에서 칼과 얼굴 사이가 좁아지지 않음, 4번 칸 칼이 거의 수평이 아님(약 28°). 두 칸만 한 장씩 그려 Claude가 발 기준으로 맞춰 끼운다.

- 저장: `assets/incoming/player-parry-cell3-raw.png`, `assets/incoming/player-parry-cell4-raw.png` (각 443×443, 한 인물)
- 첨부: `prompts/art-v14/ref/parry-cell2.png`, `prompts/art-v14/ref/parry-cell4.png`

```
(A) cell 3, CLASH. Start from the attached parry-cell2.png and keep everything identical — canvas size 443x443, scale, stance, feet, legs, hips, torso, cloak, hat position — except: both hands and the upright sword are pulled back TOWARD THE FACE by about 14 px, so the gap between the blade and the hat/face is clearly narrower than in parry-cell2.png; the elbows bend a little more. The hat moves back at most 4 px. Blade stays upright. Transparent background, no effects.

(B) cell 4, SWEEP. Start from the attached parry-cell4.png and keep everything identical — canvas 443x443, scale, stance, feet, legs, torso, hat, cloak — except the sword: rotate the blade around the hands so it points forward and only about 10 degrees above horizontal (now it is about 28 degrees). Hands stay where they are. Transparent background, no effects.
```
