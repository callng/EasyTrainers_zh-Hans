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
        events, logs, console, pressedKeys = {}, {}, {}, {}
        gamepadButtons = 0
        registerForEvent = function(name, callback) events[name] = callback end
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
        ImGui = {IsMouseDown=function() return false end, GetMousePos=function() return 0,0 end}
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
        -- Game features and the renderer are boundaries; startup, JSON, logging,
        -- language, native input polling, menu state and scale run unchanged.
        modules["Features/Settings/Settings"] = {Initialize=function()
            settingsLanguage = require("Core/Language").GetCurrentCode()
            settingsReady = true
        end}
        modules["Features/Features"] = {
            Initialize=function() assert(settingsReady); featuresReady=true end,
            Update=function() featuresUpdated=true end,
            Shutdown=function() featuresStopped=true end
        }
        modules["View/MainMenu"] = {Root=function() return "test-root" end}
        modules["Render"] = {
            Initialize=function(root)
                assert(featuresReady and root=="test-root"); renderReady=true
            end,
            Draw=function(delta)
                assert(renderReady and delta>=0 and delta<=0.1)
                local state = require("Core/State")
                require("Core/Input").Update(state.Time.Time)
                state.Update(delta)
                drawCalls = (drawCalls or 0)+1
            end,
            Shutdown=function() require("Core/State").Shutdown(); renderStopped=true end
        }
    ''')
    load = lua.eval("require")
    logger = load("Core/Logger")
    logger.Log("bootstrap")
    assert lua.globals().logs[1].Text == "[EasyTrainer] bootstrap"
    entry = lua.execute((ROOT / "init.lua").read_text(encoding="utf-8"))
    lua.globals().events["onInit"]()
    assert entry.Version == "2.4.1" and lua.globals().renderReady
    assert lua.globals().package is None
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
    source = "EasyTrainer 2.4.1 initialized"
    assert lua.globals().logs[len(lua.globals().logs)].Text == "[EasyTrainer] " + language.Text(source)

    events["onDraw"]()
    assert lua.globals().drawCalls == 1 and not state.Menu.Open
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

    events["onUpdate"]()
    assert lua.globals().featuresUpdated
    events["onShutdown"]()
    assert lua.globals().featuresStopped and lua.globals().renderStopped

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

print("CET private module cache (package=nil): real startup, language fallback, translated logs,")
print("F4 press/hold/release, controller toggle, CET-overlay fallback and shutdown pass.")
