# 수로병 찌르기

- 저장: `assets/incoming/floodguard-thrust-raw.png` (후처리 없이 원본 그대로)
- 첨부할 이미지: `prompts/art-v14/ref/hero-stand.png`, `prompts/art-v14/ref/legacy-floodguard.png`, `assets/incoming/sword-chop-raw.png`
- 보정 명령(Claude가 실행, 인물 크기를 기준 시트와 비교해 --scale/--body-height 조정): `py -3 tools/normalize_sprites.py assets/incoming/floodguard-thrust-raw.png --grid 4x2 --name rebuilt-floodguard-thrust --scale 1 --body-height 290 --durations 140,510,40,50,70,50,180,520 --out assets/enemies/v14 --json rebuilt-animations.json --anchor-colour 85,100,90`

## GPT에게 보낼 요청문

```
Create ONE sprite sheet: 수로병 찌르기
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
1. [140 ms] guard, spear angled up
2. [510 ms] TELL (held long): spear pulled far back, level, body coiled — clear attack warning
3. [40 ms] step in
4. [50 ms] lunge begins
5. [70 ms] IMPACT (the hit lands on this cell): full lunge, spear straight forward at chest height, arms extended
6. [50 ms] just after: lunge held
7. [180 ms] recover: pull spear back
8. [520 ms] guard

No smear arcs or sparks (the game draws effects).
Cell 5 is the IMPACT cell: the weapon tip must be clearly visible there.
```

## 재요청 1 (2026-12-08)

첫 결과(`assets/incoming/floodguard-thrust-raw.png`)는 타격 칸이 깊게 웅크린 자세(서 있을 때 키의 약 0.85)이고 창이 짧다. 타격 순간 창끝이 허리에서 97 px(화면 기준)인데 게임의 찌르기 판정은 124 px, 옛 원화는 161 px였다. 허리를 세운 채 앞발을 내딛는 찌르기, 더 긴 창으로 다시 요청한다. 판정·타이밍은 그대로.

- 저장: `assets/incoming/floodguard-thrust-raw2.png`
- 첨부: `assets/incoming/floodguard-thrust-raw.png`, `assets/incoming/floodguard-sweep-raw.png`, `prompts/art-v14/ref/legacy-floodguard.png`
- 보정 명령: `py -3 tools/normalize_sprites.py assets/incoming/floodguard-thrust-raw2.png --grid 2x4 --name rebuilt-floodguard-thrust --scale 1 --body-height <서 있는 칸 높이> --durations 140,510,40,50,70,50,180,520 --out assets/enemies/v14 --json rebuilt-animations.json --anchor-colour 90,92,90 --anchor-tolerance 14`

```
Redo of the floodguard spear thrust sheet. Same floodguard, same style, same palette, same 8 poses in the same order as the attached floodguard-thrust-raw.png (attach it, floodguard-sweep-raw.png and legacy-floodguard.png as references).

CHANGES
- Layout: 2 columns x 4 rows of WIDE cells (each cell about twice as wide as it is tall). Poses in reading order (left→right, top→bottom). The figure stands in the LEFT half of each cell, facing right, leaving empty room in front of him for the spear.
- Figure size: about 230 px from top of helmet to boot sole when standing, the same in every cell.
- Spear: LONGER than in the first sheet — the full spear (butt to steel tip) is about 1.5 x the standing figure height. Same leaf-shaped steel head, held in both hands in every cell.
- Cells 4-6 (lunge begins, IMPACT, lunge held): an UPRIGHT lunge, not a crouch. Torso stays nearly vertical (helmet top no lower than 0.9 x standing height), front foot steps far forward, back leg straight. Both arms push the spear straight forward and LEVEL at chest height.
- Cell 5 (IMPACT): the steel spear tip is about 0.85 x the standing figure height in front of the waist cloth. The whole spear must stay inside the cell.
- Cell 2 (TELL): spear drawn far back, level, body coiled but upright — a clear warning.
- No trails, no arcs, no sparks (the game draws effects).
- Fully transparent background, no text, no ground shadow, nothing crosses a cell edge, no two cells the same drawing.
```

결과: `floodguard-thrust-raw2.png` 채택. 창이 요청보다 길게 그려져(타격 칸 창끝 189 px) 창대 중간을 잘라낸 사본 `floodguard-thrust-raw2-trim.png`로 보정, 타격 칸 창끝 161 px(옛 원화와 같음). body-height 282.
