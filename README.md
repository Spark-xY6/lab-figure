# Lab Figure · 科研绘图助手

用一句话说清要比较什么，再让图把这件事画明白。Lab Figure 是一个独立的中文 Agent Skill，适合论文单图、组图、图形摘要和图注，也能帮你找出换机器后字体或版式出错的原因。

> **可以先这样试。** `$lab-figure 这两组各有 6 个点，只有组别和数值两列，能画配对连线吗？先讲理由，不要画图。`
>
> 一个合适的回答会先核对两组是否来自同一批对象。只有点数相同，还不能确定谁和谁是一对。

## 安装

**用 Codex** 时，在你准备使用它的机器上，把下面这一句发给 Codex。

```text
请用 $skill-installer 从 https://github.com/Spark-xY6/lab-figure/tree/main/skills/lab-figure 安装 lab-figure。如果已经有同名技能，先检查差异，保留我的本地修改。
```

**手动安装** 可[下载 ZIP](https://github.com/Spark-xY6/lab-figure/archive/refs/heads/main.zip)，解压后把 [skills/lab-figure](skills/lab-figure/) 整个文件夹放进客户端的技能目录。确认目录层级是 `lab-figure/SKILL.md`，同级保留 `references`、`agents` 和 `LICENSE`。刷新技能列表或新开会话，输入 `$lab-figure` 试用。

技能本身只有文字和界面说明。审图、选图和讨论方案可以直接开始。实际作图使用你已有的绘图工具。多台电脑或服务器各自在自己的工具环境里使用同一份规则，无需共享账号、字体文件或私人设置。

## 常用问法

| 场景 | 可以直接发给助手 |
| --- | --- |
| 设计新图 | `$lab-figure 我有不同条件下的效应量和区间，想让读者比较方向和幅度。先看数据定义和可比的原始论文面板，再给我一个组图方案。` |
| 只审不改 | `$lab-figure 假设第一次看这张图，哪一处最容易误读？告诉我位置和理由，先别改文件。` |
| 局部修改 | `$lab-figure 只缩小 b 的纵轴标题和刻度之间的空白。用原作图源，保持数据、配色和其他面板不变，另存副本。` |
| 跨机导出 | `$lab-figure 服务器画图，桌面端用 Illustrator 改字。请检查这份 SVG 的整行标签，列出还要在哪一步实际试改。` |
| 核对图注 | `$lab-figure 对照最终组图和已有统计说明，核对样本单位、误差线与比较对象，缺的信息单独列出。` |

## 想一起改进

发现问题可以[提一个 Issue](https://github.com/Spark-xY6/lab-figure/issues/new?template=feedback.md)，说清你问了什么、哪里答得不合适、怎样回答更有用。想直接改规则，可以 Fork 仓库，在新分支修改对应章节，再提交 Pull Request。一个改动配一个能复现问题的虚构例子，再给一个不该套用这条规则的情形。

**仓库、讨论和贡献都公开。** 请只用自行构造的示例。不要粘贴未发表图表、截图、实验数据、项目名、真实路径、日志或配置。即使删除帖子或文件，别人也可能已经保存了副本。

| 想改的部分 | 对应文件 |
| --- | --- |
| 触发范围和任务分流 | [技能入口](skills/lab-figure/SKILL.md) |
| 选图、文献参考和多面板逻辑 | [证据与图形](skills/lab-figure/references/evidence.md) |
| 留白、字号、颜色和坐标 | [版式](skills/lab-figure/references/layout.md) |
| 限定修改、复现和前后对照 | [局部改图](skills/lab-figure/references/revision.md) |
| 机器差异、交接和可编辑性 | [跨机器工作](skills/lab-figure/references/environments.md) · [矢量导出](skills/lab-figure/references/export.md) |
| 图注、图像和交付检查 | [图注与交付](skills/lab-figure/references/captions.md) |

## 来源和许可

沿用 [Apache License 2.0](LICENSE)。本项目参考了 [Yuan1z0825/nature-skills 的科研绘图部分](https://github.com/Yuan1z0825/nature-skills/tree/2375e0abdf42158ef149256f2c64b1f759a0d274)，结合多种绘图环境的使用经验，重新编写了中文规则、故障排查和示例。没有打包上游示例图库、作图脚本或第三方字体。
