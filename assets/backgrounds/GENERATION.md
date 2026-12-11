# 스테이지 배경 생성 기록

2026-11-08. 내장 image_gen으로 생성. 참조는 기존 `mountain.png`의 도트 밀도·분위기·팔레트이며 원본 파일을 덮어쓰지 않았다. 생성 PNG를 수정/필터링하지 않고 게임에서 배경 크기로 표시한다. 아래는 최종 요청문이다.

## mountain-trail-v1.png

Create one production background asset for our existing East Asian swordsman side-scrolling pixel action game '벼랑 아래 칼날'. Reference image is STYLE/PALETTE reference only, not an edit target. New scene: stage 2, ascending mountain trail through old pine forest after light rain, cold deep blue-green atmosphere, mist layers, rugged rock faces, aged stone lanterns and distant stone steps climbing toward a barely visible mountain dojo. Match reference's serious restrained dense pixel art, crisp hand-placed pixel clusters, no soft painterly brushwork, no bright comic colors. Wide landscape 16:9 composition, side-view orthographic background, horizon and distant details in upper half; lower 45% dark low-detail mist and forest depth so real game characters and separate floor tiles read clearly. No solid ground at the bottom, no foreground platforms, no playable stairs or colliding scenery. Keep the horizontal middle area uncluttered. No people, no swords, no text, no UI, no logo, no rain streak overlay (game renders it). Professionally layered environmental art, consistent with attached dusk mountains. This must be an individual full background, not a contact sheet or mockup.

## dojo-courtyard-v1.png

Produce ONE full 16:9 landscape game BACKGROUND asset, serious East Asian pixel art for the swordsman game 벼랑 아래 칼날. Attached image is only a reference for pixel density, lighting and palette, NOT composition. Entirely NEW scene: stage 3 just outside the reclaimed mountain sword dojo, close view of a weathered courtyard perimeter wall and an impressive closed dark-wood gate with curved charcoal tiled roofs, hanging narrow dark crimson cloth banners, moss and pine branches, the dojo roof visible behind the wall, dusky storm sky and faint crimson light. The architecture and wall occupy most of the upper 55% across the width, making this clearly different from a mountain panorama. Camera is side-view orthographic, NO perspective road leading toward the viewer, NO tall vertical torii poles in front of the combat plane. The lower 40% is dark desaturated low-detail mist/shadows, no visible solid floor or platforms (actual game renders those separately). No characters, no weapons, no text, no UI, no bright lights, no painterly airbrush. Match reference's crisp restrained detailed hand-placed pixel clusters and mature mood. Foreground swordsmen and their white weapon trails will be drawn over this, so keep contrast modest at lower/middle part. Individual usable background, not a mockup or sheet.
# 2026-11-29 도장 확장 배경

- `dojo-eaves.png`는 기존 도장 정문 배경의 남색·먹색 계열을 참조해 새로 그린 높은 처마와 절벽 골짜기다. 화면 하단을 안개로 정리해 플레이어와 발판의 윤곽이 드러나게 했다.
- `dojo-inner-hall.png`는 기존 달빛 도장 배경을 참조해 별도로 그린 회랑이다. 닫힌 내문과 푸른 창살, 낮은 등불을 두고 전투 높이의 명암을 눌렀다. 언뜻 동일한 방으로 읽히지 않도록 기존 도장의 달·외부 전망과 구성을 달리했다.
- 프로젝트 원화 참조로 생성했고 기존 배경을 보존한다. 두 배경은 충돌이나 발판을 정의하지 않는다.

- `dojo-upper-gallery.png`는 내전 상층 전용 원화다. 하층 회랑의 낡은 목재와 도트 밀도를 참조해 큰 개방 창과 고지 전망을 배치했다. 어두운 벽 앞에 캐릭터와 발판을 따로 표시한다.

- `dojo-epilogue.png`는 본편 결말 전용 원화다. 기존 도장의 찢어진 창호·붉은 천·목재와 같은 산 능선을 참조했다. 비어 있는 실내의 바닥과 새벽빛을 보이고 플레이 충돌면은 그리지 않는다.

- `dojo-bell-court.png`는 심화 삼연전 첫 조우 전용 원화다. `dojo-eaves.png`의 남색 계열과 도트 밀도를 참조해 왼쪽 종루와 오른쪽 먼 전각, 가운데 텅 빈 안개 골짜기를 배치했다. 무기와 지지면이 보이는 중하단은 낮은 질감의 배경이며, 발판과 전투 바닥은 기존 등록 좌표로 따로 그린다.

- 수로길 `mountain-waterway.png`와 수문 마당 `watergate-courtyard.png`는 기존 산길의 슬레이트색 지형·안개를 참조한 새 배경이다. 전자는 먼 산문과 바위 수로, 후자는 가까운 두 수문과 도르래를 보여 준다. 실제 지면·발판·낙창 판정은 게임에서 별도로 그린다.

- `watergate-hall.png`는 수문 마당과 처마 회랑을 질감 참조로 사용해 생성한 지하 수문 내부다. 세 돌 아치, 철창 뒤 두 물줄기, 오른쪽 끝 황동 권양기를 배치했다. 전투 높이는 어두운 벽과 물안개로 남겼다. 원화는 그대로 사용하고 작은 물빛 선, 돌 바닥, 발판과 엄폐는 게임에서 따로 그린다.
