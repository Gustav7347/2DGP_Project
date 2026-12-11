# 창병 창 던져 올리기

- 저장: `assets/incoming/spear-drop-raw.png` (후처리 없이 원본 그대로)
- 첨부할 이미지: `prompts/art-v14/ref/hero-stand.png`, `prompts/art-v14/ref/legacy-spear.png`, `assets/incoming/spear-idle-raw.png`
- 보정 명령(Claude가 실행, 인물 크기를 기준 시트와 비교해 --scale/--body-height 조정): `py -3 tools/normalize_sprites.py assets/incoming/spear-drop-raw.png --grid 4x2 --name rebuilt-spear-drop --scale 1 --body-height 290 --durations 242,218,240,80,32,88,225,475 --out assets/enemies/v14 --json rebuilt-animations.json --anchor-colour 95,55,50`

## GPT에게 보낼 요청문

```
Create ONE sprite sheet: 창병 창 던져 올리기
Serious East Asian swordsman side-scrolling pixel art for the game '벼랑 아래 칼날'. SIMPLE style: large flat colour masses, 2-3 shades per material, faces hidden or shadowed (no detailed facial features, no muscle rendering), crisp hand-placed pixel clusters, dark 1px outline. Match the attached reference's pixel density, palette mood and level of detail exactly, and match the figure scale of the attached spear-idle-raw.png.

Enemy SPEARMAN of the rival school, same game. Simple style like the hero: ponytail, black cloth mask over lower face, TEAL-GREEN sleeveless jacket with dark red sash, grey trousers, wrapped shins, LONG spear held in both hands. Silhouette: tall and lean, the spear is longer than the body.

HARD RULES
- Fully transparent background (real alpha). No white/grey backdrop, no ground shadow, no floor line, no text, no frame numbers, no borders.
- One sheet of equal square cells, poses in reading order (left→right, top→bottom). Every cell holds exactly one full figure; nothing (blade tip, cloak, weapon) crosses a cell edge.
- Same scale in every cell, identical to spear-idle-raw.png: about 290 px from head/hat top to boot sole when standing.
- Character faces RIGHT in every cell. The weapon is held consistently; its direction must not flip between cells.
- No two cells may be the same drawing: every cell shows a visibly different body position.
- Leave any unused trailing cells fully transparent. No stray coloured pixels outside the figure.

POSES (8 cells, 4 columns x 2 rows; timing in ms only for your understanding of rhythm):
1. [242 ms] guard, spear level in both hands
2. [218 ms] shift grip: spear drawn back, weight on rear leg
3. [240 ms] TELL (held long): spear raised high in the right hand, point up-forward, body coiled to throw upward — the warning
4. [80 ms] throw: arm whipping up, spear leaving the hand going UP
5. [32 ms] IMPACT / RELEASE (the attack lands on this cell): spear GONE from the hands, right arm fully extended up-forward, empty open hand
6. [88 ms] empty-handed, arm still extended, watching upward
7. [225 ms] empty-handed recover
8. [475 ms] empty-handed guard stance, fists ready

No smear arcs or sparks (the game draws effects).
The game draws the falling spear itself: do NOT draw the thrown spear anywhere in cells 5-8.
```
