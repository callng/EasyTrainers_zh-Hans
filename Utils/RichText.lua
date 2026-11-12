local Language = require("Core/Language")
local Draw = require("Core/Draw")

local RichText = {}

local function Push(runs, text, strong)
    if text == "" then return end

    local last = runs[#runs]
    if last and last.Strong == strong then
        last.Text = last.Text .. text
        return
    end
    table.insert(runs, { Text = text, Strong = strong })
end

local function Trim(paragraphs)
    while #paragraphs > 0 and #paragraphs[#paragraphs] == 0 do table.remove(paragraphs) end
    while #paragraphs > 0 and #paragraphs[1] == 0 do table.remove(paragraphs, 1) end
    return paragraphs
end

function RichText.Parse(text)
    text = Language.Text(text):gsub("\r", ""):gsub("<[Bb][Rr]%s*/?>", "\n"):gsub("{[^}]*}", "")

    local paragraphs = {}
    local depth = 0
    for line in (text .. "\n"):gmatch("(.-)\n") do
        local runs = {}
        local position = 1

        while true do
            local first, last, tag = line:find("<([^>]*)>", position)
            if not first then break end

            Push(runs, line:sub(position, first - 1), depth > 0)
            if tag:sub(1, 1) == "/" then
                depth = math.max(0, depth - 1)
            elseif tag:lower():find("^rich") then
                depth = depth + 1
            end
            position = last + 1
        end

        Push(runs, line:sub(position), depth > 0)
        if #runs == 1 and not runs[1].Text:find("%S") then runs = {} end
        table.insert(paragraphs, runs)
    end
    return Trim(paragraphs)
end

local function Words(runs)
    local words = {}
    local word = nil
    local space = false

    for _, run in ipairs(runs) do
        for character in run.Text:gmatch("[%z\1-\127\194-\244][\128-\191]*") do
            if character:match("^%s$") then
                word = nil
                space = true
            else
                -- Chinese has no spaces between words. Keep every UTF-8 character
                -- breakable, while English words and rich spans stay together.
                local wide = character:byte(1) >= 128
                if wide then word = nil end
                if not word then
                    word = { Space = space }
                    table.insert(words, word)
                    space = false
                end
                Push(word, character, run.Strong)
                if wide then word = nil end
            end
        end
    end
    return words
end

local function Append(line, x, text, strong, gap)
    local last = line[#line]
    if last and last.Strong == strong then
        last.Text = last.Text .. (gap and " " or "") .. text
        return
    end
    table.insert(line, { X = x, Text = text, Strong = strong })
end

function RichText.Layout(paragraphs, width, size)
    local _, lineHeight = Draw.TextSize("Ag", size, true)
    local space = Draw.TextSize(" ", size, true)
    local lines = {}

    for _, runs in ipairs(paragraphs) do
        local line = {}
        local x = 0

        for _, word in ipairs(Words(runs)) do
            local wordWidth = 0
            for _, part in ipairs(word) do
                part.Width = Draw.TextSize(part.Text, size, true)
                wordWidth = wordWidth + part.Width
            end

            local gap = #line > 0 and word.Space
            local start = x + (gap and space or 0)
            if #line > 0 and start + wordWidth > width then
                table.insert(lines, line)
                line = {}
                gap = false
                start = 0
            end

            x = start
            for index, part in ipairs(word) do
                if wordWidth <= width then
                    Append(line, x, part.Text, part.Strong, gap and index == 1)
                    x = x + part.Width
                else
                    -- Resource names and long English words can also exceed a
                    -- whole line. Split without losing their rich-text style.
                    for character in part.Text:gmatch("[%z\1-\127\194-\244][\128-\191]*") do
                        local characterWidth = Draw.TextSize(character, size, true)
                        if #line > 0 and x + characterWidth > width then
                            table.insert(lines, line)
                            line, x, gap = {}, 0, false
                        end
                        Append(line, x, character, part.Strong, gap and index == 1)
                        gap = false
                        x = x + characterWidth
                    end
                end
            end
        end
        table.insert(lines, line)
    end
    return lines, lineHeight
end

return RichText
