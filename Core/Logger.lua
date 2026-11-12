local Logger = {}

local PREFIX = "[EasyTrainer] "

local function Display(message)
    local language = package.loaded["Core/Language"]
    if type(language) == "table" then message = language.Text(message) end
    return tostring(message)
end

function Logger.Log(message)
    local text = PREFIX .. Display(message)
    spdlog.info(text)
    print(text)
end

function Logger.Error(message)
    local text = PREFIX .. Display("Error: " .. tostring(message))
    spdlog.error(text)
    print(text)
end

return Logger
