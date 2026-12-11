# 보스 돌진 찌르기

- 저장: `assets/incoming/boss-rush-raw.png` (후처리 없이 원본 그대로)
- 첨부할 이미지: `prompts/art-v14/ref/hero-stand.png`, `prompts/art-v14/ref/legacy-boss.png`, `assets/incoming/sword-chop-raw.png`
- 보정 명령(Claude가 실행, 인물 크기를 기준 시트와 비교해 --scale/--body-height 조정): `py -3 tools/normalize_sprites.py assets/incoming/boss-rush-raw.png --grid 4x2 --name rebuilt-boss-rush --scale 1 --body-height 290 --durations 236,213,231,80,40,80,250,470 --out assets/enemies/v14 --json rebuilt-animations.json --anchor-colour 120,30,35`

## GPT에게 보낼 요청문

```
Create ONE sprite sheet: 보스 돌진 찌르기
Serious East Asian swordsman side-scrolling pixel art for the game '벼랑 아래 칼날'. SIMPLE style: large flat colour masses, 2-3 shades per material, faces hidden or shadowed (no detailed facial features, no muscle rendering), crisp hand-placed pixel clusters, dark 1px outline. Match the attached reference's pixel density, palette mood and level of detail exactly, and match the figure scale of the attached sword-chop-raw.png.

Enemy BOSS: the dojo master of the rival school, same game. Simple style like the hero: black topknot, face hidden by a black cloth mask (no features), long DARK RED layered robe over black under-robe, black wide trousers, brown wrapped forearms and boots, one long slightly curved sword held in BOTH hands. Silhouette: broad shoulders, heavy robe hem, no hat, no cloak.

HARD RULES
- Fully transparent background (real alpha). No white/grey backdrop, no ground shadow, no floor line, no text, no frame numbers, no borders.
- One sheet of equal square cells, poses in reading order (left→right, top→bottom). Every cell holds exactly one full figure; nothing (blade tip, cloak, weapon) crosses a cell edge.
- Same scale in every cell, identical to sword-chop-raw.png: about 290 px from head/hat top to boot sole when standing.
- Character faces RIGHT in every cell. The weapon is held consistently; its direction must not flip between cells.
- No two cells may be the same drawing: every cell shows a visibly different body position.
- Leave any unused trailing cells fully transparent. No stray coloured pixels outside the figure.

POSES (8 cells, 4 columns x 2 rows; timing in ms only for your understanding of rhythm):
1. [236 ms] guard
2. [213 ms] settle weight back, blade drawn to the hip
3. [231 ms] crouch low, front knee bent, coiled to dash
4. [80 ms] launch: body low and forward, robe streaming back
5. [40 ms] IMPACT (the hit lands on this cell): full lunge, both arms extended, blade straight forward at chest height
6. [80 ms] just after: lunge held, blade still forward
7. [250 ms] recover: pull back upright
8. [470 ms] guard

The boss wears the mask in every cell. No smear arcs or sparks (the game draws effects).
Cell 5 is the IMPACT cell: the blade tip must be clearly visible there.
```
