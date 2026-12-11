# 보스 장거리 찌르기

- 저장: `assets/incoming/boss-thrust-raw.png` (후처리 없이 원본 그대로)
- 첨부할 이미지: `prompts/art-v14/ref/hero-stand.png`, `prompts/art-v14/ref/legacy-boss.png`, `assets/incoming/sword-chop-raw.png`
- 보정 명령(Claude가 실행, 인물 크기를 기준 시트와 비교해 --scale/--body-height 조정): `py -3 tools/normalize_sprites.py assets/incoming/boss-thrust-raw.png --grid 4x2 --name rebuilt-boss-thrust --scale 1 --body-height 290 --durations 236,213,231,80,48,72,200,520 --out assets/enemies/v14 --json rebuilt-animations.json --anchor-colour 120,30,35`

## GPT에게 보낼 요청문

```
Create ONE sprite sheet: 보스 장거리 찌르기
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
2. [213 ms] blade drawn back to the side, point forward
3. [231 ms] crouch, coil
4. [80 ms] lunge begins: long step
5. [48 ms] IMPACT (the hit lands on this cell): VERY long lunge, body nearly horizontal, both arms and blade in one straight line far forward
6. [72 ms] just after: lunge held
7. [200 ms] recover: pull back
8. [520 ms] guard

The boss wears the mask in every cell. No smear arcs or sparks (the game draws effects).
Cell 5 is the IMPACT cell: the blade tip must be clearly visible there.
```

## 재요청 1 (2026-12-08)

첫 결과(`assets/incoming/boss-thrust-raw.png`)는 동작은 맞지만 타격 칸의 칼끝이 몸에서 약 100 px(화면 기준)밖에 나가지 않는다. 게임의 장거리 찌르기 판정은 250 px이라 칼이 닿기 전에 맞는 것처럼 보인다. 옛 원화는 칼날 앞에 가는 직선 궤적을 그려 이 거리를 메웠다. 같은 방식으로 다시 요청한다.

- 저장: `assets/incoming/boss-thrust-raw2.png`
- 보정 명령: `py -3 tools/normalize_sprites.py assets/incoming/boss-thrust-raw2.png --grid 2x4 --name rebuilt-boss-thrust --scale 1 --body-height <서 있는 칸 높이> --durations 236,213,231,80,48,72,200,520 --out assets/enemies/v14 --json rebuilt-animations.json --anchor-colour 82,64,52`

```
Redo of the boss long thrust sheet. Same boss, same style, same poses and order as the attached boss-thrust-raw.png (attach it and boss-chop-raw.png as references).

CHANGES
- Layout: 2 columns x 4 rows of WIDE cells (each cell about twice as wide as it is tall). Poses in reading order (left→right, top→bottom). The figure stands at the LEFT side of each cell, facing right, leaving empty room in front of him.
- Figure size: about 190 px from top of head to boot sole when standing (smaller than before so the wide cell has room).
- Cell 5 (IMPACT) and cell 6: the lunge is as long as possible, body low and stretched, both arms and the blade in one straight horizontal line. Directly in front of the blade tip, continue the blade line with a THIN, STRAIGHT, PALE steel-white thrust trail (2-4 px thick, slightly tapering, solid pixels, no blur) whose far end is about 1.4 x the standing figure height in front of the blade tip. Cell 6 has the same trail but shorter (about half).
- No trail in any other cell. No arcs, no sparks.
- Fully transparent background, no text, nothing crosses a cell edge.
```
