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
</p>

<p align="center">
  <a href="LICENSE"><img alt="MIT license" src="https://img.shields.io/badge/license-MIT-green?style=flat-square"></a>
  <img alt="Status: early" src="https://img.shields.io/badge/status-early-orange?style=flat-square">
</p>

hyb는 연구자를 위한 작은 코딩 에이전트(Claude Code, Codex, Antigravity) plugin입니다. 에이전트가 돌기 전에 한 줄(무엇을 예상하는지), 결과를 읽은 뒤에 한 줄(어떤 한계를 안고 가는지)을 직접 씁니다. hyb는 그 두 줄을 그대로 남기고, 에이전트에게는 확인할 수 있는 영수증 형태로 보고하라고 요청합니다.

<p align="center">
  <img src="assets/demo.gif" alt="터미널 속 대화. 사용자가 p: at 100 epochs each, aug gains under 1 point를 쓰고 세 run의 비교를 맡긴다. hyb가 예측을 저장한다. 에이전트는 영수증으로 답한다: 판정 +0.7, 증거, 대신 정한 것(best가 아니라 마지막 epoch), 미확인(run마다 seed 하나). hyb가 마무리할 줄을 보여 주고, 사용자가 u: one seed per run; +0.7 may be seed noise를 쓴다. hyb report에 예측, 판정, 한계가 나란히 나온다." width="720">
  <br/>
  <sub>합성 데이터로 재현한 화면입니다(영어). hyb의 줄은 실제 출력이고, 에이전트 답은 같은 데이터로 실제 Claude Code를 돌린 답을 줄인 것입니다(<a href="assets/demo/README.md">만든 방법</a>).</sub>
</p>

<p align="center">
  <a href="#이렇게-동작합니다">이렇게 동작합니다</a> ·
  <a href="#설치">설치</a> ·
  <a href="#왜">왜</a> ·
  <a href="#내가-쓰는-줄">내가 쓰는 줄</a> ·
  <a href="#줄과-명령의-예시">줄과 명령의 예시</a> ·
  <a href="#hyb가-하는-일">hyb가 하는 일</a> ·
  <a href="#명령">명령</a> ·
  <a href="#다른-에이전트">다른 에이전트</a> ·
  <a href="#데이터">데이터</a>
</p>

---

## 이렇게 동작합니다

새 augmentation이 baseline보다 3점쯤 높게 나왔는데, 그 run은 두 배 오래(baseline 100 epoch, 그 run은 200 epoch) 학습했다고 해 봅시다. augmentation을 넣고 100 epoch로 돌린 run이 방금 끝났습니다. 에이전트에게 비교를 맡기기 전에, 메시지 맨 위에 내 예상을 씁니다.

```text
p: 100 epoch끼리면 augmentation의 우위는 1점 미만이다. +3점의 대부분은 긴 schedule 덕이다
o: 그래도 1점 이상이면 augmentation 덕으로 보고, 앞으로는 100 epoch끼리만 비교한다
runs/의 base_100ep, aug_100ep, aug_200ep에서 마지막 val accuracy를 비교해 줘
```

- **`p:`** 예측(**p**rediction). 결과로 맞고 틀림이 갈리게
- **`o:`** (선택) 아니면(**o**therwise). 예측이 틀리면 무엇을 할지

답 위에 `hyb: 예측, 아니면 저장 → unit 261201-644b "runs/의 base_100ep, aug_100ep, aug_200ep…"`가 보입니다. *unit*은 내가 맡긴 일 하나이고, id로 나중에 그 일을 가리킬 수 있습니다. 에이전트는 영수증으로 보고하라는 요청을 받습니다. 예를 들면 이렇습니다.

```text
판정: 마지막 val accuracy는 base_100ep 76.1, aug_100ep 76.8 (+0.7), aug_200ep 79.0
증거:
- [path] runs/base_100ep/metrics.csv, runs/aug_100ep/metrics.csv, runs/aug_200ep/metrics.csv (직접 실행)
- 명령: python3 compare_runs.py (직접 실행)
대신 정한 것: "마지막"은 best epoch가 아니라 마지막 epoch로 봄
미확인: 설정마다 run이 하나뿐이라 seed 간 흔들림은 모름; 200 epoch baseline이 없어 200 epoch에서 augmentation이 더하는 몫은 보이지 않음; config 파일이 없어 다른 설정이 같은지 확인하지 못함
hyb unit 261201-644b
```

판정은 결과만 말합니다. 내 예측과 맞대 보는 건 내 몫입니다. 에이전트가 대신 정한 것과 확인하지 않은 것도 함께 보세요.

읽은 뒤에는 **`u:`**(미확인, **u**nchecked)로 이 결과를 받아들이며 안고 가는 한계 하나를 내 말로 씁니다. 이걸로 이 일이 마무리됩니다. 같은 창이면 `u:`와 내 말만 쓰면 되고, 쓸 줄은 hyb가 보여 줍니다.

```text
u: run마다 seed가 하나뿐이라 +0.7은 seed 간 흔들림 안에 있을 수 있다
```

그러면 `hyb report`에 내 예측, 에이전트 판정, 내 한계가 나란히 나옵니다.

<details>
<summary>다른 예시</summary>

평가:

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

</details>

## 설치

Claude Code 대화창에 칩니다(Codex나 Antigravity는 [다른 에이전트](#다른-에이전트) 참고).

```text
/plugin marketplace add bjkim95/harness-your-brain
/plugin install hyb@harness-your-brain
```

Claude Code를 재시작하고, 쓸 프로젝트를 연 뒤 대화창에 `hyb init --lang ko`를 칩니다. `--lang ko`면 hyb의 안내가 한국어로 나옵니다. `python3`만 있으면 됩니다(3.10에서 시험). 다른 패키지는 필요 없습니다.

- **데이터는 내 프로젝트 안에만 남습니다.** 모두 프로젝트의 `.hyb/`에 저장되고, 이 폴더는 git에서 스스로 빠집니다. hyb는 네트워크를 쓰지 않고 프롬프트를 막지 않습니다.
- **처음 보게 될 것:** `p:` 없이 실험이나 분석을 맡기면 에이전트가 먼저 한 번 예상을 묻고 쓸 줄을 보여 줍니다. 그냥 진행하라고 해도 됩니다. `hyb mode quiet`로 끕니다.
- **갱신**은 Claude Code에서 `/hyb:update`를 치고 재시작합니다. Codex와 Antigravity는 [다른 에이전트](#다른-에이전트)를 보세요.
- **먼저 연습하려면** `hyb tutorial --sandbox`로 연습 폴더를 만들거나, 대화창에 `hyb tutorial <내 연구 주제>`를 쳐서 내 주제 옆의 예시 작업을 봅니다.

## 왜

> *"You may offload the work and much of the auditing, but not the accountability."* (Addy Osmani)
> (일과 검증의 상당 부분은 넘길 수 있어도, 책임은 넘길 수 없다.)

에이전트가 일을 하면 결과는 대개 그럴듯해 보이고, 내 예상을 세우지 않은 채 받아들이기 쉽습니다. 그러면 결과가 놀라운 것이었는지, 무엇을 배웠는지, 무엇이 끝내 확인되지 않았는지 알 수 없게 됩니다. hyb는 대신 생각해 주지 않습니다. 중요한 두 순간에 내 말로 쓴 한 줄을 요청하고, 그것을 남깁니다.

| 문제 | 벌어지는 일 | hyb가 하는 일 |
| :--- | :--- | :--- |
| 예측 없이 일을 넘긴다 | 무엇이 돌아와도 괜찮아 보인다 | `p:`가 에이전트가 돌기 전의 예측을 원문 그대로 저장한다 |
| 에이전트가 "끝났다"고 한다 | 무엇을 돌렸고 열었고 대신 정했는지 모른다 | 영수증으로 보고받는다: 판정, 열어 볼 수 있는 증거, 대신 정한 것, 확인하지 않은 것 |
| 다음 결과로 넘어간다 | 논문에 들어갈 때쯤엔 그 결과의 한계를 잊는다 | `u:`가 안고 가는 한계를 남기고, `hyb promote`가 결과를 내보내기 전에 다시 꺼낸다 |

## 내가 쓰는 줄

메시지 맨 위에 한 줄에 하나씩 씁니다. 모든 메시지에 쓸 필요는 없습니다. 단순한 수정이나 질문에는 아무것도 안 써도 됩니다.

| 짧게 | 길게 | 언제 |
| :--- | :--- | :--- |
| `p:` | `예측:` | 일을 넘기기 전: 결과로 맞고 틀림이 갈리게, 무엇이 나올지 |
| `o:` | `아니면:` | (선택) 넘기기 전: 예측이 틀리면 무엇을 할지 |
| `u:` | `미확인:` | 결과를 읽은 뒤: 안고 가는 한계 하나, 내 말로. 이 일을 마무리한다 |
| `m:` | `내 이해:` | 중요한 제안을 받아들이기 전: 그 제안을 내 말로 |
| `s:` | `건너뜀:` | 예측 없이 맡길 때: 이유. 쓰는 순간 끝난 일로 남는다 |
| `c:` | `반론:` | 내 `p:`/`o:`의 반대편 논리를 에이전트에게 요청. 내 줄로 저장되지는 않는다 |

- `#id` 없는 `u:`는 이 창에서 결과를 기다리는 일이 분명할 때만(하나뿐이고 이 창이 마지막으로 연 일) 거기 붙습니다. 아니면 저장하지 않고 고를 줄(`u: #id …`)을 보여 줍니다. 콜론 뒤의 `#id`로 일을 직접 가리킬 수 있습니다.
- `u:`와 새 `p:`를 한 메시지에 같이 써도 됩니다. `u:`는 방금 읽은 일을 마무리하고, `p:`는 다음 일을 엽니다.
- 저장된 줄은 답 위에 보이니 잘못 들어가도 바로 알 수 있고, `hyb undo`로 그 메시지의 줄을 되돌립니다.

<details>
<summary>줄에 대해 더</summary>

- 긴 형태는 영어, 중국어, 일본어로도 됩니다(`Prediction:`, `预测：`, `予測：` 등). `hyb help --lang en|zh|ja`로 볼 수 있습니다.
- `c: p`나 `c: o`는 그 줄만, `c: <각도>`는 그 각도에서 반론을 요청합니다. 반론을 듣고 줄을 고쳐도 처음 줄이 원문으로 남습니다.
- 줄은 메시지 맨 위에서만 읽습니다. `p: 0.05 이하만`(예측이 아니라 p값)처럼 시작해야 하는 메시지라면 앞에 다른 말을 한 단어 붙이거나, `.hyb/config.json`에서 `"short_aliases": false`로 짧은 형태를 끄고 긴 형태를 쓰세요.
- `u:` 없이 14일이 지난 일과 건너뛴 일은 [`hyb revisit`](#hyb가-하는-일)에서 다시 봅니다.

</details>

## 줄과 명령의 예시

인용은 모두 Addy Osmani의 글에서 가져왔고, 그 아래 줄이 나온 문장입니다.

<details>
<summary><b><code>p:</code></b> 결과를 내가 판단할 일을 맡기기 전</summary>

> *"Once you've read a well-written response, though, it's hard to imagine any other possibility."*
> (잘 쓴 답을 한번 읽고 나면, 다른 가능성은 떠올리기 어렵다.)

```text
p: 100 epoch끼리면 augmentation의 우위는 1점 미만이다
```

hyb가 그대로 남기고, 에이전트는 영수증으로 답하라는 요청을 받습니다. 판정을 내 예측과 맞대 보는 건 내 몫입니다.

</details>

<details>
<summary><b><code>o:</code></b> (선택) 예측이 틀리면 할 일을 지금 정해 둘 때</summary>

> *"Define 'verified' upfront, because post-facto, you'll rationalize any outcome."*
> ("확인됐다"의 기준은 미리 정하라. 나중에 정하면 어떤 결과든 합리화하게 된다.)

```text
o: 그래도 1점 이상이면 augmentation 덕으로 보고, 앞으로는 100 epoch끼리만 비교한다
```

숫자를 본 뒤에 기준을 옮길 수 없게 됩니다.

</details>

<details>
<summary><b><code>u:</code></b> 영수증을 읽은 뒤</summary>

> *"When a check goes green, ask what it proved. Then ask what it didn't."*
> (확인이 통과했다면, 그것이 무엇을 증명했는지 물어라. 그리고 무엇을 증명하지 못했는지 물어라.)

```text
u: run마다 seed가 하나뿐이라 +0.7은 seed 간 흔들림 안에 있을 수 있다
```

이걸로 이 일이 마무리되고, `hyb report`에 내 예측, 판정, 이 한계가 나란히 남습니다. 영수증을 받은 창에서는 `u:`와 내 말만 쓰면 됩니다. hyb가 보여 주는 줄에는 필요할 때만 `#id`가 붙습니다.

</details>

<details>
<summary><b><code>m:</code></b> 에이전트의 중요한 제안을 받아들이기 전</summary>

> *"When you can't explain the answer to a question, even by way of your agent, you've ceded ownership."*
> (에이전트를 통해서라도 답을 설명할 수 없다면, 이미 주인 자리를 내준 것이다.)

에이전트가 제안합니다: *"loss가 튀는 건 bf16 overflow 때문입니다. gradient clipping 1.0을 넣고 learning rate는 그대로 두겠습니다."* 진행하라고 하기 전에 내 말로 다시 씁니다.

```text
m: 그러니까 spike는 lr이 아니라 수치 범위 문제라 clipping으로 막고, lr과 schedule은 안 건드린다는 거지
```

에이전트는 내가 틀리게 이해한 점과 빠진 결정만 말하라는 요청을 받습니다. 예: *"맞습니다. 정해지지 않은 게 하나 있습니다. 1.0은 근거 없이 고른 값입니다."* 이 줄을 쓸 수 없다면, 받아들이기 전에 더 물어보세요. `nudge` 모드에서는 에이전트가 제안을 하고 내 승인을 기다릴 때 이 줄을 먼저 권합니다. 그냥 승인해도 됩니다.

</details>

<details>
<summary><b><code>s:</code></b> 예측 없이 맡길 때</summary>

> *"Where the stakes are low, feel free to delegate entirely."*
> (걸린 것이 작다면 통째로 맡겨도 된다.)

```text
s: 어제 돌린 걸 seed만 바꿔 다시 돌리는 거라 따로 예상할 게 없음
```

쓰는 순간 끝난 일이 됩니다. 나중에 한계를 덧붙이고 싶을 때를 위해 `hyb revisit`에 다시 나옵니다.

</details>

<details>
<summary><b><code>c:</code></b> 내 예측의 반대편 논리를 듣고 싶을 때</summary>

> *"Have I heard the counter argument from a different angle?"*
> (다른 각도에서 나온 반론을 들어 보았는가?)

```text
c:
```

`c: p`나 `c: o`는 그 줄만, `c: <각도>`(예: `c: 데이터`)는 그 각도에서 반론을 요청합니다. 에이전트는 내 줄이 틀릴 수 있는 구체적인 경우를 대고, 더 나은 계획을 대신 써 주지는 않습니다. 다음 메시지에 쓴 `p:`는 그 일의 수정본이 되고, 처음 줄은 원문으로 남습니다.

</details>

<details>
<summary><b><code>hyb promote</code></b> 결과를 논문·슬라이드에 넣기 전</summary>

> *"Understand what you're shipping well enough to defend it. Because at some point, someone could ask."*
> (내보내는 것을 변호할 수 있을 만큼 이해하라. 언젠가 누군가 물을 수 있으니까.)

`hyb promote 644b`를 치면 기록된 모든 제한이 번호와 함께 나옵니다.

```text
내보내기 전에 정할 제한:
  1. 설정마다 run이 하나뿐이라 seed 간 흔들림은 모름  (영수증)
  2. 200 epoch baseline이 없어 200 epoch에서 augmentation이 더하는 몫은 보이지 않음  (영수증)
  3. config 파일이 없어 다른 설정이 같은지 확인하지 못함  (영수증)
  4. run마다 seed가 하나뿐이라 +0.7은 seed 간 흔들림 안에 있을 수 있다  (내 u:)
```

모든 제한이 `명시`로 채워진 줄이 함께 나오니, 고쳐서 보냅니다.

```text
hyb promote 644b 1:명시 2:생략:"부록에서 다룸" 3:명시 4:명시
```

그러면 에이전트가 1, 3, 4를 담은 붙여 넣을 문장을 쓰고, 2는 리뷰어가 물을 때를 위해 글 아래에 따로 적습니다.

</details>

<details>
<summary><b><code>hyb revisit</code></b> 여유가 있을 때</summary>

> *"I'm OK with letting some of that go, but I want it to be intentional."*
> (일부는 놓아도 괜찮다. 다만 의도해서 놓고 싶다.)

미뤄 둔 것 세 개(건너뛴 일, `u:` 없이 14일이 지난 일, 내보낼 때 뺀 제한)를 보여 주고, 항목마다 답할 줄(`u: #id …`)과 그만 볼 줄(`hyb revisit drop <id>`)을 붙입니다. 다시 치면 다음 세 개가 나옵니다.

</details>

<details>
<summary><b><code>hyb mode strict</code></b> 마감 주간처럼 스스로를 묶고 싶을 때</summary>

> *"You have to build critical thinking into your day, because by default nothing will do it for you."*
> (비판적 사고는 하루 속에 직접 넣어야 한다. 가만히 두면 아무것도 그걸 대신해 주지 않는다.)

줄 없이 실행을 맡기면 에이전트의 `python train.py`가 멈추고, 에이전트가 이렇게 전합니다.

```text
hyb: 실행하기 전에 예상을 한 줄 적어 주세요: p: (예상). 건너뛰려면 s: (이유). 그 한 줄만 보내면 하던 일을 이어서 합니다.
```

`hyb mode nudge`로 돌아가면 멈추지 않고 묻기만 합니다.

</details>

<details>
<summary><b><code>hyb undo</code></b> 줄이 잘못 저장됐을 때</summary>

p값 이야기였는데 메시지가 `p: 0.05 이하만 남겨 줘`로 시작해서 예측으로 저장됐다면, `hyb undo`로 그 메시지의 줄과 그 줄이 연 일을 되돌립니다.

</details>

<details>
<summary><b><code>hyb report</code></b> 하루에 한 번</summary>

결과를 기다리는 일, 영수증에 적혔는데 없던 경로, 최근 7일 동안의 내 예측·판정·한계가 나란히 나옵니다. `hyb report --days 30`은 한 달을 돌아봅니다. 결과를 기다리는 일은 기간과 상관없이 항상 나옵니다.

</details>

## hyb가 하는 일

매일:

- **줄을 남깁니다.** 프로젝트 안 `.hyb/`에 시각과 함께, unit으로 묶어 저장합니다. 다른 세션이나 에이전트가 전달한 메시지는 내 줄로 저장하지 않습니다.
- **영수증을 받아 기록합니다**(위의 틀). 답의 원문과, 거기 적힌 경로가 그 순간 있었는지를 남깁니다. 없던 경로는 `hyb report`가 보여 주니 직접 열어 보면 됩니다. 영수증이 오면 마무리할 줄(`u: #id …`)을 보여 줍니다.
- **판단이 걸린 일 전에 묻습니다**(기본값인 `nudge` 모드). 에이전트가 `p:`를 한 번 묻고, 예상을 대신 제안하지는 않습니다. 중요한 제안을 하고 내 승인을 기다릴 때는 `m:`을 권합니다.
- **세션마다 하루 한 번 알립니다.** 결과를 기다리는 일, 또는 마지막 내 줄이 며칠 전인지.

필요할 때:

- **`hyb promote`**: 결과를 논문, 보고서, 슬라이드로 옮기기 전에 기록된 모든 제한(영수증의 미확인과 내 `u:`)을 보여 주고, 제한마다 정합니다: 본문에 명시, 이유를 남기고 생략, 보류. 그다음 에이전트가 붙여 넣을 글을 씁니다.
- **`hyb revisit`**: 건너뛴 일, `u:` 없이 남은 일, 내보낼 때 뺀 제한을 몇 개씩, 항목마다 답할 줄과 함께 다시 보여 줍니다.
- **`hyb mode strict`**: 스스로 거는 약정. 실험이나 분석을 돌리는 명령은 `p:`나 `s:`를 쓸 때까지 기다리고, 에이전트는 이를 풀 수 없습니다.
- **`hyb off` / `hyb on`**, 잘못 저장된 줄을 되돌리는 **`hyb undo`**.

<details>
<summary>자세히</summary>

- 에이전트 맥락에 넣는 지시: 영수증 틀로 보고하기(증거마다 `[path]` · `[cell]` · `[cite]` · `[run]` · `[remote]` · `[step]` 종류와 출처), 내 예측이 맞았는지는 쓰지 않기, 내 `p:`/`o:`에서 사실 문제만 짚기, 자기 예측을 먼저 내놓지 않기, 내 예측 줄을 다른 에이전트에게 넘기지 않기, 예측이 아직 열려 있으면 다음 턴에도 그 틀 쓰기(최대 세 턴).
- Claude Code에서는 턴이 끝난 뒤 transcript를 읽어 줄마다 출처를 확인합니다. 다른 프로그램이 내 터미널에 대신 입력한 글(예: 터미널 멀티플렉서가 보낸 키 입력)은 직접 친 것과 똑같아 보여서 가리지 못합니다.
- 다른 기계의 파일(`[remote]`, `host:/경로`)은 확인하지 않습니다.
- `hyb promote`: 영수증이 없는 일이면 에이전트가 원천에서 결과를 먼저 다시 확인합니다. 내 `p:`를 결과로 쓰지 않습니다. 뺀 제한은 글이 아니라 글 아래에 따로 적습니다.
- `hyb revisit`: 다시 치면 다음 몇 개가 나오고, 답한 항목은 빠집니다. 나중에 쓴 `u:`·`m:`는 그렇게 표시되고, `p:`는 결과 뒤에 쓸 수 없습니다.
- `strict`: `p:`나 `s:`는 그 메시지와 다음 메시지 하나(에이전트가 한 번 되묻는 경우)까지 통하고, 새 요청에는 다시 한 줄이 필요합니다. 읽기, 수정, 테스트는 막지 않습니다. 줄을 쓰고 한참 뒤에 도는 백그라운드 작업(subagent 등)의 명령도 멈출 수 있습니다. 멈출 명령은 `.hyb/config.json`의 `strict_commands`(정규식 목록)입니다.

</details>

## 명령

에이전트 대화창에 명령만 한 줄로 치면 hyb가 실행해 결과를 보여 주고, 에이전트는 한 줄로만 답합니다. Claude Code에서는 `/hyb:<명령>`도 됩니다.

| 명령 | 하는 일 |
| :--- | :--- |
| `hyb report` | 할 일, 그리고 내 줄과 에이전트 판정을 나란히(최근 7일. 한 달은 `--days 30`) |
| `hyb show [id]` | 일 하나를 통째로, 에이전트 영수증과 함께 |
| `hyb undo` | 방금 메시지로 저장된 줄 되돌리기 |
| `hyb help` | 줄 목록 |
| `hyb tutorial [주제]` | 예시 줄(`--sandbox`: 연습 폴더) |
| `hyb mode quiet\|nudge\|strict` | hyb가 얼마나 물을지 |
| `hyb off` / `hyb on` | 이 프로젝트에서 hyb 끄기, 원래 모드로 다시 켜기 |

<details>
<summary>모든 명령과 터미널</summary>

| 명령 | 하는 일 |
| :--- | :--- |
| `hyb init [--lang en\|ko\|zh\|ja]` | 이 프로젝트에서 시작, 또는 hyb 언어 바꾸기 |
| `hyb promote [id]` | 결과를 내보내기 전에 제한마다 정하고, 붙여 넣을 글 받기 |
| `hyb revisit [drop ID]` | 미뤄 둔 것을 몇 개씩 |
| `hyb challenge [p\|o\|각도]` | `c:`와 같음 |
| `hyb report --days N --detail` | 최근 7일 대신 N일을 돌아봄(결과를 기다리는 일은 항상 나옴), 출처별 개수 |
| `hyb show [id] --full` | 영수증 원문까지 |
| `hyb version` | 지금 도는 hyb 버전 |

터미널에서는 이 저장소를 clone해 `bin/hyb`를 실행합니다(예: `python3 -I ~/harness-your-brain/bin/hyb report`). 터미널에서만 되는 것: `hyb update`(Claude Code plugin만 갱신하고 Codex·Antigravity는 방법을 안내. 갱신은 대화창 명령의 제한 시간보다 오래 걸려서, Claude Code에서는 `/hyb:update`로 같은 일을 함), `hyb p|o|m|u|s "…"`(hook 없이 줄 기록), `hyb install codex|gemini|antigravity`(다른 에이전트 설정 파일에 hook 추가, `--write` 없으면 미리보기만).

`hyb`로 시작하기만 하는 메시지(hyb에 대한 질문 등)는 평소처럼 에이전트에게 갑니다. 무언가를 바꾸는 명령(`hyb off`, `hyb mode` 등)도 물음표로 끝나면 실행하지 않고 질문으로 넘깁니다. 명령 이름은 맞는데 뒤가 틀리면(`hyb mode strcit`) 쓰는 법을 보여 줍니다.

</details>

## 다른 에이전트

| | Claude Code | Codex CLI | Antigravity CLI |
| :--- | :--- | :--- | :--- |
| 줄 저장 · 대화창 명령 · 넛지 | 됨 | 됨 | 됨 |
| 영수증 | 됨 | 됨 | 됨 |
| `strict` 명령 멈춤 | 됨 | 됨 | 됨 |
| 줄 출처 확인 | 됨 | 안 됨 | 안 됨 |
| hyb 안내가 보이는 곳 | 답 위 | `↳ Hook · hyb: …` | 에이전트 답 안(다른 통로가 없음) |
| 시험한 버전 | 2.1 | 0.170 | 1.5.21 |

**Codex CLI**

```text
codex plugin marketplace add bjkim95/harness-your-brain
codex plugin add hyb@harness-your-brain
```

처음 띄우면 Codex가 "Hooks need review"를 보여 줍니다. hyb hook을 신뢰해야 동작합니다. 갱신은 `codex plugin marketplace upgrade harness-your-brain` 후 `codex plugin add hyb@harness-your-brain`이고, 그다음 hyb hook을 다시 신뢰합니다(갱신할 때마다 필요).

**Antigravity CLI**

```text
git clone https://github.com/bjkim95/harness-your-brain
agy plugin install ./harness-your-brain
```

갱신은 저장소를 pull한 뒤 `agy plugin install`을 다시 실행합니다.

에이전트마다 설치 방법은 하나만 쓰세요. Gemini CLI(Antigravity CLI로 바뀜)는 `hyb install gemini --write`로 hook을 넣을 수 있지만 시험하지 않았습니다.

## 데이터

모두 프로젝트 안 `.hyb/`에 있습니다: 설정, unit마다 내 줄(JSON과 Markdown), 이벤트 기록, 영수증이 있던 에이전트 답의 원문, 작은 상태 파일. 폴더 안에 자체 `.gitignore`(`*`)가 있어 아무것도 commit되지 않습니다. 폴더를 지우면 전부 지워집니다.

hyb가 하지 **않는** 일:

- 프롬프트를 막지 않고, `strict` 모드가 아니면 에이전트도 막지 않습니다. 모든 hook은 0으로 끝나고, 무언가 실패하면 그렇다고 알리고 비켜섭니다.
- 내 줄을 대신 쓰거나 채점하지 않습니다.
- 아무것도 밖으로 보내지 않습니다. hyb는 네트워크를 쓰지 않습니다. `hyb update`는 Claude Code의 plugin 갱신 명령을 실행할 뿐입니다.

## 상태

초기(v0.1)입니다. 일부러 아직 만들지 않은 것: 영수증이 없는 것을 가리킬 때 에이전트를 멈춰 세우는 검사. 먼저 영수증을 기록하고, 실제로 놓친 사례가 쌓여 필요하다고 드러날 때 넣습니다.

## 출처

아이디어는 Addy Osmani의 [*Critical thinking when agents do the work*](https://x.com/addyosmani/article/2117512471930167377)에서 왔습니다. hyb는 독립 프로젝트이며 글쓴이와 관련이 없습니다.

## 라이선스

[MIT](LICENSE)
