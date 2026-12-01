<p align="center">
  <img src="docs/banner.png" alt="Gemini Decision for Home Assistant" width="100%">
</p>

<p align="center">
  <a href="README.md">English</a> · <b>한국어</b>
</p>

<h3 align="center">자동화에 필요한 건 "예/아니오"인데, AI는 자꾸 문단으로 대답합니다.</h3>

<p align="center">
  Gemini Decision 모델을 Home Assistant의 <code>ai_task.evaluate</code>에 연결하는 통합입니다.<br>
  카메라 사진이나 음성, 문서를 보고 판단한 결과를 문장이 아니라 확률 숫자로 받을 수 있습니다.
</p>

<p align="center">
  <a href="https://hacs.xyz"><img src="https://img.shields.io/badge/HACS-Custom-41BDF5?style=for-the-badge&logo=homeassistantcommunitystore&logoColor=white" alt="HACS Custom"></a>
  <a href="https://github.com/hyeok-yoo/ha-gemini-decision/releases"><img src="https://img.shields.io/github/v/release/hyeok-yoo/ha-gemini-decision?style=for-the-badge&color=4285F4" alt="Release"></a>
  <a href="https://www.home-assistant.io"><img src="https://img.shields.io/badge/Home%20Assistant-2026.11%2B-18BCF2?style=for-the-badge&logo=homeassistant&logoColor=white" alt="Home Assistant 2026.11+"></a>
  <a href="https://ai.google.dev"><img src="https://img.shields.io/badge/Gemini-Decision-8E75B2?style=for-the-badge&logo=googlegemini&logoColor=white" alt="Gemini Decision"></a>
  <br>
  <a href="https://github.com/hyeok-yoo/ha-gemini-decision/actions/workflows/validate.yml"><img src="https://img.shields.io/github/actions/workflow/status/hyeok-yoo/ha-gemini-decision/validate.yml?style=for-the-badge&label=validate" alt="Validate"></a>
  <a href="LICENSE"><img src="https://img.shields.io/github/license/hyeok-yoo/ha-gemini-decision?style=for-the-badge&color=34A853" alt="License"></a>
  <a href="https://github.com/hyeok-yoo/ha-gemini-decision/stargazers"><img src="https://img.shields.io/github/stars/hyeok-yoo/ha-gemini-decision?style=for-the-badge&color=FBBC05" alt="Stars"></a>
  <a href="https://github.com/sponsors/hyeok-yoo"><img src="https://img.shields.io/badge/Sponsor-%E2%9D%A4-EA4AAA?style=for-the-badge&logo=githubsponsors&logoColor=white" alt="Sponsor"></a>
</p>

<p align="center">
  <a href="https://my.home-assistant.io/redirect/hacs_repository/?owner=hyeok-yoo&repository=ha-gemini-decision&category=integration"><img src="https://my.home-assistant.io/badges/hacs_repository.svg" alt="HACS에서 열기"></a>
  <a href="https://my.home-assistant.io/redirect/config_flow_start/?domain=gemini_decision"><img src="https://my.home-assistant.io/badges/config_flow_start.svg" alt="통합 추가"></a>
</p>

<p align="center">
  <a href="#설치">설치</a> ·
  <a href="#예제">예제</a> ·
  <a href="#동작-방식">동작 방식</a> ·
  <a href="#자주-묻는-질문">자주 묻는 질문</a>
</p>

---

## 만든 이유

현관 카메라 사진을 AI에 보내서 "문 앞에 사람 있어?"라고 물어보면 보통 이런 답이 옵니다.

> 네, 입구 근처에 사람이 서 있는 것으로 보입니다...

자동화에서 쓰려면 여기서 "네"를 뽑아내야 하는데, 모델이 말투를 조금만 바꿔도 조건문이 깨집니다. "보입니다"가 얼마나 확실하다는 건지도 알 수 없고요. 저도 재실 판정 자동화를 이렇게 만들었다가 형식이 틀어지는 일이 잦아서, 결국 Decision 모델로 옮기면서 이 통합을 만들었습니다.

Decision 모델은 물어본 형식 그대로 답을 줍니다.

| | 일반 모델 + `ai_task.generate_data` | Gemini Decision + `ai_task.evaluate` |
|---|---|---|
| 답 | 자유 문장, 또는 형식이 지켜지길 바라는 JSON | 0-1 사이 확률, 보기 중 하나, 점수 |
| 애매한 장면 | 그럴듯하게 단정함 | 애매하면 확률도 중간쯤으로 나옴 |
| 자동화 조건 | 정규식이나 템플릿으로 파싱 | `{{ result.answers.person.noul > 0.8 }}` |
| 같은 입력 반복 | 표현이 바뀔 수 있음 | 직접 테스트했을 때 매번 같은 값 |

## 기능

- **질문 3종류**: `noul`(예/아니오 확률), `choice`(보기마다 확률), `score`(직접 정한 단계 중 몇 단계인지)
- **첨부 파일**: 카메라 사진, 음성, 영상, 문서(CSV, PDF 등)를 같이 보낼 수 있습니다.
- **HA 기본 기능에 그대로 연결**: 2026.11에 생긴 AI 판정 기능(`ai_task.evaluate`)을 그대로 씁니다. 따로 익힐 서비스가 없습니다.
- **의존성 없음**: 구글 SDK 없이 HTTP로 직접 호출합니다. HA가 쓰는 `google-genai` 버전을 건드리지 않아서 업데이트할 때 꼬일 일이 없습니다.
- **API 키 재사용**: 기본 Google Generative AI 통합을 이미 쓰고 있다면 키 칸을 비워 두면 됩니다. 키는 서버 안에서만 쓰고 브라우저로 보내지 않습니다.
- **답 검증**: 보기에 없는 답이나 형식이 틀린 답이 오면 이상한 값을 넘기지 않고 오류를 냅니다.
- HA 2026.11.0, 2026.12, 개발 브랜치(dev)에서 테스트했습니다.

## 설치

1. 위의 **HACS에서 열기** 버튼을 누르고 **Gemini Decision**을 설치한 뒤 HA를 재시작합니다. 버튼이 안 되면 HACS에서 이 리포를 사용자 지정 리포지터리(카테고리: Integration)로 추가하면 됩니다.
   <br>HACS 없이 쓰려면 `custom_components/gemini_decision` 폴더를 `config/custom_components/`에 복사하고 재시작하세요.
2. **통합 추가** 버튼을 누르거나, 설정 > 기기 및 서비스 > 통합 추가에서 *Gemini Decision*을 찾습니다. [Gemini API 키](https://aistudio.google.com/app/apikey)를 넣고, Google Generative AI 통합의 키를 쓸 거면 비워 둡니다.
3. `ai_task.google_ai_evaluation` 엔티티가 생깁니다. 개발자 도구 > 작업에서 바로 테스트해 볼 수 있습니다.

```yaml
action: ai_task.evaluate
data:
  entity_id: ai_task.google_ai_evaluation
  task_name: 테스트
  state: "오후 2시, 맑음, 블라인드 열려 있음"
  questions:
    daytime:
      type: noul
      instructions: 지금 낮인가요?
response_variable: result
```

이렇게 나옵니다.

```yaml
answers:
  daytime:
    type: noul
    noul: 0.985
```

## 예제

### 현관에 누가 왔는지

택배 기사일 확률이 높을 때만 알림을 보내는 예제입니다.

```yaml
triggers:
  - trigger: state
    entity_id: binary_sensor.doorbell_person
    to: "on"
actions:
  - action: ai_task.evaluate
    data:
      entity_id: ai_task.google_ai_evaluation
      task_name: 도어벨
      attachments:
        - media_content_id: media-source://camera/camera.doorbell
          media_content_type: image/jpeg
      questions:
        person:
          type: noul
          instructions: 현관 앞에 사람이 서 있나요?
        who:
          type: choice
          instructions: 누가 왔을 가능성이 가장 높나요?
          criteria:
            courier: 택배 상자를 든 배송 기사
            resident: 열쇠나 도어록을 쓰는 집 사람
            visitor: 그 밖의 방문자
    response_variable: result
  - if: "{{ result.answers.person.noul > 0.8 and result.answers.who.choice == 'courier' }}"
    then:
      - action: notify.mobile_app_phone
        data:
          message: "택배 기사가 왔습니다 ({{ (result.answers.who.probabilities.courier * 100) | round }}%)"
```

### 방 안 어디에 있는지

```yaml
- action: ai_task.evaluate
  data:
    entity_id: ai_task.google_ai_evaluation
    task_name: 침실 재실
    attachments:
      - media_content_id: media-source://camera/camera.bedroom
        media_content_type: image/jpeg
    questions:
      spot:
        type: choice
        instructions: 사람이 방 안 어디에 있나요?
        criteria:
          bed: 침대에 누워 있거나 앉아 있음
          desk: 책상에 앉아 있음
          room: 방 안 다른 곳
          empty: 아무도 없음
  response_variable: room
```

### 주방이 얼마나 어질러졌는지

```yaml
questions:
  mess:
    type: score
    instructions: 조리대를 얼마나 치워야 하나요?
    criteria:
      - 깨끗함
      - 물건 몇 개 나와 있음
      - 한 번 닦아야 함
      - 제대로 치워야 함
```

`result.answers.mess.score`에 예상 단계(여기서는 0-3)가 들어오고, `probabilities`에 단계별 확률이 같이 들어옵니다.

## 동작 방식

```mermaid
flowchart LR
    A[자동화·스크립트] -->|ai_task.evaluate| B[HA AI task]
    B --> C[Gemini Decision 엔티티]
    C -->|질문 + 상태 + 첨부| D[(Gemini Decisions API)]
    D -->|확률| C
    C -->|검증한 답| A
```

`state` 문장, 첨부 파일, 질문을 한 번의 요청으로 보내고, 돌아온 답이 질문과 맞는지 하나씩 확인한 다음 HA 표준 형식으로 돌려줍니다. 요청 한도 초과나 서버 오류 같은 일시적인 실패는 두 번까지 다시 시도합니다.

모델은 통합 옵션에서 바꿀 수 있고, 기본값은 `models/gemini-decision-1`입니다.

## 자주 묻는 질문

**공식 통합인가요?**
아닙니다. 기본 Google Generative AI 통합이 아직 `ai_task.evaluate`를 지원하지 않아서 따로 만든 커뮤니티 통합입니다. 나중에 기본 통합에서 지원하면 그쪽으로 옮기고 이건 지우면 됩니다.

**기존 Gemini 대화 에이전트나 TTS, STT에 영향이 있나요?**
없습니다. 엔티티가 따로 생기는 별도 통합이고, 파이썬 패키지도 설치하지 않습니다.

**개인정보는 괜찮나요?**
무료 등급은 입력 데이터가 구글 제품 개선에 쓰일 수 있습니다. 유료 키는 그렇게 쓰이지 않지만, 부정 사용 확인용으로 요청 기록을 일정 기간 보관합니다([자세히](https://ai.google.dev/gemini-api/docs/zdr)). 방 안 카메라 사진을 보낼 거라면 유료 키를 쓰시고, 아예 사진을 안 보내는 방법도 있습니다.

사진이 꼭 필요한 건 아닙니다. 센서 상태를 글로만 넣어도 잘 판단합니다.

```yaml
state: "침실 조명 꺼짐, TV 꺼짐, 20분째 움직임 없음, 휴대폰 협탁에서 충전 중"
```

**HA 버전은 어디까지 되나요?**
`ai_task.evaluate`가 처음 들어온 2026.11부터 됩니다. 그 이전 버전에는 이 기능 자체가 없어서 통합이 로드되지 않습니다.

## 후원

쓸 만했다면 [후원](https://github.com/sponsors/hyeok-yoo)이나 스타로 응원해 주시면 큰 힘이 됩니다. 버그나 아이디어는 [이슈](https://github.com/hyeok-yoo/ha-gemini-decision/issues)에 남겨 주세요. 한국어로 써 주셔도 됩니다.

---

<p align="center">
  Made by <a href="https://github.com/hyeok-yoo">Hyeok Yoo</a> · Google, Nabu Casa와 관계없는 개인 프로젝트입니다
</p>
