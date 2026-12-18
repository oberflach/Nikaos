-- Floating video players ("picture in picture" / Opera's video pop-out):
-- they float above other windows, follow you to every workspace, keep the
-- video's shape, and start small in the bottom-right corner. Move them with
-- Super + left drag, resize them with Super + right drag.
local pip = [[(?i)^(picture[-\s]?in[-\s]?picture|incrustation.*|video pop.?out|pop.?out video|lecteur flottant).*$]]

hl.window_rule({
    name  = "nikaos-pip",
    match = { title = pip },
    float = true,
    pin   = true,
    no_initial_focus = true,
    keep_aspect_ratio = true,
    -- 16:9 like most videos, so there are no black bars.
    size  = { "(monitor_w*0.2)", "(monitor_w*0.2*9/16)" },
    move  = { "(monitor_w-window_w-24)", "(monitor_h-window_h-24)" },
})

-- Opera/Chromium resize their video window to the screen's shape right after
-- opening it, which brings the black bars back: set 16:9 again once it is open.
pcall(function()
    hl.on("window.open", function(w)
        local title = w and w.title and w.title:lower() or ""
        if not (title:find("picture.in.picture") or title:find("incrustation")) then return end
        local mon = w.monitor
        local mw = (mon and mon.width or 1920) / ((mon and mon.scale) or 1)
        local width = math.floor(mw * 0.2)
        hl.dispatch(hl.dsp.window.resize({ x = width, y = math.floor(width * 9 / 16), exact = true,
                                           window = "address:" .. tostring(w.address or "") }))
    end)
end)

-- Keyboard control, so the video never gets a click (a click is play/pause):
-- Super + Alt + arrows moves it, Super + Alt + = / - makes it bigger/smaller.
local mod = _G.mainMod or "SUPER"
local pipCmd = "bash ~/.config/hypr/scripts/pip.sh "
for key, action in pairs({ Left = "left", Right = "right", Up = "up", Down = "down", equal = "bigger", minus = "smaller" }) do
    hl.bind(mod .. " + ALT + " .. key, hl.dsp.exec_cmd(pipCmd .. action),
        { repeating = true, description = "Vidéo flottante: " .. action })
end


-- Mouse on the video window: a normal click-and-drag moves it (left button)
-- or resizes it (right button) instead of reaching the video, so it never
-- pauses. These two binds only exist while the video window has the focus
-- (it gets it when the pointer is over it); elsewhere clicks work as usual.
local pipMouse = nil
local function isPip(w)
    local t = (w and w.title or ""):lower()
    return t:find("picture.in.picture") ~= nil or t:find("^incrustation") ~= nil
end
-- Left drag on the edge (outer 18 px) resizes, elsewhere it moves.
local function xy(v)
    if type(v) ~= "table" then return 0, 0 end
    return v.x or v[1] or 0, v.y or v[2] or 0
end
local function pipLeftDrag()
    local w = hl.get_active_window()
    local c = hl.get_cursor_pos()
    if w and c then
        local wx, wy = xy(w.at)
        local ww, wh = xy(w.size)
        local cx, cy = xy(c)
        local mx, my = 18, 18
        if cx - wx < mx or wx + ww - cx < mx or cy - wy < my or wy + wh - cy < my then
            return hl.dispatch(hl.dsp.window.resize())
        end
    end
    return hl.dispatch(hl.dsp.window.drag())
end

pcall(function()
    hl.on("window.active", function(w)
        if isPip(w) then
            if not pipMouse then
                pipMouse = {
                    hl.bind("mouse:272", pipLeftDrag, { mouse = true, description = "Vidéo flottante: déplacer ou redimensionner" }),
                    hl.bind("mouse:273", hl.dsp.window.resize(), { mouse = true, description = "Vidéo flottante: redimensionner" }),
                }
            end
        elseif pipMouse then
            for _, b in ipairs(pipMouse) do pcall(function() b:remove() end) end
            pipMouse = nil
        end
    end)
end)
