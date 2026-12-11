# 주인공 공중 3타 (돌진 베기)

- 저장: `assets/incoming/player-aircut3-raw.png` (후처리 없이 원본 그대로)
- 첨부할 이미지: `prompts/art-v14/ref/hero-stand.png`, `prompts/art-v14/ref/legacy-hero-aircuts.png`, `assets/incoming/player-attack2-raw.png`
- 보정 명령(Claude가 실행, 인물 크기를 기준 시트와 비교해 --scale/--body-height 조정): `py -3 tools/normalize_sprites.py assets/incoming/player-aircut3-raw.png --grid 4x2 --name air-cut-3 --scale 1 --body-height 278 --durations 57,64,62,52,46,86,112,171 --out assets/player/v14 --json air-cuts.json`

## GPT에게 보낼 요청문

```
Create ONE sprite sheet: hero AIRBORNE finisher: horizontal lunging cut while in the air.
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
1. [57 ms] airborne, knees tucked, blade low-forward
2. [64 ms] blade pulled back to the hip, body compact
3. [62 ms] coil: shoulders turned away, cloak flaring
4. [52 ms] body starts stretching forward, blade low horizontal
5. [46 ms] IMPACT (the hit lands on this cell): body fully stretched almost horizontal, sword arm extended straight forward at chest height, blade level, cloak streaming back
6. [86 ms] still extended, blade level, legs trailing
7. [112 ms] recover: knees tuck, blade low
8. [171 ms] airborne ready, like cell 1

IMPORTANT: the hero is in the AIR in every cell: feet never touch a floor. No smear arcs (the game draws the slash effect).
```
