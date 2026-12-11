# 주인공 공중 1타 (내려베기)

- 저장: `assets/incoming/player-aircut1-raw.png` (후처리 없이 원본 그대로)
- 첨부할 이미지: `prompts/art-v14/ref/hero-stand.png`, `prompts/art-v14/ref/legacy-hero-aircuts.png`, `assets/incoming/player-attack2-raw.png`
- 보정 명령(Claude가 실행, 인물 크기를 기준 시트와 비교해 --scale/--body-height 조정): `py -3 tools/normalize_sprites.py assets/incoming/player-aircut1-raw.png --grid 4x2 --name air-cut-1 --scale 1 --body-height 278 --durations 53,60,53,44,40,55,70,95 --out assets/player/v14 --json air-cuts.json`

## GPT에게 보낼 요청문

```
Create ONE sprite sheet: hero AIRBORNE first cut: diagonal downward slash while in the air.
Serious East Asian swordsman side-scrolling pixel art for the game '벼랑 아래 칼날'. SIMPLE style: large flat colour masses, 2-3 shades per material, faces hidden or shadowed (no detailed facial features, no muscle rendering), crisp hand-placed pixel clusters, dark 1px outline. Match the attached reference's pixel density, palette mood and level of detail exactly, and match the figure scale of the attached player-attack2-raw.png.

The character is the attached hero: conical straw hat hiding the face, navy martial outfit, red sash, grey travel cloak, wrapped forearms and shins, long straight sword.

HARD RULES
- Fully transparent background (real alpha). No white/grey backdrop, no ground shadow, no floor line, no text, no frame numbers, no borders.
- One sheet of equal square cells, poses in reading order (left→right, top→bottom). Every cell holds exactly one full figure; nothing (blade tip, cloak, weapon) crosses a cell edge.
- Same scale in every cell, identical to player-attack2-raw.png: about 290 px from head/hat top to boot sole when standing.
- Character faces RIGHT in every cell. The weapon is held consistently; its direction must not flip between cells.
- No two cells may be the same drawing: every cell shows a visibly different body position.
- Leave any unused trailing cells fully transparent. No stray coloured pixels outside the figure.

POSES (8 cells, 4 columns x 2 rows; timing in ms only for your understanding of rhythm):
1. [53 ms] airborne, knees tucked, sword low-forward (same as the jump apex)
2. [60 ms] wind-up: blade swings back over the rear shoulder
3. [53 ms] blade high behind the head, body coiled
4. [44 ms] blade sweeping down-forward through the front
5. [40 ms] IMPACT (the hit lands on this cell): arm fully extended down-forward, blade pointing diagonally down past the knees, body leaning into the cut
6. [55 ms] follow-through: blade low in front
7. [70 ms] recover: blade returning, knees tucking again
8. [95 ms] airborne ready, like cell 1 but cloak settling

IMPORTANT: the hero is in the AIR in every cell: feet never touch a floor, legs tucked or trailing. No smear arcs (the game draws the slash effect).
```
