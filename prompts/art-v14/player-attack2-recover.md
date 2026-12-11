# 주인공 2타 회수 자세 (attack2-recover, 1칸)

사유: 2타는 칼을 머리 위로 올린 채 끝난다(3타가 머리 위에서 시작하므로 연타 때는 자연스럽다). 연타 없이 끝나면 대기(칼 앞 아래)로 한 번에 튄다. 칼을 앞으로 내리는 중간 한 칸을 넣는다. 약 0.1초.

- 원본: 2타 마지막 칸 `prompts/art-v14/ref/hero-attack2-end-v14.png`(3배)를 편집. 목표 참고: 대기 `prompts/art-v14/ref/hero-idle-guard-v14.png`. 다른 게임 그림 첨부 안 함.
- 저장: `assets/incoming/recover/recover-a.png`, `recover-b.png`.

```
Edit the FIRST attached image (the hero at the end of a rising slash, sword held overhead with both hands, facing RIGHT). Keep the legs, stance, torso, hat, cloak, size, pixel style, palette, canvas and transparent background the same. Change ONLY the arms and the sword:

the sword is coming down in front of the hero, halfway between overhead and the guard of the SECOND attached image: both hands at chest height in front of the body, arms bent, the blade pointing forward and UP at about 45 degrees (tip ahead of and slightly above the hat). Full blade length, same blade as now (same width, guard and handle).
```
