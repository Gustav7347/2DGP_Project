# 보스 2페이즈 전환

- 저장: `assets/incoming/boss-phase-raw.png` (후처리 없이 원본 그대로)
- 첨부할 이미지: `prompts/art-v14/ref/hero-stand.png`, `prompts/art-v14/ref/legacy-boss.png`, `assets/incoming/sword-chop-raw.png`
- 보정 명령(Claude가 실행, 인물 크기를 기준 시트와 비교해 --scale/--body-height 조정): `py -3 tools/normalize_sprites.py assets/incoming/boss-phase-raw.png --grid 4x1 --name rebuilt-boss-phase --scale 1 --body-height 290 --durations 240,360,420,180 --out assets/enemies/v14 --json rebuilt-animations.json --anchor-colour 120,30,35`

## GPT에게 보낼 요청문

```
Create ONE sprite sheet: 보스 2페이즈 전환
Serious East Asian swordsman side-scrolling pixel art for the game '벼랑 아래 칼날'. SIMPLE style: large flat colour masses, 2-3 shades per material, faces hidden or shadowed (no detailed facial features, no muscle rendering), crisp hand-placed pixel clusters, dark 1px outline. Match the attached reference's pixel density, palette mood and level of detail exactly, and match the figure scale of the attached sword-chop-raw.png.

Enemy BOSS: the dojo master of the rival school, same game. Simple style like the hero: black topknot, face hidden by a black cloth mask (no features), long DARK RED layered robe over black under-robe, black wide trousers, brown wrapped forearms and boots, one long slightly curved sword held in BOTH hands. Silhouette: broad shoulders, heavy robe hem, no hat, no cloak.

HARD RULES
- Fully transparent background (real alpha). No white/grey backdrop, no ground shadow, no floor line, no text, no frame numbers, no borders.
- One sheet of equal square cells, poses in reading order (left→right, top→bottom). Every cell holds exactly one full figure; nothing (blade tip, cloak, weapon) crosses a cell edge.
- Same scale in every cell, identical to sword-chop-raw.png: about 290 px from head/hat top to boot sole when standing.
- Character faces RIGHT in every cell. The weapon is held consistently; its direction must not flip between cells.
- No two cells may be the same drawing: every cell shows a visibly different body position.
- Leave any unused trailing cells fully transparent. No stray coloured pixels outside the figure.

POSES (4 cells, 4 columns x 1 row; timing in ms only for your understanding of rhythm):
1. [240 ms] head bowed, crouched low, blade low
2. [360 ms] rising, blade at the side
3. [420 ms] standing tall, free hand raised in a defiant gesture, blade held out
4. [180 ms] new stance: lower and wider, blade forward

The boss wears the mask in every cell. No smear arcs or sparks (the game draws effects).
```
