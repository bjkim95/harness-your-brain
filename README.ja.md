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
  <br/><br/>
  <sub>研究者のための小さなコーディングエージェント用プラグインです。エージェントが動く前に一行、結果を読んだ後に一行を自分で書きます。</sub>
  <br/>
  <sub>hyb はそれをそのまま残し、エージェントには確かめられる形で報告するよう求めます。</sub>
</p>

<p align="center">
  <a href="LICENSE"><img alt="MIT license" src="https://img.shields.io/badge/license-MIT-green?style=flat-square"></a>
  <img alt="Status: early" src="https://img.shields.io/badge/status-early-orange?style=flat-square">
</p>

<p align="center">
  <a href="#なぜ">なぜ</a> ·
  <a href="#クイックスタート">クイックスタート</a> ·
  <a href="#自分で書く行">自分で書く行</a> ·
  <a href="#hyb-がすること">hyb がすること</a> ·
  <a href="#コマンド">コマンド</a> ·
  <a href="#ほかのエージェント">ほかのエージェント</a> ·
  <a href="#データ">データ</a>
</p>

---

## なぜ

エージェントが作業すると結果はたいていもっともらしく見え、自分の予想を立てないまま受け入れてしまいがちです。そうなると、結果が意外だったのか、何かを学んだのか、何が一度も確かめられていないのかが分からなくなります。hyb は代わりに考えることはせず、大事な二つの瞬間に自分の言葉で一行を書いてもらい、それを残します。

| 問題 | 起きること | hyb がすること |
| :--- | :--- | :--- |
| 予測なしに作業を渡す | 何が返ってきても問題なく見える | `p:` がエージェントの実行前に予測をそのまま保存する |
| エージェントが「終わりました」と言う | 何を実行し、何を開き、何を仮定したのか分からない | レシートを求める：判定、開いて確かめられる証拠、代わりに決めたこと、確認していないこと |

## クイックスタート

hyb はメッセージの先頭に書く短い行で動きます。

- **`p:`** 予測（**p**rediction）。エージェントが動く前に、結果で当たり外れが分かる形で
- **`o:`** （任意）外れたら（**o**therwise）。予測が外れたらどうするか
- **`u:`** 未確認（**u**nchecked）。結果を読んだ後に、この結果を受け入れるときに抱えたままにする限界を一つ、自分の言葉で（unit が閉じる）

残りの三つ（`m:`、`s:`、`c:`）は[自分で書く行](#自分で書く行)にあります。

**1. インストール。** Claude Code で（Codex や Antigravity は[ほかのエージェント](#ほかのエージェント)を参照）：

```text
/plugin marketplace add bjkim95/harness-your-brain
/plugin install hyb@harness-your-brain
```

Claude Code を再起動し、使うプロジェクトを開いて、対話欄にこう入力します：

```text
hyb init
```

**2. 作業を渡す前に予測を書きます。** モデル v2 のスコアが v1 より怪しいほど高く出たとします：

```text
p: val の user_id の 5% 超が train にもあり、それを除くと val 精度が 0.05 以上下がる
o: 重なりが 5% 未満なら、v1 と v2 の前処理の差分を見る
data/v2/ で train にも出てくる val の user_id を数え、それを除いた val 精度を計算し直して
```

返答の上に `hyb: 予測, 外れたらを保存 → unit 261201-69e2 "data/v2/ で train にも出てくる val の user_id を…"` と出ます。エージェントにはレシートの形で答えるよう求めます。例えばこうです：

```text
判定：val の user_id 9,870 個のうち 1,284 個（13%）が train にもあり、除くと val 精度は 0.79（含めると 0.91）
証拠：
- [path] analysis/overlap.csv（自分で実行）
- [path] data/v2/val.parquet、data/v2/train.parquet（自分で実行）
- コマンド：python check_overlap.py --split v2（自分で実行）
代わりに決めたこと：user_id が完全に一致するものだけを照合し、ID が空の val 行は残した
未確認：同じ人が別の ID で入っている場合、v1 にも同じ重なりがあるか
hyb unit 261201-69e2
```

判定は結果だけを述べます。自分の予測と照らし合わせるのは自分の役目です。

**3. 読んだら unit を閉じます。** この結果を受け入れるときに抱えたままにする限界を一つ、自分の言葉で書きます。エージェントの未確認の一覧から選んでも、そうでなくてもかまいません。大事なのは、どの限界を抱えて進むかです：

```text
u: 0.79 も val を一度分けただけの値なので、別の分け方でも同じかは分からない
```

対話欄に `hyb report` と入力すると記録された内容が、`hyb help` で行の一覧が、`hyb tutorial <研究テーマ>` で自分のテーマに近い例の作業が表示されます。

PATH に `python3` があれば動きます（3.10 で確認）。ほかのパッケージは不要です。

### ほかの例

ML の評価：

```text
p: しきい値 0.3 のほうが 0.5 より validation recall が 5 ポイント以上高い
o: 差がそれより小さければ、両方のしきい値の confusion matrix を報告する
保存してある validation のスコアとラベルで、両方のしきい値の recall を計算して
```

文献の確認：

```text
p: Smith et al. (2024) の Table 2 は prompt tuning なしの zero-shot の結果だ
o: dev set で prompt を調整していたなら、こちらの baseline 表から外す
papers/smith2024.pdf で Table 2 の評価方法を確認して
```

## 自分で書く行

メッセージの先頭に、一行に一つずつ書きます。

| 短い形 | 長い形 | いつ |
| :--- | :--- | :--- |
| `p:` | `予測：` | 作業を渡す前：結果で当たり外れが分かる形で、何が起きると思うか |
| `o:` | `外れたら：` | （任意）渡す前：予測が外れたらどうするか |
| `m:` | `私の理解：` | 重要な提案を受け入れる前：その提案を自分の言葉で |
| `u:` | `未確認：` | 結果を読んだ後：この結果を受け入れるときに抱えたままにする限界を一つ、自分の言葉で。unit が閉じる |
| `s:` | `スキップ：` | 行を書かずに進むとき：その理由 |
| `c:` | `反論：` | 自分の `p:`/`o:` の反対側の論理をエージェントに求める。依頼であり、自分の行としては保存しない |

- `p:` と `s:` は unit を開き、`o:`・`m:`・`u:` は開いている unit に付きます。コロンの後に `#id` を書くと unit を明示できます（例：`u: #a3f2 …`）。開いた unit は 14 日で期限切れになります。
- コロンは半角 `:` でも全角 `：` でもかまいません。長い形は英語・韓国語・中国語でも使えます（`Prediction:`、`예측:`、`预测：` など）。`hyb help --lang en|ko|zh` で確認できます。
- `c: p` や `c: o` はその行だけ、`c: <観点>` はその観点から反論を求めます。反論を読んで行を書き直しても、最初に書いた行が原文として残ります。

## hyb がすること

- **行を残します。** プロジェクト内の `.hyb/` に、時刻とともに unit ごとにまとめて保存します。
- **自分が書いていない行は除きます。** 他のセッションやエージェントから転送されたメッセージは、自分の行として保存しません。Claude Code ではターンの終わりに transcript を読み、行ごとの出所も確かめます。
- **エージェントのコンテキストに短い指示を加えます。**
  - 決まったレシートの形で報告する（判定、証拠ごとに `[path]`・`[cell]`・`[cite]`・`[run]`・`[remote]`・`[step]` の種類と出所、代わりに決めたこと、未確認）。ユーザーの予測が当たったかは書かない
  - `p:`/`o:` については事実の問題だけを指摘する
  - 自分の予測を先に出さない
  - 予測の行を他のエージェントに渡さない
- **レシートを記録します。** 返答が `hyb unit <id>` で終わると、その返答の原文を残し、書かれているパスがその時点で存在したかを確かめます。記録するだけです。`hyb report` が存在しなかったパスを表示するので、自分で開いて確認できます。
- **休止期間のあとに尋ねます。** 14 日間行がなければ、セッションごとに一度、意図して止めたのかを尋ねます。`hyb idle stop "理由"`（このプロジェクトで hyb を止める。再開は `hyb resume`）か `hyb idle slipped "理由"` で答えるか、そのまま `p:` をまた書けば答えになります。

制限：別のプログラムがターミナルに代わりに入力した文字（例えばターミナルマルチプレクサが送るキー入力）は自分で打ったものと同じに見え、hyb は区別できません。

hyb がしないこと：

- プロンプトやエージェントを止めません。すべての hook は 0 で終わり、何かが失敗したらそう伝えて身を引きます。
- 行を代わりに書いたり、採点したりしません。
- どこにも何も送りません。hyb はネットワークを使いません。`hyb update` は Claude Code 自身のプラグイン更新コマンドを実行するだけです。

## コマンド

どのエージェントでも、対話欄にコマンドだけを一行で入力すると、hyb が実行して結果を表示し、エージェントは一行だけ返します。ターミナルでは、このリポジトリを clone して `bin/hyb` を実行します（例：`python3 -I ~/harness-your-brain/bin/hyb report`）。

| エージェントの対話欄 | ターミナル | すること |
| :--- | :--- | :--- |
| `hyb init` | `hyb init` | このプロジェクトで使い始める。`.hyb/` を作り、このフォルダは git から自動的に外れる |
| `hyb report` | `hyb report [--days N] [--detail]` | やることと、自分の行とエージェントの判定を並べて表示。`--detail` は出所別の件数 |
| `hyb help` | `hyb help` | 行の一覧 |
| `hyb tutorial [テーマ]` | `hyb tutorial [名前] [--sandbox]` | 例の行。対話欄では自分のテーマに近い例の作業 |
| `hyb challenge [p\|o\|観点]` | `hyb challenge` | `c:` と同じ |
| `hyb idle stop\|slipped "理由"`、`hyb resume` | 同じ | 休止期間の質問に答える |
| | `hyb update` | Claude Code プラグインを更新。終わったらセッションを再起動 |
| | `hyb p\|o\|m\|u\|s "…"` | hook なしで行を記録 |
| | `hyb install codex\|gemini\|antigravity` | 他のエージェントの設定ファイルに hook を追加（`--write` なしならプレビューのみ） |

`hyb` で始まるだけのメッセージ（hyb についての質問など）は、いつも通りエージェントに届きます。Claude Code では `/hyb:init`、`/hyb:report`、`/hyb:help`、`/hyb:tutorial`、`/hyb:challenge`、`/hyb:update` も使えます。

## ほかのエージェント

| エージェント | インストール | 状態 |
| :--- | :--- | :--- |
| Claude Code | プラグイン（上記） | 確認済み |
| Codex CLI | `codex plugin marketplace add bjkim95/harness-your-brain` の後 `codex plugin add hyb@harness-your-brain` | 確認済み（Codex CLI 0.170）。hyb の案内は `↳ Hook · hyb: …` と表示される |
| Antigravity | `agy plugin install <このリポジトリのパス>` | 確認済み（Antigravity CLI 1.5.20）。ユーザーに見せるメッセージの経路がないため、hyb の出力はエージェントが代わりに表示する |
| Gemini CLI | `hyb install gemini --write` | まだ試していない |

エージェントごとにインストール方法は一つだけにしてください。更新は、Claude Code では `/hyb:update`、Codex では `codex plugin marketplace upgrade harness-your-brain` の後に `codex plugin add hyb@harness-your-brain`、Antigravity ではこのリポジトリを pull してから `agy plugin install` をもう一度実行します。対話欄のコマンドは、確認した三つのエージェントすべてで動きます。行の出所の確認とレシートの記録は Claude Code でのみ動きます。それ以外では、行は出所情報を渡さないホストからのものとして記録されます。

## データ

すべてプロジェクト内の `.hyb/` にあります：

- 設定
- 自分の行（unit ごとの JSON と Markdown）
- イベントの記録
- レシートが付いていたエージェントの返答の原文
- 小さな状態ファイル

フォルダ自体に `.gitignore`（`*`）があるので、何も commit されません。フォルダを消せばすべて消えます。

## 状態

初期段階（v0.0.x）です。入っているもの：

- 行の保存と出所の確認
- 反論と事実の指摘
- 対話欄のコマンド
- 休止期間の質問
- レシートの記録

レシートが存在しないものを指しているときにエージェントを止めるチェックは、意図してまだ作っていません。まずレシートを記録し、実際の見落としが必要性を示したときに加えます。予定しているのは `promote:`（確認した結果を論文やノートに移す）と `revisit:`（スキップした行や未確認の行を見直す）です。

## クレジット

アイデアは Addy Osmani の [*Critical thinking when agents do the work*](https://x.com/addyosmani/article/2117512471930167377) から来ています。hyb は独立したプロジェクトで、著者とは関係ありません。

## ライセンス

[MIT](LICENSE)
