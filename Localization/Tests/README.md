# 汉化验证

建议使用 Python 3.12 或 3.13，在仓库根目录运行：

```powershell
python -m pip install -r Localization/Tests/requirements.txt
python -X utf8 Localization/Tests/validate_localization.py
python -X utf8 Localization/Tests/validate_ui.py
python -X utf8 Localization/Tests/validate_cet_startup.py
python -X utf8 Localization/Tests/validate_world_editor.py
python -X utf8 Localization/Tests/validate_font.py
python -X utf8 Localization/Tests/validate_repository.py
```

`validate_localization.py`：使用 LuaJIT 2.1 编译所有 Lua 文件，并模拟语言切换、动态通知、UTF-8 文本处理和界面组件，检查当前上游语言键、占位符和模块路径；包括 `8d744b8` 新增的“读档后保持”、会话日志、配置回退日志和游戏事实恢复日志的中英切换。

`validate_ui.py` 使用实际绘制、富文本、输入、搜索、绑定、通知和信息面板模块，检查中文长段落、文字缩放、输入字数、粘贴、原始自定义文本及语言切换后的缓存。固定游戏时间、列表、坐标、预设和搜索内容，检查时钟、物品与武器品质筛选和标题、武器槽位、调校摘要、载具筛选、传送详情与距离、物件搜索的中英切换；实际执行 `init.lua` 验证首次安装语言、已有语言选择、英语回退及初始化顺序。

`validate_cet_startup.py` 模拟 CET 私有模块缓存，移除全局 `package`，保持全局 `Language` 为空。使用实际 Logger、Language、JsonHelper、Dependencies、Input、State、Render、ControlsHud、BindPopup 和启动入口，检查翻译注册前的日志、首次安装与已有语言选择、英语回退、原生输入诊断及错误日志的中英切换。通过单行绑定菜单和固定 60 Hz 计时，执行菜单及操作提示栏绘制、F3 弹窗与倒计时后取消、F4 按下/保持/释放、手柄开关、CET 悬浮层后备路径、更新及退出回调，并检查渲染过程中产生的错误日志。配置持久化、游戏功能初始化及原生绘图接口使用夹具，测试不调用游戏或原生插件。

`validate_world_editor.py` 使用实际世界编辑器 Lua 模块测试动态通知、键鼠与手柄提示、中英切换、HUD 翻译后的测量与截断、9,782 条物件原始记录，2,212 条传送地点、39 种地图后备名称、13,355 条游戏事实及 475 个分组名称，以及中文/英文搜索和切换语言后的索引刷新；实际绘制“读档后保持”开关并调用 Ref 设置回调，检查中英帮助及原始游戏事实 ID、0/1 数值保持。测试模拟游戏 API，不调用原生插件。

`validate_font.py` 不需要第三方 Python 包。它检查随仓库字体的 SHA-256 与全部译文字形，并在系统临时目录内启动 Windows PowerShell，测试字体安装、配置备份、其他字段保留、重复执行和错误输入处理，不访问实际游戏目录。

这些检查不代替游戏内实测。

`validate_repository.py` 检查 JSON 重复键、残留合并标记、文本编码，以及固定提交 `8d744b8` 的英文语言、传送地点、地图标记、游戏事实、物件目录和图片等上游资源的完整性；文本文件允许正常的 LF/CRLF 转换。

固定上游 `lang/en.json` 中 `weapons.special` 同时用于字符串标题与对象，存在一处重复键。完整文件 SHA-256 必须与基线一致，校验才接受这一个已记录的源文件重复键；新增重复键会失败，中文文件不允许重复键。显示层将分隔标题改为明确的 `Special Weapons` 后备文本，并验证中英切换。
