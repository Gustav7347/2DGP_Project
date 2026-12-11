# 주인공 사이 동작(in-between) 칸 교체 (2026-12-09)

게임 재생 순서로 삿갓 중심 이동을 재면(화면 px, 키 148 기준) 아래 세 곳에서 한 칸 사이에 몸이 크게 튄다. 이웃 두 칸은 그대로 두고 가운데 칸만 두 자세의 중간으로 다시 그린다. Claude가 받아서 해당 프레임만 교체한다(다른 프레임 등록값은 그대로).

| 동작 | 바꿀 칸 | 이웃 칸 | 지금 이동 |
|---|---|---|---|
| 공중 1타 | 6 (55 ms) | 5 → 7 | 5→6 37, 6→7 16 |
| 공중 3타 | 7 (112 ms) | 6 → 8 | 6→7 37, 7→8 8 |
| 지상 1타 | 8 (44 ms) | 7 → 9 | 7→8 26, 8→9 5 |

- 저장: `assets/incoming/inbetween-aircut1-cell6-raw.png`, `inbetween-aircut3-cell7-raw.png`, `inbetween-attack1-cell8-raw.png`
- 첨부: 각 작업의 `prompts/art-v14/ref/inbetween-<tag>-cell<N>.png` 세 장(앞 칸, 지금 칸, 뒤 칸)
- 합격 기준: 새 칸이 앞뒤 칸과 각각 삿갓 이동 화면 15 px 이하, 같은 화풍·크기, Codex 별도 검토 통과.

```
Draw ONE in-between pose for a sprite animation. Attached are three cells of the same animation, same canvas size each: PREV (cell N-1), CURRENT (cell N, to be replaced) and NEXT (cell N+1). Draw a new cell N that sits exactly HALFWAY between PREV and NEXT: hat, torso, hips, arms, legs, cloak and sword each halfway in position and angle between their PREV and NEXT positions. It must look like the same character in the same style, colours, outline and scale as the attached cells (simple pixel art, dark 1px outline, flat colour masses). Keep the figure in the same place on the canvas as PREV and NEXT (same canvas size, same ground/hip height). Fully transparent background, no effects, no smear arcs, no text.
```
