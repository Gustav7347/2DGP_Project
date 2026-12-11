# 주인공 멈춤 · 달리다 공격 준비 (3칸)

- 저장: `assets/incoming/player-brake-ready-raw.png` (후처리 없이 원본 그대로)
- 첨부할 이미지: `prompts/art-v14/ref/hero-stand.png`, `prompts/art-v14/ref/legacy-hero-misc.png`, `assets/incoming/player-run-raw.png`, `assets/incoming/player-attack2-raw.png`
- 보정 명령(Claude가 실행, 인물 크기를 기준 시트와 비교해 --scale/--body-height 조정): `(Claude가 원본을 칸 1과 칸 2-3으로 나눠 brake·run-ready로 따로 보정한 뒤 tools/register_grip.py와 plantX 등록)`

## 게임이 쓰는 곳

- 칸 1 `brake`(67ms): 달리다 멈추는 순간 한 프레임.
- 칸 2-3 `run-ready`(33·33ms): 달리다 공격을 누르면 1타 직전에 끼는 두 프레임. 앞발 위치(`plantX`)를 1타 첫 칸과 맞춘다(가로 튐 방지).

## GPT에게 보낼 요청문

```
Create ONE sprite sheet: hero transition poses: stopping from a run, then drawing into the first cut.
Serious East Asian swordsman side-scrolling pixel art for the game '벼랑 아래 칼날'. SIMPLE style: large flat colour masses, 2-3 shades per material, faces hidden or shadowed (no detailed facial features, no muscle rendering), crisp hand-placed pixel clusters, dark 1px outline. Match the attached reference's pixel density, palette mood and level of detail exactly, and match the figure scale of the attached player-attack2-raw.png.

The character is the attached hero: conical straw hat hiding the face, navy martial outfit, red sash, grey travel cloak, wrapped forearms and shins, long straight sword.

HARD RULES
- Fully transparent background (real alpha). No white/grey backdrop, no ground shadow, no floor line, no text, no frame numbers, no borders.
- One sheet of equal square cells, poses in reading order (left→right, top→bottom). Every cell holds exactly one full figure; nothing (blade tip, cloak, weapon) crosses a cell edge.
- Same scale in every cell, identical to player-attack2-raw.png: about 290 px from head/hat top to boot sole when standing.
- Character faces RIGHT in every cell. The weapon is held consistently; its direction must not flip between cells.
- No two cells may be the same drawing: every cell shows a visibly different body position.
- Leave any unused trailing cells fully transparent. No stray coloured pixels outside the figure.

POSES (3 cells in ONE row of a 4x1 sheet, 4th cell empty; timing in ms only for your understanding of rhythm):
1. [67 ms] BRAKE: stopping from a run, front foot planted ahead and skidding, body leaning back, cloak swinging forward past the body, sword low-forward
2. [33 ms] READY 1: front foot planted (same place as cell 1), both hands bring the sword up in front of the chest, blade angled up-forward
3. [33 ms] READY 2: front foot still planted, sword raised up over the right shoulder ready for a downward cut, weight on the front foot

IMPORTANT: in all three cells the FRONT foot is planted on the ground at the same spot under the body; only the upper body, back leg and sword move. Match the run (player-run-raw.png) and the first cut (player-attack2-raw.png) so the transition is seamless.
```
