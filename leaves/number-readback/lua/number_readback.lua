-- number-readback: give every number on a page a read-back form.
-- Same rules as py/number_readback.py (the reference); ../cases.json keeps
-- the ports in agreement. Languages: en, fr (1990 spelling), es (Panama
-- style: decimal point), es-ES (decimal comma).
-- Lua 5.1 / LuaJIT (KOReader), no libraries. Strings are UTF-8 bytes;
-- offsets returned are Unicode code points.

local M = { TOOL = { id = "number-readback", version = "0.2.0" } }

local NBSP, NNBSP = "\194\160", "\226\128\175" -- U+00A0, U+202F

local function push(t, v) t[#t + 1] = v end
local function floor(x) return math.floor(x) end

-- ---------------------------------------------------------------- English
local EN_ONES = { [0] = "zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine",
    "ten", "eleven", "twelve", "thirteen", "fourteen", "fifteen", "sixteen",
    "seventeen", "eighteen", "nineteen" }
local EN_TENS = { [2] = "twenty", [3] = "thirty", [4] = "forty", [5] = "fifty",
                  [6] = "sixty", [7] = "seventy", [8] = "eighty", [9] = "ninety" }
local EN_SCALES = { [0] = "", "thousand", "million", "billion", "trillion" }

local function en_below_thousand(n, words)
    if n >= 100 then
        push(words, EN_ONES[floor(n / 100)]); push(words, "hundred")
        n = n % 100
    end
    if n >= 20 then
        local w = EN_TENS[floor(n / 10)]
        if n % 10 > 0 then w = w .. "-" .. EN_ONES[n % 10] end
        push(words, w)
    elseif n > 0 then
        push(words, EN_ONES[n])
    end
end

local function en_integer(n)
    if n == 0 then return "zero" end
    local groups = {}
    while n > 0 do push(groups, n % 1000); n = floor(n / 1000) end
    local words = {}
    for g = #groups, 1, -1 do
        if groups[g] > 0 then
            en_below_thousand(groups[g], words)
            if EN_SCALES[g - 1] ~= "" then push(words, EN_SCALES[g - 1]) end
        end
    end
    return table.concat(words, " ")
end

local function en_time(h, m)
    local hw = en_integer(h)
    if m == 0 then return hw .. " o'clock" end
    if m < 10 then return hw .. " oh " .. EN_ONES[m] end
    return hw .. " " .. en_integer(m)
end

-- ---------------------------------------------------------------- French (1990 reform)
local FR_ONES = { [0] = "zéro", "un", "deux", "trois", "quatre", "cinq", "six", "sept", "huit", "neuf",
    "dix", "onze", "douze", "treize", "quatorze", "quinze", "seize" }
local FR_TENS = { [2] = "vingt", [3] = "trente", [4] = "quarante", [5] = "cinquante", [6] = "soixante" }

local function fr_below_hundred(n, final)
    if final == nil then final = true end
    if n <= 16 then return FR_ONES[n] end
    if n < 20 then return "dix-" .. FR_ONES[n - 10] end
    if n < 70 then
        local t, u = floor(n / 10), n % 10
        if u == 0 then return FR_TENS[t] end
        if u == 1 then return FR_TENS[t] .. "-et-un" end
        return FR_TENS[t] .. "-" .. FR_ONES[u]
    end
    if n < 80 then
        local rest = n - 60
        if rest == 11 then return "soixante-et-onze" end
        return "soixante-" .. fr_below_hundred(rest)
    end
    if n == 80 then return final and "quatre-vingts" or "quatre-vingt" end
    return "quatre-vingt-" .. fr_below_hundred(n - 80)
end

local function fr_below_thousand(n, final)
    if final == nil then final = true end
    local h, r = floor(n / 100), n % 100
    local parts = {}
    if h == 1 then
        push(parts, "cent")
    elseif h > 1 then
        push(parts, FR_ONES[h] .. "-cent" .. ((r == 0 and final) and "s" or ""))
    end
    if r > 0 or #parts == 0 then push(parts, fr_below_hundred(r, final)) end
    return table.concat(parts, "-")
end

local function fr_integer(n)
    if n == 0 then return "zéro" end
    local trillions = floor(n / 1e12)
    local rest = n - trillions * 1e12
    local billions = floor(rest / 1e9); rest = rest - billions * 1e9
    local millions = floor(rest / 1e6); rest = rest - millions * 1e6
    local thousands, units = floor(rest / 1000), rest % 1000
    local words = {}
    if trillions > 0 then push(words, fr_below_thousand(trillions) .. " billion" .. (trillions > 1 and "s" or "")) end
    if billions > 0 then push(words, fr_below_thousand(billions) .. " milliard" .. (billions > 1 and "s" or "")) end
    if millions > 0 then push(words, fr_below_thousand(millions) .. " million" .. (millions > 1 and "s" or "")) end
    local tail = {}
    if thousands == 1 then
        push(tail, "mille")
    elseif thousands > 0 then
        push(tail, fr_below_thousand(thousands, false) .. "-mille")
    end
    if units > 0 then push(tail, fr_below_thousand(units)) end
    if #tail > 0 then push(words, table.concat(tail, "-")) end
    return table.concat(words, " ")
end

local function fr_hours(h)
    if h == 1 then return "une heure" end
    local w = fr_integer(h)
    if w:sub(-6) == "-et-un" then w = w:sub(1, -3) .. "une" end
    return w .. " heures"
end

local function fr_time(h, m)
    if m == 0 then return fr_hours(h) end
    return fr_hours(h) .. " " .. fr_integer(m)
end

-- ---------------------------------------------------------------- Spanish
local ES_ONES = { [0] = "cero", "uno", "dos", "tres", "cuatro", "cinco", "seis", "siete", "ocho", "nueve",
    "diez", "once", "doce", "trece", "catorce", "quince", "dieciséis", "diecisiete",
    "dieciocho", "diecinueve", "veinte", "veintiuno", "veintidós", "veintitrés",
    "veinticuatro", "veinticinco", "veintiséis", "veintisiete", "veintiocho", "veintinueve" }
local ES_TENS = { [3] = "treinta", [4] = "cuarenta", [5] = "cincuenta", [6] = "sesenta",
                  [7] = "setenta", [8] = "ochenta", [9] = "noventa" }
local ES_HUNDREDS = { "ciento", "doscientos", "trescientos", "cuatrocientos", "quinientos",
                      "seiscientos", "setecientos", "ochocientos", "novecientos" }

local function es_below_hundred(n)
    if n < 30 then return ES_ONES[n] end
    local t, u = floor(n / 10), n % 10
    if u > 0 then return ES_TENS[t] .. " y " .. ES_ONES[u] end
    return ES_TENS[t]
end

local function es_below_thousand(n)
    local h, r = floor(n / 100), n % 100
    if h == 1 and r == 0 then return "cien" end
    local parts = {}
    if h > 0 then push(parts, ES_HUNDREDS[h]) end
    if r > 0 or #parts == 0 then push(parts, es_below_hundred(r)) end
    return table.concat(parts, " ")
end

local function es_apocope(words)
    if words:sub(-9) == "veintiuno" then return words:sub(1, -10) .. "veintiún" end
    if words == "uno" or words:sub(-4) == " uno" then return words:sub(1, -4) .. "un" end
    return words
end

local function es_below_million(n)
    local thousands, units = floor(n / 1000), n % 1000
    local parts = {}
    if thousands == 1 then
        push(parts, "mil")
    elseif thousands > 0 then
        push(parts, es_apocope(es_below_thousand(thousands)) .. " mil")
    end
    if units > 0 or #parts == 0 then push(parts, es_below_thousand(units)) end
    return table.concat(parts, " ")
end

local function es_integer(n)
    if n == 0 then return "cero" end
    local trillions = floor(n / 1e12)
    local rest = n - trillions * 1e12
    local millions = floor(rest / 1e6)
    local units = rest - millions * 1e6
    local words = {}
    if trillions > 0 then
        push(words, trillions == 1 and "un billón" or (es_apocope(es_below_million(trillions)) .. " billones"))
    end
    if millions > 0 then
        push(words, millions == 1 and "un millón" or (es_apocope(es_below_million(millions)) .. " millones"))
    end
    if units > 0 then push(words, es_below_million(units)) end
    return table.concat(words, " ")
end

local function es_time(h, m)
    local hw = (h == 1 and "una") or (h == 21 and "veintiuna") or es_integer(h)
    if m == 0 then return hw .. " en punto" end
    if m < 10 then return hw .. " cero " .. ES_ONES[m] end
    return hw .. " " .. es_integer(m)
end

-- ---------------------------------------------------------------- languages
local LANGS = {
    en = { ones = EN_ONES, integer = en_integer, time = en_time, decimal = ".", groups = { [","] = true },
           spaces = false, point = "point", h_times = false,
           seps = { [","] = "comma", ["."] = "dot", [":"] = "colon", ["/"] = "slash" } },
    fr = { ones = FR_ONES, integer = fr_integer, time = fr_time, decimal = ",",
           groups = { [" "] = true, [NBSP] = true, [NNBSP] = true }, spaces = true, point = "virgule", h_times = true,
           seps = { [","] = "virgule", ["."] = "point", [":"] = "deux-points", ["/"] = "barre oblique",
                    [" "] = "espace", [NBSP] = "espace", [NNBSP] = "espace" } },
    es = { ones = ES_ONES, integer = es_integer, time = es_time, decimal = ".", groups = { [","] = true },
           spaces = false, point = "punto", h_times = false,
           seps = { [","] = "coma", ["."] = "punto", [":"] = "dos puntos", ["/"] = "barra" } },
    ["es-ES"] = { ones = ES_ONES, integer = es_integer, time = es_time, decimal = ",",
           groups = { ["."] = true, [" "] = true, [NBSP] = true, [NNBSP] = true }, spaces = true, point = "coma",
           h_times = false,
           seps = { [","] = "coma", ["."] = "punto", [":"] = "dos puntos", ["/"] = "barra",
                    [" "] = "espacio", [NBSP] = "espacio", [NNBSP] = "espacio" } },
}
M.LANGS = LANGS

function M.resolve_lang(tag)
    local t = tostring(tag or "en"):gsub("^%s+", ""):gsub("%s+$", ""):gsub("_", "-"):lower()
    if t:sub(1, 2) == "fr" then return "fr" end
    if t == "es-es" then return "es-ES" end
    if t:sub(1, 2) == "es" then return "es" end
    return "en"
end

-- ---------------------------------------------------------------- shared rules
function M.digits(s, lang)
    local ones = LANGS[lang or "en"].ones
    local words = {}
    for c in s:gmatch("%d") do push(words, ones[tonumber(c)]) end
    return table.concat(words, " ")
end

function M.integer(s, lang)
    lang = lang or "en"
    if #s > 15 then return M.digits(s, lang) end
    return LANGS[lang].integer(tonumber(s))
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

local function part(s, lang)
    if #s > 1 and s:sub(1, 1) == "0" then return M.digits(s, lang) end
    return M.integer(s, lang)
end

local function is_clock(h, m)
    return (#h == 1 or h:sub(1, 1) ~= "0") and tonumber(h) <= 24 and #m == 2 and tonumber(m) < 60
end

-- Separator at byte i of s: returns the separator string, or nil.
local function sep_at(s, i)
    local c = s:sub(i, i)
    if c == "." or c == "," or c == ":" or c == "/" or c == " " then return c end
    if s:sub(i, i + 1) == NBSP then return NBSP end
    if s:sub(i, i + 2) == NNBSP then return NNBSP end
    return nil
end

-- Split a matched number into digit runs and the separators between them.
local function split_number(s)
    local nums, seps = {}, {}
    local i = 1
    while i <= #s do
        local j = i
        while s:sub(j, j):match("%d") do j = j + 1 end
        push(nums, s:sub(i, j - 1))
        if j > #s then break end
        local sep = sep_at(s, j)
        push(seps, sep)
        i = j + #sep
    end
    return nums, seps
end

-- returns kind, label, suggestion (or nil) for one matched number
function M.read(text, lang)
    lang = lang or "en"
    local cfg = LANGS[lang]

    if cfg.h_times and text:find("h", 1, true) then
        local h, m = text:match("^(%d+)h(%d*)$")
        if m == "" then
            if #h == 1 or h:sub(1, 1) ~= "0" then return "number", fr_hours(tonumber(h)), nil end
            return "number", M.digits(h, lang) .. " h", nil
        end
        if is_clock(h, m) then return "number", cfg.time(tonumber(h), tonumber(m)), nil end
        return "number", part(h, lang) .. " h " .. part(m, lang), nil
    end

    local nums, seps = split_number(text)

    if #seps == 0 then
        if #text > 1 and text:sub(1, 1) == "0" then
            return "code", M.digits(text, lang), (#text >= 5) and M.group3(text, true) or nil
        end
        return "number", M.integer(text, lang), (#text >= 5) and M.group3(text) or nil
    end

    local group_end = #seps
    if seps[#seps] == cfg.decimal and #seps >= 2 then group_end = #seps - 1 end
    local ok = group_end > 0 and #nums[1] >= 1 and #nums[1] <= 3 and nums[1]:sub(1, 1) ~= "0"
    for k = 1, group_end do
        if not cfg.groups[seps[k]] or seps[k] ~= seps[1] or #nums[k + 1] ~= 3 then ok = false end
    end
    if ok then
        local label = M.integer(table.concat(nums, "", 1, group_end + 1), lang)
        if group_end < #seps then label = label .. " " .. cfg.point .. " " .. M.digits(nums[#nums], lang) end
        return "number", label, nil
    end

    if #seps == 1 and seps[1] == cfg.decimal then
        return "number", part(nums[1], lang) .. " " .. cfg.point .. " " .. M.digits(nums[2], lang), nil
    end

    if #seps == 1 and seps[1] == ":" and is_clock(nums[1], nums[2]) then
        return "number", cfg.time(tonumber(nums[1]), tonumber(nums[2])), nil
    end

    local words = { part(nums[1], lang) }
    for k, sep in ipairs(seps) do
        push(words, cfg.seps[sep]); push(words, part(nums[k + 1], lang))
    end
    return "number", table.concat(words, " "), nil
end

-- ---------------------------------------------------------------- scanning
local function cp_count(s)
    local n = 0
    for i = 1, #s do
        local b = s:byte(i)
        if b < 0x80 or b >= 0xC0 then n = n + 1 end
    end
    return n
end

local function is_digit(b) return b and b >= 48 and b <= 57 end
local function is_ascii_alnum(b)
    return b and ((b >= 48 and b <= 57) or (b >= 65 and b <= 90) or (b >= 97 and b <= 122))
end

-- Letter or digit right after an "h" ends the time ("9h" yes, "9hab" no).
-- U+00C0..U+00FF is bytes C3 80..C3 BF, as in the Python class [À-ÿ].
local function blocks_h(s, i)
    local b = s:byte(i)
    if is_ascii_alnum(b) then return true end
    if b == 0xC3 then
        local b2 = s:byte(i + 1)
        return b2 ~= nil and b2 >= 0x80 and b2 <= 0xBF
    end
    return false
end

-- End byte of a number starting at i (a digit).
local function match_at(s, i, cfg)
    if cfg.h_times then
        for k = i + 1, i, -1 do -- one or two hour digits, longest first
            local ok = true
            for x = i, k do if not is_digit(s:byte(x)) then ok = false end end
            if ok and s:sub(k + 1, k + 1) == "h" then
                if is_digit(s:byte(k + 2)) and is_digit(s:byte(k + 3)) and not is_digit(s:byte(k + 4)) then
                    return k + 3
                end
                if not blocks_h(s, k + 2) then return k + 1 end
            end
        end
    end
    local j = i
    while is_digit(s:byte(j + 1)) do j = j + 1 end
    while true do
        local sep = sep_at(s, j + 1)
        local after = sep and j + 1 + #sep
        local ok = false
        if sep == "." or sep == "," or sep == ":" or sep == "/" then
            ok = is_digit(s:byte(after))
        elseif cfg.spaces and (sep == NBSP or sep == NNBSP) then
            ok = is_digit(s:byte(after))
        elseif cfg.spaces and sep == " " then
            ok = is_digit(s:byte(after)) and is_digit(s:byte(after + 1)) and is_digit(s:byte(after + 2))
                 and not is_digit(s:byte(after + 3))
        end
        if not ok then break end
        j = after
        while is_digit(s:byte(j + 1)) do j = j + 1 end
    end
    return j
end

function M.annotate(text, unit_id, lang_tag)
    local lang = M.resolve_lang(lang_tag)
    local cfg = LANGS[lang]
    local items = {}
    local i, len = 1, #text
    -- code points before byte `seen`, kept as a running count so a page
    -- with many numbers is not recounted from the start for each one
    local seen, cps = 1, 0
    while i <= len do
        if is_digit(text:byte(i)) then
            local j = match_at(text, i, cfg)
            local s = text:sub(i, j)
            local kind, label, suggestion = M.read(s, lang)
            cps = cps + cp_count(text:sub(seen, i - 1))
            seen = i
            local start = cps
            items[#items + 1] = {
                start = start, ["end"] = start + cp_count(s),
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
        lang = lang,
        unit = { id = unit_id or "unit", length = cp_count(text) },
        items = items,
    }
end

return M
