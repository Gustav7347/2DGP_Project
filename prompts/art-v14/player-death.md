# 주인공 쓰러짐

- 저장: `assets/incoming/player-death-raw.png` (후처리 없이 원본 그대로)
- 첨부할 이미지: `prompts/art-v14/ref/hero-stand.png`, `prompts/art-v14/ref/legacy-hero-misc.png`, `assets/incoming/player-attack2-raw.png`
- 보정 명령(Claude가 실행, 인물 크기를 기준 시트와 비교해 --scale/--body-height 조정): `py -3 tools/normalize_sprites.py assets/incoming/player-death-raw.png --grid 4x2 --name death --scale 1 --body-height 278 --durations 90,100,120,140,160,180 --out assets/player/v14 --json animations.json`

## GPT에게 보낼 요청문

```
Create ONE sprite sheet: hero death: struck down and collapsing.
Serious East Asian swordsman side-scrolling pixel art for the game '벼랑 아래 칼날'. SIMPLE style: large flat colour masses, 2-3 shades per material, faces hidden or shadowed (no detailed facial features, no muscle rendering), crisp hand-placed pixel clusters, dark 1px outline. Match the attached reference's pixel density, palette mood and level of detail exactly, and match the figure scale of the attached player-attack2-raw.png.

The character is the attached hero: conical straw hat hiding the face, navy martial outfit, red sash, grey travel cloak, wrapped forearms and shins, long straight sword.

HARD RULES
- Fully transparent background (real alpha). No white/grey backdrop, no ground shadow, no floor line, no text, no frame numbers, no borders.
- One sheet of equal square cells, poses in reading order (left→right, top→bottom). Every cell holds exactly one full figure; nothing (blade tip, cloak, weapon) crosses a cell edge.
- Same scale in every cell, identical to player-attack2-raw.png: about 290 px from head/hat top to boot sole when standing.
- Character faces RIGHT in every cell. The weapon is held consistently; its direction must not flip between cells.
- No two cells may be the same drawing: every cell shows a visibly different body position.
- Leave any unused trailing cells fully transparent. No stray coloured pixels outside the figure.

POSES (6 cells, 4 columns x 2 rows, last 2 cells empty; timing in ms only for your understanding of rhythm):
1. [90 ms] hit hard: torso jolts back, sword arm dropping
2. [100 ms] knees buckle, sword tip touches the ground
3. [120 ms] falling to one knee, head bowed under the hat
4. [140 ms] toppling forward, free hand reaching to the ground
5. [160 ms] on the ground on his side, hat tilted, sword beside him
6. [180 ms] lying still face down, hat fallen beside the head, sword flat on the ground

IMPORTANT: six clearly different poses (the old version repeated poses). Lying poses lie on the same ground line as the standing feet. No blood.
```
