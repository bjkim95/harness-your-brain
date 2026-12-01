<p align="right">
  <a href="README.md">English</a> | <strong>한국어</strong> | <a href="README.zh-CN.md">简体中文</a> | <a href="README.ja.md">日本語</a>
</p>

<p align="center">
  <img src="assets/teaser.png" alt="픽셀 아트 배너: 클라이밍 하네스를 찬 만화풍 뇌가 연필과 포스트잇을 들고, 앞서 바위를 오르는 작은 로봇과 로프로 이어져 있다. 에이전트는 앞서가고 뇌가 줄을 잡고 있다." width="100%" />
</p>

<h1 align="center">harness-your-brain</h1>

<p align="center">
  <strong>에이전트가 일을 할 때도 판단은 내 것으로.</strong>
  <br/>
  <a href="https://x.com/addyosmani">Addy Osmani</a>의 X 글 <a href="https://x.com/addyosmani/article/2117512471930167377"><em>Critical thinking when agents do the work</em></a>를 바탕으로 만들었습니다.
  <br/><br/>
  <sub>연구자를 위한 작은 코딩 에이전트 plugin입니다. 에이전트가 돌기 전에 한 줄, 결과를 읽은 뒤에 한 줄을 직접 씁니다.</sub>
  <br/>
  <sub>hyb는 그 줄을 그대로 남기고, 에이전트에게는 확인할 수 있는 형태로 보고하라고 요청합니다.</sub>
</p>

<p align="center">
  <a href="LICENSE"><img alt="MIT license" src="https://img.shields.io/badge/license-MIT-green?style=flat-square"></a>
  <img alt="Status: early" src="https://img.shields.io/badge/status-early-orange?style=flat-square">
</p>

<p align="center">
  <a href="#빠른-시작">빠른 시작</a> ·
  <a href="#왜">왜</a> ·
  <a href="#내가-쓰는-줄">내가 쓰는 줄</a> ·
  <a href="#hyb가-하는-일">hyb가 하는 일</a> ·
  <a href="#명령">명령</a> ·
  <a href="#다른-에이전트">다른 에이전트</a> ·
  <a href="#데이터">데이터</a>
</p>

---

## 빠른 시작

Claude Code에서:

```text
/plugin marketplace add bjkim95/harness-your-brain
/plugin install hyb@harness-your-brain
```

Claude Code를 재시작하고, 쓸 프로젝트에서:

```text
/hyb:init
```

그다음 일을 맡길 때 예측부터 씁니다:

```text
p: 학습률을 낮추면 2k step 안에 수렴한다
o: 3k step까지 안 되면 예전 스케줄로 돌아간다
학습률 낮춰서 돌려줘
```

답 위에 `hyb: 예측, 아니면 저장 → unit 261201-33e2 "학습률 낮춰서 돌려줘"` 같은 줄이 보이면 됩니다. 결과를 읽은 뒤에는 이번 확인이 다루지 않은 것 하나로 unit을 닫습니다:

```text
u: seed 0만 봄. 다른 seed는 안 돌림
```

`/hyb:report`는 기록된 것을 보여 줍니다. `/hyb:help`는 줄 목록이고, `/hyb:tutorial <내 연구 주제>`는 내 주제 옆의 예시 작업으로 줄 쓰는 법을 보여 줍니다.

`python3`만 있으면 됩니다(3.10에서 시험). 다른 패키지는 필요 없습니다.

## 왜

아이디어는 Addy Osmani의 글 [*Critical thinking when agents do the work*](https://x.com/addyosmani/article/2117512471930167377)에서 왔습니다. 에이전트가 일을 하면 결과는 대개 그럴듯해 보이고, 내 예상을 세우지 않은 채 받아들이기 쉽습니다. 그러면 결과가 놀라운 것이었는지, 무엇을 배웠는지, 무엇이 끝내 확인되지 않았는지 알 수 없게 됩니다.

hyb는 대신 생각해 주지 않습니다. 중요한 두 순간에 내 말로 쓴 한 줄을 요청하고, 그것을 남깁니다.

| 문제 | 벌어지는 일 | hyb가 하는 일 |
| :--- | :--- | :--- |
| 예측 없이 일을 넘긴다 | 무엇이 돌아와도 괜찮아 보인다 | `p:`가 에이전트가 돌기 전의 예측을 원문 그대로 저장한다 |
| 에이전트가 "끝났다"고 한다 | 무엇을 돌렸고 열었고 가정했는지 모른다 | 영수증을 요청한다: 판정, 열어 볼 수 있는 증거, 대신 내린 결정, 확인하지 않은 것 |
| 다른 에이전트가 대신 `p:`를 쓴다 | 내가 쓰지 않은 줄로 기록이 찬다 | 다른 세션이나 에이전트가 전달한 메시지는 내 줄로 저장하지 않는다. Claude Code에서는 턴이 끝난 뒤 줄마다 출처를 확인한다 |
| 어느새 안 쓰게 된다 | 아무도 모른다 | 14일 동안 줄이 없으면 세션마다 한 번, 일부러 멈춘 것인지 묻는다 |

## 내가 쓰는 줄

메시지 맨 위에 한 줄에 하나씩 씁니다.

| 짧게 | 길게 | 언제 |
| :--- | :--- | :--- |
| `p:` | `예측:` | 일을 넘기기 전: 무엇이 일어날지 |
| `o:` | `아니면:` | (선택) 넘기기 전: 예측이 틀리면 무엇을 할지 |
| `i:` | `내 이해:` | 중요한 제안을 받아들이기 전: 그 제안을 내 말로 |
| `u:` | `미확인:` | 결과를 읽은 뒤: 이번 확인이 다루지 않은 것 하나. unit이 닫힌다 |
| `s:` | `건너뜀:` | 줄 없이 넘어갈 때: 이유 |
| `c:` | `반론:` | 내 `p:`/`o:`의 반대편 논리를 에이전트에게 요청. 내 줄로 저장되지는 않는다 |

- `p:`와 `s:`는 unit을 엽니다. `o:`, `i:`, `u:`는 열린 unit에 붙습니다. 콜론 뒤의 `#id`로 unit을 직접 가리킬 수 있습니다(예: `u: #a3f2 …`). 열린 unit은 14일 뒤 만료됩니다.
- 긴 형태는 영어, 중국어, 일본어로도 됩니다(`Prediction:`, `预测：`, `予測：` 등). `hyb help --lang en|zh|ja`로 볼 수 있습니다.
- `c: p`나 `c: o`는 그 줄만, `c: <각도>`는 그 각도에서 반론을 요청합니다. 반론을 듣고 줄을 고쳐도 처음 줄이 원문으로 남습니다.

## hyb가 하는 일

- **줄을 남깁니다.** 프로젝트 안 `.hyb/`에 시각과 함께, unit으로 묶어 저장합니다.
- **줄이 어디서 왔는지 확인합니다.** 턴이 끝나면 Claude Code transcript를 읽어, 직접 친 줄과 다른 세션이나 하위 에이전트가 전달한 줄을 가립니다.
- **에이전트 맥락에 짧은 지시를 넣습니다.**
  - 영수증 형태로 보고하기(판정, 증거마다 `[path]` · `[cell]` · `[cite]` · `[run]` · `[remote]` · `[step]` 종류 표시, 대신 내린 결정, 확인하지 않은 것)
  - 내 `p:`/`o:`에서 사실 문제만 짚기
  - 자기 예측을 먼저 내놓지 않기
  - 내 예측 줄을 다른 에이전트에게 넘기지 않기
- **영수증을 기록합니다.** 답이 `hyb unit <id>`로 끝나면 그 답의 원문을 남기고, 거기 적힌 경로가 그 순간 있었는지 확인합니다. 기록만 합니다. `hyb report`가 없던 경로를 보여 주니 직접 열어 보면 됩니다.
- **쉬는 기간 뒤에 묻습니다.** 14일 동안 줄이 없으면 세션마다 한 번 묻습니다. 답은 셋 중 하나입니다.
  - `hyb idle stop "이유"`: 이 프로젝트에서 hyb를 멈춥니다. 다시 켤 때는 `hyb resume`
  - `hyb idle slipped "이유"`
  - 그냥 다시 `p:`를 쓰기

한계: 다른 프로그램이 내 터미널에 대신 입력한 글(예: 터미널 멀티플렉서가 보낸 키 입력)은 직접 친 것과 똑같아 보여서 hyb가 가리지 못합니다.

하지 **않는** 일:

- 프롬프트나 에이전트를 막지 않습니다. 모든 hook은 0으로 끝나고, 무언가 실패하면 그렇다고 알리고 비켜섭니다.
- 내 줄을 대신 쓰거나 채점하지 않습니다.
- 아무것도 밖으로 보내지 않습니다. hyb는 네트워크를 쓰지 않습니다. `hyb update`는 Claude Code의 plugin 갱신 명령을 실행할 뿐입니다.

## 명령

| Claude Code 안에서 | 터미널에서 | 하는 일 |
| :--- | :--- | :--- |
| `/hyb:init` | `hyb init` | 이 프로젝트에서 시작. `.hyb/`를 만들고, 이 폴더는 git에서 스스로 빠진다 |
| `/hyb:report` | `hyb report [--days N]` | 기록된 것 |
| `/hyb:help` | `hyb help` | 줄 목록 |
| `/hyb:tutorial [주제]` | `hyb tutorial [이름] [--sandbox]` | 예시 작업으로 줄 쓰기 |
| `/hyb:challenge [p\|o\|각도]` | `hyb challenge` | `c:`와 같음 |
| `/hyb:update` | `hyb update` | Claude Code plugin 갱신. 끝나면 세션 재시작 |
| | `hyb idle stop\|slipped "이유"`, `hyb resume` | 쉬는 기간 질문에 답하기 |
| | `hyb p\|o\|i\|u\|s "…"` | hook 없이 줄 기록 |
| | `hyb install codex\|gemini\|antigravity` | 다른 에이전트 설정 파일에 hook 추가(`--write` 없으면 미리보기만) |

터미널의 `hyb`는 이 저장소의 `bin/hyb`입니다(`python3 -I bin/hyb …`). PATH에 자동으로 들어가지는 않습니다.

## 다른 에이전트

| 에이전트 | 설치 | 상태 |
| :--- | :--- | :--- |
| Claude Code | plugin(위) | 시험함 |
| Codex CLI | `codex plugin marketplace add bjkim95/harness-your-brain` 후 `codex plugin add hyb@harness-your-brain` | 시험함(Codex CLI 0.170). hyb의 안내는 `↳ Hook · hyb: …`로 보인다 |
| Antigravity | `agy plugin install <이 저장소 경로>` | 시험함(Antigravity CLI 1.5.20). 사용자에게 보이는 메시지 통로가 없어 hyb의 안내는 모델에게만 간다 |
| Gemini CLI | `hyb install gemini --write` | 아직 시험 안 함 |

에이전트마다 설치 방법은 하나만 쓰세요. 줄이 어디서 왔는지 확인하는 것과 영수증 기록은 Claude Code에서만 됩니다. 다른 곳에서는 "출처 정보를 주지 않는 호스트"로 표시됩니다. `/hyb:…` 명령도 Claude Code에만 있습니다. 다른 에이전트에서는 이 저장소를 clone해 프로젝트에서 터미널 명령을 실행하세요(예: `python3 -I ~/harness-your-brain/bin/hyb init`).

## 데이터

모두 프로젝트 안 `.hyb/`에 있습니다.

- 설정
- 내 줄(unit마다 JSON과 Markdown)
- 이벤트 기록
- 영수증이 있던 에이전트 답의 원문
- 작은 상태 파일

폴더 안에 자체 `.gitignore`(`*`)가 있어 아무것도 commit되지 않습니다. 폴더를 지우면 전부 지워집니다.

## 상태

초기(v0.0.x)입니다. 들어간 것은 이렇습니다.

- 줄 저장과 출처 확인
- 반론과 사실 지적
- 쉬는 기간 질문
- 영수증 기록

영수증이 없는 것을 가리킬 때 에이전트를 멈춰 세우는 검사는 일부러 아직 만들지 않았습니다. 먼저 영수증을 기록하고, 실제로 놓친 사례가 쌓여 필요하다고 드러날 때 넣습니다. `promote:`와 `revisit:`는 예정입니다.

## 출처

아이디어는 Addy Osmani의 [*Critical thinking when agents do the work*](https://x.com/addyosmani/article/2117512471930167377)에서 왔습니다. hyb는 독립 프로젝트이며 글쓴이와 관련이 없습니다.

## 라이선스

[MIT](LICENSE)
