<h1 align="center">Bible Reader</h1>

<p align="center">
  <a href="https://github.com/hOvannes7/BibleReader/releases"><img src="https://img.shields.io/github/v/release/hOvannes7/BibleReader?style=flat-square&cacheSeconds=3600" alt="版本"></a>
  <a href="../../LICENSE"><img src="https://img.shields.io/badge/license-MIT-green?style=flat-square" alt="许可证：MIT"></a>
  <a href="#download"><img src="https://img.shields.io/badge/platform-Windows%2010%2F11%20x64-0078D6?style=flat-square" alt="平台"></a>
  <a href="https://www.python.org/"><img src="https://img.shields.io/badge/Python-3.10%2B-3776AB?style=flat-square&logo=python&logoColor=white" alt="Python"></a>
  <a href="https://doc.qt.io/qtforpython-6/"><img src="https://img.shields.io/badge/Qt-PySide6-41CD52?style=flat-square&logo=qt&logoColor=white" alt="PySide6"></a>
</p>

<p align="center">
  <a href="../../README.md">Русский</a> · <a href="README.en.md">English</a> · <a href="README.el.md">Ελληνικά</a> · <a href="README.am.md">Հայերեն</a> · <b>中文</b> · <a href="README.ar.md">العربية</a>
</p>

<p align="center">
  适用于 Windows 的桌面圣经阅读器：六种译本、八款主题、精心排版的阅读体验、
  全文搜索、书签、经文卡片和并行阅读。使用 Python +
  <a href="https://doc.qt.io/qtforpython-6/">PySide6</a> (Qt) 构建：单个 exe，
  无需安装，也无需浏览器。
</p>

<h6 align="center">
  <sub><em>这是最初用 Rust 编写的 <strong>Bible Reader</strong> 阅读器的增强版，
  更美观，也稍微更“吃资源”一些。<br>
  上一版本——
  <a href="https://github.com/hOvannes7/Bible-Reader">hOvannes7/Bible-Reader</a>——
  更轻量，适合低配置电脑。</em></sub>
</h6>

![Bible Reader — 桌面圣经阅读器](../hero.jpg)

<a id="download"></a>
## 下载

Windows 10/11 x64 的现成版本位于
[**Releases**](https://github.com/hOvannes7/BibleReader/releases) 页面。

对于从未从 GitHub 下载过任何内容的用户，这里有一个视频教程（1:16）：

https://github.com/user-attachments/assets/79ec8776-d48f-4e51-9a9f-85eceeee6cc2

下面是同样的文字步骤。

1. 在仓库页面右侧找到 [**Releases**](https://github.com/hOvannes7/BibleReader/releases)
   并打开它。
2. 在 **Assets** 中下载 `BibleReader-2.2.1-windows-x64.zip`。
3. 完整解压压缩包：右键 ZIP →“全部解压缩…”→“解压缩”。
4. 将解压后的文件夹移到任意位置，例如“文档”。不要移除其中的 `_internal` 和
   `data`，否则程序无法启动。
5. 双击 `BibleReader.exe` 运行。如果出现蓝色 SmartScreen 窗口（“Windows 已保护
   你的电脑”），点击“更多信息”→“仍要运行”。
6. 创建桌面快捷方式：右键 `BibleReader.exe`→“发送到”→“桌面快捷方式”。

Python 和 PySide6 已包含在压缩包内，译本正文位于 `data` 文件夹。设置、书签和阅读
进度保存在 `%APPDATA%\BibleReader\settings.json`（其他系统为
`~/.config/bible-reader/settings.json`）。

## 功能

- **六种离线译本**——俄语 Synodal、亚美尼亚语 (Arm)、希腊语（七十士译本 +
   拜占庭文本）、英语（NKJV / WEBU，含次经）、中文和合本以及阿拉伯语
   （GNADC 25）；俄语和英语包含全部 11 卷次经（详情见“译本”部分）。
- **排版与阅读**：八款主题，两种模式（按节、按段），内置 PT Serif（衬线）和
   Inter（无衬线），可调字号、行距和栏宽；зачало（经段标注）单独显示，并可关闭。
- **搜索与导航**：带后台索引的全文搜索，可通过 `约翰福音 3:16` 或 `Gen 1:1`
   等引用跳转，侧边栏包含书卷树和章节网格，还有书卷和章节选择窗口。
- **选择与复制**：单击选中一节，`Ctrl+单击` 加选或取消，`Shift+单击` 选择范围；
   无需瞄准文字，点击经节行任意位置即可。可从右键菜单或快捷键复制单节、带引用的
   单节或整章。
- **书签与进度**：经节书签、章节网格中的已读标记，以及“已读 N / M 章”计数器。
- **并行阅读**：两种译本并排显示，各有章节标题；支持同步滚动，只显示一个滚动条。
- **经文卡片**：12 种设计、3 种格式，可保存为 PNG/JPEG 并复制到剪贴板——见
   “经文卡片”。
- **界面**：六种界面语言（俄语、亚美尼亚语、希腊语、英语、中文、阿拉伯语）可实时
   切换；阿拉伯语从右到左布局，包括文本、搜索（支持变音符号和数字）和卡片。
   2.2.0 重新设计了界面：八款主题的新配色、Inter 字体、Phosphor SVG 图标、圆角菜单
   和列表。
- **贴心细节**：自绘窗口与对话框边框、悬浮提示、五种应用图标，以及一键重置设置或
   阅读统计。

## 从源代码运行

需要 Python 3.10+ 和 PySide6：

```powershell
pip install -r requirements.txt
python main.py
```

或者双击 `run.bat`。译本正文（`data/`）不包含在仓库中：请从发布包中取出 `data`
文件夹并放入项目根目录（或通过 `BIBLE_READER_DATA` 环境变量指定路径）。程序按以下
顺序查找数据：`BIBLE_READER_DATA`（或 `BIBLE_DATA`）→ 项目旁边的 `data` → exe
旁边的 `data` → 当前文件夹中的 `data`。

## 快捷键

| 按键 | 操作 |
|------|------|
| `←` / `→` | 上一章 / 下一章 |
| `空格` / `PgDn` | 滚动文本 |
| `Ctrl+F` | 全文搜索 |
| `Ctrl+O` | 选择书卷和章节 / 按引用跳转 |
| `Ctrl+B` | 侧边栏 |
| `Ctrl+,` | 设置 |
| `Ctrl+D` | 为选中的经节添加 / 移除书签 |
| `Ctrl+Shift+C` | 复制带引用的选中经节 |
| `Ctrl+C` | 复制选中的文本（未选中时复制选中经节） |
| `Ctrl+=` / `Ctrl+-` / `Ctrl+0` | 放大 / 缩小 / 重置字号 |
| `F11` | 全屏 |
| `Esc` | 关闭搜索 / 设置面板 |

## 经文卡片

![经文卡片](../postcard-example.png)

![卡片窗口：12 种设计与 3 种格式](../postcard-dialog.png)

选中一节或多节经文，然后从右键菜单中选择“制作卡片…”。

- **格式**：9:16（1080×1920——快拍/故事）、1:1（1080×1080——帖子）、
   16:9（1920×1080——宽屏封面）。
- **设计（12 种）**：夜空、极简、墨色、日出、翡翠、天空、日落、群山、松林、
   海浪、牛皮纸、粉彩——所有背景均由代码绘制，无需联网或位图素材。
- **文本与署名**：字号自动适配，过长的文字会适当精简；署名只包含书卷和章节，
   例如“约翰福音 3:16–18”。
- **保存 PNG…**（或按扩展名保存为 JPEG）和**复制**到剪贴板。

## 译本

| id | 译本 | 章数 | 次经卷数 |
|----|------|------|----------|
| `ru` | 俄语（Синодальный） | 1358 | 11 / 11 |
| `am` | 亚美尼亚语 (Arm) | 1290 | 8 / 11 |
| `el` | 希腊语 (LXX, Rahlfs / NT Byz) | 1341 | 10 / 11 |
| `en` | 英语 (NKJV / WEBU，含次经) | 1358 | 11 / 11 |
| `zh` | 中文（和合本） | 1345 | 9 / 11 |
| `ar` | 阿拉伯语 (GNADC 25) | 1326 | 8 / 11 |

![阿拉伯语界面与译本](../screenshot-ar.png)

数据格式为开放 JSON，详见 [`docs/DATA_FORMAT.md`](../DATA_FORMAT.md)。添加自己的
译本：创建带 `manifest.json` 的 `data/translations/<id>`，把章节放入
`books/<BookId>/<chapter>.json`，然后在“设置 → 书库 → 刷新”中更新。部分地方的
章节编号不同（希腊语诗篇、玛拉基书、阿拉伯语约珥书）——详见
[`docs/versification.md`](../versification.md)。

### 次经

旧约的 11 卷次经（以斯拉续篇上卷、多俾亚传、友弟德传、玛加伯上、玛加伯下、
玛加伯三书、以斯拉续篇下卷、智慧篇、德训篇、巴路克、耶肋米亚书信）由
[`tools/biblecom_fetch.py`](../../tools/biblecom_fetch.py) 从 bible.com 下载，英语部分由
[`tools/webu_fetch.py`](../../tools/webu_fetch.py) 从 WEBU 下载：

- **ru**——全部 11 卷来自《Synodal》译本（Synodal Orthodox Version 1994，
   bible.com id `167`）。
- **en**——66 卷正典来自 NKJV（azbyka.ru），11 卷次经（169 章）来自 World English
   Bible Updated with Deuterocanon（[eBible.org](https://ebible.org/engwebu/)，公共
   领域）。在 WEBU 中，耶肋米亚书信是巴路克第 6 章，因此单独存为 `pJer/1.json`；
   WEBU 中缺失的德训篇经文（11:15–16、16:15–16、19:18–19、22:9–10、26:19–27）
   也缺失。“World English Bible”是出版方的商标，文本未作修改。
- **el**——10 卷：7 卷来自 Brenton Greek Septuagint（`2503`）——以斯拉续篇上卷、
   多俾亚传、友弟德传、智慧篇、德训篇、巴路克、耶肋米亚书信——以及 1–3 玛加伯来自
   Rahlfs LXX（[`eliranwong/LXX-Rahlfs-1935`](https://github.com/eliranwong/LXX-Rahlfs-1935)）；
   希腊传统中没有以斯拉续篇下卷。
- **am**——8 卷来自 New Etchmiadzin Bible（`2860`）：以斯拉续篇上卷、多俾亚传、
   友弟德传、玛加伯上、玛加伯下、玛加伯三书、智慧篇、巴路克。NEB 中的德训篇章节
   编号不同（1–42），没有耶肋米亚书信和以斯拉续篇下卷。
- **zh**——9 卷来自《次經全書》（`1889`，繁体中文）：以斯拉续篇上卷、多俾亚传、
   友弟德传、玛加伯上、玛加伯下、以斯拉续篇下卷、智慧篇、德训篇、巴路克。没有
   玛加伯三书和耶肋米亚书信；以斯拉续篇上卷只有第 1、3–5 章有正文（其余为指向
   以斯拉书的引用，无经文）。
- **ar**（GNADC 25）——8 卷：多俾亚传、友弟德传、玛加伯上、玛加伯下、智慧篇、
   德训篇、巴路克、耶肋米亚书信；没有以斯拉续篇上卷/下卷和玛加伯三书。

侧边栏和导航器（`Ctrl+O`）显示全部 77 卷：次经作为单独分组放在旧约末尾；所选译本
中缺少的书卷显示为灰色。

## 项目结构

```text
main.py                  入口
bible_reader/            应用源代码 (PySide6)
  canon.py, data.py      77 卷正典与译本存储
  i18n.py, theme.py      六种界面语言与八款主题
  search.py, render.py   搜索与章节渲染
  postcard.py            卡片设计与渲染
  app.py, widgets/       主窗口与控件
assets/                  PT Serif 与 Inter 字体 (OFL)、Phosphor SVG 图标 (MIT)、应用图标
tools/                   bible.com 与 WEBU 下载脚本
docs/                    数据格式、versification.md、截图
```

## 许可证

<div align="center">

代码——MIT（<a href="../../LICENSE">LICENSE</a>）。
PT Serif 与 Inter 字体——OFL（<a href="../../assets/OFL.txt">assets/OFL.txt</a>、
<a href="../../assets/OFL-Inter.txt">assets/OFL-Inter.txt</a>）。
Phosphor 图标——MIT（内置于 <a href="../../assets/icons/">assets/icons/</a>）。<br>
圣经文本版权归 azbyka.ru、bible.com
及相关权利人所有。

</div>
