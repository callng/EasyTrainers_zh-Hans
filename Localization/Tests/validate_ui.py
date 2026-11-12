from support import ROOT, fixture, display_fixture

lua, lang, table, load = fixture()
draw, inputs, state, nav = display_fixture(lua, load)
find = lua.globals().FindHelper


def rendered():
    return [item.Text for item in lua.globals().rendered.values()]


def clear():
    lua.execute("rendered={}; measured={}")


# Measure, draw, wrap and truncate production display code at multiple text scales.
assert draw.TextSize("Infinite Stamina", 16)[0] == 64
draw.Text(0, 0, 1, "Infinite Stamina", 16)
assert rendered()[-1] == "无限耐力"
for size in (12, 16, 24, 36):
    for width in (48, 120, 320):
        source = "这是一段不含空格的中文长提示，用于检查换行和字符边界。" * 3
        lines = list(draw.WrapLines(source, width, size).values())
        assert "".join(lines) == source
        assert all(draw.TextSize(line, size, True)[0] <= width for line in lines)
        fitted = draw.FitText(source, width, size)
        assert draw.TextSize(fitted, size, True)[0] <= width
assert draw.FitText("中文", 1, 16) == ""
assert draw.FitText("Default", 400, 16, True) == "Default"
rich = load("Utils/RichText")
for source in ("中文<Rich>强调文字</>继续中文", "alpha <Rich>beta</> gamma", "verylongenglishwordwithoutspaces", "中文 English 中文"):
    paragraphs = rich.Parse(source)
    for width in (48, 96, 160):
        lines, height = rich.Layout(paragraphs, width, 16)
        parts = [part for line in lines.values() for part in line.values()]
        joined = "".join(part.Text for part in parts).replace(" ", "")
        assert joined == source.replace("<Rich>", "").replace("</>", "").replace(" ", ""), (source, joined)
        assert all(part.X + draw.TextSize(part.Text, 16, True)[0] <= width for part in parts)
        if "强调" in source:
            assert "".join(part.Text for part in parts if part.Strong) == "强调文字"
assert len(rich.Parse("<br/>甲<br/>乙<br/>")) == 2
print("Actual Draw/RichText: Chinese wrapping, rich spans, long words, scaling and UTF-8 truncation pass.")

# Native text goes through the real TextField, including clipboard and controls.
field = load("Widgets/Core/TextField")


def type_text(text):
    state.Time.Frame += 1
    lua.globals().nativeText = text
    return field.Update()


for source in ("中文测试", "🙂甲乙", "a" * 7 + "中", "中" * 100):
    field.Begin("entry", "", 8, None, False)
    type_text(source)
    assert field.Text() == source[:8]
    type_text("\b")
    assert field.Text() == source[:8][:-1]
    field.End()
field.Begin("entry", "原内容", 8, None, True)
lua.globals().clipboard = "中文\n粘贴🙂\t测试更多内容"
type_text("\x16")
assert field.Text() == "中文粘贴🙂测试更"
assert type_text("\r") == field.Result.Confirmed
assert type_text("\x1b") == field.Result.Cancelled
field.End()
row = lua.globals().rowData
entry = load("Widgets/InputText/InputText")
ref = table({"Value": "Default"})
clear()
entry.Draw("Name", ref, 8, "Empty")
assert "Default" in rendered() and ref.Value == "Default"
row.Selected = row.Activated = True
entry.Draw("Name", ref, 8, "Empty")
row.Activated = False
type_text("中文🙂输入")
state.Time.Frame += 1
lua.globals().nativeText = "\r"
assert entry.Draw("Name", ref, 8, "Empty") and ref.Value == "中文🙂输入"
search = load("Widgets/Search/Search")
query = table({"Value": ""})
row.Activated = True
search.Draw(query, "Search", 4)
row.Activated = False
state.Time.Frame += 1
lua.globals().nativeText = "椅子"
search.Draw(query, "Search", 4)
assert query.Value == "椅子"
state.Time.Frame += 1
lua.globals().nativeText = "\x1b"
search.Draw(query, "Search", 4)
assert query.Value == ""
assert search.Match("Cellphone", "手机") and search.Match("Cellphone", "CELLPHONE")
row.Selected = False
print("Actual input/search widgets: typing, paste, backspace, confirm, cancel, bilingual search and raw custom text pass.")

keybind = load("Widgets/KeyBind/KeyBind")
assert keybind.KeyName(0x26) == "上方向键"
assert keybind.KeyName(0x62) == "数字键盘 2"
assert keybind.KeyName(0x70) == "F1"
binding = table({"Keys": [0x11, 0x26], "Buttons": [inputs.Button.RightShoulder, inputs.Button.DpadRight]})
assert "方向键" in keybind.FormatBinding(binding)
original = list(binding.Keys.values()), list(binding.Buttons.values())
lang.Load("en")
assert keybind.KeyName(0x26) == lang.GetInputKey(0x26)
assert "D-Pad Right" in keybind.FormatBinding(binding)
lang.Load("zh-cn")
assert original == (list(binding.Keys.values()), list(binding.Buttons.values()))
lua.execute('''
    package.loaded["Panels/Sheet/Sheet"].TakeSheetResult=function() return sheetResult end
    package.loaded["Panels/Sheet/Sheet"].OpenSheet=function(id,label,items,index) sheetItems=items end
''')
dropdown = load("Widgets/Dropdown/Dropdown")
choices = table(["Weapons Vendor", "Ripperdoc Vendor"])
choice = table({"Value": 1})
row.Activated = True
dropdown.Draw("Category", choice, choices)
assert lua.globals().sheetItems[2].Label == "Ripperdoc Vendor"
row.Activated = False
lua.globals().sheetResult = 2
assert dropdown.Draw("Category", choice, choices) and choice.Value == 2
assert choices[2] == "Ripperdoc Vendor"
lua.globals().sheetResult = None
colorpicker = load("Widgets/ColorPicker/ColorPicker")
color = table({"R": 0, "G": 0, "B": 0, "A": 1})
assert colorpicker.FromHex("#12345678", color)
assert colorpicker.ToHex(color, True) == "#12345678" and color["红色"] is None
assert not colorpicker.FromHex("#中文", color)
print("Actual key names, binding values, dropdown indices and color channels pass.")

notifications = load("Panels/Notification/Notification")
notifications.Push("Removed 7 weapons", "success", 10)
queue = find(notifications.Draw, "s_Queue")
assert queue[1].Text == "已移除 7 件武器"
lang.Load("en")
assert queue[1].Text == "Removed 7 weapons"
lang.Load("zh-cn")
assert queue[1].Text == "已移除 7 件武器"
notifications.Draw()
tipbox = load("Panels/TipBox/TipBox")
clear()
tipbox.SetTip("500 available items")
tipbox.SetSuffix("Hotkey: Ctrl + H. Press F9 to rebind.")
tipbox.Draw()
assert any("500 件可用物品" in text for text in rendered())
assert any("快捷键" in text for text in rendered())
panel = load("Panels/InfoPanel/InfoPanel")
doc = table([{"Kind": "Title", "Text": "Weapons Vendor"},
             {"Kind": "Text", "Text": "中文长说明<Rich>强调文字</>" * 20},
             {"Kind": "Row", "Label": "Category", "Value": "Consumables"}])
for code, expected in [("zh-cn", "武器商人"), ("en", "Weapons Vendor"), ("zh-cn", "武器商人")]:
    lang.Load(code)
    clear()
    panel.Set(doc)
    panel.Draw()
    assert expected in rendered() and doc[1].Text == "Weapons Vendor"
lua.execute('package.loaded["Core/Session"]={}; package.loaded["Core/State"].Hotkeys={ToggleMenu={Keys={0x73},Buttons={}}}')
welcome = load("Panels/Welcome/Welcome")
content = find(welcome.Draw, "Content")
for code in ("zh-cn", "en", "zh-cn"):
    lang.Load(code)
    assert content().Title == lang.Get("welcome.title")
logger = lua.execute((ROOT / "Core/Logger.lua").read_text(encoding="utf-8"))
lua.execute('logs={}; spdlog={info=function(t) logs[#logs+1]=t end,error=function(t) logs[#logs+1]=t end};print=function() end')
logger.Error("EasyInputHandler couldn't be created: missing DLL")
assert "错误：无法创建 EasyInputHandler" in lua.globals().logs[1]
diagnostics = {
    "JsonHelper: replacing unreadable Config/Settings.json": "JSON 工具：正在替换无法读取的 Config/Settings.json",
    "Image: native texture error": "图片：native texture error",
    "Map: native texture error": "地图：native texture error",
    "Vehicle repair body failed: native error": "载具维修（车身）失败：native error",
    "Vehicle repair tires failed: native error": "载具维修（轮胎）失败：native error",
}
for code in ("zh-cn", "en", "zh-cn"):
    lang.Load(code)
    for source, expected in diagnostics.items():
        logger.Log(source)
        assert lua.globals().logs[len(lua.globals().logs)] == "[EasyTrainer] " + (source if code == "en" else expected)
print("Actual notifications, composed tips, info panels, welcome caches and error logs: Chinese/English/Chinese pass.")

# Keep data, query and game time unchanged while switching the language. A stale
# translated cache must refresh even when its usual data signature does not.
cache_lua, cache_lang, cache_table, cache_load = fixture()
cache_lua.execute('''
    package.loaded["Navigation/Submenu"]={Create=function(_,draw) return {Draw=draw} end}
    package.loaded["Widgets/Widgets"]={}
    package.loaded["Utils/Notify"]={}
    package.loaded["Features/World/World"]={}
    package.loaded["Features/World/Time"]={}
    package.loaded["Features/Vehicles/Performance"]={Ranges={}}
    package.loaded["Features/Weapons/Tuning"]={Ranges={}}
    package.loaded["Features/Teleports/Teleports"]={Sorts={"Name","Distance"},
        Filtered=function(list) return list end}
    package.loaded["Features/Teleports/MapPins"]={}
    package.loaded["Features/Weapons/Weapons"]={}
    package.loaded["Features/Weapons/Catalog"]={CLASSES={}}
    package.loaded["Features/Weapons/Arsenal"]={ACTIONS={},SLOTS=3}
    package.loaded["View/Weapons/WeaponItemInfo"]={}
    package.loaded["Features/WorldEditor/WorldEditor"]={}
    package.loaded["Features/WorldEditor/PropSpawner"]={}
    package.loaded["Features/WorldEditor/Editing"]={}
    package.loaded["View/Vehicles/VehicleInfo"]={}
    package.loaded["Features/WorldEditor/VehicleCatalog"]={Search=function() return {} end}
    package.loaded["Features/Vehicles/Vehicles"]={}
    package.loaded["Features/Vehicles/Catalog"]={Browsable={},CLASSES={}}
    package.loaded["Features/Vehicles/Garage"]={}
    package.loaded["Features/Teleports/Locations"]={}
    package.loaded["Features/Items/Items"]={Catalog={Version=1,STANDARD=0},BrowserState={ACTIONS={}}}
    package.loaded["View/Items/ItemInfo"]={}
    package.loaded["Widgets/Widgets"].Break=function() end
    package.loaded["Widgets/Widgets"].Tip=function() end
    package.loaded["Widgets/Widgets"].HoldButton=function() return false end
    package.loaded["Widgets/Widgets"].Dropdown=function(label,_,items) dropdowns[label]=items end
''')
cache_find = cache_lua.globals().FindHelper
clock = cache_find(cache_load("View/World/TimeView"), "Shown")
vehicle_summary = cache_find(cache_load("View/Vehicles/PerformanceView"), "Summary")
weapon_summary = cache_find(cache_load("View/Weapons/TuningView"), "Summary")
sort_items = cache_find(cache_load("View/Teleports/TeleportSettingsView"), "SortItems")
map_view = cache_load("View/Teleports/MapPinsView")
weapon_view = cache_load("View/Weapons/WeaponItemsView")
slots = cache_find(weapon_view, "SlotLabels")
tiers = cache_find(weapon_view, "Tiers")
weapon_visible = cache_find(weapon_view, "Visible")
type_page = cache_find(cache_find(weapon_view, "LINKS")[1].Menu, "TypePage")
item_view = cache_load("View/Items/ItemBrowserView")
qualities = cache_find(item_view.Search, "Qualities")
item_visible = cache_find(item_view.Search, "Visible")
fleet = cache_find(cache_load("View/Vehicles/BrowserView").Garage, "Fleet")
location_info = cache_find(cache_load("View/Teleports/LocationsView").Row, "Info")
pin_info = cache_find(map_view.Row, "PinInfo")
distances = cache_load("Features/Teleports/Distances")
spawn_view = cache_load("View/WorldEditor/SpawnPropsView")
results = cache_find(spawn_view, "Results")
query = cache_find(spawn_view, "s_State")
query.Query = "椅子"
prop_catalog = cache_load("Features/WorldEditor/PropCatalog")
vehicle_preset = cache_table({"Values": {"EnginePower": 2, "RearGrip": 3}})
weapon_preset = cache_table({"Values": {"Damage": 150, "FireRate": 200}})
map_owner, map_points = cache_table({}), cache_table([])
item_list = cache_table([{"Id": "same item", "Order": 1, "Quality": 1, "QualityName": "Tier 1", "Weight": 1}])
weapon_list = cache_table([{"Id": "same weapon", "Order": 1, "Tier": "Tier 1", "Weight": 1}])
item_page = cache_table({"Quality": 1, "Title": "same list"})
weapon_page = cache_table({"Tier": 1, "Class": 1, "Title": "same list"})
item_page.Build = cache_lua.eval("function(list) return function() return list end end")(item_list)
weapon_page.Build = cache_lua.eval("function(list) return function() return list end end")(weapon_list)
location = cache_table({"Name": "same location", "Category": "same category", "District": "same district", "Area": "same area", "Creator": "same author"})
pin = cache_table({"Name": "same pin", "Kind": "same kind", "District": "same district", "Status": "undiscovered"})
spot = cache_table({"X": 1200, "Y": 0, "Z": 0})
distances.Update(cache_table({"x": 0, "y": 0, "z": 0}), cache_table([[spot]]), True)
same_type_page = type_page("Pistol")
for code in ("zh-cn", "en", "zh-cn"):
    cache_lang.Load(code)
    assert clock(9, 0, 0).Text12 == "09:00:00 " + ("AM" if code == "en" else "上午")
    assert vehicle_summary(vehicle_preset) == cache_lang.Tip("vehicles.performance.presets.summary", cache_table({"power": "2.0", "grip": "3.0"}))
    assert weapon_summary(weapon_preset) == cache_lang.Tip("weapons.tuning.presets.summary", cache_table({"damage": "150", "firerate": "200"}))
    assert sort_items()[1].Label == cache_lang.Get("teleports.sorts.name.label")
    assert map_view.Overview(map_owner, "same title", map_points)[1].Text == cache_lang.Get("teleports.info.map")
    assert slots()[1] == cache_lang.Tip("weapons.items.loadout.slot", cache_table({"slot": 1}))
    assert len(results()) == (0 if code == "en" else len(prop_catalog.Search("椅子")))
    cache_lua.execute("dropdowns={}")
    fleet()
    assert cache_lua.globals().dropdowns[cache_lang.Get("vehicles.garage.filter.label")][1].Label == cache_lang.Get("vehicles.filters.all")
    assert location_info(location)[4].Label == cache_lang.Get("teleports.info.district")
    assert pin_info(pin)[4].Label == cache_lang.Get("teleports.info.district")
    assert distances.Text(spot) == ("1.2 km" if code == "en" else "1.2 千米")
    assert qualities(item_page, item_list)[1].Label == cache_lang.Get("items.filters.all")
    assert tiers(weapon_page, weapon_list)[1].Label == cache_lang.Get("weapons.items.filters.all")
    item_page.Quality = weapon_page.Tier = 2
    assert len(item_visible(item_page)) == len(weapon_visible(weapon_page)) == 1
    assert item_page.Quality == weapon_page.Tier == 2
    assert item_page.Heading == cache_lang.Tip("items.count", cache_table({"count": 1, "title": "same list"}))
    assert weapon_page.Heading == cache_lang.Tip("weapons.items.count", cache_table({"count": 1, "title": "same list"}))
    assert same_type_page.Tip == cache_lang.Tip("weapons.items.types.row", cache_table({"type": "Pistol"}))
print("Actual paused clock, preset summaries, sort labels, weapon slots, map overview and prop-search caches: language switching pass.")
print("Actual vehicle filters, item/weapon lists, tier selections, teleport details and stationary distances: language switching pass.")

# Execute the real entry point: native input diagnostics must use the saved
# language, and an absent settings file must keep the fresh-install default.
for saved, expected in [(None, "zh-cn"), ({"Language": {"Code": "en"}}, "en"),
                        ({"Language": {"Code": "zh-cn"}}, "zh-cn"),
                        ({"Language": {"Code": "missing-language"}}, "en")]:
    boot_lua, boot_lang, boot_table, boot_load = fixture()
    boot_lang.Load("en")
    boot_lua.globals().SavedSettings = boot_table(saved)
    boot_lua.execute('''
        events={}
        registerForEvent=function(name,callback) events[name]=callback end
        package.loaded["Core/JsonHelper"].ReadOptional=function(path)
            assert(path=="Config/Settings.json"); return SavedSettings
        end
        package.loaded["Core/Input"]={Initialize=function() inputLanguage=Language.GetCurrentCode() end}
        package.loaded["Core/State"]={}
        package.loaded["Features/Settings/Settings"]={Initialize=function() settingsReady=true end}
        package.loaded["Features/Features"]={Initialize=function() assert(settingsReady) end}
        package.loaded["Render"]={Initialize=function() end}
        package.loaded["View/MainMenu"]={Root=function() return {} end}
    ''')
    entry_point = boot_lua.execute((ROOT / "init.lua").read_text(encoding="utf-8"))
    boot_lua.globals().events["onInit"]()
    assert entry_point.Version == "2.4.1" and boot_lua.globals().inputLanguage == expected
print("Actual startup: default Chinese, saved language, fallback and diagnostic initialization order pass.")
