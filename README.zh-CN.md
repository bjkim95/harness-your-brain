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
  <br/><br/>
  <sub>一个为研究者做的小型编码智能体插件。智能体开始之前你写一行，读完结果之后再写一行。</sub>
  <br/>
  <sub>hyb 原样保存这些行，并要求智能体给出你能核对的报告。</sub>
</p>

<p align="center">
  <a href="LICENSE"><img alt="MIT license" src="https://img.shields.io/badge/license-MIT-green?style=flat-square"></a>
  <img alt="Status: early" src="https://img.shields.io/badge/status-early-orange?style=flat-square">
</p>

<p align="center">
  <a href="#为什么">为什么</a> ·
  <a href="#快速开始">快速开始</a> ·
  <a href="#你自己写的行">你自己写的行</a> ·
  <a href="#hyb-做什么">hyb 做什么</a> ·
  <a href="#命令">命令</a> ·
  <a href="#其他智能体">其他智能体</a> ·
  <a href="#你的数据">你的数据</a>
</p>

---

## 为什么

智能体干活时，结果通常看起来都挺合理，你很容易在自己从未形成预期的情况下就接受它。这样一来，你就无法分辨结果是否出乎意料、自己是否学到了什么，以及哪些东西从来没被检查过。hyb 不替你思考，只在两个关键时刻请你用自己的话写一行，然后把它保存下来。

| 问题 | 会发生什么 | hyb 做什么 |
| :--- | :--- | :--- |
| 没有预测就把工作交出去 | 不管返回什么都显得没问题 | `p:` 在智能体开始之前原样保存你的预测 |
| 智能体说“完成了” | 你不知道它运行了什么、打开了什么、假设了什么 | hyb 要求一份回执：结论、你能打开的证据、它替你定下的事、它没有检查的内容 |

## 快速开始

hyb 靠你写在消息最上面的几行短文字工作：

- **`p:`** 预测（**p**rediction）。智能体开始之前：你预计的结果，写成能被结果判定对错的样子
- **`o:`** （可选）否则（**o**therwise）。预测落空时你打算怎么做
- **`u:`** 未检查（**u**nchecked）。读完结果之后：接受这个结果时你承认的一个局限，用你自己的话（为这项工作收尾）

另外三种（`m:`、`s:`、`c:`）见[你自己写的行](#你自己写的行)。

**1. 安装。** 在 Claude Code 中（Codex 或 Antigravity 见[其他智能体](#其他智能体)）：

```text
/plugin marketplace add bjkim95/harness-your-brain
/plugin install hyb@harness-your-brain
```

重启 Claude Code，打开你的项目，在对话框中输入：

```text
hyb init --lang zh
```

加上 `--lang zh`，hyb 的提示就会用中文显示。以后用别的语言再运行一次即可切换。

**2. 交出工作之前，先写下你的预测。** 假设你的模型 v2 的分数比 v1 高得可疑：

```text
p: 超过 5% 的 val user_id 也出现在 train 中，去掉它们后 val 准确率至少下降 0.05
o: 如果重叠不到 5%，就改为比较 v1 和 v2 的预处理差异
统计 data/v2/ 中同时出现在 train 里的 val user_id 数量，并去掉这些 ID 后重新计算 val 准确率
```

回复上方会出现 `hyb: 已保存预测, 否则 → unit 261201-aa72 "统计 data/v2/ 中同时出现在 train 里的 val user_id…"`。智能体会被要求以回执形式回答，例如：

```text
结论：9,870 个 val user_id 中有 1,284 个（13%）也出现在 train 中；去掉它们后 val 准确率为 0.79（不去掉为 0.91）
证据：
- [path] analysis/overlap.csv（亲自执行）
- [path] data/v2/val.parquet、data/v2/train.parquet（亲自执行）
- 命令：python check_overlap.py --split v2（亲自执行）
替你做的决定：只匹配完全相同的 user_id；保留了 ID 缺失的 val 行
未检查：同一个人使用两个 ID 的情况；v1 是否也有同样的重叠
hyb unit 261201-aa72
```

结论只陈述结果。拿它和你的预测对照，是你自己的事。

**3. 读完结果后用 `u:` 收尾**：用你自己的话写下接受这个结果时你承认的一个局限。可以来自智能体的“未检查”列表，也可以不是；重要的是你带着哪个局限往下走。回执到达后，hyb 会给出要写的那一行（`u: #aa72 …`）：

```text
u: 0.79 也只是 val 划分一次得到的值，换一种划分是否一样还不知道
```

在对话框中输入 `hyb report` 查看已记录的内容，`hyb help` 查看所有行，`hyb tutorial <你的研究主题>` 会用一个接近你主题的示例任务演示怎么写这些行。不用自己的数据练习的话，用 `hyb tutorial --sandbox` 建一个练习文件夹。

需要 PATH 中有 `python3`（已在 3.10 上测试），不需要其他包。

### 更多示例

机器学习评估：

```text
p: 阈值 0.3 时的 validation recall 比 0.5 时至少高 5 个百分点
o: 如果提升更小，就报告两个阈值下的 confusion matrix
用保存好的 validation 分数和标签计算两个阈值下的 recall
```

文献核对：

```text
p: Smith et al. (2024) 的 Table 2 是没有做 prompt tuning 的 zero-shot 结果
o: 如果 prompt 是在 dev set 上调过的，就把它从我们的 baseline 表里去掉
在 papers/smith2024.pdf 中核对 Table 2 的评估方式
```

## 你自己写的行

写在消息的最上面，每行一个。

| 短形式 | 长形式 | 何时写 |
| :--- | :--- | :--- |
| `p:` | `预测：` | 交出工作之前：你预计的结果，写成能被结果判定对错的样子 |
| `o:` | `否则：` | （可选）交出之前：预测落空时你打算怎么做 |
| `m:` | `我的理解：` | 接受重要提议之前：用你自己的话复述这个提议 |
| `u:` | `未检查：` | 读完结果之后：接受这个结果时你承认的一个局限，用你自己的话。写下它就为这项工作收尾 |
| `s:` | `跳过：` | 不写预测就交出工作时：说明原因。写下即收尾，之后在 `hyb revisit` 中回看 |
| `c:` | `反驳：` | 请智能体给出你的 `p:`/`o:` 的反面论证。这是请求，不会作为你的行保存 |

- `p:` 和 `s:` 会开启一个 unit（交出的一项工作）。`o:`、`m:` 附加到等待 u: 的工作上。不带 `#id` 的 `u:` 只有在这个窗口里等待的工作只有一项、且正是这个窗口最后开启的那项时才会附加上去；否则不保存，并给出可以选择的行（`u: #id …`）。冒号后写 `#id` 可以明确指定 unit，例如 `u: #a3f2 …`。14 天没有 `u:` 的工作会转到 `hyb revisit`。
- 冒号可以用半角 `:` 或全角 `：`。长形式也可以用英文、韩文、日文（`Prediction:`、`예측:`、`予測：` 等），输入 `hyb help --lang en|ko|ja` 查看。繁体写法（`預測：` 等）也能识别。
- `c: p` 或 `c: o` 只针对那一行，`c: <角度>` 则从这个角度提出反驳。反驳之后即使改写了行，最初写的那一行也会作为原文保留。
- `u:` 和新的 `p:` 可以写在同一条消息里：`u:` 为你刚读完的工作收尾，`p:` 开启下一项。
- 不是每条消息都要写行。简单的修改或提问什么都不用写。交出结果需要你来判断的工作时写 `p:`，有意跳过时写 `s:`。
- 只读取消息最上面的行。如果消息必须以 `p: 0.05 以下`（p 值，不是预测）这样的内容开头，请在前面加一个词，或在 `.hyb/config.json` 中设置 `"short_aliases": false` 关闭短形式、改用长形式。保存的行会显示在回复上方，误记很容易发现；在对话框中输入 `hyb undo` 可以撤回那条消息的行。

## hyb 做什么

- **保存你的行**：带上时间戳，按 unit 分组，存放在项目内的 `.hyb/` 中。
- **挡住不是你写的行**：从其他会话或智能体转来的消息不会作为你的行保存。在 Claude Code 中，每轮结束后 hyb 还会读取 transcript，核对每一行的来源。
- **在智能体的上下文中加入简短指示**：
  - 按固定的回执格式报告（结论；每条证据标注 `[path]`、`[cell]`、`[cite]`、`[run]`、`[remote]` 或 `[step]` 类型和来源；替你做的决定；未检查），不说你的预测是否正确
  - 对你的 `p:`/`o:` 只指出事实性问题
  - 不要先给出它自己的预测
  - 不要把你的预测行转交给其他智能体
  - 预测还没关闭时，之后几轮也使用这个格式（直到出现回执，最多三轮）
- **记录回执**：当回复以 `hyb unit <id>` 结尾时，hyb 保存这条回复的原文，并检查其中提到的每个路径在那一刻是否存在。其他机器上的文件（`[remote]`、`host:/路径`）不检查。这只是记录。`hyb report` 会列出当时不存在的路径，供你自己打开确认。回执到达后，hyb 会给出接着要写的那一行（`u: #id …`；Claude Code 和 Codex）。
- **帮你把结果带出去（`hyb promote`）**：在把数字或论断写进论文、报告或幻灯片之前，hyb 列出结论、来源和记录下的每个局限（回执的未检查项和你的 `u:`），并给出预先填好的一行让你逐个决定：在正文中明记、写明原因后省略、或保留。只有每个局限都决定后，智能体才会写出可以粘贴的文字，写明你选择明记的局限，并在文字下方另列省略的局限。没有回执的工作，智能体会先回到来源重新核对结果；绝不会把你的 `p:` 当作结果。起点那一行会显示在 `hyb report` 中。
- **把搁置的事情找回来（`hyb revisit`）**：跳过的工作、14 天没有 `u:` 的工作、发出时省略的局限，每次显示三项，每项都附上回答用的那一行（`u: #id …`）和不再显示的那一行。再次运行会显示接下来的几项，已回答的项目会消失。事后写的 `u:`、`m:` 会被标记；`p:` 不能在结果之后再写。
- **在需要你判断的工作之前询问**（默认的 `nudge` 模式）：当一条没有 `p:` 的消息把实验、分析、比较、来源核对或证明交给智能体时，它会先用一行以 `hyb:` 开头的话问一次，并给出可以照抄的格式（`p: (预期)`，跳过则 `s: (原因)`），不需要记任何东西。也可以让它直接继续。它不会替你提议预测；简单修改和提问会直接处理。`hyb mode quiet` 可以关闭，询问次数会显示在 `hyb report` 中。
- **`hyb mode strict`：你给自己定的约定**。仅仅一句“继续”不再足够；运行实验或分析的命令（Python 脚本、`sbatch`、`srun`、shell 脚本、notebook 运行等）只在你写下 `p:` 或 `s:` 的那条消息和下一条消息（智能体反问你一次时）中运行，之后的新请求需要再写一行。读取、编辑和测试不会被拦。智能体无法放宽它：只有你自己输入的 `hyb` 命令才能改变模式。已在 Claude Code、Codex 和 Antigravity 中测试。写下那一行很久之后才运行的后台工作（如 subagent）的命令也可能被拦。拦哪些命令由 `.hyb/config.json` 中的 `strict_commands`（正则表达式列表）决定。
- **每个会话每天提示一次**，在当天第一条消息上：有等待 u: 的工作就提示它和要写的那一行（`u: #id …`），没有的话提示你最后一次写行是几天前（3 天起）。`hyb off` 在这个项目中关闭 hyb，`hyb on` 按原来的模式重新开启。

局限：其他程序代你在终端里输入的文字（例如终端复用器发送的按键）和你亲手输入的看起来完全一样，hyb 无法区分。

hyb **不会**：

- 阻止你的提示；不在 `strict` 模式时也不会阻止智能体。所有 hook 都以 0 退出；出了问题时，hyb 会告诉你并让开。
- 替你写行，或给你的行打分。
- 向任何地方发送任何东西。hyb 不进行网络调用。`hyb update` 只是运行 Claude Code 自己的插件更新命令。

## 命令

在任何智能体的对话框中，把命令作为整条消息输入，hyb 会运行它并显示结果，智能体只回一行。在终端中，请克隆本仓库并运行 `bin/hyb`，例如 `python3 -I ~/harness-your-brain/bin/hyb report`。

| 在智能体对话框中 | 在终端中 | 作用 |
| :--- | :--- | :--- |
| `hyb init [--lang zh]` | 相同 | 在这个项目中开始使用。会创建 `.hyb/`，它会在 git 中自动忽略自己 |
| `hyb report` | `hyb report [--days N] [--detail]` | 待处理的事，以及你的行与智能体结论并排显示。`--detail` 显示按来源的计数 |
| `hyb help` | `hyb help` | 所有行一览 |
| `hyb tutorial [主题]` | `hyb tutorial [名称] [--sandbox]` | 示例行；在对话框中会围绕你的主题演示 |
| `hyb challenge [p\|o\|角度]` | `hyb challenge` | 与 `c:` 相同 |
| `hyb show [id]` | `hyb show [id] [--full]` | 完整查看一项工作：你的行及其来源、智能体的回执 |
| `hyb promote [id]` | 相同 | 把结果写进论文或幻灯片之前逐个决定局限，之后由智能体写出可粘贴的文字 |
| `hyb revisit` | 相同 | 一次看几项搁置的事情，每项附上回答用的一行 |
| `hyb mode [quiet\|nudge\|strict]` | 相同 | quiet：不询问 · nudge（默认）：在需要判断的工作之前询问 · strict：在你写下一行之前，实验命令也要等待 |
| `hyb off ["原因"]`、`hyb on` | 相同 | 在这个项目中关闭 hyb，并按原来的模式重新开启 |
| `hyb undo` | 相同 | 撤回上一条消息保存的行（对话框：这个窗口；终端：项目里最后一次保存） |
| `hyb version` | `hyb version`、`hyb --version` | 正在运行的 hyb 版本 |
| | `hyb update` | 更新 Claude Code 插件，之后重启会话 |
| | `hyb p\|o\|m\|u\|s "…"` | 不经过 hook 记录一行 |
| | `hyb install codex\|gemini\|antigravity` | 把 hook 加入其他智能体的配置文件（不加 `--write` 时只预览） |

只是以 `hyb` 开头的消息（比如关于 hyb 的提问）会照常发给智能体。会改变设置的命令（`hyb off`、`hyb mode` 等）如果以问号结尾，也不会执行，而是作为提问交给智能体。命令名正确但后面写错时（`hyb mode strcit`），会显示用法。在 Claude Code 中，`/hyb:init`、`/hyb:report`、`/hyb:show`、`/hyb:promote`、`/hyb:revisit`、`/hyb:mode`、`/hyb:off`、`/hyb:on`、`/hyb:undo`、`/hyb:help`、`/hyb:tutorial`、`/hyb:challenge`、`/hyb:update` 也可以用。

## 其他智能体

| | Claude Code | Codex CLI | Antigravity CLI |
| :--- | :--- | :--- | :--- |
| 安装 | 插件（见上文） | `codex plugin marketplace add bjkim95/harness-your-brain`，然后 `codex plugin add hyb@harness-your-brain`。第一次启动时要在 "Hooks need review" 中信任 hyb 的 hook，否则不会运行 | `agy plugin install <本仓库路径>` |
| 保存行、对话框命令、提醒 | 可用 | 可用。hyb 的提示显示为 `↳ Hook · hyb: …` | 可用。没有直接显示给你的通道，由智能体在回复第一行代为转达 |
| 记录回执 | 可用 | 可用。回执之后的提示也显示为 `↳ Hook · hyb: …` | 可用（回复结束时从对话记录文件读取） |
| strict 拦截命令 | 可用 | 可用 | 可用 |
| 核对行的来源 | 可用 | 不可用（标记为不提供来源信息的宿主） | 不可用（同左） |
| 测试过的版本 | 2.1 | 0.170 | 1.5.21 |
| 更新 | `/hyb:update` | `codex plugin marketplace upgrade harness-your-brain`，然后 `codex plugin add hyb@harness-your-brain`，再重新信任 hyb 的 hook（每次更新都需要） | pull 本仓库后重新运行 `agy plugin install` |

每个智能体只用一种安装方式。Gemini CLI（已被 Antigravity CLI 取代）可以用 `hyb install gemini --write` 加入 hook，但没有测试过。

## 你的数据

所有内容都留在项目中的 `.hyb/` 里：

- 你的配置
- 你的行，按 unit 保存（JSON 和 Markdown）
- 事件日志
- 带有回执的智能体回复原文
- 少量状态文件

这个文件夹自带 `.gitignore`（`*`），所以不会被提交。删除这个文件夹即可清除全部内容。

## 状态

早期版本（v0.0.x）。已包含：

- 保存你的行并核对来源
- 反驳和事实性指出
- `hyb promote` 和 `hyb revisit`
- 对话框中的命令
- 需要判断的工作之前的询问（`quiet`、`nudge`、`strict`）和每日提示
- 回执记录
- 撤回误存的行（`hyb undo`）

当回执指向不存在的东西时阻止智能体的检查，目前有意还没有做。hyb 先记录回执，只有当实际遗漏表明有必要时才会加入这项检查。

## 致谢

这个想法来自 Addy Osmani 的 [*Critical thinking when agents do the work*](https://x.com/addyosmani/article/2117512471930167377)。hyb 是独立项目，与作者没有关联。

## 许可证

[MIT](LICENSE)
