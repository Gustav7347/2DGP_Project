# 에셋 출처

## 2026-11-29 내전 수문장

수문장 전투·걷기·올려베기의 원화는 프로젝트의 일반 검사 원화를 미술 참조로 사용해 새로 생성했다. `enemies/sentinel-*.png`의 발과 골반을 `enemies/sentinel-registration.json`에 등록한다.

## 2026-11-29 산길과 도장 바람

- `audio/courtyard-wind.wav`는 SketchMan3의 [wind whoosh loop](https://opengameart.org/content/wind-whoosh-loop) (CC0)다. 제작자는 JaggedStone의 [Loopable Dungeon Ambience](https://opengameart.org/content/loopable-dungeon-ambience) (CC0)의 일부를 썼다고 명시한다. 공개 OGG를 44.1kHz 16비트 PCM WAV로 변환했다. 클립 자체의 편집이나 신규 녹음 없이 게임 믹서에서 장소별 음량과 전환을 설정한다.

## D29 글꼴과 UI

현재 글꼴은 [Galmuri / quiple](https://github.com/quiple/galmuri)의 v2.40.4 배포본이다. Galmuri9.ttf·Galmuri11.ttf·Galmuri11-Bold.ttf를 수정 없이 포함했다. [SIL Open Font License 1.1](fonts/Galmuri-OFL.txt), 원본 주소/개별 SHA256은 [글꼴 출처](fonts/SOURCE.json)에 있다. 본문은 갈무리9의20px, 일반 정보는 갈무리11의24px, 제목/강조는 갈무리11 Bold의24/36/48/72/96px을 사용한다. OS 기본 글꼴을 게임 자산으로 복사하지 않았다.

현재 먹색 패널·검붉은 선택선·키 표시는 코드로 제작한 자체 도형이다. 기존 Lorc/Game-icons의 아이콘과 자체 비네트/인물 문장은 계속 사용하며 아래 출처 고지를 유지한다. D24의 금속 프레임 PNG는 과거 시안 자산이고 현재 패널 출력에는 사용하지 않는다. 비교용 다른 서체와 Steam 참고 스크린샷은 검증 폴더에만 두며 게임에 재배포하지 않는다.

## 현재 D24 화면·동작·음향

2026-11-09: 현재 달리기는 이 프로젝트용 AI 생성 `player/run-authored-v6.png`의 전신8프레임이다. [Martial Hero / LuizMelo](https://luizmelo.itch.io/martial-hero)의 CC0 동작을 참고했으며 원본 캐릭터 스프라이트는 배포하지 않는다. 이전 분리 리그는 보존한 시안이며 활성 동작이 아니다. 제작·보류 이유는 [달리기 제작 기록](player/RUN_GENERATION.md)에 있다.

UI 아이콘은 **Lorc / [Game-icons.net](https://game-icons.net)**, [CC BY3.0](https://creativecommons.org/licenses/by/3.0/)다. 출처SVG·개별 blobID·수정 내용·원문 고지는 [UI 출처](ui/ATTRIBUTION.md), ui/sources.json, licenses/game-icons-license.txt에 포함했다. 배경 사각형 제거·색 통일·PNG 내보내기를 적용했으며 F1 도움말에도 저자를 표시한다. 철제/먹색 프레임·인장·삿갓 문장은 프로젝트용으로 코드로 만든 SVG/PNG이며 Kenney의 UI 그림을 가져온 것이 아니다. 바탕·맑은고딕은 설치된 Windows 글꼴을 읽고 재배포하지 않는다.

현재 새 효과음14개(휘두름/적중/패링 각3,선택1,발소리2,점프1,착지1)는 rubberduck의 [80 CC0 RPG SFX](https://opengameart.org/content/80-cc0-rpg-sfx)와 Kenney의 [RPG Audio](https://kenney.nl/assets/rpg-audio), [Impact Sounds](https://kenney.nl/assets/impact-sounds), [Interface Sounds](https://kenney.nl/assets/interface-sounds)에서 실제 선택한 소스를 편집했다. 모두 CC0이며 원본ZIP/OGG·라이선스·게시자 페이지·재생성 해시는 assets/licenses/presentation-v2와 source-presentation-v2 파일에 보존했다. 상세 선택과 가공은 [새 음향 고지](licenses/presentation-v2/NOTICE.md)와 tools/prepare_presentation_audio.py를 따른다. 기존 G 원음을 새 세트에 재사용하지 않았고 피격 hurt는 기존의 짧은 몸 타격음을 유지한다. 측정·무음 믹서 연결과 실제 청취는 구분한다.

아래 D21~D23 및 이전 음원 목록은 제작 이력이다. 현재 재생 파일은 bladegame/config.py의 SOUND_FILES가 기준이다.

2026-11-08 보완: 보스의 찌르기·기절·2페이즈 추가 자세와 돌/목재 바닥·발판도 이 프로젝트용 AI 생성 에셋이다. 실제로 쓰지 않는 셀은 좌표 목록에서 제외하고, 찌르기는 단독 스프라이트로 분리해 인접 셀의 칼이 잘리지 않도록 했다. 원본 PNG를 보존하고 런타임 클리핑용 좌표만 작성한다.

## 캐릭터·배경

2026-11-09 D23 당시: `player/run-rig-v1.png`는 기존 주인공을 참고해 내장 imagegen으로 생성한 달리기 분리 원화였다. D24에서 전신 시트로 교체했으며 이전 원본은 보존한다.

2026-11-08 제품 흐름 보완: `backgrounds/mountain-trail-v1.png`와 `backgrounds/dojo-courtyard-v1.png`는 기존 배경을 스타일 참고로 내장 image_gen에서 별도 생성했다. 원본 산 배경을 보존했고 새 파일을 각각 산길·도장 앞에 연결했다. 최종 요청문은 [배경 생성 기록](backgrounds/GENERATION.md)에 보존했다. 게임에서 비·색조를 별도 렌더링하며 새 배경 PNG 자체를 재편집하지 않았다.

주인공(삿갓·남색 무복·적색 허리띠), 검사, 창병, 도장주, 산과 도장 배경은 이 프로젝트용으로 AI 이미지 생성 도구에서 제작했다. 주인공은 몸과 공통 장검을 나누어 사용한다. 프레임 좌표·손 위치·칼 각도·타이밍은 게임의 JSON 데이터로 지정한다. 원본 PNG를 자동 보정하거나 배경 제거 필터로 다시 가공하지 않았다.

기존 1타 공격 제작 때 [Martial Hero / LuizMelo](https://luizmelo.itch.io/martial-hero)의 공개 동작 영상을 준비·회전·회수의 참고로 사용했다. 해당 게임 캐릭터 이미지나 스프라이트 파일은 배포물에 넣지 않았다.

## PixelFX

[patch-gg/pixelfx](https://github.com/patch-gg/pixelfx), MIT License.

- 사용 효과: `melee/sword-slash`, `melee/thrust`, `impacts/parry`, `impacts/hit-spark`.
- PNG·JSON 시트로 내보냈으며 검격 팔레트를 게임의 회색·백색 계열로 조정했다.
- 라이선스 원문: `licenses/pixelfx-MIT.txt`, 고지: `licenses/pixelfx-NOTICE.md`.
- 일부 효과 원작: Hugo Duprez / Sprite Fusion, MIT. 포함된 원문 고지를 유지한다.
- PixelFX의 기본 캐릭터·전용 글꼴은 사용하지 않는다.

## 녹음 효과음

### 현재 검격 적중·패링 구성

2026-11-08 D21: 새로운 검격 원음을 내려받거나 다시 합성하지 않았다. 기존 `game-impact-3-soft.wav`를 육참골단 반격 역할에도 연결하고, 잔영은 별도 채널의 낮은 게인으로 혼합한다. 패링의 남은 칼바람 정리와 같은 반격의 중복 피격음 정리는 런타임 처리다. 음색의 사용자 채택이나 청취 합격으로 해석하지 않는다.

- [Sword Hit / qubodup](https://freesound.org/people/qubodup/sounds/442769/), CC0. 제작자는 FreeDink의 sword1.wav 대체를 목표로 구성한 소리라고 설명한다. 실제 배포 게임에서 채택됐다는 뜻으로 쓰지 않는다. `source-game-sword.mp3`와 변환 PCM 사본을 보존했다.
- [Slash - Rpg / colorsCrimsonTears](https://freesound.org/people/colorsCrimsonTears/sounds/580307/), CC0. 클래식 RPG에서 적을 베는 소리를 목표로 제작한 완성형 절삭음이다. `source-game-rpg-slash.mp3`와 PCM 사본을 보존했다.
- [Meat Slime Hit Layer 1](https://freesound.org/people/qubodup/sounds/877025/), [2](https://freesound.org/people/qubodup/sounds/877026/), [3](https://freesound.org/people/qubodup/sounds/877027/), qubodup, CC0. 제작자는 Netherspire 트레일러용 베기 적중을 보강하기 위해 구성했다고 설명한다. `source-game-cut-1/2/3.mp3`와 PCM 사본을 보존했다.
- 위 파일은 로그인 없이 공개된 Freesound 고품질 MP3 미리보기를 내려받아 사용했다. 원본 WAV/FLAC 마스터나 무손실 다운로드라고 부르지 않는다. PCM 사본은 SDL_mixer로 44.1kHz mono로 변환하고 25% 게인을 적용했다. 편집 시 층별 음량을 다시 맞췄다.
- `game-impact-1/2/3-soft.wav`: 완성형 검격·절삭·베기 대상 소리를 겹친 0.29/0.32/0.38초 적중음. `game-parry-1/2/3-soft.wav`: 기존 StarNinjas 금속 반응에 짧은 검격층을 겹치고 0.21초로 정리했다. 제작용 `tools/prepare_game_audio.py`로 재현하며 numpy는 제작 시에만 필요하다.
- 현재 게임은 휘두름에 기존 칼바람, 적중에 새 검격 합성, 피격에 기존 몸 타격, 패링에 새 짧은 금속 반응을 사용한다. 합성은 소리 층을 섞는다는 의미이며 생성형 모델로 만든 음원이라는 뜻이 아니다. 전투 기본 음량 15%와 채널 제한은 유지한다.

### 기존 소스와 보존한 이전 구성

- [Swishes Sound Pack / artisticdude](https://opengameart.org/content/swishes-sound-pack), CC0. `swish-1.wav`, `swish-7.wav`, `swish-9.wav`를 검격 바람 소리로 사용.
- [20 Sword Sound Effects / StarNinjas](https://opengameart.org/content/20-sword-sound-effects-attacks-and-clashes), CC0. `sword.4.ogg`, `sword_clash.3.ogg`, `sword_clash.5.ogg`, `sword_clash.8.ogg`, `sword_clash.10.ogg`를 적중·패링·선택에 사용. [작가 페이지](https://opengameart.org/users/starninjas).
- [37 hits/punches / Independent.nu](https://opengameart.org/node/2558), qubodup 게시, CC0. `hit09.mp3.flac`, `hit10.mp3.flac`, `hit18.mp3.flac`를 각각 `body-1.flac`, `body-2.flac`, `body-3.flac`로 보존했다. 이 녹음과 소량의 기존 칼 적중음을 혼합해 1·2·3타의 `impact-*-soft.wav`를 만들었다. 몸 타격음은 0.20/0.24/0.30초, 2.2kHz 저역 통과, 피크 0.30/0.32/0.36으로 제한했다. 합성 발진음은 추가하지 않았다.
- 런타임에는 원본에서 고음·DC 성분·앞뒤 클릭을 줄이고 피크를 제한한 `*-soft.wav` 파일을 사용한다. 패링 금속음은 0.48초·2.1kHz·피크 0.34로 줄였다. 기본 재생 음량 15%, 칼바람 채널은 그중 65%, 일반 적중 85%, 잔영검 42.5%. 원본 녹음 파일도 함께 보존한다. 수치는 장치별 청취 평가를 대신하지 않는다.
- CC0 원문: <https://creativecommons.org/publicdomain/zero/1.0/>.

Windows 맑은 고딕은 설치된 시스템 글꼴을 읽으며 게임 폴더에 재배포하지 않는다.

v26 주인공 질주(run-v26.png)와 제동 자세(brake-v26.png)는 기존 주인공 복장을 참조한 내장 imagegen 생성물이다. 질주 후보 8칸에서 7자세를 선택하고 발·손·칼 기준점을 개별 등록했다.

`assets/player/run-draw-ready.png`의 두 준비 자세는 실행 중인 주인공의 질주·제동·첫 공격 원화를 참조한 내장 imagegen 결과다. 원본의 투명 배경을 유지하고 `animations.json`에 자세별 영역, 앞발, 손잡이, 칼끝을 등록했다.

## 외부 원본 전투 효과음

StarNinjas의 [20 Sword Sound Effects](https://opengameart.org/content/20-sword-sound-effects-attacks-and-clashes)와 Kenney의 [Impact Sounds](https://kenney.nl/assets/impact-sounds)는 CC0다. 아래 원본을 겹치거나 합성하지 않고 각각 모노 44.1kHz 16비트 WAV로 변환했다. 앞 무음, 길이, 음량, 가장자리 페이드만 조정했다.

| 적용 파일 순서 | 제작자 | 원본 파일 |
| --- | --- | --- |
| external-swing-1~3 | StarNinjas | sword.4.ogg, sword.6.ogg, sword.3.ogg |
| external-parry-1~3 | Kenney | impactMetal_light_002.ogg, impactMetal_medium_001.ogg, impactMetal_light_004.ogg |
| external-impact-1~3 | Kenney | impactSoft_medium_001.ogg, impactSoft_medium_002.ogg, impactSoft_heavy_001.ogg |
| spear-sweep-cue.wav | Kenney | impactWood_light_003.ogg |
| roof-drop-cue.wav | Kenney | impactMetal_medium_003.ogg |
| rear-ready.wav | Kenney | RPG Audio / cloth2.ogg |
| footstep-wood-1.wav | Kenney | impactWood_light_000.ogg |
| footstep-wood-2.wav | Kenney | impactWood_light_002.ogg |
| land-wood.wav | Kenney | impactWood_medium_000.ogg |

뒤 공격 준비음은 [Kenney RPG Audio](https://kenney.nl/assets/rpg-audio)의 CC0 원음 `cloth2.ogg`를 쓴다. 기존에 보존한 OGG의 앞 무음을 줄여 0.17초, 44.1kHz 모노로 변환하고 짧게 페이드했다. 변환 파일 피크는 −9.48 dBFS다.

마룻바닥 세 소리는 `source-presentation-v2-kenney-impact.zip`에서 가져왔다. 앞 무음을 줄이고 0.115초·0.125초·0.180초로 잘라 짧은 페이드를 적용했다. 계측 피크는 각각 −13.97·−12.64·−15.53 dBFS다.

횡창과 낙창 예고음은 원본에 −8dB 게인과 끝 30ms 페이드를 적용했다.

## 내전·도장 배경 음악

- `dojo-whispers.wav`는 Ruhinre의 [Whispers in the Fog](https://opengameart.org/content/whispers-in-the-fog) 루프를 변환했다. CC0. 스테레오 44.1kHz PCM으로 변환하고 처음 12ms와 끝 32ms에 페이드를 넣었다.
- `dojo-taiko.wav`는 Marwan Antonios의 [Cinematic percussion loop](https://opengameart.org/content/cinematic-percussion-loop)에서 가져왔다. CC0. 32Hz 하이패스와 1.6kHz 로우패스, -7dB 게인, 같은 시작과 끝 페이드를 적용했다. 원본의 12초 타이밍은 유지한다.
`assets/enemies/boss-attack-links.png`는 기존 도장주 복장·체형을 참조해 내장 이미지 생성으로 만든 돌진 3자세와 연속 찌르기 준비 1자세다. 투명 원화에 접지와 칼끝 좌표만 등록했다.
- 결말 배경 dojo-epilogue.png는 프로젝트의 기존 도장 원화를 참조해 새벽의 빈 실내를 생성한 이미지다.
- 심화 삼연전의 dojo-bell-court.png는 프로젝트의 도장 처마 배경을 참조해 별도로 생성한 종루 원화다.
- `enemies/floodguard.png`와 `enemies/floodguard-gait.png`는 프로젝트 검 수문장의 질감을 참조해 생성한 장창 수문장의 투명 전투 9자세와 보행 4자세다. `enemies/floodguard-registration.json`에 그리는 범위와 발·창끝 좌표를 등록했다.
- `backgrounds/watergate-hall.png`는 프로젝트 수문 마당과 처마 회랑을 참조해 새로 그린 수문 회랑 배경이다.
- `audio/sluice-drips.wav`는 JaggedStone의 [Loopable Dungeon Ambience](https://opengameart.org/node/29778), CC0 원음 `dungeon_ambient_1.ogg`의 59~78초 구간을 사용한다. 저·고역을 정리하고 마지막 1초와 시작을 교차해 18초, 44.1kHz 스테레오 PCM 루프로 저장했다.

`player/augment-flow.png`, `player/augment-retreat.png`, `player/augment-fall.png`는 기존 주인공 원화의 복장을 참조해 내장 이미지 생성으로 만든 흘려베기·후퇴·낙철 전신 12자세다. 투명 원화의 프레임 범위, 발 기준점, 타격 자세의 손잡이와 칼끝을 `player/augment-poses.json`에 등록했다.

`enemies/rebuilt-*.png`는 기존 검병·창병·두 수문장·도장주 원화를 참조한 내장 이미지 생성 전신 자세다. `fx/rebuilt-combat.png`에는 같은 방식으로 생성한 검광·쓸기·찌르기·패링·피격·착지·2페이즈 전환 원화가 있다. 두 아틀라스의 JSON에 프레임 영역, 시간, 기준점과 시각 접촉점을 등록했다.

## 2026-12-11 전투 효과음 v21

`audio/sfx-v21-*.wav` 11개(휘두름 3, 적중 3, 패링 2, 적 칼 부딪힘, 반격, 피격)는 `tools/build_sfx_v21.py`로 만든다. 원음은 모두 CC0이고 저장소에 이미 있는 것만 썼다: StarNinjas 20 Sword Sound Effects(sword.3/4/6, 휘두름 칼날층), Kenney Impact Sounds(impactMetal_medium, impactPunch), Kenney RPG Audio(cloth1/3), 위 표의 qubodup Sword Hit·Meat Slime Hit, colorsCrimsonTears Slash - Rpg. 바람 소리·강철 울림·몸 둔탁음·딸깍음은 스크립트에서 합성했다. 각 파일은 바꾼 이전 파일(external-*)과 음량(RMS)을 맞추고 정점을 0.47 아래로 부드럽게 눌렀다. 이전 파일은 지우지 않았다.

## 2026-12-11 전투 효과음 v22
- `assets/audio/sfx-v22-*.wav` — `tools/build_sfx_v22.py`가 만든 파일. 원음은 모두 CC0:
  Kenney RPG Audio(drawKnife1~3, chop, cloth2·4, metalLatch), Kenney Impact Sounds(impactBell_heavy, impactPlate, impactSoft),
  StarNinjas sword pack(sword.5). 합성층(바람·쇠 울림·저음)은 스크립트가 만든다.

## 2026-12-11 전투 효과음 v23
- `assets/audio/sfx-v23-*.wav` — `tools/build_sfx_v23.py`가 만든 파일. 녹음된 실제 칼 소리 위주이며 합성층은 저음(thump)만 남겼다.
- Chequered Ink, "400+ Sounds Pack" 및 "96 Extra SFX" (https://ci.itch.io/400-sounds-pack) — CC0 1.0. 페이지에 상업적 사용 가능, 생성형 AI 미사용으로 명시.
  사용: sword_slice, sword_light, sword_clash, sword_clash_2, sword_unsheath, metal_blunt_tap, metal_clang, swipe, whoosh_1·2, punch_2·3, splat_quick, hit_muffled, impact_heavy_dull_2.
- Hove Audio, "Sword Combat Sound Effects Pack FREE VERSION" (https://hoveaudio.itch.io/sword-combat-sound-effects-pack-free-version) — 페이지 태그 "Royalty Free", 제작자 댓글로 출처 표기 불필요. zip 안에 별도 라이선스 문서는 없다.
  사용: SwordStab 01·11·17, SwordStabwRing 01, BaseMetal 03·06, Ring FX 01, Whoosh 26.
- 원본 zip은 `verification/external-sfx/`(git 제외)에 보관한다. 출처 표기 의무는 없지만 기록으로 남긴다.
