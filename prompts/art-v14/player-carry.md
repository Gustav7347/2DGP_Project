# 주인공 칼 옮기기 전환 자세 (carry, 1칸)

사유: 달리기 v18은 칼을 뒤로 끌고 달린다(블라스퍼머스 방식, 사용자 선택). 제동·공격 준비·점프·대기는 칼이 앞에 있어 달리다 넘어가는 순간 칼이 뒤→앞으로 한 번에 튄다(`verification/motion-audit/run-transitions.png`). 칼이 그 중간(바로 아래)을 지나는 한 칸을 넣는다. 멈출 때·달리다 공격할 때·달리기 시작할 때·달리다 점프할 때 약 0.05초 보인다.

- 원본: 게임 속 제동 자세 `prompts/art-v14/ref/hero-brake-v14.png`(3배 확대). 이것을 편집한다. 다른 게임 그림은 첨부하지 않는다.
- 저장: `assets/incoming/carry/carry-a.png`, `carry-b.png`.

```
Edit the attached image (the hero braking to a stop, facing RIGHT). Keep EVERYTHING the same - the legs and stance, torso, hat, cloak, left arm, size, pixel style, palette, canvas and transparent background - and change only the RIGHT arm and the sword:

the right hand is at the hip beside the body, gripping the sword, and the sword hangs STRAIGHT DOWN (blade vertical, tip pointing at the ground, tip just above the ground line next to the feet). Full blade length, same blade as now (same width, guard and handle). The sword is passing from behind the hero to the front, so it must be vertical, not pointing forward and not pointing back.
```
