# 수로병 낮게 휘두르기

- 저장: `assets/incoming/floodguard-sweep-raw.png` (후처리 없이 원본 그대로)
- 첨부할 이미지: `prompts/art-v14/ref/hero-stand.png`, `prompts/art-v14/ref/legacy-floodguard.png`, `assets/incoming/sword-chop-raw.png`
- 보정 명령(Claude가 실행, 인물 크기를 기준 시트와 비교해 --scale/--body-height 조정): `py -3 tools/normalize_sprites.py assets/incoming/floodguard-sweep-raw.png --grid 4x2 --name rebuilt-floodguard-sweep --scale 1 --body-height 290 --durations 229,207,224,80,44,76,210,490 --out assets/enemies/v14 --json rebuilt-animations.json --anchor-colour 85,100,90`

## GPT에게 보낼 요청문

```
Create ONE sprite sheet: 수로병 낮게 휘두르기
Serious East Asian swordsman side-scrolling pixel art for the game '벼랑 아래 칼날'. SIMPLE style: large flat colour masses, 2-3 shades per material, faces hidden or shadowed (no detailed facial features, no muscle rendering), crisp hand-placed pixel clusters, dark 1px outline. Match the attached reference's pixel density, palette mood and level of detail exactly, and match the figure scale of the attached sword-chop-raw.png.

Enemy FLOODGUARD (armoured waterway spearman), same game. Simple style like the hero: round iron helmet, face shadowed (no features), heavy DARK lamellar armour, GREY-GREEN waist cloth hanging in front, grey wrapped arms and shins, a long spear with a leaf-shaped steel head held in both hands. Silhouette: stocky and heavy, broad.

HARD RULES
- Fully transparent background (real alpha). No white/grey backdrop, no ground shadow, no floor line, no text, no frame numbers, no borders.
- One sheet of equal square cells, poses in reading order (left→right, top→bottom). Every cell holds exactly one full figure; nothing (blade tip, cloak, weapon) crosses a cell edge.
- Same scale in every cell, identical to sword-chop-raw.png: about 290 px from head/hat top to boot sole when standing.
- Character faces RIGHT in every cell. The weapon is held consistently; its direction must not flip between cells.
- No two cells may be the same drawing: every cell shows a visibly different body position.
- Leave any unused trailing cells fully transparent. No stray coloured pixels outside the figure.

POSES (8 cells, 4 columns x 2 rows; timing in ms only for your understanding of rhythm):
1. [229 ms] guard, spear angled up
2. [207 ms] spear drawn back low
3. [224 ms] coil, weight back
4. [80 ms] step in, spear swinging forward low
5. [44 ms] IMPACT (the hit lands on this cell): low horizontal sweep, spear shaft level at knee height, head far forward
6. [76 ms] just after: spear past the front
7. [210 ms] recover
8. [490 ms] guard

No smear arcs or sparks (the game draws effects).
Cell 5 is the IMPACT cell: the weapon tip must be clearly visible there.
```
