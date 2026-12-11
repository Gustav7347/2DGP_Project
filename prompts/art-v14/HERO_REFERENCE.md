# 주인공 단일 기준 (모든 동작 공통)

기준: 대기 1칸 `prompts/art-v14/ref/hero-idle-v14.png`(게임 속 그림 3배). 모든 주인공 그림은 이 한 장에 맞춘다. 다른 게임 그림은 첨부하지 않는다.

| 항목 | 기준 | 검사 |
| --- | --- | --- |
| 크기 | 화면 몸높이 148에서 삿갓 폭 56.7px | `tools/hero_consistency.py`, `tests/test_hero_consistency.py` ±4% |
| 비례 | 삿갓 폭을 1로 볼 때 삿갓 위→허리띠 1.28, 허리띠→발바닥 1.34(선 자세). 머리 크고 몸 짧은 땅딸막한 체형 | 같은 도구(자세별 차이 감안) |
| 색 | 남색 옷 (80,78,91), 붉은 띠 (129,73,70), 삿갓 (186,145,122), 망토 (99,85,93) | 차 16 미만 |
| 화풍 | 굵고 어두운 외곽선(불투명 픽셀의 약 28%), 부드러운 명암, 통 넓은 바지, 발목 감은 흰 천 | 외곽선 비율·윤곽 선명도 |
| 칼 | 화면 칼날 126–140 | `tests/test_blade_length.py` 112–150 |

새 그림 요청 공통 문구(영문 프롬프트 앞에 붙임):
```
Match the SECOND attached image exactly in art style, body proportions and colours: same chunky proportions (large straw hat, short torso, short legs - the hat is as wide as the torso is tall), same thick dark outline weight, same soft shading, same baggy trousers and white leg wraps, same palette. Only the pose comes from the first image.
```
