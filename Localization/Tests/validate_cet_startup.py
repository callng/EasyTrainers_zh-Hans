"""Run real startup/input/translation modules with CET's private module cache."""
import json
from pathlib import Path

from lupa.luajit21 import LuaRuntime

ROOT = Path(__file__).resolve().parents[2]


def boot(saved, native=True):
    lua = LuaRuntime(unpack_returned_tuples=True)

    def table(value):
        if isinstance(value, dict):
            return lua.table_from({key: table(item) for key, item in value.items()})
        if isinstance(value, list):
            return lua.table_from([table(item) for item in value])
        return value

    def read(path):
        if path == "Config/Settings.json":
            return json.dumps(saved) if saved is not None else None
        file = ROOT / path
        return file.read_text(encoding="utf-8-sig") if file.is_file() else None

    lua.globals().ReadFile = read
    lua.globals().ReadModule = lambda name: read(name + ".lua")
    lua.globals().DecodeJson = lambda text: table(json.loads(text))
    lua.globals().NativeAvailable = native
    lua.execute('''
        -- CET's require owns its cache. Production code cannot access package.
        local modules = {}
        require = function(name)
            if modules[name] ~= nil then return modules[name] end
            local chunk = assert(loadstring(assert(ReadModule(name)), "@"..name..".lua"))
            modules[name] = chunk() or true
            return modules[name]
        end
        package = nil
        events, logs, console, pressedKeys, windows, rendered = {}, {}, {}, {}, {}, {}
        gamepadButtons = 0
        local frameClock = 0
        os.clock = function() return frameClock end
        registerForEvent = function(name, callback)
            if name == "onDraw" then
                events[name] = function() frameClock=frameClock+1/60; callback() end
            else
                events[name] = callback
            end
        end
        spdlog = {
            info = function(text) logs[#logs+1] = {Level="info",Text=text} end,
            error = function(text) logs[#logs+1] = {Level="error",Text=text} end
        }
        print = function(text) console[#console+1] = text end
        json = {decode=DecodeJson}
        io.open = function(path, mode)
            assert(mode == "r")
            local text = ReadFile(path)
            if not text then return nil, "No such file", 2 end
            return {read=function(_, format) assert(format=="*a"); return text end,
                    close=function() return true end}
        end
        GetDisplayResolution = function() return 1920,1080 end
        dir = function(folder)
            assert(folder == "lang")
            return {"en.json", "zh-cn.json"}
        end
        ImGuiWindowFlags = {NoDecoration=0,NoInputs=0,NoMove=0,NoResize=0,NoSavedSettings=0,
            NoScrollbar=0,NoScrollWithMouse=0,NoFocusOnAppearing=0,NoBringToFrontOnFocus=0}
        ImGuiCond = {Always=0}
        ImGuiCol = {WindowBg=0}
        ImGuiStyleVar = {WindowBorderSize=0}
        local function noop() end
        ImGui = setmetatable({
            IsMouseDown=function() return false end,
            GetMousePos=function() return 0,0 end,
            GetFontSize=function() return 16 end,
            CalcTextSize=function(text) return #text*8,16 end,
            GetWindowDrawList=function() return {} end,
            Begin=function(name) windows[name]=(windows[name] or 0)+1; return true end,
            ImDrawListAddText=function(_,size,x,y,color,text) rendered[#rendered+1]=text end
        }, {__index=function() return noop end})
        EasyInputScripts = {}
        if NativeAvailable then
            EasyInputHandler = {new=function() return {
                IsKeyPressed=function(_, vk) return pressedKeys[vk] == true end,
                GetPressedGamepadButton=function() return gamepadButtons end,
                GetGamepadAxis=function() return 0 end,
                IsKeyboardActive=function() return true end,
                IsGamepadConnected=function() return true end
            } end}
        end
        -- Game features and saved settings are boundaries. The renderer and
        -- panels load and draw through the real startup path.
        modules["Features/Settings/Settings"] = {Initialize=function()
            settingsLanguage = require("Core/Language").GetCurrentCode()
            settingsReady = true
        end, Update=noop, Shutdown=function() settingsStopped=true end,
            SetLanguage=function(code)
                return require("Core/Language").Load(code)
            end}
        modules["Features/Features"] = {
            Initialize=function() assert(settingsReady); featuresReady=true end,
            Update=function() featuresUpdated=true end,
            Draw=noop,
            Shutdown=function() featuresStopped=true end
        }
        modules["View/MainMenu"] = {Root=function()
            assert(featuresReady)
            return require("Navigation/Submenu").Create("mainmenu.title", function()
                local widget = require("Widgets/Core/Widget")
                local label = L("self.godmode.label")
                widget.Bindable(widget.Begin(label), label, widget.Kinds.Toggle)
            end)
        end}
    ''')
    load = lua.eval("require")
    logger = load("Core/Logger")
    logger.Log("bootstrap")
    assert lua.globals().logs[1].Text == "[EasyTrainer] bootstrap"
    entry = lua.execute((ROOT / "init.lua").read_text(encoding="utf-8"))
    lua.globals().events["onInit"]()
    assert entry.Version == "2.5.0"
    assert load("Panels/Footer/FooterStyle").Version == "v" + entry.Version
    assert load("Navigation/Submenu").Current().Title == "mainmenu.title"
    assert lua.globals().package is None
    assert lua.globals().Language is None
    return lua, load, logger


cases = [(None, "zh-cn"), ({"Language": {"Code": "en"}}, "en"),
         ({"Language": {"Code": "zh-cn"}}, "zh-cn"),
         ({"Language": {"Code": "missing-language"}}, "en")]
for saved, expected in cases:
    lua, load, logger = boot(saved)
    language, state, inputs = load("Core/Language"), load("Core/State"), load("Core/Input")
    events = lua.globals().events
    assert language.GetCurrentCode() == lua.globals().settingsLanguage == expected
    source = "Redscript and EasyInputHandler found"
    assert any(log.Text == "[EasyTrainer] " + language.Text(source)
               for log in lua.globals().logs.values())
    source = "EasyTrainer 2.5.0 initialized"
    assert lua.globals().logs[len(lua.globals().logs)].Text == "[EasyTrainer] " + language.Text(source)
    startup_log_count = len(lua.globals().logs)

    events["onDraw"]()
    assert state.Time.Frame == 1 and not state.Menu.Open
    lua.globals().pressedKeys[inputs.VK.F4] = True
    events["onDraw"]()
    assert state.Menu.Open
    events["onDraw"]()
    assert state.Menu.Open  # Holding F4 must not repeatedly toggle.
    lua.globals().pressedKeys[inputs.VK.F4] = False
    events["onDraw"]()
    lua.globals().pressedKeys[inputs.VK.F4] = True
    events["onDraw"]()
    assert not state.Menu.Open
    lua.globals().pressedKeys[inputs.VK.F4] = False
    lua.globals().gamepadButtons = inputs.Button.RightShoulder + inputs.Button.DpadRight
    events["onDraw"]()
    assert state.Menu.Open
    lua.globals().gamepadButtons = 0
    events["onDraw"]()
    assert lua.globals().windows["##EasyTrainerMenu"] > 0
    assert lua.globals().windows["##EasyTrainerControls"] > 0
    assert language.Text("Move") in list(lua.globals().rendered.values())
    assert len(lua.globals().logs) == startup_log_count

    keybind = load("Widgets/KeyBind/KeyBind")
    lua.globals().pressedKeys[inputs.VK.F3] = True
    events["onDraw"]()
    assert keybind.IsCapturing()
    assert lua.globals().windows["##EasyTrainerBindPopup"] > 0
    assert language.Get("bindpopup.title").upper() in list(lua.globals().rendered.values())
    assert len(lua.globals().logs) == startup_log_count
    lua.globals().pressedKeys[inputs.VK.F3] = False
    for _ in range(int(keybind.Style.Countdown * 60) + 1):
        events["onDraw"]()
    lua.globals().pressedKeys[inputs.VK.Escape] = True
    events["onDraw"]()
    assert not keybind.IsCapturing()
    lua.globals().pressedKeys[inputs.VK.Escape] = False
    events["onDraw"]()
    assert len(lua.globals().logs) == startup_log_count

    submenu = load("Navigation/Submenu")
    submenu.Open(load("View/Settings/AboutView").Menu)
    events["onDraw"]()
    lua.execute("rendered={}")
    events["onDraw"]()
    assert list(lua.globals().rendered.values()).count("v2.5.0") == 2
    assert len(lua.globals().logs) == startup_log_count

    languages = language.GetAvailable("lang")
    assert [(item.code, item.name) for item in languages.values()] == [
        ("en", "English"), ("zh-cn", "简体中文")]
    submenu.Open(load("View/Settings/LanguageView").Menu)
    events["onDraw"]()
    lua.execute("rendered={}")
    events["onDraw"]()
    assert "English" in list(lua.globals().rendered.values()), "English language option was mistranslated"
    assert "简体中文" in list(lua.globals().rendered.values())
    for index, code, name in ((4, "en", "English"), (5, "zh-cn", "简体中文")):
        load("Navigation/Navigation").State.Current = index
        lua.globals().pressedKeys[inputs.VK.Return] = True
        events["onDraw"]()
        assert language.GetCurrentCode() == code, (index, code, language.GetCurrentCode())
        assert language.GetCurrentName() == name
        lua.globals().pressedKeys[inputs.VK.Return] = False
        lua.execute("rendered={}")
        events["onDraw"]()
        assert list(lua.globals().rendered.values()).count(name) == 2

    for code in ("zh-cn", "en", "zh-cn"):
        assert language.Load(code)
        source = "EasyInputHandler couldn't be created: missing DLL"
        logger.Error(source)
        actual = lua.globals().logs[len(lua.globals().logs)]
        assert actual.Level == "error"
        assert actual.Text == "[EasyTrainer] " + language.Text("Error: " + source)
        if code == "zh-cn":
            assert "错误：无法创建 EasyInputHandler" in actual.Text
        else:
            assert actual.Text == "[EasyTrainer] Error: " + source
        assert lua.globals().console[len(lua.globals().console)] == actual.Text

    final_log_count = len(lua.globals().logs)
    events["onUpdate"]()
    assert lua.globals().featuresUpdated
    events["onShutdown"]()
    assert lua.globals().featuresStopped and lua.globals().settingsStopped
    assert len(lua.globals().logs) == final_log_count

lua, load, logger = boot(None, native=False)
state = load("Core/State")
events = lua.globals().events
events["onDraw"]()
assert not state.Menu.Open
events["onOverlayOpen"]()
events["onDraw"]()
assert state.Menu.Open and state.Menu.Cursor
events["onOverlayClose"]()
events["onDraw"]()
assert not state.Menu.Open

print("CET private module cache (package=nil, Language=nil): real startup, Render, ControlsHud and BindPopup pass.")
print("Menu/HUD drawing, F3 popup/cancel, F4 press/hold/release, controller toggle,")
print("footer/About version, language menu labels and selection, fallback, translated logs,")
print("CET-overlay fallback and shutdown pass.")
