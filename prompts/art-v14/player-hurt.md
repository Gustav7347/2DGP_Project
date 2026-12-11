# 주인공 피격

- 저장: `assets/incoming/player-hurt-raw.png` (후처리 없이 원본 그대로)
- 첨부할 이미지: `prompts/art-v14/ref/hero-stand.png`, `prompts/art-v14/ref/legacy-hero-move.png`
- 보정 명령(Claude가 실행): `py -3 tools/normalize_sprites.py assets/incoming/player-hurt-raw.png --grid 4x2 --name hurt --scale 1 --body-height 220 --durations 30,30,30,30,30,30 --out assets/player/v14 --json animations.json`

## GPT에게 보낼 요청문

```
Create ONE sprite sheet: hero hit reaction.
Serious East Asian swordsman side-scrolling pixel art for the game '벼랑 아래 칼날'. SIMPLE style: large flat colour masses, 2-3 shades per material, faces hidden or shadowed (no detailed facial features, no muscle rendering), crisp hand-placed pixel clusters, dark 1px outline. Match the attached hero reference's pixel density, palette mood and level of detail exactly.

The character is the attached hero: conical straw hat hiding the face, navy martial outfit, red sash, grey travel cloak, wrapped forearms and shins, long straight sword.

HARD RULES
- Fully transparent background (real alpha). No white/grey backdrop, no ground shadow, no floor line, no text, no frame numbers, no borders.
- One sheet: 4 columns x 2 rows of 320x320 px cells, poses in reading order (left→right, top→bottom). Every cell holds exactly one full figure; nothing (blade tip, cloak) crosses a cell edge.
- Same scale in every cell: standing height from top of head/hat to boot sole = 220 px, straw hat brim width = 77 px. Feet of a grounded pose touch the cell's bottom 12 px band.
- Character faces RIGHT in every cell. The sword is in the RIGHT hand in front of the body; blade edge/direction must not flip between cells.
- No two cells may be the same drawing: every cell shows a visibly different body position.
- Leave any unused trailing cells fully transparent.

POSES (6 cells, same order; timing in ms only for your understanding of rhythm):
1. [30 ms] impact: head and torso snap back, hat tilted, blade dropping
2. [30 ms] recoil: stumble back one step
3. [30 ms] lowest: knees bent, free hand out for balance
4. [30 ms] recover: torso straightening
5. [30 ms] guard returning
6. [30 ms] guard stance
```
