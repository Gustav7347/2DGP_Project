# 상급 검병 돌진베기

- 저장: `assets/incoming/sentinel-rush-raw.png` (후처리 없이 원본 그대로)
- 첨부할 이미지: `prompts/art-v14/ref/hero-stand.png`, `prompts/art-v14/ref/legacy-sentinel.png`, `assets/incoming/sword-chop-raw.png`
- 보정 명령(Claude가 실행, 인물 크기를 기준 시트와 비교해 --scale/--body-height 조정): `py -3 tools/normalize_sprites.py assets/incoming/sentinel-rush-raw.png --grid 4x2 --name rebuilt-sentinel-rush --scale 1 --body-height 290 --durations 223,202,215,80,41,79,220,480 --out assets/enemies/v14 --json rebuilt-animations.json --anchor-colour 135,80,40`

## GPT에게 보낼 요청문

```
Create ONE sprite sheet: 상급 검병 돌진베기
Serious East Asian swordsman side-scrolling pixel art for the game '벼랑 아래 칼날'. SIMPLE style: large flat colour masses, 2-3 shades per material, faces hidden or shadowed (no detailed facial features, no muscle rendering), crisp hand-placed pixel clusters, dark 1px outline. Match the attached reference's pixel density, palette mood and level of detail exactly, and match the figure scale of the attached sword-chop-raw.png.

Enemy SENTINEL (elite gate swordsman), same game. Simple style like the hero: black topknot, face shadowed (no features), DARK GREY padded jacket and wide trousers, BROWN-ORANGE sash, brown wrapped forearms and shins, one curved single-edged sabre in the right hand. Silhouette: lean, no hat, no cloak.

HARD RULES
- Fully transparent background (real alpha). No white/grey backdrop, no ground shadow, no floor line, no text, no frame numbers, no borders.
- One sheet of equal square cells, poses in reading order (left→right, top→bottom). Every cell holds exactly one full figure; nothing (blade tip, cloak, weapon) crosses a cell edge.
- Same scale in every cell, identical to sword-chop-raw.png: about 290 px from head/hat top to boot sole when standing.
- Character faces RIGHT in every cell. The weapon is held consistently; its direction must not flip between cells.
- No two cells may be the same drawing: every cell shows a visibly different body position.
- Leave any unused trailing cells fully transparent. No stray coloured pixels outside the figure.

POSES (8 cells, 4 columns x 2 rows; timing in ms only for your understanding of rhythm):
1. [223 ms] guard
2. [202 ms] settle weight back
3. [215 ms] crouch low, coiled to dash
4. [80 ms] launch: body low and forward
5. [41 ms] IMPACT (the hit lands on this cell): full lunge, arm extended, blade straight forward
6. [79 ms] just after: lunge held
7. [220 ms] recover upright
8. [480 ms] guard

No smear arcs or sparks (the game draws effects).
Cell 5 is the IMPACT cell: the weapon tip must be clearly visible there.
```
