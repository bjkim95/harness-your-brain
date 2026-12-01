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
  <a href="#왜">왜</a> ·
  <a href="#빠른-시작">빠른 시작</a> ·
  <a href="#내가-쓰는-줄">내가 쓰는 줄</a> ·
  <a href="#hyb가-하는-일">hyb가 하는 일</a> ·
  <a href="#명령">명령</a> ·
  <a href="#다른-에이전트">다른 에이전트</a> ·
  <a href="#데이터">데이터</a>
</p>

---

## 왜

에이전트가 일을 하면 결과는 대개 그럴듯해 보이고, 내 예상을 세우지 않은 채 받아들이기 쉽습니다. 그러면 결과가 놀라운 것이었는지, 무엇을 배웠는지, 무엇이 끝내 확인되지 않았는지 알 수 없게 됩니다. hyb는 대신 생각해 주지 않습니다. 중요한 두 순간에 내 말로 쓴 한 줄을 요청하고, 그것을 남깁니다.

| 문제 | 벌어지는 일 | hyb가 하는 일 |
| :--- | :--- | :--- |
| 예측 없이 일을 넘긴다 | 무엇이 돌아와도 괜찮아 보인다 | `p:`가 에이전트가 돌기 전의 예측을 원문 그대로 저장한다 |
| 에이전트가 "끝났다"고 한다 | 무엇을 돌렸고 열었고 가정했는지 모른다 | 영수증을 요청한다: 판정, 열어 볼 수 있는 증거, 대신 정한 것, 확인하지 않은 것 |

## 빠른 시작

hyb는 메시지 맨 위에 쓰는 짧은 줄로 동작합니다.

- **`p:`** 예측(**p**rediction). 에이전트가 돌기 전에, 결과로 맞고 틀림이 갈리게
- **`o:`** (선택) 아니면(**o**therwise). 예측이 틀리면 무엇을 할지
- **`u:`** 미확인(**u**nchecked). 결과를 읽은 뒤에, 이 결과를 받아들이며 안고 가는 한계 하나를 내 말로 (이 일을 마무리)

나머지 셋(`m:`, `s:`, `c:`)은 [내가 쓰는 줄](#내가-쓰는-줄)에 있습니다.

**1. 설치.** Claude Code에서 합니다(Codex나 Antigravity는 [다른 에이전트](#다른-에이전트) 참고).

```text
/plugin marketplace add bjkim95/harness-your-brain
/plugin install hyb@harness-your-brain
```

Claude Code를 재시작하고, 쓸 프로젝트를 연 뒤 대화창에 이렇게 칩니다.

```text
hyb init --lang ko
```

`--lang ko`면 hyb의 안내가 한국어로 나옵니다. 나중에 다른 언어로 다시 실행하면 바뀝니다.

**2. 일을 넘기기 전에 예측을 씁니다.** 모델 v2의 점수가 v1보다 수상하게 높게 나왔다고 해 봅시다.

```text
p: val user_id의 5% 넘게 train에도 있고, 그걸 빼면 val 정확도가 0.05 이상 떨어진다
o: 겹침이 5% 미만이면 v1과 v2의 전처리 차이를 본다
data/v2/에서 train에도 있는 val user_id 수를 세고, 그 ID를 뺀 val 정확도를 다시 계산해 줘
```

답 위에 `hyb: 예측, 아니면 저장 → unit 261201-644b "data/v2/에서 train에도 있는 val user_id 수를 세고…"`가 보입니다. 에이전트는 영수증 형태로 답하라는 요청을 받습니다. 예를 들면 이렇습니다.

```text
판정: val user_id 9,870개 중 1,284개(13%)가 train에도 있고, 이를 빼면 val 정확도는 0.79 (넣으면 0.91)
증거:
- [path] analysis/overlap.csv (직접 실행)
- [path] data/v2/val.parquet, data/v2/train.parquet (직접 실행)
- 명령: python check_overlap.py --split v2 (직접 실행)
대신 정한 것: user_id가 정확히 같은 것만 맞춰 봤고, ID가 비어 있는 val 행은 남김
미확인: 같은 사람이 다른 ID로 들어간 경우, v1에도 같은 겹침이 있는지
hyb unit 261201-644b
```

판정은 결과만 말합니다. 내 예측과 맞대 보는 건 내 몫입니다.

**3. 결과를 읽은 뒤 `u:`로 마무리합니다.** 이 결과를 받아들이며 안고 가는 한계 하나를 내 말로 씁니다. 에이전트의 미확인 목록에서 골라도 되고 아니어도 됩니다. 중요한 건 어떤 한계를 안고 가는지입니다. 영수증이 오면 hyb가 쓸 줄(`u: #644b …`)을 보여 줍니다.

```text
u: 0.79도 val을 한 번 나눈 값이라 다른 split에서도 같은지는 모름
```

대화창에 `hyb report`를 치면 기록된 것을, `hyb help`는 줄 목록을, `hyb tutorial <내 연구 주제>`는 내 주제 옆의 예시 작업을 보여 줍니다. 내 데이터 없이 연습하려면 `hyb tutorial --sandbox`로 연습 폴더를 만드세요.

`python3`만 있으면 됩니다(3.10에서 시험). 다른 패키지는 필요 없습니다.

### 다른 예시

ML 평가:

```text
p: 임계값 0.3에서 validation recall이 0.5일 때보다 5%p 이상 높다
o: 차이가 더 작으면 두 임계값의 confusion matrix를 보고한다
저장된 validation 점수와 라벨로 두 임계값의 recall을 계산해 줘
```

문헌 확인:

```text
p: Smith et al. (2024)의 Table 2는 prompt tuning 없는 zero-shot 결과다
o: dev set으로 prompt를 튜닝했다면 우리 baseline 표에서 뺀다
papers/smith2024.pdf에서 Table 2의 평가 방식을 확인해 줘
```

## 내가 쓰는 줄

메시지 맨 위에 한 줄에 하나씩 씁니다.

| 짧게 | 길게 | 언제 |
| :--- | :--- | :--- |
| `p:` | `예측:` | 일을 넘기기 전: 결과로 맞고 틀림이 갈리게, 무엇이 나올지 |
| `o:` | `아니면:` | (선택) 넘기기 전: 예측이 틀리면 무엇을 할지 |
| `m:` | `내 이해:` | 중요한 제안을 받아들이기 전: 그 제안을 내 말로 |
| `u:` | `미확인:` | 결과를 읽은 뒤: 이 결과를 받아들이며 안고 가는 한계 하나, 내 말로. 이 일을 마무리한다 |
| `s:` | `건너뜀:` | 예측 없이 맡길 때: 이유. 쓰는 순간 끝난 일로 남고, 나중에 `hyb revisit`에서 다시 본다 |
| `c:` | `반론:` | 내 `p:`/`o:`의 반대편 논리를 에이전트에게 요청. 내 줄로 저장되지는 않는다 |

- `p:`와 `s:`는 unit(맡긴 일 하나)을 엽니다. `o:`, `m:`는 결과를 기다리는 일에 붙습니다. `#id` 없는 `u:`는 이 창에서 결과를 기다리는 일이 하나뿐이고 이 창이 마지막으로 연 일일 때만 거기 붙습니다. 아니면 저장하지 않고 고를 줄(`u: #id …`)을 보여 줍니다. 콜론 뒤의 `#id`로 일을 직접 가리킬 수 있습니다(예: `u: #a3f2 …`). `u:` 없이 14일이 지난 일은 `hyb revisit`으로 넘어갑니다.
- 긴 형태는 영어, 중국어, 일본어로도 됩니다(`Prediction:`, `预测：`, `予測：` 등). `hyb help --lang en|zh|ja`로 볼 수 있습니다.
- `c: p`나 `c: o`는 그 줄만, `c: <각도>`는 그 각도에서 반론을 요청합니다. 반론을 듣고 줄을 고쳐도 처음 줄이 원문으로 남습니다.
- `u:`와 새 `p:`를 한 메시지에 같이 써도 됩니다. `u:`는 방금 읽은 일을 마무리하고, `p:`는 다음 일을 엽니다.
- 모든 메시지에 줄을 쓸 필요는 없습니다. 단순한 수정이나 질문에는 아무것도 안 써도 됩니다. 결과를 내가 판단할 일을 넘길 때 `p:`를, 그걸 일부러 건너뛸 때 `s:`를 씁니다.
- 줄은 메시지 맨 위에서만 읽습니다. `p: 0.05 이하만`(예측이 아니라 p값)처럼 시작해야 하는 메시지라면 앞에 다른 말을 한 단어 붙이거나, `.hyb/config.json`에서 `"short_aliases": false`로 짧은 형태를 끄고 긴 형태를 쓰세요. 저장된 줄은 답 위에 보이니 잘못 들어가도 바로 알 수 있고, 대화창에 `hyb undo`를 치면 그 메시지의 줄이 되돌려집니다.

## hyb가 하는 일

- **줄을 남깁니다.** 프로젝트 안 `.hyb/`에 시각과 함께, unit으로 묶어 저장합니다.
- **내가 쓰지 않은 줄은 거릅니다.** 다른 세션이나 에이전트가 전달한 메시지는 내 줄로 저장하지 않습니다. Claude Code에서는 턴이 끝난 뒤 transcript를 읽어 줄마다 출처도 확인합니다.
- **에이전트 맥락에 짧은 지시를 넣습니다.**
  - 정해진 영수증 틀로 보고하기(판정, 증거마다 `[path]` · `[cell]` · `[cite]` · `[run]` · `[remote]` · `[step]` 종류와 출처, 대신 정한 것, 미확인). 내 예측이 맞았는지는 쓰지 않기
  - 내 `p:`/`o:`에서 사실 문제만 짚기
  - 자기 예측을 먼저 내놓지 않기
  - 내 예측 줄을 다른 에이전트에게 넘기지 않기
  - 예측이 아직 열려 있으면 다음 턴에도 그 틀 쓰기(영수증이 나올 때까지, 최대 세 턴)
- **영수증을 기록합니다.** 답이 `hyb unit <id>`로 끝나면 그 답의 원문을 남기고, 거기 적힌 경로가 그 순간 있었는지 확인합니다. 다른 기계의 파일(`[remote]`, `host:/경로`)은 확인하지 않습니다. 기록만 합니다. `hyb report`가 없던 경로를 보여 주니 직접 열어 보면 됩니다. 영수증이 오면 이어서 쓸 줄(`u: #id …`)을 보여 줍니다(Claude Code, Codex).
- **결과를 내보낼 때 돕습니다(`hyb promote`).** 숫자나 주장을 논문, 보고서, 슬라이드로 옮기기 전에 판정, 원천, 기록된 모든 제한(영수증의 미확인과 내 `u:`)을 보여 주고, 제한마다 정할 줄을 미리 채워 줍니다: 본문에 명시, 이유를 남기고 생략, 보류. 모든 제한이 정해져야 에이전트가 명시하기로 한 제한을 담아 붙여 넣을 글을 쓰고, 뺀 제한은 글 아래에 따로 적습니다. 영수증이 없는 일이면 에이전트가 원천에서 결과를 먼저 다시 확인합니다. 내 `p:`를 결과로 쓰지 않습니다. 시작할 줄은 `hyb report`에 나옵니다.
- **미뤄 둔 것을 다시 꺼냅니다(`hyb revisit`).** 건너뛴 일, `u:` 없이 14일이 지난 일, 내보낼 때 뺀 제한을 세 개씩 보여 주고, 항목마다 답할 줄(`u: #id …`)과 그만 보는 줄을 함께 보여 줍니다. 다시 치면 다음 몇 개가 나오고, 답한 항목은 빠집니다. 나중에 쓴 `u:`·`m:`는 그렇게 표시되고, `p:`는 결과 뒤에 쓸 수 없습니다.
- **판단이 걸린 일 전에 묻습니다**(기본값인 `nudge` 모드). `p:` 없는 메시지로 실험, 분석, 비교, 출처 확인, 증명을 맡기면 에이전트가 먼저 `hyb:`로 시작하는 한 줄로 한 번 묻고, 그대로 따라 쓸 형식(`p: (예상)`, 건너뛰려면 `s: (이유)`)을 보여 줍니다. 외울 것이 없습니다. 그냥 진행하라고 해도 됩니다. 예상을 대신 제안하지는 않고, 단순 수정이나 질문은 묻지 않고 바로 처리합니다. `hyb mode quiet`로 끄고, 물어본 횟수는 `hyb report`에 나옵니다.
- **`hyb mode strict`: 스스로 거는 약정.** "그냥 진행해"만으로는 안 되고, 실험이나 분석을 실제로 돌리는 명령(Python 스크립트, `sbatch`, `srun`, 셸 스크립트, 노트북 실행 등)은 `p:`나 `s:`를 쓴 메시지와 그다음 메시지 하나(에이전트가 한 번 되묻는 경우)에서만 돌고, 그 뒤의 새 요청에는 다시 한 줄이 필요합니다. 읽기, 수정, 테스트는 막지 않습니다. 에이전트는 풀 수 없고, 내가 직접 친 `hyb` 명령으로만 모드가 바뀝니다. Claude Code, Codex, Antigravity에서 시험했습니다. 줄을 쓰고 한참 뒤에 도는 백그라운드 작업(subagent 등)의 명령도 멈출 수 있습니다. 멈출 명령은 `.hyb/config.json`의 `strict_commands`(정규식 목록)로 고칠 수 있습니다.
- **세션마다 하루 한 번, 그날 첫 메시지에 알립니다.** 결과를 기다리는 일이 있으면 그 일과 쓸 줄(`u: #id …`)을, 없으면 마지막 내 줄이 며칠 전인지(3일부터)를 알려 줍니다. `hyb off`로 이 프로젝트에서 hyb를 끄고, `hyb on`으로 원래 모드 그대로 다시 켭니다.

한계: 다른 프로그램이 내 터미널에 대신 입력한 글(예: 터미널 멀티플렉서가 보낸 키 입력)은 직접 친 것과 똑같아 보여서 hyb가 가리지 못합니다.

하지 **않는** 일:

- 프롬프트를 막지 않고, `strict` 모드가 아니면 에이전트도 막지 않습니다. 모든 hook은 0으로 끝나고, 무언가 실패하면 그렇다고 알리고 비켜섭니다.
- 내 줄을 대신 쓰거나 채점하지 않습니다.
- 아무것도 밖으로 보내지 않습니다. hyb는 네트워크를 쓰지 않습니다. `hyb update`는 Claude Code의 plugin 갱신 명령을 실행할 뿐입니다.

## 명령

어느 에이전트든 대화창에 명령만 한 줄로 치면 hyb가 실행해 결과를 보여 주고, 에이전트는 한 줄로만 답합니다. 터미널에서는 이 저장소를 clone해 `bin/hyb`를 실행합니다(예: `python3 -I ~/harness-your-brain/bin/hyb report`).

| 에이전트 대화창 | 터미널 | 하는 일 |
| :--- | :--- | :--- |
| `hyb init [--lang ko]` | 같음 | 이 프로젝트에서 시작. `.hyb/`를 만들고, 이 폴더는 git에서 스스로 빠진다 |
| `hyb report` | `hyb report [--days N] [--detail]` | 할 일, 그리고 내 줄과 에이전트 판정을 나란히. `--detail`은 출처별 개수 |
| `hyb help` | `hyb help` | 줄 목록 |
| `hyb tutorial [주제]` | `hyb tutorial [이름] [--sandbox]` | 예시 줄. 대화창에서는 내 주제 옆의 예시 작업 |
| `hyb challenge [p\|o\|각도]` | `hyb challenge` | `c:`와 같음 |
| `hyb show [id]` | `hyb show [id] [--full]` | 일 하나를 통째로: 내 줄과 출처, 에이전트 영수증 |
| `hyb promote [id]` | 같음 | 결과를 논문·슬라이드로 옮기기 전에 제한마다 정하기. 그다음 에이전트가 붙여 넣을 글을 씀 |
| `hyb revisit` | 같음 | 미뤄 둔 것을 몇 개씩, 항목마다 답할 줄과 함께 |
| `hyb mode [quiet\|nudge\|strict]` | 같음 | quiet: 묻지 않음 · nudge(기본): 판단이 걸린 일 전에 물음 · strict: 줄을 쓰기 전에는 실험 명령도 기다림 |
| `hyb off ["이유"]`, `hyb on` | 같음 | 이 프로젝트에서 hyb 끄기, 원래 모드로 다시 켜기 |
| `hyb undo` | 같음 | 방금 메시지로 저장된 줄 되돌리기(대화창: 이 창, 터미널: 프로젝트의 마지막 저장) |
| `hyb version` | `hyb version`, `hyb --version` | 지금 도는 hyb 버전 |
| | `hyb update` | Claude Code plugin 갱신. 끝나면 세션 재시작 |
| | `hyb p\|o\|m\|u\|s "…"` | hook 없이 줄 기록 |
| | `hyb install codex\|gemini\|antigravity` | 다른 에이전트 설정 파일에 hook 추가(`--write` 없으면 미리보기만) |

`hyb`로 시작하기만 하는 메시지(hyb에 대한 질문 등)는 평소처럼 에이전트에게 갑니다. 무언가를 바꾸는 명령(`hyb off`, `hyb mode` 등)도 물음표로 끝나면 실행하지 않고 질문으로 넘깁니다. 명령 이름은 맞는데 뒤가 틀리면(`hyb mode strcit`) 쓰는 법을 보여 줍니다. Claude Code에서는 `/hyb:init`, `/hyb:report`, `/hyb:show`, `/hyb:promote`, `/hyb:revisit`, `/hyb:mode`, `/hyb:off`, `/hyb:on`, `/hyb:undo`, `/hyb:help`, `/hyb:tutorial`, `/hyb:challenge`, `/hyb:update`도 됩니다.

## 다른 에이전트

| | Claude Code | Codex CLI | Antigravity CLI |
| :--- | :--- | :--- | :--- |
| 설치 | plugin(위) | `codex plugin marketplace add bjkim95/harness-your-brain` 후 `codex plugin add hyb@harness-your-brain`. 처음 띄울 때 "Hooks need review"에서 hyb hook을 신뢰해야 동작 | `agy plugin install <이 저장소 경로>` |
| 줄 저장 · 대화창 명령 · 넛지 | 됨 | 됨. hyb의 안내는 `↳ Hook · hyb: …`로 보임 | 됨. 사용자에게 바로 보이는 통로가 없어 에이전트가 답 첫 줄로 대신 전함 |
| 영수증 기록 | 됨 | 됨. 영수증 뒤 안내도 `↳ Hook · hyb: …`로 보임 | 됨(답이 끝날 때 대화 기록 파일에서 읽음) |
| strict 명령 멈춤 | 됨 | 됨 | 됨 |
| 줄 출처 확인 | 됨 | 안 됨("출처 정보를 주지 않는 호스트"로 표시) | 안 됨(같음) |
| 시험한 버전 | 2.1 | 0.170 | 1.5.21 |
| 갱신 | `/hyb:update` | `codex plugin marketplace upgrade harness-your-brain` 후 `codex plugin add hyb@harness-your-brain`. 그다음 hyb hook을 다시 신뢰(갱신할 때마다 필요) | 이 저장소를 pull한 뒤 `agy plugin install` 다시 실행 |

에이전트마다 설치 방법은 하나만 쓰세요. Gemini CLI(Antigravity CLI로 바뀜)는 `hyb install gemini --write`로 hook을 넣을 수 있지만 시험하지 않았습니다.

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
- `hyb promote`와 `hyb revisit`
- 대화창 명령
- 판단이 걸린 일 전의 물음(`quiet`, `nudge`, `strict`)과 하루 한 번 알림
- 영수증 기록
- 잘못 저장된 줄 되돌리기(`hyb undo`)

영수증이 없는 것을 가리킬 때 에이전트를 멈춰 세우는 검사는 일부러 아직 만들지 않았습니다. 먼저 영수증을 기록하고, 실제로 놓친 사례가 쌓여 필요하다고 드러날 때 넣습니다.

## 출처

아이디어는 Addy Osmani의 [*Critical thinking when agents do the work*](https://x.com/addyosmani/article/2117512471930167377)에서 왔습니다. hyb는 독립 프로젝트이며 글쓴이와 관련이 없습니다.

## 라이선스

[MIT](LICENSE)
