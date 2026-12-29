-- Touchscreen gestures (hyprgrass plugin). Hyprland's own gestures only listen
-- to the trackpad. Keep every plugin call guarded: the plugin is loaded after
-- the config is parsed, and an unguarded call that throws leaves the session
-- with no keybinds at all.

hl.on("hyprland.start", function()
  hl.exec_cmd("bash " .. os.getenv("HOME") .. "/.config/hypr/scripts/load_plugins.sh")
end)

hl.config({
  gestures = { workspace_swipe_touch = true, workspace_swipe_cancel_ratio = 0.15 },
})

-- No key repeat from the on-screen keyboard.
hl.device({ name = "hl-virtual-keyboard-wvkbd-mobintl", repeat_rate = 0 })

if hl.plugin and hl.plugin.hyprgrass then
  hl.config({ plugin = { hyprgrass = { sensitivity = 1.0, long_press_delay = 400 } } })
  -- Three fingers sideways: change workspace, following the finger.
  hl.plugin.hyprgrass.gesture({
    pattern = { kind = "swipe", fingers = 3, direction = "horizontal" },
    action = "workspace",
  })
  -- From the bottom edge: launcher. From the top edge: system panel.
  hl.plugin.hyprgrass.bind({
    pattern = { kind = "edge", origin = "down", direction = "up" },
    action = hl.dsp.exec_cmd("serpantinum msg toggle launcher"),
  })
  hl.plugin.hyprgrass.bind({
    pattern = { kind = "edge", origin = "up", direction = "down" },
    action = hl.dsp.exec_cmd("serpantinum msg toggle system"),
  })
  -- Four-finger tap: close the window.
  hl.plugin.hyprgrass.bind({
    pattern = { kind = "tap", fingers = 4 },
    action = hl.dsp.window.close(),
  })
end
