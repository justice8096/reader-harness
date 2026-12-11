-- probe-numbers: mark every number in a text unit.
-- The reference Kind 1 tool used to prove each reader harness.
-- Lua strings are bytes; the contract counts Unicode code points, so
-- byte offsets are converted. Input must be valid UTF-8.
-- Works in Lua 5.1 and LuaJIT (KOReader), no libraries.

local M = { TOOL = { id = "probe-numbers", version = "0.1.0" } }

-- Number of code points in text[1 .. byte_pos - 1].
local function cp_before(text, byte_pos)
    local n = 0
    for i = 1, byte_pos - 1 do
        local b = text:byte(i)
        -- count every byte that is not a UTF-8 continuation byte
        if b < 0x80 or b >= 0xC0 then n = n + 1 end
    end
    return n
end

local function is_digit(b) return b and b >= 48 and b <= 57 end
local function is_sep(b) return b == 44 or b == 46 or b == 58 end -- , . :

-- Same rule as the regex [0-9]+([.,:][0-9]+)* in the other ports.
function M.find(text)
    local found = {}
    local i, len = 1, #text
    while i <= len do
        if is_digit(text:byte(i)) then
            local j = i
            while is_digit(text:byte(j + 1)) do j = j + 1 end
            while is_sep(text:byte(j + 1)) and is_digit(text:byte(j + 2)) do
                j = j + 2
                while is_digit(text:byte(j + 1)) do j = j + 1 end
            end
            found[#found + 1] = { i, j }
            i = j + 1
        else
            i = i + 1
        end
    end
    return found
end

function M.annotate(text, unit_id, _lang) -- the probe is language-blind
    local items = {}
    for _, r in ipairs(M.find(text)) do
        local s = cp_before(text, r[1])
        items[#items + 1] = {
            start = s,
            ["end"] = s + cp_before(text:sub(r[1], r[2]), #text:sub(r[1], r[2]) + 1),
            kind = "number",
            text = text:sub(r[1], r[2]),
            _bytes = { r[1], r[2] }, -- for the adapter; not part of the contract
        }
    end
    return {
        schema = "rh-annotation/1",
        tool = { id = M.TOOL.id, version = M.TOOL.version },
        unit = { id = unit_id or "unit", length = cp_before(text, #text + 1) },
        items = items,
    }
end

return M
