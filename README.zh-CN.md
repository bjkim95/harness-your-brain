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
  <a href="#快速开始">快速开始</a> ·
  <a href="#为什么">为什么</a> ·
  <a href="#你自己写的行">你自己写的行</a> ·
  <a href="#hyb-做什么">hyb 做什么</a> ·
  <a href="#命令">命令</a> ·
  <a href="#其他智能体">其他智能体</a> ·
  <a href="#你的数据">你的数据</a>
</p>

---

## 快速开始

在 Claude Code 中：

```text
/plugin marketplace add bjkim95/harness-your-brain
/plugin install hyb@harness-your-brain
```

重启 Claude Code，打开你的项目，然后运行：

```text
/hyb:init
```

之后，交代任务时先写下你的预测：

```text
p: 把学习率调低后 2k 步内收敛
o: 到 3k 步还没收敛就退回原来的调度
把学习率调低后跑一下
```

回复上方会出现类似 `hyb: 已保存预测, 否则 → unit 261201-33e2 "把学习率调低后跑一下"` 的一行。读完结果后，用一件这次检查没有覆盖的事来关闭这个 unit：

```text
u: 只看了 seed 0，其他 seed 没跑
```

`/hyb:report` 显示已记录的内容，`/hyb:help` 列出所有行。`/hyb:tutorial <你的研究主题>` 会用一个接近你主题的示例任务演示怎么写这些行（教程目前只有英文和韩文）。

需要 PATH 中有 `python3`（已在 3.10 上测试），不需要其他包。

## 为什么

这个想法来自 Addy Osmani 的文章 [*Critical thinking when agents do the work*](https://x.com/addyosmani/article/2117512471930167377)。智能体干活时，结果通常看起来都挺合理，你很容易在自己从未形成预期的情况下就接受它。这样一来，你就无法分辨结果是否出乎意料、自己是否学到了什么，以及哪些东西从来没被检查过。

hyb 不替你思考。它只在两个关键时刻请你用自己的话写一行，然后把它保存下来。

| 问题 | 会发生什么 | hyb 做什么 |
| :--- | :--- | :--- |
| 没有预测就把工作交出去 | 不管返回什么都显得没问题 | `p:` 在智能体开始之前原样保存你的预测 |
| 智能体说“完成了” | 你不知道它运行了什么、打开了什么、假设了什么 | hyb 要求一份回执：结论、你能打开的证据、它替你做的决定、它没有检查的内容 |
| 别的智能体替你写了 `p:` | 你的记录里混进了不是你写的行 | 从其他会话或智能体转来的消息不会作为你的行保存；在 Claude Code 中，每轮结束后还会核对每一行的来源 |
| 不知不觉不用了 | 没人察觉 | 连续 14 天没有写行时，hyb 会在每个会话中问一次是不是有意停下 |

## 你自己写的行

写在消息的最上面，每行一个。

| 短形式 | 长形式 | 何时写 |
| :--- | :--- | :--- |
| `p:` | `预测：` | 交出工作之前：你预计会发生什么 |
| `o:` | `否则：` | （可选）交出之前：预测落空时你打算怎么做 |
| `i:` | `我的理解：` | 接受重要提议之前：用你自己的话复述这个提议 |
| `u:` | `未检查：` | 读完结果之后：这次检查没有覆盖的一件事。写下它会关闭 unit |
| `s:` | `跳过：` | 不写行就继续时：说明原因 |
| `c:` | `反驳：` | 请智能体给出你的 `p:`/`o:` 的反面论证。这是请求，不会作为你的行保存 |

- `p:` 和 `s:` 会开启一个 unit，`o:`、`i:`、`u:` 附加到已开启的 unit 上。冒号后写 `#id` 可以明确指定 unit，例如 `u: #a3f2 …`。开启的 unit 14 天后过期。
- 冒号可以用半角 `:` 或全角 `：`。长形式也可以用英文、韩文、日文（`Prediction:`、`예측:`、`予測：` 等），用 `hyb help --lang en|ko|ja` 查看。繁体写法（`預測：` 等）也能识别。
- `c: p` 或 `c: o` 只针对那一行，`c: <角度>` 则从这个角度提出反驳。反驳之后即使改写了行，最初写的那一行也会作为原文保留。

## hyb 做什么

- **保存你的行**：带上时间戳，按 unit 分组，存放在项目内的 `.hyb/` 中。
- **核对一行的来源**：每轮结束时读取 Claude Code 的 transcript，区分你亲手输入的行和其他会话或子智能体转来的行。
- **在智能体的上下文中加入简短指示**：
  - 以回执形式报告（结论；每条证据标注 `[path]`、`[cell]`、`[cite]`、`[run]`、`[remote]` 或 `[step]` 类型；替你做的决定；没有检查的内容）
  - 对你的 `p:`/`o:` 只指出事实性问题
  - 不要先给出它自己的预测
  - 不要把你的预测行转交给其他智能体
- **记录回执**：当回复以 `hyb unit <id>` 结尾时，hyb 保存这条回复的原文，并检查其中提到的每个路径在那一刻是否存在。这只是记录。`hyb report` 会列出当时不存在的路径，供你自己打开确认。
- **在空闲期之后询问**：连续 14 天没有写行时，每个会话问一次。可以用 `hyb idle stop "原因"`（在这个项目中暂停 hyb；`hyb resume` 恢复）或 `hyb idle slipped "原因"` 回答，或者直接再写一个 `p:`。

局限：其他程序代你在终端里输入的文字（例如终端复用器发送的按键）和你亲手输入的看起来完全一样，hyb 无法区分。

hyb **不会**：

- 阻止你的提示或智能体。所有 hook 都以 0 退出；出了问题时，hyb 会告诉你并让开。
- 替你写行，或给你的行打分。
- 向任何地方发送任何东西。hyb 不进行网络调用。`hyb update` 只是运行 Claude Code 自己的插件更新命令。

## 命令

| 在 Claude Code 中 | 在终端中 | 作用 |
| :--- | :--- | :--- |
| `/hyb:init` | `hyb init` | 在这个项目中开始使用。会创建 `.hyb/`，它会在 git 中自动忽略自己 |
| `/hyb:report` | `hyb report [--days N]` | 已记录的内容 |
| `/hyb:help` | `hyb help` | 所有行一览 |
| `/hyb:tutorial [主题]` | `hyb tutorial [名称] [--sandbox]` | 用示例任务演示写行 |
| `/hyb:challenge [p\|o\|角度]` | `hyb challenge` | 与 `c:` 相同 |
| `/hyb:update` | `hyb update` | 更新 Claude Code 插件，之后重启会话 |
| | `hyb idle stop\|slipped "原因"`、`hyb resume` | 回答空闲期的询问 |
| | `hyb p\|o\|i\|u\|s "…"` | 不经过 hook 记录一行 |
| | `hyb install codex\|gemini\|antigravity` | 把 hook 加入其他智能体的配置文件（不加 `--write` 时只预览） |

在终端中，`hyb` 指本仓库的 `bin/hyb`（`python3 -I bin/hyb …`），不会自动加入 PATH。

## 其他智能体

| 智能体 | 安装 | 状态 |
| :--- | :--- | :--- |
| Claude Code | 插件（见上文） | 已测试 |
| Codex CLI | `codex plugin marketplace add bjkim95/harness-your-brain`，然后 `codex plugin add hyb@harness-your-brain` | 已测试（Codex CLI 0.170）。hyb 的提示显示为 `↳ Hook · hyb: …` |
| Antigravity | `agy plugin install <本仓库路径>` | 已测试（Antigravity CLI 1.5.20）。Antigravity 没有向你显示消息的通道，hyb 的提示只会传给模型 |
| Gemini CLI | `hyb install gemini --write` | 尚未测试 |

每个智能体只用一种安装方式。核对行的来源和记录回执只在 Claude Code 中可用；在其他地方，行会被标记为来自不提供来源信息的宿主。`/hyb:…` 命令也只存在于 Claude Code 中。在其他智能体上，请克隆本仓库，在你的项目中运行终端命令，例如 `python3 -I ~/harness-your-brain/bin/hyb init`。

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
- 空闲期询问
- 回执记录

当回执指向不存在的东西时阻止智能体的检查，目前有意还没有做。hyb 先记录回执，只有当实际遗漏表明有必要时才会加入这项检查。`promote:` 和 `revisit:` 在计划中。

## 致谢

这个想法来自 Addy Osmani 的 [*Critical thinking when agents do the work*](https://x.com/addyosmani/article/2117512471930167377)。hyb 是独立项目，与作者没有关联。

## 许可证

[MIT](LICENSE)
