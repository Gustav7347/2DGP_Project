# 주인공 기본 자세 (4프레임 루프)

- 저장: `assets/incoming/player-idle-raw.png` (후처리 없이 원본 그대로)
- 첨부할 이미지: `prompts/art-v14/ref/hero-stand.png`, `prompts/art-v14/ref/legacy-hero-move.png`, `assets/incoming/player-attack2-raw.png`(크기·화풍 기준)
- 보정 명령(Claude가 실행, 인물 크기를 2타와 비교해 --scale 조정): `py -3 tools/normalize_sprites.py assets/incoming/player-idle-raw.png --grid 4x2 --name idle --scale 1 --body-height 278 --durations 230,210,230,210 --out assets/player/v14 --json animations.json --loop` → `tools/register_grip.py`로 칼 등록

## GPT에게 보낼 요청문

```
Create ONE sprite sheet: hero idle guard stance, a slow breathing loop.
Serious East Asian swordsman side-scrolling pixel art for the game '벼랑 아래 칼날'. SIMPLE style: large flat colour masses, 2-3 shades per material, faces hidden or shadowed (no detailed facial features, no muscle rendering), crisp hand-placed pixel clusters, dark 1px outline. Match the attached hero reference's pixel density, palette mood and level of detail exactly, and match the figure scale of the attached player-attack2-raw.png.

The character is the attached hero: conical straw hat hiding the face, navy martial outfit, red sash, grey travel cloak, wrapped forearms and shins, long straight sword.

HARD RULES
- Fully transparent background (real alpha). No white/grey backdrop, no ground shadow, no floor line, no text, no frame numbers, no borders.
- One sheet: 4 columns x 2 rows of equal square cells, poses in reading order (left→right, top→bottom). Every cell holds exactly one full figure; nothing (blade tip, cloak) crosses a cell edge.
- Same scale in every cell, identical to player-attack2-raw.png: about 290 px from hat top to boot sole when standing. Feet touch the bottom of the cell area at the same height in every cell.
- Character faces RIGHT in every cell. The sword is held in front of the body; blade edge/direction must not flip between cells.
- No two cells may be the same drawing: every cell shows a visibly different body position.
- Leave any unused trailing cells fully transparent. No stray coloured pixels outside the figure.

POSES (4 cells in the top row, bottom row empty; timing in ms only for your understanding of rhythm):
1. [230 ms] ready guard: knees softly bent, feet shoulder-width apart (front foot ahead), sword held low-forward in both hands, blade tip at waist height pointing toward the enemy
2. [210 ms] breathe in: shoulders and hat rise 3-4 px, cloak hem lifts slightly
3. [230 ms] top of breath: like cell 2 but the cloak and sash tails sway back
4. [210 ms] breathe out: shoulders settle back down, cloak falls; leads smoothly into cell 1

IMPORTANT: this is a subtle loop. Feet do NOT move between cells, the blade angle changes only a few degrees, and the body size is identical in all 4 cells. Only breathing, cloak and sash move. Same height and stance as the guard at the end of player-attack3 so the transition is seamless.
```
