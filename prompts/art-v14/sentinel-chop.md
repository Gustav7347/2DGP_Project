# 상급 검병 내려베기

- 저장: `assets/incoming/sentinel-chop-raw.png` (후처리 없이 원본 그대로)
- 첨부할 이미지: `prompts/art-v14/ref/hero-stand.png`, `prompts/art-v14/ref/legacy-sentinel.png`, `assets/incoming/sword-chop-raw.png`
- 보정 명령(Claude가 실행, 인물 크기를 기준 시트와 비교해 --scale/--body-height 조정): `py -3 tools/normalize_sprites.py assets/incoming/sentinel-chop-raw.png --grid 4x2 --name rebuilt-sentinel-chop --scale 1 --body-height 290 --durations 160,515,45,50,70,180,220,300 --out assets/enemies/v14 --json rebuilt-animations.json --anchor-colour 135,80,40`

## GPT에게 보낼 요청문

```
Create ONE sprite sheet: 상급 검병 내려베기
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
1. [160 ms] guard
2. [515 ms] TELL (held long): sabre raised high behind the head, body coiled — clear attack warning
3. [45 ms] release: step in, blade starts down
4. [50 ms] IMPACT (the hit lands on this cell): blade at the contact point low-front, arm extended
5. [70 ms] just after: blade below the contact point, deep lunge
6. [180 ms] follow-through
7. [220 ms] recover: blade returning
8. [300 ms] guard

No smear arcs or sparks (the game draws effects).
Cell 4 is the IMPACT cell: the weapon tip must be clearly visible there.
```
