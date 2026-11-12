local Logger = {}

local PREFIX = "[EasyTrainer] "
local s_Translator = nil

function Logger.SetTranslator(translate)
    s_Translator = translate
end

local function Display(message)
    if s_Translator then message = s_Translator(message) end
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
