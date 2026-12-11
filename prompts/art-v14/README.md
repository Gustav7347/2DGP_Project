# v14 원화 요청서 (GPT ↔ Claude)

설계: `docs/superpowers/specs/2026-12-07-art-motion-unification-design.md` · 규칙: `ASSET_SPEC.md`의 "v14 통일 규칙"

## 주고받는 방법

1. 사용자가 GPT에게: "`prompts/art-v14/<파일>.md` 요청서대로 생성해서 저장해 줘"
2. GPT: 요청서의 "GPT에게 보낼 요청문" 블록과 첨부 이미지로 생성 → `assets/incoming/<id>-raw.png`에 **후처리 없이** 저장
3. Claude: 요청서의 보정 명령 실행 → 경고 확인 → `tools/anim_sheet.py`로 기존 동작과 나란히 비교 → 채택 또는 재요청
   - 보정 명령은 기존 등록값(판정 시각 `impactFrame`·`impactTimeMs`, 달리기 `footContacts`·`loop` 등)을 유지하고 그림 좌표만 바꾼다.
   - `NEEDS REGISTRATION`이 나오면 새 그림 기준 좌표를 다시 등록한다: 칼 `grip`/`tip`/`swordAngleDeg`는 `tools/register_grip.py`, 달리기 `plantX`(디딤발 x)는 별도 등록. 등록 전에는 `tests/test_v14_art.py`가 실패한다.
4. 재요청이면 Claude가 요청서 끝에 `## 재요청 n` 절(사유와 바꿀 점)을 추가 → 사용자가 GPT에게 "재요청 n 반영해서 다시"

## 순서 (마감 2026-12-14)

| 순서 | 요청서 | 비고 |
| --- | --- | --- |
| 1 | player-attack1, player-attack2, player-attack3 | 가장 눈에 띄는 동작 |
| 2 | player-run, player-jump, player-hurt | |
| 3 | sword-* 6개 | 거의 모든 전투에 등장 |
| 4 | spear-* 7개 | |

5일차(12-11)까지 적 원화가 안 끝나면 그 적은 기존 원화 + 외곽선(v14 기본)으로 확정한다.

## 고정 조건 (모든 요청서 공통)

- 프레임 수와 프레임별 시간은 기존 동작과 같다. 게임이 공격 판정·적 예고를 프레임 순번과 시간으로 맞추기 때문이다. 각 칸은 기존 같은 순번 프레임과 같은 단계를 그린다.
- 320×320 칸, 서 있는 키 220px, 주인공 삿갓 챙 77px(기준 원화 비율 59/170).
- 오른쪽을 보고, 투명 배경, 같은 그림 반복 금지.
