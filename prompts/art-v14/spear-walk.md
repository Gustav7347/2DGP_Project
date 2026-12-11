# 창병 걷기

- 저장: `assets/incoming/spear-walk-raw.png` (후처리 없이 원본 그대로)
- 첨부할 이미지: `prompts/art-v14/ref/hero-stand.png`, `prompts/art-v14/ref/legacy-spear.png`
- 보정 명령(Claude가 실행): `py -3 tools/normalize_sprites.py assets/incoming/spear-walk-raw.png --grid 4x2 --name rebuilt-spear-walk --scale 1 --body-height 220 --durations 138,150,206,131,138,150,206,131 --out assets/enemies/v14 --json rebuilt-animations.json`

## GPT에게 보낼 요청문

```
Create ONE sprite sheet: 창병 걷기.
Serious East Asian swordsman side-scrolling pixel art for the game '벼랑 아래 칼날'. SIMPLE style: large flat colour masses, 2-3 shades per material, faces hidden or shadowed (no detailed facial features, no muscle rendering), crisp hand-placed pixel clusters, dark 1px outline. Match the attached hero reference's pixel density, palette mood and level of detail exactly.

Enemy SPEARMAN of the rival school, same game. Simple style like the hero: ponytail, black cloth mask over lower face, TEAL-GREEN sleeveless jacket with dark red sash, grey trousers, wrapped shins, LONG spear held in both hands. Silhouette: tall and lean, the spear is longer than the body.

HARD RULES
- Fully transparent background (real alpha). No white/grey backdrop, no ground shadow, no floor line, no text, no frame numbers, no borders.
- One sheet: 4 columns x 2 rows of 320x320 px cells, poses in reading order (left→right, top→bottom). Every cell holds exactly one full figure; nothing (blade tip, cloak) crosses a cell edge.
- Same scale in every cell: standing height from top of head/hat to boot sole = 220 px. Feet of a grounded pose touch the cell's bottom 12 px band.
- Character faces RIGHT in every cell. The sword is in the RIGHT hand in front of the body; blade edge/direction must not flip between cells.
- No two cells may be the same drawing: every cell shows a visibly different body position.
- Leave any unused trailing cells fully transparent.

POSES (8 cells, same order; timing in ms only for your understanding of rhythm):
1. [138 ms] right foot contact
2. [150 ms] weight on right
3. [206 ms] passing
4. [131 ms] left toe off
5. [138 ms] left foot contact
6. [150 ms] weight on left
7. [206 ms] passing
8. [131 ms] right toe off
```
