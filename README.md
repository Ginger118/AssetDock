# 造物簿 · AssetDock

**把散在 AI 对话和文件夹里的成果，整理成一棵可以展开的知识树。**

[下载 Windows 便携 EXE](https://github.com/Ginger118/AssetDock/releases/latest/download/AssetDock-Portable.exe)　·　[下载安装版 EXE](https://github.com/Ginger118/AssetDock/releases/latest/download/AssetDock-Setup.exe)　·　[下载 0.4.0 ZIP](https://github.com/Ginger118/AssetDock/releases/download/v0.4.0/AssetDock-0.4.0-Windows-x64.zip)　·　[查看校验值](https://github.com/Ginger118/AssetDock/releases/download/v0.4.0/SHA256SUMS.txt)

![一棵从蓝色文件夹中生长出来的树，枝头挂着笔记、代码和文档](docs/images/knowledge-tree.png)

上周让 AI 写过一个整理选题的脚本。今天又要排期，偏偏想不起在哪个对话里写的，也分不清下载文件夹里哪个版本能用。

在造物簿里搜「选题」，打开 **内容创作 → 选题与排期 → 代码**。你能找到脚本、它解决的问题和本机路径。旁边的「探索过程」还保留了当初怎么确定选题、筛选去重、安排发布。下周接着做时，沿这根分支就能回来。

## 第一次使用，选一个下载就够了

| 你想怎么用 | 下载 | 打开方法 |
| --- | --- | --- |
| 想先看一眼 | [便携 EXE](https://github.com/Ginger118/AssetDock/releases/latest/download/AssetDock-Portable.exe) | 双击打开，首次启动会缓存程序 |
| 准备天天用 | [安装版 EXE](https://github.com/Ginger118/AssetDock/releases/latest/download/AssetDock-Setup.exe) | 按向导安装，需要桌面图标就勾选桌面快捷方式 |
| 想自己选存放目录 | [完整 ZIP](https://github.com/Ginger118/AssetDock/releases/download/v0.4.0/AssetDock-0.4.0-Windows-x64.zip) | 全部解压，进入 AssetDock 文件夹，双击 AssetDock.exe |

适用 Windows 10 / 11 x64。使用独立桌面窗口，需要系统有 Microsoft Edge WebView2 运行时及 .NET Framework 4.6.2 或更新版本。无需安装 Python。当前文件未做代码签名，下载后可在[发布页](https://github.com/Ginger118/AssetDock/releases/tag/v0.4.0)核对 SHA-256。GitHub 自动生成的 Source code 压缩包供开发者使用。

## 用示例库走一遍

新用户第一次打开会看到虚构的示例资料。可以直接点，不用先选个人目录。

1. 在 **知识树** 点「选题与排期」右边的加号。滚轮缩放，拖动画布移动，点右下角的小地图跳转。「展开全部」可以看到每份文件和每条回复。
2. 打开 **全部对话**，找到「访谈设计」。点「回看探索过程」，从提出采访问题一路回到整理访谈发现。最外层每个主题只出现一次。
3. 进 **代码**，点「选题雷达 · 自动去重脚本.py」。切换版本查看变化，点「定位原件」找到文件。给它加一颗星，就能在「重要资产」找到。
4. 在 **知识树 → 探索回顾** 里选近七天，把这周的方向、里程碑和可复用成果导出为 Markdown。

![示例库里的知识树，展示两个方向和三个主题](docs/images/map.png)

## 什么时候用得上

| 生活里的小麻烦 | 可以这样做 |
| --- | --- |
| 明早要访谈，想复用上次的提问顺序 | 搜「访谈」，找到提纲和记录模板，复制一份再改。 |
| 同时用两个 AI 做同一个应用 | 从「软件开发」展开项目。对话按阶段回看，代码、说明书和安装包按类型找。 |
| 发现昨天的文案更好 | 到「时间轴」打开昨天记录的文本版本，比较差异，复制想保留的段落。 |
| 周五写周报，记不清这周忙了什么 | 在「统计概览」查看来源和产出变化，再按主题导出本周回顾。 |
| 给家里和办公室的电脑都放了同一份模板 | 进入「多设备」，用同一个配对码比较两边的星标清单，先看重复数量。 |

![全部对话按主题显示探索阶段，原始回复默认折叠](docs/images/stories.png)

## 让自己的资料长进来

点 **接入我的数据 → 采集来源**，先加一个小项目，确认后点「保存并采集」。可以添加 Codex 会话、兼容的 WorkBuddy JSONL 记录，也可以直接选择产出文件夹。没找到 WorkBuddy 时，可等待默认目录出现或选择自定义位置。日志格式因客户端版本而异。

- 本机规则参考项目、会话、标题和部分文本推断主题及价值。归类不准时，打开分支或详情点「调整归类」。可以把不同应用分别放在同一个「软件开发」方向里。
- 开启采集后每分钟检查一次，随时可点「立即扫描」。点「停止采集」会暂停扫描和自动交接。隐藏到托盘后程序继续运行，双击托盘图标恢复。点右上角关闭按钮可完全退出。
- 只记录实际扫描到的版本。小型文本可比较内容，大型文件、图片和安装包保留位置与指纹。请另外备份原件。

## 与 KnowledgeSync 一起使用

两款软件可以分别下载。**造物簿负责找到值得留下的成果，[KnowledgeSync](https://github.com/Ginger118/KnowledgeSync) 负责把选中的材料送到 Obsidian 或飞书。** 联动默认关闭，示例库无法投递。

比如想把采访模板放进自己的笔记库。先在 KnowledgeSync 设好目标，回造物簿选「同步联动 → 检测同步路线」。第一次保留手动方式，点「确认联动设置」。打开模板详情，点「预览同步」，核对后再点「写入收件箱」。等 KnowledgeSync 处理后，在笔记库搜索「造物簿」就能找到。

**写入收件箱只表示完成交接。** 最终送达请看 KnowledgeSync 的运行记录。自动交接会立即处理已有星标，正文和自动模式都需单独开启。[查看联动说明和常见问题](docs/knowledge-sync.md)

## 资料存在哪里

索引、文本快照与配置留在当前 Windows 用户的本机目录，默认不上传，也无需登录。示例库与个人库分开。移除来源或卸载不会清空已有索引。资料库未加密，请妥善保管。不要选整个用户目录、密钥目录或同步目标。对外分享前请检查导出文件里的路径、标题、说明和正文。

[详细使用说明](AssetDock/使用说明.md)　·　[多设备去重预案](docs/devices.md)　·　[构建与测试](docs/build.md)
