"""LuaJIT fixtures. Native game calls are mocked; production Lua runs unchanged."""
import json
from pathlib import Path
from lupa.luajit21 import LuaRuntime

ROOT = Path(__file__).resolve().parents[2]


def fixture():
    lua = LuaRuntime(unpack_returned_tuples=True)

    def table(value):
        if isinstance(value, dict):
            return lua.table_from({key: table(item) for key, item in value.items()})
        if isinstance(value, list):
            return lua.table_from([table(item) for item in value])
        return value

    def read(path):
        file = ROOT / path
        return table(json.loads(file.read_text(encoding="utf-8-sig"))) if file.exists() else None

    lua.globals().ReadJson = read
    lua.globals().package.path = ROOT.as_posix() + "/?.lua;" + ROOT.as_posix() + "/?/init.lua"
    lua.execute('''
        spdlog={info=function() end, error=function() end}
        print=function() end
        package.loaded["Core/JsonHelper"] = {Read=ReadJson, ReadOptional=ReadJson, ReadQuiet=ReadJson}
        dir=function() return {"en.json", "zh-cn.json"} end
        function FindHelper(root, name, seen)
            if type(root)~="function" and type(root)~="table" then return end
            seen=seen or {}; if seen[root] then return end; seen[root]=true
            if type(root)=="table" then
                local found=FindHelper(root.Draw or root.Menu,name,seen)
                if found then return found end
                return
            end
            for i=1,100 do
                local key,value=debug.getupvalue(root,i); if not key then break end
                if key==name then return value end
                if type(value)=="function" or (type(value)=="table" and (value.Draw or value.Menu)) then
                    local found=FindHelper(value,name,seen); if found then return found end
                end
            end
        end
    ''')
    language = lua.eval('require("Core/Language")')
    assert lua.globals().Language is None
    assert language.Load("zh-cn")

    def load(module):
        return lua.eval("require")(module.removesuffix(".lua"))

    return lua, language, table, load


def display_fixture(lua, load):
    lua.execute('''
        rendered, measured = {}, {}
        local function noop() end
        local function constants() return setmetatable({}, {__index=function() return 0 end}) end
        ImGuiWindowFlags=constants(); ImGuiCond=constants(); ImGuiCol=constants(); ImGuiStyleVar=constants()
        ImGui=setmetatable({
            CalcTextSize=function(text)
                measured[#measured+1]=text
                local width, maximum, lines=0,0,1
                for c in text:gmatch("[%z\\1-\\127\\194-\\244][\\128-\\191]*") do
                    if c=="\\n" then maximum=math.max(maximum,width);width=0;lines=lines+1
                    else width=width+(c:byte(1)>=128 and 16 or 8) end
                end
                return math.max(maximum,width),lines*16
            end,
            GetFontSize=function() return 16 end,
            GetWindowDrawList=function() return {} end,
            ImDrawListAddText=function(_,size,x,y,color,text)
                rendered[#rendered+1]={Text=text,X=x,Y=y,Size=size}
            end,
            Begin=function() return true end,
            GetClipboardText=function() return clipboard or "" end,
        }, {__index=function() return noop end})
        GetDisplayResolution=function() return 1920,1080 end
        package.loaded["Core/State"]={
            Time={Frame=0,Time=0,Delta=0.1}, Menu={X=40,Y=40,Width=600,Height=500,Open=true,Cursor=false},
            Device={Device=1},Devices={Keyboard=1,Controller=2,Mouse=3},SetTyping=noop
        }
        package.loaded["Core/State"].IsController=function() return false end
        package.loaded["Navigation/Navigation"]={State={Editing=false,EditPressed=false},
            MoveDown=noop,MoveUp=noop,RowY=function() return 0 end,RowStep=function() return 36 end,
            Content=function() return {X=0,Y=0,Width=600,Height=500} end,
            Next=function() return 1 end,NextBreak=noop}
        package.loaded["Core/Dependencies"]={InputHandler=function() return false end,Redscript=function() return false end}
    ''')
    inputs = load("Core/Input")
    inputs.TypedText = lua.eval('function() return nativeText or "" end')
    inputs.KeyPressed = lua.eval("function() return false end")
    inputs.KeyName = lua.eval("function() return nil end")
    inputs.MousePos = lua.eval("function() return 0,0 end")
    inputs.IsAvailable = lua.eval("function() return true end")
    inputs.BeginText = inputs.EndText = lua.eval("function() end")
    lua.execute('''
        rowData={Id="test-row",Index=1,X=0,Y=0,Width=600,Height=36,Visible=true,
            Selected=false,Hovered=false,Held=false,Clicked=false,Activated=false}
        package.loaded["Widgets/Core/Widget"]={Begin=function(label)
            rowData.Label=label; return rowData end, Bindable=function() end}
        package.loaded["Panels/Sheet/Sheet"]={SheetOpen=function() return false end,
            SheetVisible=function() return false end,SheetTip=function() return "" end}
        package.loaded["Panels/InfoPanel/MapView"]={Fit=function() return {} end,Draw=function() end}
        package.loaded["Panels/InfoPanel/ImageView"]={Draw=function() end}
        package.loaded["Core/Icons"]={Get=function() return "↔" end}
    ''')
    draw = load("Core/Draw")
    draw.Refresh()
    return draw, inputs, load("Core/State"), load("Navigation/Navigation")
