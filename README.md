# PRICE 비공식 한글 패치

<p align="center">
  <a href="https://store.steampowered.com/app/465520/PRICE/">
    <img src="https://shared.akamai.steamstatic.com/store_item_assets/steam/apps/465520/header.jpg" alt="PRICE" width="460">
  </a>
</p>

<p align="center">
  <img src="https://shared.akamai.steamstatic.com/store_item_assets/steam/apps/465520/ss_ef7e222d9f700d9901522a33009692aacdcfcac0.600x338.jpg" alt="PRICE 게임 화면" width="400">
  <img src="https://shared.akamai.steamstatic.com/store_item_assets/steam/apps/465520/ss_ffc04abc57941c522b56a4f55980900ac9a68015.600x338.jpg" alt="PRICE 단서 조합 화면" width="400">
</p>

<p align="center"><sub>이미지 출처: <a href="https://store.steampowered.com/app/465520/PRICE/">Steam 상점 페이지</a> (영문판 화면)</sub></p>

YetuGame의 방탈출 어드벤처 **[PRICE](https://store.steampowered.com/app/465520/PRICE/)** (Steam, 영문판 v1.3.5)용 비공식 한국어 패치입니다.

- 대사 전체, 단서·아이템 이름과 설명을 한국어로 옮겼습니다.
- 글꼴을 **맑은 고딕(굵게)**으로 바꿨습니다. 원래 글꼴로는 한글이 깨지거나, 얇은 획(예: "같"의 ㅏ)이 흐리게 보입니다.
- 원작의 진행 버그 2개를 함께 고쳤습니다. (아래 참고)

> 이 저장소에는 게임 파일이 들어 있지 않습니다. 패처가 **여러분 PC에 설치된 정품 게임 파일**을 읽어서 그 자리에서 패치를 만듭니다.

## 설치

1. [Releases](../../releases)에서 `PRICE_KR_Patch.exe`를 내려받습니다.
2. 게임을 끈 상태에서 실행하고 `1`(설치)을 누릅니다.
   - 스팀 설치 폴더는 자동으로 찾습니다. 못 찾으면 `PRICE.exe`가 있는 폴더 경로를 붙여 넣으면 됩니다.
   - 게임이 `C:\Program Files (x86)` 안에 있어 권한 오류가 나면, exe를 마우스 오른쪽 버튼으로 눌러 **관리자 권한으로 실행**하세요.
3. 게임을 실행합니다.

**패치 전에 만든 세이브는 불러올 때 오류가 날 수 있습니다.** 새로 시작하는 것을 권장합니다.

### 제거

패처를 다시 실행해 `2`(제거)를 누르거나, 게임 폴더의 `scenario.xp3`를 지우면 원래대로 돌아갑니다. 게임 원본 파일은 수정하지 않습니다.

### 파이썬으로 직접 실행

```
python patcher/price_kr.py
```

Python 3.8 이상이면 되고, 추가로 설치할 라이브러리는 없습니다.

## 고친 원작 버그

| 증상 | 원인 |
|---|---|
| 오르골을 먼저 고치면 **작은 열쇠를 얻을 수 없어** 진행이 막힘 | 작은 열쇠 이벤트가 톱니바퀴 2를 가지고 있어야 발생하는데, 오르골이 톱니바퀴를 가져가 버림 |
| 특정 아이템 창을 열 때 게임이 멈춤 | 줄바꿈 함수가 제한 길이 안에 띄어쓰기가 없으면 범위를 벗어남 |

## 아직 영어인 부분

- 메뉴 버튼(Start, Load, Config 등)과 알림창(단서 획득, 비밀번호 입력 등)은 글씨가 그림에 들어 있어 아직 영어입니다.
- 회상 영상에 들어 있는 영어 자막은 바꾸지 않았습니다.

## 막혔을 때 (스포일러)

<details>
<summary>비밀번호</summary>

- 첫 번째 방 잠긴 서랍: `3725`
- 첫 번째 방 옷장: `666`
- 두 번째 방: `4659`

</details>

<details>
<summary>타로 카드 배치 (왼쪽부터)</summary>

연인 → 죽음 → 마법사 → 매달린 사람

</details>

## 저작권

PRICE의 모든 권리는 YetuGame에 있습니다. 이 패치는 비영리 팬 번역이며, 정품 게임이 있어야 사용할 수 있습니다. 권리자의 요청이 있으면 배포를 중단합니다.
