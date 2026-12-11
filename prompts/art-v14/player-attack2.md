# 주인공 2타 (올려베기)

- 저장: `assets/incoming/player-attack2-raw.png` (후처리 없이 원본 그대로)
- 첨부할 이미지: `prompts/art-v14/ref/hero-stand.png`, `prompts/art-v14/ref/legacy-hero-attacks.png`
- 보정 명령(Claude가 실행): `py -3 tools/normalize_sprites.py assets/incoming/player-attack2-raw.png --grid 4x2 --name attack2 --scale 1 --body-height 220 --durations 35,44,53,33,29,49,94,93 --out assets/player/v14 --json animations.json`

## GPT에게 보낼 요청문

```
Create ONE sprite sheet: hero second cut: rising upward slash.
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
1. [35 ms] low crouch, blade low behind the front knee
2. [44 ms] coil: shoulders turn away, blade edge turned up
3. [53 ms] push: back foot drives, hips rise
4. [33 ms] STEP IN: front foot lands forward, blade rising past the knee
5. [29 ms] IMPACT (the hit lands on this cell): blade rising through the contact point at chest height, pale smear arc trailing below it
6. [49 ms] just after impact: blade high above the front shoulder, body fully extended upward
7. [94 ms] hold-ready: blade above head, weight settling onto the front foot (different from cell 6)
8. [93 ms] ready for the third cut: blade high, knees reloading
```
