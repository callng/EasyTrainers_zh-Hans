import json
import re
from support import ROOT, fixture, display_fixture

lua, lang, table, load = fixture()
draw, inputs, state, nav = display_fixture(lua, load)
find = lua.globals().FindHelper
zh = json.loads((ROOT / "lang/zh-cn.json").read_text(encoding="utf-8"))

# Exhaustively visit the source catalog, not only representative search hits.
rows = load("Data/PropCatalog")
catalog = load("Features/WorldEditor/PropCatalog")
catalog.Load()
assert catalog.Count() == len(rows) == 9782
raw = {row[4]: (row[1], row[2], row[3]) for row in rows.values()}
count = 0
for category in catalog.GetCategories().values():
    assert category.Name in zh["_text"]
    for group in category.Groups.values():
        assert group.Name in zh["_text"]
        for entry in group.Props.values():
            count += 1
            assert entry.Name in zh["_text"], entry.Name
            assert (entry.Name, entry.Category, entry.Group) == raw[entry.Path]
assert count == 9782
for query in ("chair", "椅子", "荒坂", "广告", "螳螂刀"):
    assert len(catalog.Search(query)) > 0, query
english = [entry.Path for entry in catalog.Search("chair").values()]
lang.Load("en")
assert len(catalog.Search("椅子")) == 0
assert [entry.Path for entry in catalog.Search("chair").values()] == english
lang.Load("zh-cn")
assert len(catalog.Search("椅子")) > 0
print("All 9,782 prop records, names, groups and resource paths preserved; bilingual search/cache pass.")

# Load the real new fact reader against the actual JSON files, without game calls.
lua.execute('''
    local Language = require("Core/Language")
    notifications={}
    local function note(t) notifications[#notifications+1]=Language.Text(t) end
    package.loaded["Utils/Notify"]={Info=note,Success=note,Warning=note,Error=note}
    json={decode=function(text) return DecodeJson(text) end}
''')
lua.globals().DecodeJson = lambda text: table(json.loads(text))
gamefacts = load("Features/World/GameFacts")
gamefacts.LoadAll()
while gamefacts.Busy():
    gamefacts.Load()
assert gamefacts.Total == gamefacts.LoadedCount == len(gamefacts.All) == 13355
groups = set()
for category in gamefacts.Categories.values():
    source = json.loads((ROOT / f"Config/GameFacts/{category.File}.json").read_text(encoding="utf-8"))
    assert list(category.Sources.values()) == source["Sources"]
    for group, raw_group in zip(category.Groups.values(), source["Groups"]):
        groups.add(group.Name)
        assert group.Name == raw_group["Name"]
        assert group.Name in zh["_text"] or re.fullmatch(r"mq\d+", group.Name), group.Name
        for fact, row in zip(group.Facts.values(), raw_group["Facts"]):
            assert (fact.Name, fact.Seen, fact.Sets, fact.Checks) == tuple(row[:4])
            assert list(fact.SetIn.values()) == row[4]
            assert list(fact.CheckedIn.values()) == row[5]
facts = load("Features/World/Facts")
lua.execute('''
    package.loaded["Navigation/Submenu"]={Create=function(title,draw) return {Title=title,Draw=draw} end}
    package.loaded["Widgets/Widgets"]={SearchMatch=require("Widgets/Search/Search").Match}
''')
view = load("View/World/FactsView")
matches = find(view.Menu, "Matches")
info = find(view.Menu, "GameFactInfo")
query = find(view.Menu, "s_AllSearch")
query.Query = "梦继续"
results = matches(query, gamefacts.All, gamefacts.Version)
assert len(results) > 0
fact = results[1]
for code in ("zh-cn", "en", "zh-cn"):
    lang.Load(code)
    doc = info(fact)
    assert doc[1].Text == lang.Get("facts.all.categories." + fact.Category.Key + ".label")
    assert doc[2].Text == fact.Name
    assert len(matches(query, gamefacts.All, gamefacts.Version)) == (0 if code == "en" else len(results))
print(f"All {gamefacts.Total:,} fact identifiers, values and sources preserved; {len(groups)} group names, bilingual search and info caches pass.")

# Draw the new censorship toggle through the real menu and Ref setter.
lua.execute('''
    local widgets = require("Widgets/Widgets")
    widgets.Toggle = function(label, ref) factToggles[#factToggles+1] = {Label=label, Ref=ref} end
    widgets.Tip = function(text) factTips[#factTips+1] = text end
    widgets.Info = function() end
''')
menus = find(view.Menu, "s_Menus")
facts.Values["censorship_nudity"] = 0
facts.Values["censorship_suggestive"] = 1
for code in ("zh-cn", "en", "zh-cn"):
    lang.Load(code)
    lua.execute("factToggles, factTips = {}, {}")
    menus.censorship.Draw()
    toggle = lua.globals().factToggles[1]
    assert toggle.Label == lang.Get("facts.keep.label")
    assert lua.globals().factTips[1] == lang.Get("facts.keep.tip")
    toggle.Ref.Value = True
    assert facts.KeepCensorship
    assert facts.Kept["censorship_nudity"] == 0
    assert facts.Kept["censorship_suggestive"] == 1
    toggle.Ref.Value = False
    assert not facts.KeepCensorship and len(list(facts.Kept.items())) == 0
print("Actual censorship menu toggle, help and stored fact IDs/values: Chinese/English pass.")

# Check all location fields and every fallback variant from upstream map filters.
locations = json.loads((ROOT / "Config/Locations.json").read_text(encoding="utf-8-sig"))
location_count = 0
for creator in locations["creators"]:
    for location in creator["locations"]:
        location_count += 1
        for key in ("name", "category", "district", "area", "place"):
            if location.get(key) and re.search("[A-Za-z]", location[key]):
                assert lang.Text(location[key]) != location[key], (key, location[key])
lua.execute('package.loaded["Utils/GameText"]={FromName=function() return nil end}')
pins = load("Features/Teleports/MapPins")
label = find(pins.Collect, "VariantLabel")
lua.execute('MappinUIUtils={MappinToString=function() return "missing" end}')
source = (ROOT / "Features/Teleports/MapPins.lua").read_text(encoding="utf-8")
variants = set(re.findall(r'"(\w+Variant)"', source))
for variant in variants:
    readable = label(variant, 1)
    assert lang.Text(readable) != readable, (variant, readable)
assert lang.Format("%s Apartment", "Northside") == "北区公寓"
assert lang.Format("%s Front Desk", "Japantown") == "日本街前台"
pins.Ready = True
lang.Load("en")
assert not pins.Ready
lang.Load("zh-cn")
print(f"All {location_count} teleport locations and {len(variants)} map fallback variants covered; language reset pass.")

# Execute current clipboard operations, including skipped clauses and raw scene data.
lua.execute('''
    package.loaded["Features/WorldEditor/Selection"]={GetAll=function() return {{Entity="one"},{Entity="two"}} end,Clear=function() end}
    package.loaded["Features/WorldEditor/PropSpawner"]={Delete=function(e) return e=="one" end}
    package.loaded["Features/WorldEditor/Layout"]={WithChildren=function(items) return items end,
        Capture=function() return {Items={{Name="Cellphone"},{Name="Other"}}},1 end,
        Target=function() return {} end,OffsetTo=function() return {} end,
        Spawn=function(layout) pasted=layout; return 2 end,SelectRoot=function() end}
    notifications={}
''')
clipboard = load("Features/WorldEditor/Clipboard")
assert clipboard.CopyItems(table([]))
assert "已复制 2 个物件" in lua.globals().notifications[1]
assert "已跳过" in lua.globals().notifications[1]
clipboard.DeleteSelection()
assert "已删除 1 个物件" in lua.globals().notifications[2]
assert lang.Get("notify.worldeditor.delete.kept") in lua.globals().notifications[2]
clipboard.Paste()
assert "已粘贴 2 个物件" in lua.globals().notifications[3]
assert lua.globals().pasted.Items[1].Name == "Cellphone"

# Rendering helpers remain private; use Lua debug upvalues to inspect their real output.
lua.execute('''
    for _,name in ipairs({"Controls","Physics","Entities","FreeCam","Inspector","Picker","Grab","Grabbables","Attachments","Scene","ContextMenu"}) do
        package.loaded["Features/WorldEditor/"..name]={}
    end
''')
hud = load("Features/WorldEditor/Hud")
prepare = find(hud.Draw, "Prepare")
draw_helpers = find(hud.Draw, "Draw")
for code, expected in (("zh-cn", "世界编辑器"), ("en", "World Editor"), ("zh-cn", "世界编辑器")):
    lang.Load(code)
    row = table([{"Text": "World Editor", "Color": "Text", "Gap": 0}])
    prepare(row, 16)
    assert expected in list(lua.globals().measured.values())
    draw_helpers.TextCentered(0, 0, 400, 40, 1, "World Editor", 16)
    assert lua.globals().rendered[len(lua.globals().rendered)].Text == expected
print("Actual editor copy/delete/paste, skipped details and HUD measurement/drawing pass.")
