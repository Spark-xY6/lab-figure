# Lab Figure · 从数据探索到论文发表的科研绘图技能

**Lab Figure 面向高水平学术期刊的发表需求，尤其适合生命科学研究。** 你可以带着一个还没有答案的问题和一张数据表开始。它帮助智能助手把原始观测、独立生物学重复和关键对照画清楚，再把有证据支持的发现组织成论文主图、补图和可继续编辑的矢量母版。

[安装](#安装) · [可以直接复制的问法](#常用问法) · [Illustrator 验收方法](skills/lab-figure/references/illustrator.md) · [项目来源](#来源和许可)

## 平均荧光强度都翻倍，细胞的变化一样吗？

只看均值，两种处理的结果完全一样。把每个细胞画出来，就会发现接下来要追问的问题很不一样。

![对照组均值为 2，处理 A 和 B 均值均为 4。A 的五个细胞集中在 3 至 5，B 有四个细胞在 1 至 3，另一个为 12。](docs/cell-fluorescence.svg)

**示意例子，非真实结果。** 每行 5 个细胞，每个点代表一个细胞。横轴是单细胞荧光强度（任意单位），同一读数的点上下错开，右侧是算术均值。三行没有逐个细胞的配对关系。

- **处理 A** 的读数集中在 3–5。对照组集中在 1–3。值得看的是，这种整体偏移在不同供者中是否一致。
- **处理 B** 有 4 个读数仍在 1–3，另一个达到 12，拉高了均值。值得回看这个细胞的原始图像和分割边界，再看其他独立样本中有没有类似的高值。保留这个点，先不把它解释为新的细胞亚群。

两个处理组的均值都是 4，**“多数细胞更亮”和“少数高值拉高均值”却是两个不同的研究问题。** 同一供者的 5 个细胞也不能算作 5 位独立供者。探索阶段先弄清数据能回答什么，再决定论文图里该放哪些证据。

### 从第一张探索图到整篇论文

| 研究进展 | 这时怎样画更有用 |
| --- | --- |
| 刚拿到显微定量结果 | 先按供者或独立实验展示细胞分布，保留低值、极端值和方向相反的重复。探索单图按内容定尺寸，无需先排 A4 |
| 想知道效应是否普遍 | 有配对设计时连接同一供者的两次测量，另看每位供者的差值。多组织或多批次结果分开展示，避免总体均值遮住局部反转 |
| 准备主图和补图 | 让代表性图像、同批样本的定量和跨重复汇总能够相互对应。标清比例尺、组别、观察单位和独立重复数，图注说明如何读图 |
| 合作改图、投稿和返修 | 逐图核验矢量图层、完整文本框和最终落位。主图成型后沿用确认过的母版，只改指定对象 |

这张示意图借鉴了 [Weissgerber 等人在 PLOS Biology 图 1 中展示原始分布的思路](https://doi.org/10.1371/journal.pbio.1002128.g001)。这里使用自行构造的荧光读数。

## 只改一个轴题，能查出旁边的点也动了吗？

> “只把 b 图的横轴标题往右挪一点。其他地方别动。”

如果交来的是一张嵌在 PDF 里的位图，连轴题都选不中。如果重跑整套脚本，合作者昨晚手调的箭头、图例和间距又可能全部丢失。

![双分图测试样图，右图横轴为每秒速率，图中有两枚橙色圆点](skills/lab-figure/assets/vector-panels.svg)

**示意例子，非真实结果。** 看右图的 `Rate (s⁻¹)` 和右侧橙点。我们用这份[公开 SVG](skills/lab-figure/assets/vector-panels.svg) 做了两次测试，都只允许把轴题向右移 6 个 SVG 坐标单位。

| 测试副本实际改了哪里 | [前后对照工具](skills/lab-figure/scripts/figure_delta.py)查到了什么 |
| --- | --- |
| 只有轴题的横坐标从 196 变成 202 | 只有指定变化，额外差异为 0 |
| 同样移动轴题，同时把右侧橙点向下挪了 1 个单位 | 找到 1 处额外变化，圆点的纵坐标 `cy` 从 56 变成 57 |

如果把整个 b 图都排除在检查之外，这个点就漏掉了。**授权改一个对象的一个属性，同一分图里的其余内容仍受保护。** 这次测试核对的是 SVG 结构。原生文件、最终视觉效果和数据含义需要各自的证据。

<details>
<summary>用公开样图复现这次检查</summary>

复制上面的 SVG，在文本编辑器里只把 `id="y"` 的 `x` 从 196 改成 202，另存为 `target-only.svg`。再复制一份，把 `cx="261"` 的圆点的 `cy` 从 56 改成 57，另存为 `also-point.svg`。保留其余内容不变。在仓库根目录用现有 Python 环境分别运行下列只读检查。这里以 Conda 的 base 环境为例。

```text
conda run -n base python skills/lab-figure/scripts/figure_delta.py skills/lab-figure/assets/vector-panels.svg target-only.svg --change y x 196 202
conda run -n base python skills/lab-figure/scripts/figure_delta.py skills/lab-figure/assets/vector-panels.svg also-point.svg --change y x 196 202
```

第一份应得到 `specified_fields_only`，第二份应得到 `review_tree` 并提示 `cy`。该模式适合目标有稳定 ID、结构可比的 SVG。重导出打乱对象顺序时，可另用同一条件渲染的预览检查指定小区域之外有无变化。详见[局部改图](skills/lab-figure/references/revision.md)。

</details>

## 全矢量、文字可编辑、能交给别人接着改，分别怎么验？

以 [Nature 的主图制作指南](https://research-figure-guide.nature.com/figures/building-and-exporting-figure-panels/) 为例，交付时需要保留可编辑图层。实际投稿前，请核对目标期刊及相应稿件阶段的要求。

| 投稿前碰到的事 | 交付前需要确认 |
| --- | --- |
| 放大 PDF 字很清楚，几千个散点却只能一起选中 | 逐层检查点、线、误差区间、坐标和插图。整组矢量可以继续拆查，嵌入位图要定位到具体分图。统计图以全矢量为目标，显微照片保留原始像素并标明混合内容 |
| 在 Adobe Illustrator 里，`log₂(RPKM)` 要分三次才能改完 | 一条逻辑标签放在同一个文本框，只有 2 下移。逐框替换整串、试改上下标，另测插入字符后右半行能否自然跟随。转曲的字仍是矢量轮廓，却无法直接改写 |
| 移动一个分图，轴题留在原地，邻图的点却被带走了 | 新整图按分图编组，组内分开数据、坐标、文字和统计标记。在副本试移、复位，再检查相邻分图和组内单个对象 |
| 在编辑器里改得动，合作者重新打开又拆字了 | 对声明可编辑的 AI、PDF 和 SVG 分别试改、按原格式另存、关闭、重开。明确哪份可手改、哪份仅供显示、哪些尚未验证 |
| 独立图很清楚，Word 导出的稿件里局部发糊 | 对照[最终含图页](skills/lab-figure/references/captions.md#在-word-里还要查最后一次导出)，追查透明叠加、裁切或粘贴引起的局部栅格化。保留母版，在获准的显示副本上修复 |

**做过哪些实测？** 在 Illustrator 30.1.0 中，针对上面的[双分图](skills/lab-figure/assets/vector-panels.svg)和另一份[排印样图](skills/lab-figure/assets/whole-label.svg)，分别检查了 AI、保留编辑能力的 PDF 和 Illustrator 专用 SVG。每种格式重开后，两份样图分别保留了 **5/5、14/14 个文本框**的等长试改，并检查了 **2/2、8/8 段上下标**。双分图还试移了两个分图。

这是两份公开测试样图的结果。普通 SVG 直接导入、增删字符后的重排和论文最终落位需另验。图元只做了抽测。没有相应编辑器时，助手会标明哪些检查仍待完成。

## 图有很重的“AI 味”，先遮住标题看看

同一批样本处理前后各测一次。两根柱子上方写着“总体上升”，读者仍不知道有多少样本下降。按真实样本编号把前后两点连起来，向上、向下和变化最大的那几条线就直接可见。此时，图内只需留下条件、单位和必要标记。整图的核心发现写进图注标题。

- **少靠文字和框线。** 用共同基线、位置、对齐和留白组织比较。删去复述结论的大标题、说明段、底色条和套框，保留有读数作用的零线、配对线、比例尺和误差区间。
- **同一个对象，整版用同一种颜色。** a 图蓝色代表对照、橙色代表处理，b 图只有处理时仍用橙色。普通文字默认黑色，允许用彩字强调读数、表示升降或对应几条指标曲线，避免零散灰字、杂色和字体混用。[整版配色](skills/lab-figure/references/publication.md#全版只学一次颜色)
- **让人读出证据。** 先看原始点、分布或代表性例子，再看总体效应、区间和例外。标明样本单位和各组数量，避免星号、横线盖过真正的差异。不同群体方向相反时分别展示。
- **按真正的版面看图。** 探索单图用自然尺寸。论文整图按本项目的[竖向 A4 检查](skills/lab-figure/references/publication.md#逐张核对-a4-实际落位)核算页边距、图注和最终字号。补一块按原格尺寸交付。投稿文件另按目标期刊要求准备。

## 主图基本成型后，默认保留现有版式

用作者确认过的最新手调版做底稿。能改一个框就只改一个框，必须重画一块就按原尺寸放回。整批完成后集中核对一次，查漏改、误改和邻近遮挡。要求“检查整张图”只扩大查看范围。发现别处的灰字或旧配色，先指出位置，保留原样。

## 安装

把下面这句话发给支持技能的助手即可。

```text
请帮我安装 https://github.com/Spark-xY6/lab-figure 里的 lab-figure，按首页的安装说明操作。有同名版本先别覆盖。
```

安装后新开会话，输入 `$lab-figure`，接着说你想解决的问题。多台机器各装一次即可。已有旧版可让助手先对比差异，保留本地修改后更新。日常使用沿用现有绘图环境，无需安装新软件。

<details>
<summary>给安装助手的路径和备用方法</summary>

- 仅当用户要求安装时，用 `$skill-installer` 安装 [skills/lab-figure](https://github.com/Spark-xY6/lab-figure/tree/main/skills/lab-figure)。有 Git 时优先用 `--method git`。遇到同名技能，先检查差异，保留本地修改。
- 无法自动安装时，可[下载仓库 ZIP](https://github.com/Spark-xY6/lab-figure/archive/refs/heads/main.zip)，解压后取出 [skills/lab-figure](skills/lab-figure/) 整个文件夹。若拿到的是单独的技能包，解压后直接使用其中的 `lab-figure` 文件夹。
- 把该文件夹放进客户端的技能目录。确认层级是 `lab-figure/SKILL.md`，同级保留 `references`、`agents`、`scripts`、`assets` 和 `LICENSE`。

</details>

## 常用问法

| 场景 | 可以直接发给助手 |
| --- | --- |
| 从数据探索开始 | `$lab-figure 这是单细胞荧光表，有供者、处理、细胞编号和强度。先按供者展示分布，看看均值差异来自整体移动还是少数高值。保留所有点，不做新检验，先不排 A4。` |
| 从探索到论文主图 | `$lab-figure 把代表性显微图与对应定量放在一起，再展示各独立实验的结果。区分细胞数和独立重复数，保留方向不一致的实验。先给组图方案。` |
| 返修防漂移 | `$lab-figure 用我手调过的母版，只把 b 的横轴标题右移。保留轴区、数据点、字号和邻图。整批改完看一次差异，明确有没有多改。` |
| 减少 AI 味 | `$lab-figure 遮住每个 panel 的结论标题，告诉我哪一处比较看不出来。优先调整对齐、配对和颜色，先给建议，不改图。` |
| 投稿前逐图检查 | `$lab-figure 对照主图、补图和合稿 PDF，逐图列出位图所在位置、转曲文字、拆框和未实测格式。保留原始照片和母版。` |
| 查假矢量 | `$lab-figure 检查这份 PDF 里的散点、轴线和文字分别能不能改。哪些地方要回源重新导出？先别动原图。` |
| 改组图 | `$lab-figure 这一页全是小图。按读者要做的比较重新分配宽度，把重复解释移到图注。保留原数据，先给一版布局建议。` |
| 补一个 panel | `$lab-figure 这张图要放在右下角。照左邻图的坐标区、字号和点径做，按原尺寸放回整图看一次，给我能直接置入的独立文件。` |
| 设计新图 | `$lab-figure 我有不同条件下的效应量和区间，想让读者比较方向和幅度。先看数据定义和可比的原始论文面板，再给我一个组图方案。` |
| 只审不改 | `$lab-figure 假设第一次看这张图，哪一处最容易误读？告诉我位置和理由，先别改文件。` |
| 局部修改 | `$lab-figure 只缩小 b 的纵轴标题和刻度之间的空白。用原作图源，保持数据、配色和其他面板不变，另存副本。` |
| 交给同学手改 | `$lab-figure 用我确认过的 AI 母版副本，只改指定轴题。试一下整框文字、上下标和线宽，按原格式保存重开，核对其他地方没动。` |
| 闪退后继续 | `$lab-figure 先别重启 Illustrator。查上次做到哪个文件、哪一步，列出可以复用的结果和还没测的部分。` |
| 跨机导出 | `$lab-figure 服务器画图，桌面端用 Illustrator 改字。请检查这份 SVG 的整行标签，列出还要在哪一步实际试改。` |
| 通读整图 | `$lab-figure 遮住图内标题，检查主比较能否一眼看懂。找出换义的颜色、多余的灰字和分隔线，保留必要的单位、配对线和比较线。` |
| 核对图注 | `$lab-figure 整图标题概括发现，每个分图先说展示什么，把相同的统计说明合到末尾。照最终图核对编号、样本单位和误差线。` |

整图标题在正式图注开头概括发现。每个分图的首句说明展示内容，从第二句起按需解释读法。简单分图一句就够，共同统计说明集中到末尾。整套交付前[逐图核验全矢量](skills/lab-figure/references/captions.md#图注定稿后逐图核验全矢量)，注明混合图层和未实测的格式。

只有截图时，助手可以指出读图和排版问题。精确重画需要可信的数据或可编辑源文件。可选的[文件结构检查](skills/lab-figure/references/export.md)和[改图前后对照](skills/lab-figure/references/revision.md)都在本地只读运行。它们不能保证零误改，也不能替代在目标编辑器里试改。

## 用 Illustrator 改图

优先把原生 AI 母版交给接着改图的人。[每条标签逐框试改](skills/lab-figure/references/illustrator.md#illustrator-逐框验收)，分开记录整串替换、增删字符、上下标和保存重开的结果。普通 SVG 在浏览器里看起来完全正常，导入 Illustrator 后仍可能把一行字拆成好几个框。需要交付可编辑 PDF 或 SVG 时，每种格式都要在副本里改过，按原格式保存、关闭、重开，再检查改动还在不在。

[Illustrator 实测与故障处理](skills/lab-figure/references/illustrator.md)里有两个虚构样件，可以先用来试手。一个测[分图移动](skills/lab-figure/assets/vector-panels.svg)，一个测[旋转文字和上下标](skills/lab-figure/assets/whole-label.svg)。日常使用无需启动 Illustrator。可选的 Windows 原生助手需要本机已有 Illustrator 和相应依赖，仅在明确选择原生模式后操作副本。只准备图源时不会启动编辑器。

## 想一起改进

发现问题可以[提一个 Issue](https://github.com/Spark-xY6/lab-figure/issues/new?template=feedback.md)，说清你问了什么、哪里答得不合适、怎样回答更有用。想直接改规则，可以 Fork 仓库，在新分支修改对应章节，再提交 Pull Request。一个改动配一个能复现问题的虚构例子，再给一个不该套用这条规则的情形。

**仓库、讨论和贡献都公开。** 请只用自行构造的示例。不要粘贴未发表图表、截图、实验数据、项目名、真实路径、日志或配置。即使删除帖子或文件，别人也可能已经保存了副本。

| 想改的部分 | 对应文件 |
| --- | --- |
| 触发范围和任务分流 | [技能入口](skills/lab-figure/SKILL.md) |
| 从读者的比较任务安排阅读顺序、文字和版面 | [从单图到整版](skills/lab-figure/references/publication.md) |
| 选图、文献参考和多面板逻辑 | [证据与图形](skills/lab-figure/references/evidence.md) |
| 留白、字号、颜色和坐标 | [版式](skills/lab-figure/references/layout.md) |
| 限定修改、复现和前后对照 | [局部改图](skills/lab-figure/references/revision.md) |
| 机器差异、交接和可编辑性 | [跨机器工作](skills/lab-figure/references/environments.md) · [矢量导出](skills/lab-figure/references/export.md) |
| Illustrator 文字、分组、闪退、续跑和同版复用 | [实测与故障处理](skills/lab-figure/references/illustrator.md) |
| 图注、图像和交付检查 | [图注与交付](skills/lab-figure/references/captions.md) |

## 来源和许可

Lab Figure 在 [Yuan1z0825/nature-skills 的 nature-figure](https://github.com/Yuan1z0825/nature-skills/tree/2375e0abdf42158ef149256f2c64b1f759a0d274/skills/nature-figure) 基础上改写和优化，沿用 [Apache License 2.0](LICENSE)。感谢上游作者。该版本的[质量检查](https://github.com/Yuan1z0825/nature-skills/blob/2375e0abdf42158ef149256f2c64b1f759a0d274/skills/nature-figure/references/qa-contract.md)已经涵盖矢量导出、可编辑文字、分图对齐和标注避让。

我们把生命科学研究中的数据探索、证据组织和多轮改图串在一起。从单细胞分布、独立重复和配对关系入手，延伸到 Illustrator 逐框试改与同格式重开、按指定属性检查误改、从手调稿继续修改，以及 Word 最终图页复核。这里的对照限于所链接的上游版本。仓库没有打包上游示例图库、作图脚本或第三方字体。
