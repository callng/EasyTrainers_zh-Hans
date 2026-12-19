# EasyTrainer 简体中文汉化

基于 [Avi6481 / EasyTrainers](https://github.com/Avi6481/EasyTrainers) 的简体中文汉化分支，当前基线为 **2.5.0**（上游提交 `8d744b83b41bf058c0f66826537861dc15c04906`）。原作者为 Avi；汉化已获原作者许可。

保留原版功能、英语选项和作者署名，汉化菜单、帮助说明、通知、物品与武器分类、载具菜单、传送地点及新版地图、黑墙能力、武器调校和世界编辑器等界面。采用《赛博朋克 2077》的肉体、反应、技术能力、镇定、专长、街头声望、义体、快速破解、不朽等用语。

## 安装汉化


1. 退出游戏，备份现有的 `EasyTrainer` 文件夹和个人配置。
2. 安装原作者对应版本的完整 EasyTrainer，以及其要求的 Cyber Engine Tweaks（CET）、RED4ext、redscript 等前置。本仓库维护 Lua 汉化与字体修复，不包含原作者的 DLL 或 REDscript；这些组件继续使用原作者发布的版本。前置包括 CET、RED4ext、redscript、EasyInputHandler 和 EasyTrainerUtility，后两个原生组件随原作者下载包提供。**当前 Lua 基于 2.5.0，请使用对应的完整原版安装包和配套原生组件。**
3. 下载本仓库 ZIP（绿色 `Code` → `Download ZIP`）并解压。将解压目录内的运行文件覆盖到游戏中的以下目录，使 `init.lua` 直接位于 `EasyTrainer` 文件夹内：

   ```text
   <游戏根目录>\bin\x64\plugins\cyber_engine_tweaks\mods\EasyTrainer\
   ```

   升级时备份并保留整个个人 `Config` 目录。2.5 系列使用 `Config/Settings.json` 保存界面、语言和快捷键，`Config/Options.json` 保存功能选项、传送点与调校预设，`Config/WorldEditorSaves.json` 保存世界编辑器场景；仓库不附带个人配置文件。新版会在启动时尝试读取并迁移 Mod 根目录中的同名配置；若初始化配置写入失败，则回退到根目录保存。世界编辑器场景在保存失败时也会尝试写入根目录。若有这些根目录文件，也请一并备份保留。从 2.3 升级时，旧格式设置、快捷键和预设需在新版中重新确认；场景模块可读取旧的 `Config/JSON/WorldEditorSaves.json`。


   本仓库根目录就是 Mod 目录，不要多套一层 `EasyTrainers_zh-Hans-main`。至少完整复制 `Config`、`Core`、`Data`、`Features`、`Navigation`、`Panels`、`Style`、`Utils`、`View`、`Widgets`、`lang`、`Localization`、`Render.lua` 和 `init.lua`。通过 Git 克隆时不需要复制 `.git`。
4. 首次安装默认选择简体中文；已有 2.5 配置保留原来的语言选择。进入 `Settings → Language → 简体中文` 切换。中文界面可在“设置 → 语言”中切回 English。
5. 武器、义体、载具、专长等数据库名称优先使用游戏自身的本地化。建议将游戏文字语言设为简体中文，以使用官方译名。外部 Mod 未提供中文的名称、内部 ID、作者姓名和自定义输入保留原样。

使用模组管理器时，按原 Mod 的方式部署这些文件；下方字体工具必须从**实际游戏目录中的部署副本**运行。

## 功能与本次同步

支持键盘、鼠标和手柄。菜单包含自身能力、数值调整、角色成长、传送、载具、武器、物品、游戏事实、时间、天气和世界编辑器；设置提供主题、布局、导航、快捷键、通知和语言选择。

大多数能力可即时启用或关闭。角色属性、物品、金钱、车库、调校和游戏事实会产生真实的游戏变化，并随游戏存档保存；尝试前请备份存档。

本次同步上游提交 `8d744b8`，版本升级至 2.5.0：

- 同步 2.5.0 的 ESP、HUD、覆盖层、视觉效果、手电筒、首次装备、载具飞行、汽车控制、我的武器、已拥有物品、调试报告及更多世界编辑器功能。
- 数据目录随上游迁移到 Config/GameFacts、Config/Locations.json 和 Config/MapPins.json，汉化测试同步更新路径和资源完整性清单。
- 保留内容审查读档后保持、配置路径回退、会话生命周期清理、中文显示适配与 CET 菜单初始化修复。

汉化覆盖 4,917 个上游语言键、动态通知与计量单位、键鼠和手柄帮助、界面测试页、2,212 条传送地点、9,782 条物件记录，以及游戏事实分组和信息面板。物件支持中文或英文搜索；游戏事实名称、来源脚本、数据库 ID、资源路径、型号、尺寸、变体后缀及自定义输入保留原始数据。

世界编辑器可使用自由镜头、生成物件与载具、选择和搬运、编辑位置与旋转、附着、复制粘贴、撤销重做和场景保存。在“设置 → 快捷键 → 世界编辑器”中为编辑器开关及操作绑定按键。

### 打开菜单

新版默认键盘按键为 **F4**，手柄组合为 **RB + 方向键右**，可在“设置 → 快捷键”中修改。已有 2.5 配置可能使用其他组合；旧版 `Config/JSON/bindings.json` 中的 Insert 不再作为新版默认配置加载。

### 原生组件源码

原作者的两个 DLL 均开源并通过 GitHub 构建：

- [EasyInputHandler](https://github.com/Avi6481/EasyInputHandler)
- [EasyTrainerUtility](https://github.com/Avi6481/EasyTrainerUtility)

本仓库提供 Lua 汉化和字体工具，原生组件使用原作者发布的对应版本。

## 中文字体：方框、问号或缺字

**仓库直接附带完整 Noto Sans SC 字体，下载仓库即可取得，无需另找字体或联网下载。**

- 字体：`Localization/Fonts/NotoSansSC-Regular.otf`
- 字体授权：`Localization/OFL-Noto-CJK.txt`（SIL Open Font License 1.1）
- 固定来源、版本和 SHA-256：[`Localization/FONT-SOURCE.md`](Localization/FONT-SOURCE.md)

启用步骤：

1. 完整安装本仓库的文件，保留 `Localization/Fonts` 子目录。
2. 先启动一次游戏，让 CET 生成 `config.json`，然后退出游戏。
3. 进入以下目录，双击 **`启用完整中文字体.cmd`**：

   ```text
   bin\x64\plugins\cyber_engine_tweaks\mods\EasyTrainer\Localization\
   ```

4. 工具会校验并将随包字体复制到：

   ```text
   bin\x64\plugins\cyber_engine_tweaks\fonts\NotoSansSC-Regular.otf
   ```

   然后备份 CET 配置，并只修改以下两个配置字段：

   ```json
   {
     "font": {
       "path": "NotoSansSC-Regular.otf",
       "language": "ChineseFull"
     }
   }
   ```

   上面的 JSON 仅说明两个字段，**不要用它覆盖完整 `config.json`**。工具保留字号、快捷键、控制台和其他 CET 设置；已正确配置时不会重复改写。若同名字体原先不同，工具也会先备份原字体。
5. 重启游戏后生效。此设置作用于 CET 的共享字体，因此其他 CET 界面也会使用该字体；不会改动游戏本身的字体文件。

### 恢复字体设置

退出游戏。在 `bin\x64\plugins\cyber_engine_tweaks` 中找到工具生成的：

```text
config.json.before-EasyTrainer-zh-*.bak
```

选择需要恢复的备份，复制并命名为同目录的 `config.json`。如果工具替换过已有同名字体，对应备份位于 `fonts` 目录，以 `NotoSansSC-Regular.otf.before-EasyTrainer-zh-` 开头，可按需恢复。

## 汉化与中文适配修复

- 覆盖语言文件，并补齐 Lua 中直接写死的显示文本、动态通知、筛选项目与计量单位。
- 翻译仅作用于显示层；保留数据库 ID、传送坐标、分类标识、回调参数、RGBA 通道和存档数据。
- 保留中英切换与英语回退；切换时刷新传送菜单缓存和物件中文搜索索引。
- 保留新版打字机动画的 UTF-8 字符边界，允许中文搜索与输入，并修复无空格中文长段落及富文本换行。
- 中文提示、通知、信息面板和世界编辑器 HUD 使用翻译后的文字测量与截断，兼容文字缩放；切换语言时刷新缓存。
- 修复上游英文重复键导致的“特殊武器能力”分隔标题显示，保留英文原始文件及全部游戏数据。
- 字体和一键启用工具一并版本管理，保留原作者与第三方组件署名及许可证。

## 验证

校验脚本和依赖说明见 [`Localization/Tests/README.md`](Localization/Tests/README.md)，检查记录见 [`Localization/汉化校验记录.txt`](Localization/汉化校验记录.txt)。包含 LuaJIT 语法、语言键与占位符、中英切换、中文 UTF-8 边界、显示组件、世界编辑器动态提示与 HUD、物件双语搜索、原始数据保持和字体覆盖检查；字体配置工具使用独立临时目录测试。

**尚未进行游戏内实测。** 中文输入法、不同分辨率、原生插件版本和其他 Mod 组合仍需在游戏中验证。

## 致谢与授权

- EasyTrainer 原作者：Avi / Avi6481；[上游仓库](https://github.com/Avi6481/EasyTrainers)。原作者的关于页面、署名和链接保留。
- 传送地点数据 `Config/Locations.json`：LocationKingGRP，按上游新版署名保留。
- Noto Sans SC 字体来自 CET 官方仓库，版权归字体原作者所有，按 SIL OFL 1.1 分发，详见随附许可证和字体来源说明。
- 本汉化基于原作者许可维护；此说明不替原作者代码、DLL 或第三方资源重新指定许可证。

## 参与翻译

欢迎提交拉取请求。其他语言可复制 `lang/en.json` 后翻译字符串并保留键名；提交前运行仓库校验。简体中文显示补充位于 `lang/zh-cn.json` 的 `_text` 和 `_patterns` 中。
