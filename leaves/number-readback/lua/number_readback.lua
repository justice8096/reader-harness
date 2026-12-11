-- number-readback: give every number on a page a read-back form.
-- Same rules as py/number_readback.py; ../cases.json keeps the ports in
-- agreement. Lua 5.1 / LuaJIT (KOReader), no libraries.
-- Lua strings are bytes; offsets returned are Unicode code points.
-- Numbers are handled as digit strings, so long numbers never lose precision.

local M = { TOOL = { id = "number-readback", version = "0.1.0" } }

local ONES = { [0] = "zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine",
    "ten", "eleven", "twelve", "thirteen", "fourteen", "fifteen", "sixteen",
    "seventeen", "eighteen", "nineteen" }
local TENS = { [2] = "twenty", [3] = "thirty", [4] = "forty", [5] = "fifty",
               [6] = "sixty", [7] = "seventy", [8] = "eighty", [9] = "ninety" }
local SCALES = { [0] = "", "thousand", "million", "billion", "trillion" }
local SEP_WORDS = { [","] = "comma", ["."] = "dot", [":"] = "colon", ["/"] = "slash" }

local function push(t, v) t[#t + 1] = v end

local function below_thousand(n, words)
    if n >= 100 then
        push(words, ONES[math.floor(n / 100)]); push(words, "hundred")
        n = n % 100
    end
    if n >= 20 then
        local w = TENS[math.floor(n / 10)]
        if n % 10 > 0 then w = w .. "-" .. ONES[n % 10] end
        push(words, w)
    elseif n > 0 then
        push(words, ONES[n])
    end
end

function M.digits(s)
    local words = {}
    for c in s:gmatch("%d") do push(words, ONES[tonumber(c)]) end
    return table.concat(words, " ")
end

function M.integer(s)
    if #s > 15 then return M.digits(s) end
    local trimmed = s:gsub("^0+", "")
    if trimmed == "" then return "zero" end
    -- split into groups of three from the right, as strings
    local groups = {}
    local i = #trimmed
    while i >= 1 do
        local j = math.max(1, i - 2)
        push(groups, tonumber(trimmed:sub(j, i)))
        i = j - 1
    end
    local words = {}
    for g = #groups, 1, -1 do
        if groups[g] > 0 then
            below_thousand(groups[g], words)
            if SCALES[g - 1] ~= "" then push(words, SCALES[g - 1]) end
        end
    end
    return table.concat(words, " ")
end

function M.group3(s, from_left)
    local out = {}
    if from_left then
        for i = 1, #s, 3 do push(out, s:sub(i, i + 2)) end
        return table.concat(out, " ")
    end
    local head = #s % 3
    if head == 0 then head = 3 end
    push(out, s:sub(1, head))
    for i = head + 1, #s, 3 do push(out, s:sub(i, i + 2)) end
    return table.concat(out, " ")
end

local function part(s)
    if #s > 1 and s:sub(1, 1) == "0" then return M.digits(s) end
    return M.integer(s)
end

-- returns kind, label, suggestion (or nil) for one matched number
function M.read(text)
    local nums, seps = {}, {}
    for num, sep in text:gmatch("(%d+)([.,:/]?)") do
        push(nums, num)
        if sep ~= "" then push(seps, sep) end
    end

    if #seps == 0 then
        if #text > 1 and text:sub(1, 1) == "0" then
            return "code", M.digits(text), (#text >= 5) and M.group3(text, true) or nil
        end
        return "number", M.integer(text), (#text >= 5) and M.group3(text) or nil
    end

    local comma_end = #seps
    if seps[#seps] == "." and #seps >= 2 then comma_end = #seps - 1 end
    local ok = comma_end > 0 and #nums[1] >= 1 and #nums[1] <= 3 and nums[1]:sub(1, 1) ~= "0"
    for k = 1, comma_end do
        if seps[k] ~= "," or #nums[k + 1] ~= 3 then ok = false end
    end
    if ok then
        local label = M.integer(table.concat(nums, "", 1, comma_end + 1))
        if comma_end < #seps then label = label .. " point " .. M.digits(nums[#nums]) end
        return "number", label, nil
    end

    if #seps == 1 and seps[1] == "." then
        return "number", part(nums[1]) .. " point " .. M.digits(nums[2]), nil
    end

    if #seps == 1 and seps[1] == ":" and (#nums[1] == 1 or nums[1]:sub(1, 1) ~= "0")
        and tonumber(nums[1]) <= 24 and #nums[2] == 2 and tonumber(nums[2]) < 60 then
        local h, m = M.integer(nums[1]), tonumber(nums[2])
        if m == 0 then return "number", h .. " o'clock", nil end
        if m < 10 then return "number", h .. " oh " .. ONES[m], nil end
        return "number", h .. " " .. M.integer(nums[2]), nil
    end

    local words = { part(nums[1]) }
    for k, sep in ipairs(seps) do
        push(words, SEP_WORDS[sep]); push(words, part(nums[k + 1]))
    end
    return "number", table.concat(words, " "), nil
end

local function cp_count(s)
    local n = 0
    for i = 1, #s do
        local b = s:byte(i)
        if b < 0x80 or b >= 0xC0 then n = n + 1 end
    end
    return n
end

local function is_digit(b) return b and b >= 48 and b <= 57 end
local function is_sep(b) return b == 44 or b == 46 or b == 58 or b == 47 end -- , . : /

function M.annotate(text, unit_id)
    local items = {}
    local i, len = 1, #text
    while i <= len do
        if is_digit(text:byte(i)) then
            local j = i
            while is_digit(text:byte(j + 1)) do j = j + 1 end
            while is_sep(text:byte(j + 1)) and is_digit(text:byte(j + 2)) do
                j = j + 2
                while is_digit(text:byte(j + 1)) do j = j + 1 end
            end
            local s = text:sub(i, j)
            local kind, label, suggestion = M.read(s)
            local start = cp_count(text:sub(1, i - 1))
            items[#items + 1] = {
                start = start, ["end"] = start + #s, -- digits and separators are one byte each
                kind = kind, text = s, label = label, suggestion = suggestion,
                _bytes = { i, j },
            }
            i = j + 1
        else
            i = i + 1
        end
    end
    return {
        schema = "rh-annotation/1",
        tool = { id = M.TOOL.id, version = M.TOOL.version },
        unit = { id = unit_id or "unit", length = cp_count(text) },
        items = items,
    }
end

return M
