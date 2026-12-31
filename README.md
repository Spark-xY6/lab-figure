# Lab Figure · 论文绘图与组图

读者看到一个平均值，却不知道原始数据长什么样。翻到下一幅图，同一种颜色又换了意思。等到投稿前要改字，才发现 PDF 里包着一张截图。

Lab Figure 是一个给智能助手用的科研绘图技能。**让读者一眼看懂最重要的发现，也看得出证据在哪里。**

同一批样本做了两次测量，就把同一个样本的两个点连起来，谁升谁降一目了然。要看一个现象有多普遍，可以左边放一个样本的散点和趋势，右边放所有样本的效应和区间，标出左边那个样本。不同群体的趋势相反时，分开画，让读者看见差异。

| 你遇到的问题 | 助手会怎样处理 |
| --- | --- |
| 只有统计量，读者看不出差异从哪来 | 从原始点、分布、配对或具体例子入手，再接总体比较。先说明每个点代表谁，汇总后单位变了就重新标明 |
| 满图都是星号和横线，反而找不到结论 | 标明各组 *n* 和单位。只比几组就画短横线，完整两两比较可用字母。突出主差异的方向、大小和关键例外 |
| 各分图单看都不错，拼起来颜色、字体和边框很乱 | [先定整图配色](skills/lab-figure/references/publication.md#全版只学一次颜色)，缺组或调序也不换色。普通文字统一黑色，升降、指标或关键读数才用彩字。用对齐和留白减少标题、说明段与装饰框 |
| 一个量有好几个名字，换幅图就得重新背颜色 | 按第一次读稿的审稿人视角通读整版。统一同一量的名称、单位、方向与尺度。同一对象跨图同色，避开红绿对照，再用点形、位置或线型区分 |
| PDF、SVG 看似矢量，实际只有底图能整体移动 | 分开查数据点、线、坐标和文字。按需要回到绘图源导出，保留原始照片和显微图的像素 |
| 字能选中，改一个上下标就错位 | 分开核实活文字、整行文本框和目标软件重开试改。明确哪份能接着改，哪份适合印刷 |
| 在 Illustrator 里移动一个分图，却把旁边的点也带走了 | 新图按分图编组，轴、点、文字各自可改。用副本试移再复位，对照相邻分图 |
| Illustrator 中途闪退，几十个文件要从头来 | 在同一台电脑上串行操作。异常时保留现场，等用户手动处理，只补缺少验证的步骤 |
| 单独的图很清楚，放进 Word 导出后散点变糊 | 对照实际导出的图页，定位透明度、粘贴和转换造成的变化，保留原始可编辑母版 |
| 一页挤满等宽小图，或者一张图叠了太多东西 | 给主比较留足宽度。不同问题分开画，可比的图对齐坐标区，有差异的组保留各自的分布和结论 |
| 主图已成型，只想改一处 | [只改点名的对象和属性](skills/lab-figure/references/revision.md#主图基本成型后默认只改点名处)。保留手调版和邻图，整批改完集中对照一次 |
| 单图看着合适，一放进论文就得整体缩小 | 单图探索不强制 A4。确定位置后按原格尺寸做每个 panel。论文整图[逐张核对竖向 A4](skills/lab-figure/references/publication.md#逐张核对-a4-实际落位)，实测页边距、图注和最终尺寸 |
| 图里写了很多话，读完还得自己算差异 | 用共同基线、配对关系或等值线直接显示差异。保留读图需要的单位、条件、反例和不确定性 |
| 手工排好了，只改一个标签却牵动整版 | 沿用手改稿，限定对象和属性，整批改完集中对照一次 |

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

沿用 [Apache License 2.0](LICENSE)。本项目参考了 [Yuan1z0825/nature-skills 的科研绘图部分](https://github.com/Yuan1z0825/nature-skills/tree/2375e0abdf42158ef149256f2c64b1f759a0d274)，结合多种绘图环境的使用经验，重新编写了中文规则、故障排查和示例。没有打包上游示例图库、作图脚本或第三方字体。
