<p align="right">
  <a href="README.md">English</a> | <a href="README.ko.md">한국어</a> | <a href="README.zh-CN.md">简体中文</a> | <strong>日本語</strong>
</p>

<p align="center">
  <img src="assets/teaser.png" alt="ピクセルアートのバナー：クライミングハーネスを着けた漫画風の脳が鉛筆と付箋を持ち、先を登る小さなロボットとロープでつながっている。エージェントが先に進み、脳がロープを握っている。" width="100%" />
</p>

<h1 align="center">harness-your-brain</h1>

<p align="center">
  <strong>エージェントが作業しても、判断は自分のものに。</strong>
  <br/>
  <a href="https://x.com/addyosmani">Addy Osmani</a> の X 記事 <a href="https://x.com/addyosmani/article/2117512471930167377"><em>Critical thinking when agents do the work</em></a> をもとに作りました。
</p>

<p align="center">
  <a href="LICENSE"><img alt="MIT license" src="https://img.shields.io/badge/license-MIT-green?style=flat-square"></a>
  <img alt="Status: early" src="https://img.shields.io/badge/status-early-orange?style=flat-square">
</p>

hyb は、研究者のための小さなコーディングエージェント（Claude Code、Codex、Antigravity）用プラグインです。エージェントが動く前に一行（何を予想するか）、結果を読んだ後に一行（どの限界を抱えたまま進むか）を自分で書きます。hyb はその二行をそのまま残し、エージェントには確かめられるレシートの形で報告するよう求めます。

<p align="center">
  <img src="assets/demo.gif" alt="ターミナルの中の会話。ユーザーが p: at 100 epochs each, aug gains under 1 point と書き、三つの run の比較を任せる。hyb が予測を保存する。エージェントはレシートで答える：判定 +0.7、証拠、代わりに決めたこと（best ではなく最後の epoch）、未確認（run ごとに seed が一つ）。hyb が締めくくる行を示し、ユーザーが u: one seed per run; +0.7 may be seed noise と書く。hyb report に予測、判定、限界が並ぶ。" width="720">
  <br/>
  <sub>合成データで再現した画面です（英語）。hyb の行は実際の出力で、エージェントの返答は同じデータで実際に Claude Code を動かした返答を短くしたものです（<a href="assets/demo/README.md">作り方</a>）。</sub>
</p>

<p align="center">
  <a href="#しくみ">しくみ</a> ·
  <a href="#インストール">インストール</a> ·
  <a href="#なぜ">なぜ</a> ·
  <a href="#自分で書く行">自分で書く行</a> ·
  <a href="#行とコマンドの例">行とコマンドの例</a> ·
  <a href="#hyb-がすること">hyb がすること</a> ·
  <a href="#コマンド">コマンド</a> ·
  <a href="#ほかのエージェント">ほかのエージェント</a> ·
  <a href="#データ">データ</a>
</p>

---

## しくみ

新しい augmentation が baseline より 3 ポイントほど高く出たものの、その run は学習も倍長かった（baseline は 100 epoch、その run は 200 epoch）としましょう。augmentation を入れて 100 epoch で回した run がちょうど終わりました。エージェントに比較を任せる前に、メッセージの先頭に自分の予想を書きます。

```text
p: どちらも 100 epoch なら、augmentation の差は 1 ポイント未満。+3 の大半は学習を長くした分だ
o: それでも 1 ポイント以上の差があれば augmentation の効果とみなし、今後は 100 epoch 同士で比べる
runs/ の base_100ep、aug_100ep、aug_200ep の最終 val accuracy を比べて
```

- **`p:`** 予測（**p**rediction）。結果で当たり外れが分かるように
- **`o:`**（任意）外れたら（**o**therwise）。予測が外れたら何をするか

返答の上に `hyb: 予測, 外れたらを保存 → unit 261201-69e2 "runs/ の base_100ep、aug_100ep、aug_200ep …"` が表示されます。*unit* は任せた作業一つのことで、id で後からその作業を指せます。エージェントはレシートで報告するよう求められます。たとえば次のようになります。

```text
判定：最終 val accuracy は base_100ep 76.1、aug_100ep 76.8（+0.7）、aug_200ep 79.0
証拠：
- [path] runs/base_100ep/metrics.csv、runs/aug_100ep/metrics.csv、runs/aug_200ep/metrics.csv（自分で実行）
- コマンド：python3 compare_runs.py（自分で実行）
代わりに決めたこと：「最終」は best の epoch ではなく最後の epoch とした
未確認：設定ごとに run が一つだけなので seed 間のばらつきは不明；200 epoch の baseline がないため、200 epoch で augmentation が上乗せする分は見えない；config ファイルがなく、ほかの設定が同じかは確かめられなかった
hyb unit 261201-69e2
```

判定は結果だけを述べます。自分の予測と突き合わせるのは自分の役目です。エージェントが代わりに決めたことと、確認していないことも見てください。

読んだら **`u:`**（未確認、**u**nchecked）で、この結果を受け入れるときに抱えたままにする限界を一つ、自分の言葉で書きます。これでこの作業が締めくくられます。同じウィンドウなら `u:` と自分の言葉だけで足り、書く行は hyb が示します。

```text
u: run ごとに seed が一つだけなので、+0.7 は seed 間のばらつきの範囲内かもしれない
```

すると `hyb report` に、自分の予測、エージェントの判定、自分の限界が並んで表示されます。

<details>
<summary>ほかの例</summary>

評価：

```text
p: しきい値 0.3 では、validation の recall が 0.5 のときより 5 ポイント以上高い
o: 差がそれより小さければ、両方のしきい値の混同行列を報告する
保存した validation のスコアとラベルで、両方のしきい値の recall を計算して
```

文献の確認：

```text
p: Smith et al. (2024) の Table 2 は、prompt tuning なしの zero-shot の結果だ
o: dev set で prompt を調整していたなら、こちらの baseline の表から外す
papers/smith2024.pdf で Table 2 の評価方法を確かめて
```

</details>

## インストール

Claude Code の対話欄に入力します（Codex や Antigravity は[ほかのエージェント](#ほかのエージェント)を参照）。

```text
/plugin marketplace add bjkim95/harness-your-brain
/plugin install hyb@harness-your-brain
```

Claude Code を再起動し、使うプロジェクトを開いて、対話欄に `hyb init --lang ja` と入力します。`--lang ja` で hyb の案内が日本語になります。必要なのは `python3` だけです（3.10 で確認）。ほかのパッケージは要りません。

- **データは自分のプロジェクトの中だけに残ります。** すべてプロジェクトの `.hyb/` に保存され、このフォルダは git から自動的に外れます。hyb はネットワークを使わず、プロンプトを止めません。
- **最初に目にすること：** `p:` なしで実験や分析を任せると、エージェントがまず一度予想を尋ね、そのまま書ける行を示します。そのまま進めてと言っても大丈夫です。`hyb mode quiet` で切れます。
- **更新**は、Claude Code で `/hyb:update` と入力して再起動します。Codex と Antigravity は[ほかのエージェント](#ほかのエージェント)を見てください。
- **先に練習するなら**、`hyb tutorial --sandbox` で練習フォルダを作るか、対話欄に `hyb tutorial <研究テーマ>` と入力して、自分のテーマに近い例の作業を見ます。

## なぜ

> *"You may offload the work and much of the auditing, but not the accountability."* (Addy Osmani)
> （作業も確認の多くも任せられる。だが責任は任せられない。）

エージェントが作業すると、結果はたいていもっともらしく見え、自分の予想を立てないまま受け入れてしまいがちです。そうなると、結果が意外だったのか、何を学んだのか、何が確認されないままなのかが分からなくなります。hyb は代わりに考えません。大事な二つの瞬間に自分の言葉で一行を求め、それを残します。

| 問題 | 起きること | hyb がすること |
| :--- | :--- | :--- |
| 予測なしで作業を渡す | 何が返ってきても問題なく見える | `p:` がエージェントが動く前の予測をそのまま保存する |
| エージェントが「終わりました」と言う | 何を実行し、何を開き、何を代わりに決めたのか分からない | レシートで報告させる：判定、開いて確かめられる証拠、代わりに決めたこと、確認していないこと |
| 次の結果に移る | 論文に載るころには、その結果の限界を忘れている | `u:` が抱えたままにする限界を残し、`hyb promote` が結果を外に出す前にもう一度出す |

## 自分で書く行

メッセージの先頭に、一行に一つずつ書きます。すべてのメッセージに書く必要はありません。単純な修正や質問には何も書かなくてかまいません。

| 短い形 | 長い形 | いつ |
| :--- | :--- | :--- |
| `p:` | `予測：` | 作業を渡す前：何が出るか、結果で当たり外れが分かるように |
| `o:` | `外れたら：` | （任意）渡す前：予測が外れたら何をするか |
| `u:` | `未確認：` | 結果を読んだ後：抱えたままにする限界を一つ、自分の言葉で。この作業を締めくくる |
| `m:` | `私の理解：` | 重要な提案を受け入れる前：その提案を自分の言葉で |
| `s:` | `スキップ：` | 予測なしで任せるとき：その理由。書いた時点で締めくくられる |
| `c:` | `反論：` | 自分の `p:`/`o:` への反対側の論理をエージェントに求める。自分の行としては保存されない |

- `#id` のない `u:` は、このウィンドウで u: 待ちの作業がはっきりしているとき（一つだけで、このウィンドウが最後に開いた作業）だけ、そこに付きます。そうでなければ保存せず、選ぶための行（`u: #id …`）を示します。コロンの後に `#id` を書くと unit を明示できます。
- `u:` と新しい `p:` は一つのメッセージに一緒に書けます。`u:` は読み終えた作業を締めくくり、`p:` は次の作業を開きます。
- 保存された行は返答の上に表示されるので間違いにはすぐ気づけ、`hyb undo` でそのメッセージの行を取り消せます。

<details>
<summary>行についてもう少し</summary>

- 長い形は英語、韓国語、中国語でも使えます（`Prediction:`、`예측:`、`预测：` など）。`hyb help --lang en|ko|zh` で確認できます。
- `c: p` や `c: o` はその行だけ、`c: <観点>` はその観点から反論を求めます。反論を聞いて行を直しても、最初の行が原文として残ります。
- 行はメッセージの先頭でしか読みません。`p: 0.05 以下だけ`（予測ではなく p 値）のように始めるしかないメッセージなら、前に一語足すか、`.hyb/config.json` で `"short_aliases": false` にして短い形を切り、長い形を使ってください。
- `u:` なしで 14 日経った作業とスキップした作業は、[`hyb revisit`](#hyb-がすること) で見直します。

</details>

## 行とコマンドの例

引用はすべて Addy Osmani の記事からで、その下の行はこの一文から生まれました。

<details>
<summary><b><code>p:</code></b> 結果を自分で判断する作業を任せる前</summary>

> *"Once you've read a well-written response, though, it's hard to imagine any other possibility."*
> （よく書けた答えを一度読むと、ほかの可能性を思い浮かべるのは難しい。）

```text
p: どちらも 100 epoch なら、augmentation の差は 1 ポイント未満
```

hyb がそのまま残し、エージェントはレシートで答えるよう求められます。判定を自分の予測と突き合わせるのは自分の役目です。

</details>

<details>
<summary><b><code>o:</code></b>（任意）予測が外れたら何をするかを今決めておくとき</summary>

> *"Define 'verified' upfront, because post-facto, you'll rationalize any outcome."*
> （「確認できた」の基準は先に決めよ。後から決めると、どんな結果も正当化してしまう。）

```text
o: それでも 1 ポイント以上の差があれば augmentation の効果とみなし、今後は 100 epoch 同士で比べる
```

数字を見た後で基準を動かせなくなります。

</details>

<details>
<summary><b><code>u:</code></b> レシートを読んだ後</summary>

> *"When a check goes green, ask what it proved. Then ask what it didn't."*
> （チェックが通ったら、それが何を証明したかを問え。次に、何を証明していないかを問え。）

```text
u: run ごとに seed が一つだけなので、+0.7 は seed 間のばらつきの範囲内かもしれない
```

これでこの作業が締めくくられ、`hyb report` に自分の予測、判定、この限界が並びます。レシートを受け取ったウィンドウでは `u:` と自分の言葉だけで足ります。hyb が示す行には、必要なときだけ `#id` が付きます。

</details>

<details>
<summary><b><code>m:</code></b> エージェントの重要な提案を受け入れる前</summary>

> *"When you can't explain the answer to a question, even by way of your agent, you've ceded ownership."*
> （エージェントを通してでも答えを説明できないなら、主導権はもう手放している。）

エージェントが提案します：*「loss のスパイクは bf16 のオーバーフローが原因です。gradient clipping 1.0 を入れ、learning rate はそのままにします。」* 進めてと言う前に、自分の言葉で言い直します。

```text
m: つまりスパイクは lr ではなく数値範囲の問題なので clipping で止め、lr と schedule は触らないということ
```

エージェントは、自分の理解の誤りと抜けている決定だけを述べるよう求められます。例：*「その通りです。一つ決まっていないことがあります。1.0 は根拠なく選んだ値です。」* この行が書けないなら、受け入れる前にもっと尋ねてください。`nudge` モードでは、エージェントが提案をして承認を待つときにこの行を勧めます。そのまま承認してもかまいません。

</details>

<details>
<summary><b><code>s:</code></b> 予測なしで任せるとき</summary>

> *"Where the stakes are low, feel free to delegate entirely."*
> （懸かっているものが小さいなら、まるごと任せてかまわない。）

```text
s: 昨日のジョブを seed だけ変えて回し直すだけなので、予想することはない
```

書いた時点で締めくくられます。後から限界を書き足したくなったときのために、`hyb revisit` にまた出てきます。

</details>

<details>
<summary><b><code>c:</code></b> 自分の予測への反対側の論理を聞きたいとき</summary>

> *"Have I heard the counter argument from a different angle?"*
> （別の角度からの反論を聞いたか？）

```text
c:
```

`c: p` や `c: o` はその行だけ、`c: <観点>`（例：`c: データ`）はその観点から反論を求めます。エージェントは自分の行が外れうる具体的な場合を挙げ、より良い計画を代わりに書くことはしません。次のメッセージで書いた `p:` はその作業の修正版になり、最初の行は原文として残ります。

</details>

<details>
<summary><b><code>hyb promote</code></b> 結果を論文やスライドに入れる前</summary>

> *"Understand what you're shipping well enough to defend it. Because at some point, someone could ask."*
> （出すものは、擁護できるくらい理解しておけ。いずれ誰かが尋ねるかもしれないから。）

`hyb promote 69e2` と入力すると、記録されたすべての限界が番号付きで出ます。

```text
外に出す前に決める限界：
  1. 設定ごとに run が一つだけなので seed 間のばらつきは不明  （レシート）
  2. 200 epoch の baseline がないため、200 epoch で augmentation が上乗せする分は見えない  （レシート）
  3. config ファイルがなく、ほかの設定が同じかは確かめられなかった  （レシート）
  4. run ごとに seed が一つだけなので、+0.7 は seed 間のばらつきの範囲内かもしれない  （自分の u:）
```

すべての限界が `明記` で埋まった行も一緒に出るので、直して送ります。

```text
hyb promote 69e2 1:明記 2:省略:"付録で扱う" 3:明記 4:明記
```

するとエージェントが 1、3、4 を含む貼り付け用の文を書き、2 は査読者に聞かれたとき用に文の下に別に書きます。

</details>

<details>
<summary><b><code>hyb revisit</code></b> 手が空いたとき</summary>

> *"I'm OK with letting some of that go, but I want it to be intentional."*
> （その一部を手放すのはかまわない。ただ、意図して手放したい。）

保留にしたもの三件（スキップした作業、`u:` なしで 14 日経った作業、外に出すときに省いた限界）を示し、各項目に答える行（`u: #id …`）と表示しない行（`hyb revisit drop <id>`）を添えます。もう一度実行すると次の三件が出ます。

</details>

<details>
<summary><b><code>hyb mode strict</code></b> 締め切りの週など、自分を縛りたいとき</summary>

> *"You have to build critical thinking into your day, because by default nothing will do it for you."*
> （批判的思考は自分の一日に組み込まなければならない。放っておけば、何もそれを代わりにしてくれない。）

行を書かずに実行を任せると、エージェントの `python train.py` が止まり、エージェントがこう伝えます。

```text
hyb: 実行する前に、予想を一行で書いてください：p: (予想)。飛ばすなら s: (理由)。その一行を送ってくれれば、作業を続けます。
```

`hyb mode nudge` に戻すと、止めずに尋ねるだけになります。

</details>

<details>
<summary><b><code>hyb undo</code></b> 行が間違って保存されたとき</summary>

p 値の話だったのに、メッセージが `p: 0.05 以下の行だけ残して` で始まったため予測として保存された、というときは、`hyb undo` でそのメッセージの行と、その行が開いた作業を取り消します。

</details>

<details>
<summary><b><code>hyb report</code></b> 一日に一回</summary>

u: 待ちの作業、レシートに書かれていたのに存在しなかったパス、直近 7 日の自分の予測・判定・限界が並びます。`hyb report --days 30` は一か月をさかのぼります。u: 待ちの作業は期間に関係なく常に出ます。

</details>

## hyb がすること

ふだん：

- **行を残します。** プロジェクトの `.hyb/` に、時刻とともに unit ごとにまとめて保存します。ほかのセッションやエージェントから転送されたメッセージは、自分の行として保存しません。
- **レシートを受け取って記録します**（上の形式）。返答の原文と、そこに書かれたパスがその時点で存在したかを残します。存在しなかったパスは `hyb report` に出るので、自分で開いて確認できます。レシートが届くと、締めくくる行（`u: #id …`）を示します。
- **判断が要る作業の前に尋ねます**（既定の `nudge` モード）。エージェントは `p:` を一度尋ね、予想を代わりに示すことはしません。重要な提案をして自分の承認を待つときは、`m:` を勧めます。
- **セッションごとに一日一回知らせます。** u: 待ちの作業、または最後に自分で書いた行が何日前か。

必要なとき：

- **`hyb promote`**：結果を論文、報告書、スライドに移す前に、記録されたすべての限界（レシートの未確認と自分の `u:`）を並べ、限界ごとに決めます：本文に明記、理由を残して省略、保留。その後エージェントが貼り付け用の文を書きます。
- **`hyb revisit`**：スキップした作業、`u:` なしで残った作業、外に出すときに省いた限界を数件ずつ、各項目に答える行を添えて示します。
- **`hyb mode strict`**：自分にかける約束。実験や分析を動かすコマンドは `p:` か `s:` を書くまで待ち、エージェントには解けません。
- **`hyb off` / `hyb on`**、間違って保存された行を取り消す **`hyb undo`**。

<details>
<summary>詳しく</summary>

- エージェントの文脈に入れる指示：レシートの形式で報告する（証拠ごとに `[path]`・`[cell]`・`[cite]`・`[run]`・`[remote]`・`[step]` の種類と出所）、自分の予測が当たったかどうかは書かない、自分の `p:`/`o:` の事実の問題だけを指摘する、自分の予測を先に出さない、自分の予測の行をほかのエージェントに渡さない、予測がまだ開いていれば後のターンでもその形式を使う（最大三ターン）。
- Claude Code では、ターンが終わるたびに transcript を読んで行ごとの出所を確かめます。ほかのプログラムが自分のターミナルに代わりに入力した文字（ターミナルマルチプレクサが送るキー入力など）は、自分で打ったものと同じに見えるため区別できません。
- 別のマシンのファイル（`[remote]`、`host:/パス`）は確かめません。
- `hyb promote`：レシートのない作業では、エージェントがまず出典で結果を確認し直します。自分の `p:` が結果として使われることはありません。省いた限界は文の中ではなく、文の下に別に書きます。
- `hyb revisit`：もう一度実行すると次の数件が出て、答えた項目は消えます。後から書いた `u:`・`m:` はそう記録され、`p:` は結果の後には書けません。
- `strict`：`p:` か `s:` は、そのメッセージと次のメッセージ一つ（エージェントが一度聞き返す場合）まで有効で、新しい依頼にはもう一行が必要です。読む、編集する、テストするは止めません。行を書いてからだいぶ後に動くバックグラウンドの作業（subagent など）のコマンドも止まることがあります。止めるコマンドは `.hyb/config.json` の `strict_commands`（正規表現のリスト）です。

</details>

## コマンド

エージェントの対話欄にコマンドだけを一行で入力すると、hyb が実行して結果を表示し、エージェントは一行だけ返します。Claude Code では `/hyb:<コマンド>` も使えます。

| コマンド | すること |
| :--- | :--- |
| `hyb report` | やること、そして自分の行とエージェントの判定を並べて（直近 7 日。一か月なら `--days 30`） |
| `hyb show [id]` | 作業一つを丸ごと、エージェントのレシートとともに |
| `hyb undo` | 直前のメッセージで保存された行を取り消す |
| `hyb help` | 行の一覧 |
| `hyb tutorial [テーマ]` | 例の行（`--sandbox`：練習フォルダ） |
| `hyb mode quiet\|nudge\|strict` | hyb がどれだけ尋ねるか |
| `hyb off` / `hyb on` | このプロジェクトで hyb をオフにし、元のモードで再開する |

<details>
<summary>すべてのコマンドとターミナル</summary>

| コマンド | すること |
| :--- | :--- |
| `hyb init [--lang en\|ko\|zh\|ja]` | このプロジェクトで使い始める、または hyb の言語を変える |
| `hyb promote [id]` | 結果を外に出す前に限界ごとに決め、貼り付け用の文を受け取る |
| `hyb revisit [drop ID]` | 保留にしたものを数件ずつ |
| `hyb challenge [p\|o\|観点]` | `c:` と同じ |
| `hyb report --days N --detail` | 7 日ではなく N 日をさかのぼる（u: 待ちの作業は常に表示）、出所ごとの件数 |
| `hyb show [id] --full` | レシートの原文まで |
| `hyb version` | 動いている hyb のバージョン |

ターミナルでは、このリポジトリを clone して `bin/hyb` を実行します（例：`python3 -I ~/harness-your-brain/bin/hyb report`）。ターミナルでだけ使えるもの：`hyb update`（Claude Code プラグインだけを更新し、Codex と Antigravity は手順を表示。更新は対話欄のコマンドの制限時間より長くかかるので、Claude Code では `/hyb:update` で同じことをする）、`hyb p|o|m|u|s "…"`（hook なしで行を記録）、`hyb install codex|gemini|antigravity`（ほかのエージェントの設定ファイルに hook を追加、`--write` なしならプレビューのみ）。

`hyb` で始まるだけのメッセージ（hyb についての質問など）は、いつも通りエージェントに届きます。何かを変えるコマンド（`hyb off`、`hyb mode` など）も、疑問符で終わっていれば実行せずに質問として渡します。コマンド名は合っていて後ろが違うとき（`hyb mode strcit`）は、使い方を示します。

</details>

## ほかのエージェント

| | Claude Code | Codex CLI | Antigravity CLI |
| :--- | :--- | :--- | :--- |
| 行の保存・対話欄のコマンド・問いかけ | 動く | 動く | 動く |
| レシート | 動く | 動く | 動く |
| `strict` でコマンドを待たせる | 動く | 動く | 動く |
| 行の出所の確認 | 動く | 動かない | 動かない |
| hyb の案内が出る場所 | 返答の上 | `↳ Hook · hyb: …` | エージェントの返答の中（ほかの経路がない） |
| 確認したバージョン | 2.1 | 0.170 | 1.5.21 |

**Codex CLI**

```text
codex plugin marketplace add bjkim95/harness-your-brain
codex plugin add hyb@harness-your-brain
```

初回起動時に Codex が "Hooks need review" を表示します。hyb の hook を信頼しないと動きません。更新は `codex plugin marketplace upgrade harness-your-brain` の後に `codex plugin add hyb@harness-your-brain` を実行し、続けて hyb の hook をもう一度信頼します（更新のたびに必要）。

**Antigravity CLI**

```text
git clone https://github.com/bjkim95/harness-your-brain
agy plugin install ./harness-your-brain
```

更新は、リポジトリを pull してから `agy plugin install` をもう一度実行します。

エージェントごとにインストール方法は一つだけにしてください。Gemini CLI（Antigravity CLI に置き換わりました）は `hyb install gemini --write` で hook を入れられますが、試していません。

## データ

すべてプロジェクトの `.hyb/` にあります：設定、unit ごとの自分の行（JSON と Markdown）、イベントの記録、レシートがあったエージェントの返答の原文、小さな状態ファイル。フォルダの中に専用の `.gitignore`（`*`）があるため、何もコミットされません。フォルダを消せばすべて消えます。

hyb が**しない**こと：

- プロンプトを止めません。`strict` モードでなければエージェントも止めません。すべての hook は 0 で終わり、何かが失敗したらそう伝えて身を引きます。
- 自分の行を代わりに書いたり、採点したりしません。
- 何も外に送りません。hyb はネットワークを使いません。`hyb update` は Claude Code のプラグイン更新コマンドを実行するだけです。

## 状態

初期段階（v0.1）です。意図してまだ作っていないもの：レシートが存在しないものを指しているときにエージェントを止めるチェック。まずレシートを記録し、実際の見落としが必要性を示したときに加えます。

## 出典

アイデアは Addy Osmani の [*Critical thinking when agents do the work*](https://x.com/addyosmani/article/2117512471930167377) から来ています。hyb は独立したプロジェクトで、著者とは関係がありません。

## ライセンス

[MIT](LICENSE)
