# 첫 검병 대련 전신 원화

2026-11-30. 절벽 아래 첫 검병과 검술 연습의 검사에서 주인공과 검병의 지상 동작을 같이 제작했다. 내장 이미지 생성에 기존 프로젝트의 삿갓 검객·검병과 직접 그린 보폭 스케치를 제공했다. 외부 작품은 자세·타이밍의 참고로 썼다.

| 등록 | 생성 지시 |
| --- | --- |
| `duel-poses.png` | 기존 삿갓·가린 얼굴·남색 옷·회색 망토·붉은 띠와 칼 하나를 유지한다. 고정 측면의 투명 배경에 정지, 첫발, 제동, 양손 세로 가드, 접촉, 횡 쳐내기, 회수, 머리 위 준비, 전진 베기, 회수를 전신으로 나눠 그린다. |
| `duel-run.png` | 원래 캐릭터와 별도 제작한 여섯 보폭 스케치를 사용한다. 밝은 발싸개가 있는 다리와 어두운 다리가 각각 착지, 골반 아래 지지, 뒷발로 밀기를 수행한다. 그림의 크기와 칼 길이를 맞추고, 천과 검은 몸과 함께 움직인다. |
| `../enemies/duel-sword.png` | 자주색 겉옷·황토색 띠·머리를 묶은 기존 검병을 유지한다. 오른쪽 고정 측면의 아홉 자세에 대기, 네 보행 자세, 머리 위 준비, 공격, 쳐내져 위로 올라간 검, 반격을 맞아 물러남을 담는다. |

첫 주인공 시트의 질주 칸은 앞다리 구분이 모호해 제외하고, 여섯 자세의 별도 질주 시트를 넣었다. `duel-poses.json`은 각 프레임과 지지 높이, 골반 기준점, 패링 검자루와 끝을 등록한다. 무효과 좌우 영상과 입력 기록은 프로젝트의 `verification/new-duel`에 있다.

- 핵심 자세가 읽힌 뒤 전환을 만든다. [Dead Cells 애니메이터 제작기](https://www.gamedeveloper.com/production/art-design-deep-dive-using-a-3d-pipeline-for-2d-animation-in-i-dead-cells-i-)
- 이동 중 지지발과 정지 직전의 별도 자세를 구분한다. [LUNA 보행 제작기](https://www.lantern-studio.com/blog/2018/10/18/devlog-18-mind-the-gap-the-study-of-lunas-character-walking-system)
- 지상 방어와 다음 반격을 연속된 전신 동작으로 본다. [Nine Sols 개발진 소개](https://shop.redcandlegames.com/projects/ninesols) · [Sekiro의 Lady Butterfly 공방](https://blog.activision.com/ca/en/sekiro/2019-04/Sekiro-Shadows-Die-Twice-Boss-Strategies-Part-2-More-Tips-for-Tackling-Three-Tough-Boss-Foes)
