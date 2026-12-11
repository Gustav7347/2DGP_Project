# 주인공 3타 (마무리 베기)

- 저장: `assets/incoming/player-attack3-raw.png` (후처리 없이 원본 그대로)
- 첨부할 이미지: `prompts/art-v14/ref/hero-stand.png`, `prompts/art-v14/ref/legacy-hero-attacks.png`
- 보정 명령(Claude가 실행): `py -3 tools/normalize_sprites.py assets/incoming/player-attack3-raw.png --grid 4x2 --name attack3 --scale 1 --body-height 220 --durations 58,91,51,35,35,98,142,140 --out assets/player/v14 --json animations.json`

## GPT에게 보낼 요청문

```
Create ONE sprite sheet: hero finisher: big horizontal-diagonal finishing cut.
Serious East Asian swordsman side-scrolling pixel art for the game '벼랑 아래 칼날'. SIMPLE style: large flat colour masses, 2-3 shades per material, faces hidden or shadowed (no detailed facial features, no muscle rendering), crisp hand-placed pixel clusters, dark 1px outline. Match the attached hero reference's pixel density, palette mood and level of detail exactly.

The character is the attached hero: conical straw hat hiding the face, navy martial outfit, red sash, grey travel cloak, wrapped forearms and shins, long straight sword.

HARD RULES
- Fully transparent background (real alpha). No white/grey backdrop, no ground shadow, no floor line, no text, no frame numbers, no borders.
- One sheet: 4 columns x 2 rows of 320x320 px cells, poses in reading order (left→right, top→bottom). Every cell holds exactly one full figure; nothing (blade tip, cloak) crosses a cell edge.
- Same scale in every cell: standing height from top of head/hat to boot sole = 220 px, straw hat brim width = 77 px. Feet of a grounded pose touch the cell's bottom 12 px band.
- Character faces RIGHT in every cell. The sword is in the RIGHT hand in front of the body; blade edge/direction must not flip between cells.
- No two cells may be the same drawing: every cell shows a visibly different body position.
- Leave any unused trailing cells fully transparent.

POSES (8 cells, same order; timing in ms only for your understanding of rhythm):
1. [58 ms] blade high from the previous cut, weight on back foot
2. [91 ms] wind-up: torso twists back, blade behind the head (clearly different from cell 1)
3. [51 ms] LUNGE: big step forward, body low
4. [35 ms] SMEAR: wide pale arc across the front, blade at shoulder height
5. [35 ms] impact: blade fully extended forward-low, deepest lunge
6. [98 ms] follow-through: blade sweeps past the front foot, cloak whips
7. [142 ms] settle: weight back, blade returning low
8. [140 ms] recover to guard stance
```
