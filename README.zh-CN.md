<p align="right">
  <a href="README.md">English</a> | <a href="README.ko.md">한국어</a> | <strong>简体中文</strong> | <a href="README.ja.md">日本語</a>
</p>

<p align="center">
  <img src="assets/teaser.png" alt="像素风横幅：一个系着攀岩安全带的卡通大脑，拿着铅笔和便利贴，用绳子连着在前面攀爬的小机器人。智能体先走，大脑握着绳子。" width="100%" />
</p>

<h1 align="center">harness-your-brain</h1>

<p align="center">
  <strong>让智能体干活时，判断依然是你自己的。</strong>
  <br/>
  基于 <a href="https://x.com/addyosmani">Addy Osmani</a> 的 X 文章 <a href="https://x.com/addyosmani/article/2117512471930167377"><em>Critical thinking when agents do the work</em></a>。
</p>

<p align="center">
  <a href="LICENSE"><img alt="MIT license" src="https://img.shields.io/badge/license-MIT-green?style=flat-square"></a>
  <img alt="Status: early" src="https://img.shields.io/badge/status-early-orange?style=flat-square">
</p>

hyb 是一个为研究者做的小型编码智能体（Claude Code、Codex、Antigravity）插件。智能体开始之前，你写一行：你预期会怎样。读完结果之后，再写一行：你接受的局限。hyb 原样保存这两行，并要求智能体用你能核对的回执来报告。

<p align="center">
  <img src="assets/demo.gif" alt="终端里的一段对话。用户写下 p: at 100 epochs each, aug gains under 1 point，并让智能体比较三次运行。hyb 保存预测。智能体用回执回答：结论 +0.7、证据、替你做的决定（最后一个 epoch，而不是最好的）、未检查（每次运行只有一个 seed）。hyb 给出收尾用的那一行，用户写下 u: one seed per run; +0.7 may be seed noise。hyb report 把预测、结论和局限并排显示。" width="720">
  <br/>
  <sub>用合成数据重现的画面（英文）。hyb 的行是它的真实输出；智能体的回答是在同一份数据上真实运行 Claude Code 后缩短的（<a href="assets/demo/README.md">制作方法</a>）。</sub>
</p>

<p align="center">
  <a href="#工作方式">工作方式</a> ·
  <a href="#安装">安装</a> ·
  <a href="#为什么">为什么</a> ·
  <a href="#你写的行">你写的行</a> ·
  <a href="#每一行和命令的示例">每一行和命令的示例</a> ·
  <a href="#hyb-做什么">hyb 做什么</a> ·
  <a href="#命令">命令</a> ·
  <a href="#其他智能体">其他智能体</a> ·
  <a href="#数据">数据</a>
</p>

---

## 工作方式

假设你的新数据增强比基线高了大约 3 个点，但那次运行的训练时间也长了一倍（基线 100 个 epoch，它是 200 个）。加了增强、训练 100 个 epoch 的运行刚刚结束。在让智能体比较之前，你在消息最上面写下你的预期：

```text
p: 都训练 100 个 epoch 时，增强比基线高不到 1 个点；+3 的大部分来自更长的训练
o: 如果仍高出 1 个点或更多，就归功于增强，以后只在 100 个 epoch 下比较
比较 runs/ 中 base_100ep、aug_100ep、aug_200ep 最后的 val accuracy。
```

- **`p:`** 预测（**p**rediction），写成结果能判断对错的样子
- **`o:`**（可选）否则（**o**therwise），预测不成立时你会做什么

回复上方会显示 `hyb: 已保存预测, 否则 → unit 261201-aa72 "比较 runs/ 中 base_100ep、aug_100ep、aug_200…"`。*unit* 是你交出的一项工作，之后可以用它的 id 指向它。智能体会被要求用回执来报告，例如：

```text
结论：最后的 val accuracy 为 base_100ep 76.1、aug_100ep 76.8（+0.7）、aug_200ep 79.0
证据：
- [path] runs/base_100ep/metrics.csv、runs/aug_100ep/metrics.csv、runs/aug_200ep/metrics.csv（亲自执行）
- 命令：python3 compare_runs.py（亲自执行）
替你做的决定：“最后”指最后一个 epoch，而不是最好的 epoch
未检查：每种设置只有一次运行，seed 之间的波动未知；没有 200 个 epoch 的基线，看不出增强在 200 个 epoch 时的贡献；没有 config 文件，无法确认其他设置相同
hyb unit 261201-aa72
```

结论只说结果；把它和你的预测对照是你的事。也请看看智能体替你做了什么决定、哪些没有检查。

读完之后，用 **`u:`**（未检查，**u**nchecked）写下接受这个结果时你承认的一个局限，用你自己的话。这样就为这项工作收尾。在同一个窗口里，只写 `u:` 和你的话就够了；要写的那一行由 hyb 给出：

```text
u: 每种设置只有一个 seed，+0.7 可能在 seed 间的波动之内
```

之后 `hyb report` 会把你的预测、智能体的结论和你的局限并排显示。

<details>
<summary>更多示例</summary>

评估：

```text
p: 阈值为 0.3 时，验证集 recall 比 0.5 时至少高 5 个百分点
o: 如果提升更小，就报告两个阈值下的混淆矩阵
用保存的验证集分数和标签计算两个阈值下的 recall。
```

文献核对：

```text
p: Smith et al. (2024) 的 Table 2 是没有 prompt 调优的 zero-shot 结果
o: 如果 prompt 是在 dev set 上调优的，就把它从我们的基线表中去掉
在 papers/smith2024.pdf 中核对 Table 2 的评估方式。
```

</details>

## 安装

在 Claude Code 的对话框中输入（Codex 或 Antigravity 见[其他智能体](#其他智能体)）：

```text
/plugin marketplace add bjkim95/harness-your-brain
/plugin install hyb@harness-your-brain
```

重启 Claude Code，打开要用的项目，在对话框中输入 `hyb init --lang zh`。加上 `--lang zh` 后 hyb 的提示会用中文显示。只需要 `python3`（在 3.10 上测试），不需要其他包。

- **数据只留在你的项目里。** 全部保存在项目的 `.hyb/` 中，这个文件夹会自动从 git 中排除。hyb 不使用网络，也不会拦截你的提示。
- **你最先会看到的：** 不写 `p:` 就交出实验或分析时，智能体会先问一次你的预期，并给出可以照抄的行。也可以直接让它继续。用 `hyb mode quiet` 关闭。
- **更新**：在 Claude Code 中输入 `/hyb:update` 后重启。Codex 和 Antigravity 见[其他智能体](#其他智能体)。
- **想先练习**，可以用 `hyb tutorial --sandbox` 建一个练习文件夹，或在对话框中输入 `hyb tutorial <你的研究主题>`，看一个接近你主题的示例任务。

## 为什么

> *"You may offload the work and much of the auditing, but not the accountability."* (Addy Osmani)
> （工作和大部分审核都可以交出去，但责任不能。）

智能体干活时，结果通常看起来很合理，很容易在没有形成自己预期的情况下就接受它。这样你就分不清结果是否出乎意料、你学到了什么、哪些东西始终没有被检查。hyb 不替你思考：它在两个关键时刻请你用自己的话写一行，并保存下来。

| 问题 | 会发生什么 | hyb 做什么 |
| :--- | :--- | :--- |
| 不写预测就交出工作 | 无论返回什么都显得没问题 | `p:` 在智能体开始前原样保存你的预测 |
| 智能体说“完成了” | 你不知道它运行了什么、打开了什么、替你定了什么 | 智能体用回执报告：结论、能打开的证据、替你做的决定、没有检查的内容 |
| 你转向下一个结果 | 等写进论文时，这个结果的局限已被忘记 | `u:` 保存你接受的局限，`hyb promote` 在结果发出之前把它找回来 |

## 你写的行

写在消息最上面，每行一条。不必每条消息都写：简单的修改和提问什么都不用写。

| 短形式 | 长形式 | 什么时候 |
| :--- | :--- | :--- |
| `p:` | `预测：` | 交出工作之前：你预期会出现什么，写成结果能判断对错的样子 |
| `o:` | `否则：` | （可选）交出之前：预测不成立时你会做什么 |
| `u:` | `未检查：` | 读完结果之后：你接受的一个局限，用你自己的话。为这项工作收尾 |
| `m:` | `我的理解：` | 接受重要提议之前：用你自己的话复述这个提议 |
| `s:` | `跳过：` | 不写预测就交出工作时：说明原因。写下即收尾 |
| `c:` | `反驳：` | 请智能体给出你的 `p:`/`o:` 的反面论证。这是请求，不会作为你的行保存 |

- 不带 `#id` 的 `u:` 只有在毫无疑问时（这个窗口里等待的工作只有一项，并且是这个窗口最后开启的）才会附加上去；否则不保存，并给出可以选择的行（`u: #id …`）。冒号后写 `#id` 可以明确指定 unit。
- `u:` 和新的 `p:` 可以写在同一条消息里：`u:` 为你刚读完的工作收尾，`p:` 开启下一项。
- 保存的行会显示在回复上方，误记很容易发现；用 `hyb undo` 可以撤回那条消息的行。

<details>
<summary>关于行的更多说明</summary>

- 长形式也可以用英文、韩文和日文（`Prediction:`、`예측:`、`予測：` 等），用 `hyb help --lang en|ko|ja` 查看。
- `c: p` 或 `c: o` 只反驳那一行，`c: <角度>` 从那个角度反驳。听完反驳后修改的行，最初的版本会作为原文保留。
- 只读取消息最上面的行。如果消息必须以 `p: 0.05 以下`（p 值，不是预测）这样的内容开头，请在前面加一个词，或在 `.hyb/config.json` 中设置 `"short_aliases": false` 关闭短形式、改用长形式。
- 14 天没有 `u:` 的工作和跳过的工作，会在 [`hyb revisit`](#hyb-做什么) 中回看。

</details>

## 每一行和命令的示例

引文都来自 Addy Osmani 的文章，下面那一行就是从这句话来的。

<details>
<summary><b><code>p:</code></b> 交出需要你判断结果的工作之前</summary>

> *"Once you've read a well-written response, though, it's hard to imagine any other possibility."*
> （一旦读过一份写得很好的回答，就很难再想象其他可能。）

```text
p: 都训练 100 个 epoch 时，增强比基线高不到 1 个点
```

hyb 原样保存，智能体会被要求用回执回答。把结论和你的预测对照是你的事。

</details>

<details>
<summary><b><code>o:</code></b>（可选）现在就决定预测不成立时做什么</summary>

> *"Define 'verified' upfront, because post-facto, you'll rationalize any outcome."*
> （事先定义什么算“已验证”，因为事后你会为任何结果找理由。）

```text
o: 如果仍高出 1 个点或更多，就归功于增强，以后只在 100 个 epoch 下比较
```

看到数字之后，就不能再挪动标准。

</details>

<details>
<summary><b><code>u:</code></b> 读完回执之后</summary>

> *"When a check goes green, ask what it proved. Then ask what it didn't."*
> （检查通过时，问它证明了什么。再问它没有证明什么。）

```text
u: 每种设置只有一个 seed，+0.7 可能在 seed 间的波动之内
```

这样这项工作就收尾了，`hyb report` 会把你的预测、结论和这个局限并排显示。在收到回执的那个窗口里，只写 `u:` 和你的话就够了；hyb 给出的那一行只在需要时才带 `#id`。

</details>

<details>
<summary><b><code>m:</code></b> 接受智能体的重要提议之前</summary>

> *"When you can't explain the answer to a question, even by way of your agent, you've ceded ownership."*
> （即使借助智能体也无法解释答案时，你就已经交出了主导权。）

智能体提议：*“loss 的尖峰是 bf16 溢出造成的。我会加上 1.0 的梯度裁剪，学习率保持不变。”* 在让它继续之前，你用自己的话复述：

```text
m: 也就是说尖峰是数值范围的问题，不是学习率的问题；用裁剪挡住，学习率和 schedule 都不动
```

智能体会被要求只指出你理解错的地方和遗漏的决定，例如 *“对。还有一点没定：1.0 是没有依据随便选的。”* 如果写不出这一行，就在接受之前多问一问。在 `nudge` 模式下，智能体提出提议并等你同意时，会主动建议你写这一行；也可以直接同意。

</details>

<details>
<summary><b><code>s:</code></b> 不写预测就交出工作时</summary>

> *"Where the stakes are low, feel free to delegate entirely."*
> （风险不大的地方，尽管全部交出去。）

```text
s: 只是换个 seed 重跑昨天的任务，没什么可预测的
```

写下即收尾。之后如果想补上局限，它会出现在 `hyb revisit` 中。

</details>

<details>
<summary><b><code>c:</code></b> 想听听你的预测的反面论证时</summary>

> *"Have I heard the counter argument from a different angle?"*
> （我听过从另一个角度提出的反方论证吗？）

```text
c:
```

`c: p` 或 `c: o` 只针对那一行，`c: <角度>`（例如 `c: 数据`）从那个角度反驳。智能体会列出你的行可能出错的具体情形，但不会替你写一个更好的计划。下一条消息里写的 `p:` 会成为这项工作的修订版，最初的那一行作为原文保留。

</details>

<details>
<summary><b><code>hyb promote</code></b> 把结果写进论文或幻灯片之前</summary>

> *"Understand what you're shipping well enough to defend it. Because at some point, someone could ask."*
> （对你交付的东西要理解到能为它辩护的程度。因为总有一天会有人问。）

输入 `hyb promote aa72`，会列出记录下的每个局限：

```text
发出之前要决定的局限：
  1. 每种设置只有一次运行，seed 之间的波动未知  （回执）
  2. 没有 200 个 epoch 的基线，看不出增强在 200 个 epoch 时的贡献  （回执）
  3. 没有 config 文件，无法确认其他设置相同  （回执）
  4. 每种设置只有一个 seed，+0.7 可能在 seed 间的波动之内  （你的 u:）
```

同时会给出一行，所有局限都预填为 `明记`。改好后发回：

```text
hyb promote aa72 1:明记 2:省略:"附录中讨论" 3:明记 4:明记
```

智能体随后写出可以粘贴的一句话，写明 1、3、4，并把 2 另列在文字下方，以备审稿人提问。

</details>

<details>
<summary><b><code>hyb revisit</code></b> 有空的时候</summary>

> *"I'm OK with letting some of that go, but I want it to be intentional."*
> （放下其中一些也没关系，但我希望是有意为之。）

显示三项搁置的事情（跳过的工作、14 天没有 `u:` 的工作、发出时省略的局限），每项附上回答用的一行（`u: #id …`）和不再显示的一行（`hyb revisit drop <id>`）。再运行一次会显示接下来的三项。

</details>

<details>
<summary><b><code>hyb mode strict</code></b> 想约束自己的时候，比如截止日期那一周</summary>

> *"You have to build critical thinking into your day, because by default nothing will do it for you."*
> （你得把批判性思考放进日常，因为默认情况下没有任何东西会替你做。）

不写行就让智能体运行，它的 `python train.py` 会被拦下，智能体会转达：

```text
hyb: 运行之前，请用一行写下你的预期：p: (预期)。要跳过：s: (原因)。只要发这一行，我就会接着做。
```

`hyb mode nudge` 会回到只询问、不拦截。

</details>

<details>
<summary><b><code>hyb undo</code></b> 行被误存时</summary>

你说的是 p 值，但消息以 `p: 只保留 p 小于 0.05 的行` 开头，hyb 把它存成了预测。`hyb undo` 会撤回那条消息的行，以及它开启的那项工作。

</details>

<details>
<summary><b><code>hyb report</code></b> 每天一次</summary>

显示等待 `u:` 的工作、回执里提到但当时不存在的路径，以及最近 7 天里你的预测、结论和局限并排。`hyb report --days 30` 回看一个月；等待你的工作不论时间范围都会显示。

</details>

## hyb 做什么

日常：

- **保存你的行。** 带时间戳，按 unit 分组，保存在项目的 `.hyb/` 中。其他会话或智能体转来的消息不会作为你的行保存。
- **收取并记录回执**（上面的格式）：保存回复原文，以及其中提到的每个路径在那一刻是否存在。当时不存在的路径会列在 `hyb report` 中，供你打开确认。回执到达后，hyb 会给出收尾用的那一行（`u: #id …`）。
- **在需要你判断的工作之前询问**（默认的 `nudge` 模式）：智能体问一次 `p:`，但从不替你提议预测。当它提出重要提议、等你同意时，会建议你写 `m:`。
- **每个会话每天提示一次**：等待 `u:` 的工作，或你最后一次写行是几天前。

需要时：

- **`hyb promote`**：在把结果写进论文、报告或幻灯片之前，列出记录下的每个局限（回执的未检查项和你的 `u:`），由你逐个决定：在正文中明记、写明原因后省略、或保留。之后智能体写出可以粘贴的文字。
- **`hyb revisit`**：跳过的工作、没有 `u:` 的工作、发出时省略的局限，每次回看几项，每项附上回答用的那一行。
- **`hyb mode strict`**：你给自己定的约定。运行实验或分析的命令要等你写下 `p:` 或 `s:` 才执行，智能体无法放宽。
- **`hyb off` / `hyb on`**，以及撤回误存的行的 **`hyb undo`**。

<details>
<summary>详细</summary>

- 加入智能体上下文的指示：用回执格式报告（每条证据标明 `[path]`、`[cell]`、`[cite]`、`[run]`、`[remote]` 或 `[step]` 类型和来源），不说你的预测是否正确；只指出你的 `p:`/`o:` 中的事实问题；不先给出自己的预测；不把你的预测行转交给其他智能体；预测仍在等待时，之后的回合也用这个格式（最多三轮）。
- 在 Claude Code 中，每轮结束后 hyb 读取 transcript 核对每一行的来源。其他程序代你在终端中输入的文字（例如终端复用器发送的按键）看起来和你亲手输入的一样，hyb 无法区分。
- 其他机器上的文件（`[remote]`、`host:/路径`）不检查。
- `hyb promote`：没有回执的工作，智能体会先回到来源重新核对结果；绝不会把你的 `p:` 当作结果。省略的局限另列在文字下方，不放进正文。
- `hyb revisit`：再次运行会显示接下来的几项，已回答的项目会消失。事后写的 `u:`、`m:` 会被标记；`p:` 不能在结果之后再写。
- `strict`：`p:` 或 `s:` 对它所在的消息和下一条消息（智能体反问你一次时）有效，新的请求需要再写一行。读取、编辑和测试不会被拦。写下那一行很久之后才运行的后台工作（如 subagent）的命令也可能被拦。拦哪些命令由 `.hyb/config.json` 中的 `strict_commands`（正则表达式列表）决定。

</details>

## 命令

在智能体对话框中把命令作为整条消息输入，hyb 会运行它并显示结果，智能体只回一行。在 Claude Code 中也可以用 `/hyb:<命令>`。

| 命令 | 作用 |
| :--- | :--- |
| `hyb report` | 待办，以及你的行与智能体结论并排（最近 7 天；一个月用 `--days 30`） |
| `hyb show [id]` | 完整查看一项工作，连同智能体的回执 |
| `hyb undo` | 撤回上一条消息保存的行 |
| `hyb help` | 行的一览 |
| `hyb tutorial [主题]` | 示例行（`--sandbox`：练习文件夹） |
| `hyb mode quiet\|nudge\|strict` | hyb 询问的多少 |
| `hyb off` / `hyb on` | 在这个项目中关闭 hyb，并按原来的模式重新开启 |

<details>
<summary>全部命令与终端</summary>

| 命令 | 作用 |
| :--- | :--- |
| `hyb init [--lang en\|ko\|zh\|ja]` | 在这个项目中开始使用，或切换 hyb 的语言 |
| `hyb promote [id]` | 结果发出之前逐个决定局限，并得到可粘贴的文字 |
| `hyb revisit [drop ID]` | 每次回看几项搁置的事情 |
| `hyb challenge [p\|o\|角度]` | 与 `c:` 相同 |
| `hyb report --days N --detail` | 回看 N 天而不是 7 天（等待 `u:` 的工作总是全部显示），按来源计数 |
| `hyb show [id] --full` | 连同回执原文 |
| `hyb version` | 正在运行的 hyb 版本 |

在终端中，从本仓库的克隆运行 `bin/hyb`（例如 `python3 -I ~/harness-your-brain/bin/hyb report`）。只能在终端用的：`hyb update`（只更新 Claude Code 插件，并显示 Codex 和 Antigravity 的更新方法；更新耗时超过对话框命令的时限，所以在 Claude Code 中用 `/hyb:update` 做同样的事）、`hyb p|o|m|u|s "…"`（不经过 hook 记录一行）、`hyb install codex|gemini|antigravity`（把 hook 加入其他智能体的配置文件，不加 `--write` 时只预览）。

只是以 `hyb` 开头的消息（比如关于 hyb 的提问）会照常发给智能体。会改变设置的命令（`hyb off`、`hyb mode` 等）如果以问号结尾，也不会执行，而是作为提问交给智能体。命令名正确但后面写错时（`hyb mode strcit`），会显示用法。

</details>

## 其他智能体

| | Claude Code | Codex CLI | Antigravity CLI |
| :--- | :--- | :--- | :--- |
| 保存行、对话框命令、提醒 | 可用 | 可用 | 可用 |
| 回执 | 可用 | 可用 | 可用 |
| `strict` 拦截命令 | 可用 | 可用 | 可用 |
| 核对行的来源 | 可用 | 不可用 | 不可用 |
| hyb 的提示显示在 | 回复上方 | `↳ Hook · hyb: …` | 智能体的回复中（没有其他通道） |
| 测试过的版本 | 2.1 | 0.170 | 1.5.21 |

**Codex CLI**

```text
codex plugin marketplace add bjkim95/harness-your-brain
codex plugin add hyb@harness-your-brain
```

第一次启动时 Codex 会显示 "Hooks need review"：要信任 hyb 的 hook 才会运行。更新时先运行 `codex plugin marketplace upgrade harness-your-brain`，再运行 `codex plugin add hyb@harness-your-brain`，然后重新信任 hyb 的 hook（每次更新都需要）。

**Antigravity CLI**

```text
git clone https://github.com/bjkim95/harness-your-brain
agy plugin install ./harness-your-brain
```

更新时 pull 仓库，再重新运行 `agy plugin install`。

每个智能体只用一种安装方式。Gemini CLI（已被 Antigravity CLI 取代）可以用 `hyb install gemini --write` 加入 hook，但没有测试过。

## 数据

全部在项目的 `.hyb/` 中：配置、按 unit 保存的你的行（JSON 和 Markdown）、事件日志、带回执的智能体回复原文，以及少量状态文件。文件夹里有自己的 `.gitignore`（`*`），所以不会提交任何内容。删除这个文件夹即可全部删除。

hyb **不会**：

- 拦截你的提示；不在 `strict` 模式时也不拦智能体。所有 hook 都以 0 退出；出错时 hyb 会说明并让开。
- 替你写行，或给你的行打分。
- 向任何地方发送任何东西。hyb 不使用网络；`hyb update` 只是运行 Claude Code 自己的插件更新命令。

## 状态

早期版本（v0.1）。有意还没有做的：当回执指向不存在的东西时阻止智能体的检查。hyb 先记录回执，只有当实际遗漏表明有必要时才会加入。

## 来源

想法来自 Addy Osmani 的 [*Critical thinking when agents do the work*](https://x.com/addyosmani/article/2117512471930167377)。hyb 是独立项目，与作者没有关联。

## 许可证

[MIT](LICENSE)
