# Windows 构建与验收

用户直接下载[发布附件](https://github.com/Ginger118/AssetDock/releases/latest)即可。以下步骤供开发者使用。

在 Windows x64 准备 Python 3.12、.NET Framework 自带的 64 位 C# 编译器、WebView2 运行时和 Inno Setup 6。使用非标准安装目录时，将环境变量 `ISCC_EXE` 指向 ISCC.exe。

```powershell
python -B -X utf8 qa/test_assetdock.py
python -B -X utf8 qa/build_windows.py
python -m pip install psutil
python -B -X utf8 qa/windows_check.py
```

构建从 python.org 和 NuGet 获取指定版本的 Windows CPython 嵌入包及 WebView2 SDK，并核对固定 SHA-256。已经缓存的文件也要通过校验。只复制程序清单里的源文件、运行库和许可证。产物位于 `release/0.5.0`。无需复制任何用户数据。

验收使用临时个人目录和合成记录。它运行解压版、便携版，检查启动提醒、托盘唤回、每日条数、窗口、启停和数据保留，比较正式安装包解出的全部文件与 ZIP，另用隔离安装标识验证快捷方式、重复安装与卸载。

需要额外检查界面时，可安装 websocket-client 及 Playwright 的 Windows Chromium，在项目根目录给 `qa/browser.py` 传入解压后包含 AssetDock.exe 的目录。它使用一次性示例库和独立浏览器配置。设置可选变量 `KS_TEST_CODE` 指向 KnowledgeSync 2.5.1 源码目录后，单元测试还可运行隔离的 Obsidian 写入测试。
