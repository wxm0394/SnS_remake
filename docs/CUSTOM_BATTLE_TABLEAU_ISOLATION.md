# Custom Battle crash isolation — tableau A/B test

Target base: `64274c18ce724edc4fa5b40133b5c1c3b0bd3bc7`

## What this patch changes

- Defaults `$g_cb_enable_troop_tableau` to `0` on every open of
  `game_custom_battle_designer`.
- Guards the only `create_mesh_overlay_with_tableau_material` operation in
  `destiny_cb_draw_troop_card` behind an explicit `== 1` check.
- Keeps all seven shared card-renderer call sites, troop names, level/HP text,
  faction/roster selectors, and battle configuration intact. When disabled,
  the 3D model area displays `3D 预览已关闭`.
- Registers the switch in `core/global_variables.py` and adds source-level
  regression tests.

This is a diagnostic safe-mode patch, not proof that the renderer is the root
cause. The native game renderer cannot be emulated by pytest.

## Build and source checks

From the repository root:

```bash
python3 -m pytest -q tests/test_custom_battle_tableau_isolation.py
python3 -m compileall -q module_system tests
python3 -B module_system/process_all.py
```

Do not run the full `.sco` injector stage as part of this UI diagnosis; it is
unrelated and can mutate binary scenes.

## In-game isolation matrix

1. **Default safe mode (`0`)**: launch the rebuilt module and open Custom Battle
   repeatedly. If it still crashes, the 3D tableau is not the only trigger;
   next isolate roster combo population and the card-stat operations.
2. **Opt-in (`1`)**: change the single assignment in
   `module_system/module_presentations.py` to
   `(assign, "$g_cb_enable_troop_tableau", 1)`, rebuild, and repeat. If the
   crash returns only in this mode, the native tableau path is implicated.
3. Restore `0` after the A/B run. Do not leave `1` enabled until the underlying
   troop/item/tableau resource issue is found.

Keep each run on the same game install, save state, display mode, and selected
battle defaults. Record whether the crash happens before the panel is visible,
while it is drawing, or only after interacting with a selector.
