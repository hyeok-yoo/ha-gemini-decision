<p align="center">
  <img src="docs/banner.png" alt="Gemini Decision for Home Assistant" width="100%">
</p>

<p align="center">
  <b>English</b> · <a href="README.ko.md">한국어</a>
</p>

<h3 align="center">Your automations ask yes-or-no questions. Stop answering them with paragraphs.</h3>

<p align="center">
  Gemini Decision models as a native <code>ai_task.evaluate</code> entity: probabilities for yes/no, multiple choice and scores,<br>
  straight from camera snapshots, audio, video or documents. It has no Python dependencies, so Home Assistant updates won't break it.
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
  <a href="https://my.home-assistant.io/redirect/hacs_repository/?owner=hyeok-yoo&repository=ha-gemini-decision&category=integration"><img src="https://my.home-assistant.io/badges/hacs_repository.svg" alt="Open in HACS"></a>
  <a href="https://my.home-assistant.io/redirect/config_flow_start/?domain=gemini_decision"><img src="https://my.home-assistant.io/badges/config_flow_start.svg" alt="Add integration"></a>
</p>

<p align="center">
  <a href="#quick-start">Quick start</a> ·
  <a href="#examples">Examples</a> ·
  <a href="#how-it-works">How it works</a> ·
  <a href="#faq">FAQ</a> ·
  <a href="README.ko.md">한국어</a>
</p>

---

## Why

You point a chat model at a doorbell snapshot and ask *"is someone at the door?"*. You get back *"Yes, it appears that a person is standing near the entrance..."*, and now your automation has to parse prose, guess what "appears" means, and break the day the model phrases it differently.

I hit this with my own room-presence automations, where the replies kept drifting out of format, and moving them to a Decision model is why this integration exists.

Gemini Decision models return the answer in the format you asked for:

| | Chat model via `ai_task.generate_data` | **Gemini Decision via `ai_task.evaluate`** |
|---|---|---|
| Answer | Free text, or JSON you hope it follows | A number between 0 and 1, an option, or a score |
| Ambiguous scene | Confident-sounding guess | A middling probability you can act on |
| Automation logic | Regex or template parsing | `{{ result.answers.person.noul > 0.8 }}` |
| Same input twice | Can change wording | Same answer in my tests |

## Features

- **Three question types**: `noul` (yes/no probability), `choice` (probability for every option), `score` (a level on your own scale).
- **Multimodal**: attach camera snapshots, audio clips, video and documents (CSV, PDF, ...). JPEG, PNG, WAV, MP4 and friends are sent as-is.
- **Native Home Assistant entity**: plugs into the Decisions slot that Home Assistant added in 2026.11. No custom actions to learn.
- **Zero dependencies**: talks to the Gemini API over plain HTTP. It doesn't touch Home Assistant's own `google-genai` version.
- **Reuses your key**: if the built-in Google Generative AI integration is set up, leave the key empty and it uses that one (server-side, never sent to your browser).
- **Strict answers**: if the API returns a missing option, a wrong type or a broken score, the action fails loudly instead of handing your automation garbage.
- **Tested** on Home Assistant 2026.11.0, 2026.12 and the current dev branch.

## Quick start

1. **Install.** Click **Open in HACS** above (or add this repository as a custom repository, category *Integration*), install **Gemini Decision**, and restart Home Assistant.
   <br>Manual install: copy `custom_components/gemini_decision` to `config/custom_components/` and restart.
2. **Add the integration.** Click **Add integration** above, or go to Settings > Devices & services > Add integration > *Gemini Decision*. Paste a [Gemini API key](https://aistudio.google.com/app/apikey), or leave it empty to reuse the Google Generative AI integration's key.
3. **Ask something.** You now have `ai_task.google_ai_evaluation`. Try it in Developer tools > Actions:

```yaml
action: ai_task.evaluate
data:
  entity_id: ai_task.google_ai_evaluation
  task_name: smoke test
  state: "It's 2 PM, sunny, and the blinds are open."
  questions:
    daytime:
      type: noul
      instructions: Is it daytime?
response_variable: result
```

```yaml
answers:
  daytime:
    type: noul
    noul: 0.985
```

## Examples

### Who is at the door?

```yaml
triggers:
  - trigger: state
    entity_id: binary_sensor.doorbell_person
    to: "on"
actions:
  - action: ai_task.evaluate
    data:
      entity_id: ai_task.google_ai_evaluation
      task_name: doorbell
      attachments:
        - media_content_id: media-source://camera/camera.doorbell
          media_content_type: image/jpeg
      questions:
        person:
          type: noul
          instructions: Is a person standing at the door?
        who:
          type: choice
          instructions: Who is most likely at the door?
          criteria:
            courier: A delivery or courier worker holding a parcel
            resident: Someone who lives here, using a key or the keypad
            visitor: Anyone else
    response_variable: result
  - if: "{{ result.answers.person.noul > 0.8 and result.answers.who.choice == 'courier' }}"
    then:
      - action: notify.mobile_app_phone
        data:
          message: "Courier at the door ({{ (result.answers.who.probabilities.courier * 100) | round }}% sure)"
```

### Where is everyone in the room?

```yaml
- action: ai_task.evaluate
  data:
    entity_id: ai_task.google_ai_evaluation
    task_name: bedroom occupancy
    attachments:
      - media_content_id: media-source://camera/camera.bedroom
        media_content_type: image/jpeg
    questions:
      spot:
        type: choice
        instructions: Where is the person in this room?
        criteria:
          bed: Lying or sitting on the bed
          desk: Sitting at the desk
          room: Elsewhere in the room
          empty: Nobody is in the room
  response_variable: room
```

### How messy is the kitchen?

```yaml
questions:
  mess:
    type: score
    instructions: How much cleaning does the counter need?
    criteria:
      - Spotless
      - A few items out
      - Needs a wipe
      - Needs real cleaning
```

`result.answers.mess.score` is the expected level (0-3 here), and `probabilities` lists the chance of each level.

## How it works

```mermaid
flowchart LR
    A[Automation or script] -->|ai_task.evaluate| B[Home Assistant AI task]
    B --> C[Gemini Decision entity]
    C -->|questions + state + attachments| D[(Gemini Decisions API)]
    D -->|probabilities| C
    C -->|validated answers| A
```

The entity sends your `state` text, attachments and questions to the Gemini Decisions API in one request, checks that every answer matches the question you asked, and returns Home Assistant's standard evaluation result. Transient API errors (rate limits, 5xx) are retried twice.

You can switch the model in the integration's options. The default is `models/gemini-decision-1`.

## FAQ

**Is this the official Google Gemini integration?**
No. It's a community integration that adds evaluation support next to the built-in Google Generative AI integration, which doesn't support `ai_task.evaluate` yet. If that changes, you can switch to it and remove this one.

**Does it change my existing Gemini conversation agent, TTS or STT?**
No. It's a separate integration with its own entity, and it doesn't install or replace any Python packages.

**What about privacy?**
On the free tier, Google may use your inputs to improve its products. On a paid key it doesn't, but Google still keeps requests for a limited time to check for abuse ([details](https://ai.google.dev/gemini-api/docs/zdr)). So use a paid key for indoor cameras, or skip pictures entirely.

You don't need images at all, by the way. Plain sensor states work fine:

```yaml
state: "Bedroom lights off, TV off, no motion for 20 minutes, phone charging on the nightstand."
```

**Which Home Assistant versions are supported?**
2026.11 and newer, the release that added `ai_task.evaluate`. Older versions don't have the action, so the integration refuses to load there.

## Support

If this saves you from one more regex over an LLM reply, consider [sponsoring](https://github.com/sponsors/hyeok-yoo) or starring the repo. Bug reports and ideas are welcome in [issues](https://github.com/hyeok-yoo/ha-gemini-decision/issues).

---

## 한국어

한국어 설명은 [README.ko.md](README.ko.md)에 있습니다.

---

<p align="center">
  Made by <a href="https://github.com/hyeok-yoo">Hyeok Yoo</a> · Not affiliated with Google or Nabu Casa
</p>
