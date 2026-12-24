# Lab Figure · 科研绘图助手

让助手“只挪一下图例”，结果整张图都变了？电脑上看得很清楚，缩进论文就看不清字？我把自己在实验室改论文图时反复遇到的问题整理成了 Lab Figure。这里收录了我在选图、排版、局部改图和交付前检查时会用到的规则。

## 不装也能试

能读取 GitHub 的助手可以临时参考规则。复制下面这句就能试，无需上传自己的图。

```text
请读取 https://github.com/Spark-xY6/lab-figure 里的 skills/lab-figure/SKILL.md 和相关参考文件，只在本次对话用，不安装。假设一幅图宽 120 mm，字号 10 pt，缩到论文里只剩 72 mm 宽。字会变多大？怎样改才能看得清？先给建议，不改文件。
```

**示意例子，非真实结果。** 这时字只剩 6 pt。可以先按最终宽度重排，缩短重复标签，把位置还给数据和文字。若助手访问不了链接，把技能文件夹放到本地工作区，指定它读取其中的 `SKILL.md` 即可。

## 想常用，发一句话给支持技能的助手

```text
请帮我安装 https://github.com/Spark-xY6/lab-figure 里的 lab-figure，按首页的安装说明操作。有同名版本先别覆盖。
```

安装后新开会话，输入 `$lab-figure`，接着说你想解决的问题。多台机器各装一次即可。已安装的同学可让助手先对比差异，保留本地修改后更新原来的技能。

## 怎么减少改一处、乱一片

我改完一批图，通常会把成图和底稿放在一起看两件事。该改的是否都改到了？已经定好的内容还在吗？比如你手调过一张组图，现在只想移动图例和修改一个轴题。助手应以你的手调稿为底，连续做完这两处，交付前集中对照一次。同一幅小图里的其他文字、点、颜色和手工标记都要保留。已有可复用的证据就跳过重复检查。发现越界时只追查受影响部分。

这是给助手的工作方法，不能保证每次零误改。日常使用无需额外安装。遇到难定位的变化，可选用[只读对照工具](skills/lab-figure/references/revision.md)检查指定的 SVG 属性或同尺寸 PNG 预览的框外差异。工具不会自动运行、改写文件或联网，也不能替你判断图中科学含义。

<details>
<summary>给安装助手的路径和备用方法</summary>

- 仅当用户要求安装时，用 `$skill-installer` 安装 [skills/lab-figure](https://github.com/Spark-xY6/lab-figure/tree/main/skills/lab-figure)。有 Git 时优先用 `--method git`。遇到同名技能，先检查差异，保留本地修改。
- 无法自动安装时，可[下载仓库 ZIP](https://github.com/Spark-xY6/lab-figure/archive/refs/heads/main.zip)，解压后取出 [skills/lab-figure](skills/lab-figure/) 整个文件夹。若拿到的是单独的技能包，解压后直接使用其中的 `lab-figure` 文件夹。
- 把该文件夹放进客户端的技能目录。确认层级是 `lab-figure/SKILL.md`，同级保留 `references`、`agents` 和 `LICENSE`。临时使用时可只读本地文件，无需安装环境、运行脚本或提供账号凭据。

</details>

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
