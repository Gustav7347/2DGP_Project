# 주인공 1타 (내려베기)

- 저장: `assets/incoming/player-attack1-raw.png` (후처리 없이 원본 그대로)
- 첨부할 이미지: `prompts/art-v14/ref/hero-stand.png`, `prompts/art-v14/ref/legacy-hero-attacks.png`
- 보정 명령(Claude가 실행): `py -3 tools/normalize_sprites.py assets/incoming/player-attack1-raw.png --grid 4x3 --name attack --scale 1 --body-height 220 --durations 55,72,38,45,31,55,86,44,44 --out assets/player/v14 --json animations.json`

## GPT에게 보낼 요청문

```
Create ONE sprite sheet: hero first cut: overhead downward slash.
Serious East Asian swordsman side-scrolling pixel art for the game '벼랑 아래 칼날'. SIMPLE style: large flat colour masses, 2-3 shades per material, faces hidden or shadowed (no detailed facial features, no muscle rendering), crisp hand-placed pixel clusters, dark 1px outline. Match the attached hero reference's pixel density, palette mood and level of detail exactly.

The character is the attached hero: conical straw hat hiding the face, navy martial outfit, red sash, grey travel cloak, wrapped forearms and shins, long straight sword.

HARD RULES
- Fully transparent background (real alpha). No white/grey backdrop, no ground shadow, no floor line, no text, no frame numbers, no borders.
- One sheet: 4 columns x 3 rows of 320x320 px cells, poses in reading order (left→right, top→bottom). Every cell holds exactly one full figure; nothing (blade tip, cloak) crosses a cell edge.
- Same scale in every cell: standing height from top of head/hat to boot sole = 220 px, straw hat brim width = 77 px. Feet of a grounded pose touch the cell's bottom 12 px band.
- Character faces RIGHT in every cell. The sword is in the RIGHT hand in front of the body; blade edge/direction must not flip between cells.
- No two cells may be the same drawing: every cell shows a visibly different body position.
- Leave any unused trailing cells fully transparent.

POSES (9 cells, same order; timing in ms only for your understanding of rhythm):
1. [55 ms] guard stance, sword low in front, weight centred
2. [72 ms] raise: both hands lift the sword above the hat, back foot pushes
3. [38 ms] top of the raise: blade horizontal above the head, front foot lifts to step (different from cell 2)
4. [45 ms] STEP IN: front foot lands one stride forward, blade starts down at 45°
5. [31 ms] IMPACT (the hit lands on this cell): blade reaches low-front at the contact point, pale motion smear arc trailing behind it from high-front, body lunging
6. [55 ms] just after impact: blade past the contact point, front knee bent deep, cloak flying back
7. [86 ms] follow-through: blade below waist behind the impact point, torso still forward
8. [44 ms] recover: pull blade back to guard height, back foot slides in
9. [44 ms] guard stance again (the game moves the body forward; keep the figure centred in its cell)
```
