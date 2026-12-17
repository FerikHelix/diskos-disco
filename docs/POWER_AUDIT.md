# Power, wakeup and timer audit

This inventory maps every `lv_timer_create` and production `pthread_create` site in `ui/` (outside vendored LVGL and test programs) to its screen/state requirement and power policy. It is the checklist backing `openspec/changes/improve-battery-life/`.

## Policy classes

- **KEEP** - required keep-alive or safety path, or a main-loop timer in the documented allowlist. Never paused by `ui_power_watch`; visual feature polls in the allowlist can still be paused by `polls_set_paused` when the panel is fully off.
- **VIS** - visibility/state gated. Paused by `ui_power_watch` through `ui_power_sync()` (screen change, visibility change, wake/screen-off) or by the owning feature when its screen/overlay/game/operation is hidden/inactive, then resumed promptly on activation.
- **DEF** - deferrable/transient. One-shot, bounded retry, incremental fill, operation-scoped poll or on-demand worker: it is deleted/paused once the operation completes and does not produce hidden periodic work.

## LVGL timers (all 141 sites)

| File:line | Callback | Class | Screen/state requirement and rationale |
| --- | --- | --- | --- |
| `ui/albumwall.c:429` | `aw_seed_cb` | VIS | album-wall seed work; only active while the wall is shown |
| `ui/albumwall.c:444` | `aw_trim_cb` | VIS | album-wall cache trim; paused while the wall is visible and resumes when left |
| `ui/albumwall.c:469` | `aw_prefetch_cb` | VIS | album-wall prefetch; paused when the wall is hidden |
| `ui/azjump.c:216` | `wheel_timeout` | DEF | one-shot modal wheel timeout; deleted with the wheel |
| `ui/azjump.c:266` | `wheel_timeout` | DEF | one-shot modal wheel timeout; deleted with the wheel |
| `ui/books.c:545` | `ch_tick` | VIS | ui_power_watch on SCR_CHAPTERS |
| `ui/braun_home.c:108` | `tick_cb` | VIS | ui_power_watch on SCR_HOME |
| `ui/bt.c:892` | `bt_guard_tick` | VIS | Bluetooth guard poll; feature-state gated, not screen-off visual work |
| `ui/bt.c:910` | `bt_guard_msg_cb` | DEF | one-shot guard message timer |
| `ui/bt.c:1055` | `bt_codec_upgrade_cb` | DEF | codec-upgrade retry only while an upgrade is pending |
| `ui/bt.c:1356` | `bt_autoroute_poll_cb` | VIS | Bluetooth route poll while routing is active |
| `ui/bt.c:1492` | `bt_conn_poll_cb` | VIS | Bluetooth connection poll while a connection is active |
| `ui/bt.c:1669` | `scan_timer_cb` | VIS | bounded Bluetooth scan-step timer (repeat count 1 where applicable) |
| `ui/bt.c:1694` | `scan_timer_cb` | VIS | bounded Bluetooth scan-step timer (repeat count 1 where applicable) |
| `ui/bt.c:1767` | `scan_timer_cb` | VIS | bounded Bluetooth scan-step timer (repeat count 1 where applicable) |
| `ui/bt.c:1969` | `scanpoll_cb` | DEF | short-lived scan result poll while scanning |
| `ui/bt.c:2031` | `scan_timer_cb` | VIS | bounded Bluetooth scan-step timer (repeat count 1 where applicable) |
| `ui/bt.c:2059` | `delayed_scan_cb` | DEF | one-shot delayed scan |
| `ui/bt.c:2087` | `radio_on_poll_cb` | VIS | radio-on transition poll while turning on |
| `ui/bt.c:2109` | `radio_on_poll_cb` | VIS | radio-on transition poll while turning on |
| `ui/bt.c:2198` | `bt_aptx_poll_cb` | VIS | aptX state poll while aptX is active |
| `ui/bt.c:2238` | `bootrestore_poll_cb` | VIS | boot-restore poll while restoring Bluetooth/Wi-Fi state |
| `ui/bt.c:2433` | `scanwait_poll_cb` | VIS | scan-wait poll while a scan wait is active |
| `ui/classic.c:122` | `inv_watch` | VIS | classic inventory import watch; active during the import only |
| `ui/classic.c:351` | `bars_tick` | VIS | ui_power_watch on SCR_NOWPLAYING |
| `ui/classic.c:427` | `csaver_tick` | VIS | ui_power_watch on SCR_SAVER |
| `ui/controls.c:285` | `pr_tick` | VIS | pairing/radio progress tick while the relevant controls are active |
| `ui/curvelist.c:102` | `watch_cb` | VIS | curvelist focus/visibility watch while a curved list is live |
| `ui/curvelist.c:546` | `wheel_settle_cb` | DEF | one-shot wheel settle timer |
| `ui/debug_ui.c:272` | `debug_poll` | VIS | debug overlay poll; paused until debug mode is enabled |
| `ui/disco.c:588` | `nav_single_cb` | DEF | single-tap timeout |
| `ui/disco.c:798` | `sheen_show_cb` | DEF | one-shot sheen display timer |
| `ui/disco_home.c:198` | `simple_tap_done` | DEF | single-tap disambiguation timeout |
| `ui/disco_home.c:242` | `ctl_tick` | VIS | home control auto-hide timer while Music controls are shown |
| `ui/disco_home.c:881` | `prog_tick` | VIS | ui_power_watch on SCR_HOME |
| `ui/disco_home.c:883` | `idle_timer_cb` | DEF | one-shot idle hint after start |
| `ui/eqcustom.c:834` | `draw_tmr_cb` | VIS | EQ editor redraw timer while the editor is active |
| `ui/eqpreset.c:127` | `zfoc_tick` | VIS | preset focus timer while the Zune preset view is active |
| `ui/eqpreset.c:245` | `profile_poll` | VIS | EQ profile worker result poll while a request is pending |
| `ui/fileops.c:196` | `poll_cb` | DEF | file-operation progress poll; deleted when the operation finishes |
| `ui/flappy.c:249` | `flappy_tick` | VIS | game tick paused on screen-off/leave and resumed on wake; fixed-step accumulator |
| `ui/folderbrowser.c:392` | `fb_fill_cb` | DEF | incremental row fill timer; deleted when filling completes |
| `ui/home.c:631` | `np_progress_tick` | VIS | ui_power_watch on SCR_HOME |
| `ui/home.c:632` | `settle_cb` | DEF | one-shot title settle timer; paused after firing |
| `ui/home_shortcuts.c:70` | `main_tap_done` | DEF | single/double-tap timeout |
| `ui/invaders.c:265` | `inv_tick` | VIS | game tick paused on screen-off/leave and resumed on wake; fixed-step accumulator |
| `ui/lastfm_ui.c:169` | `refresh_cb` | VIS | Last.fm UI refresh while the dialog is active |
| `ui/library.c:422` | `wheel_settle_rows` | DEF | one-shot wheel-settle timer |
| `ui/library.c:1170` | `fill_cb` | DEF | incremental library row fill; deleted when complete |
| `ui/library.c:2022` | `zwatch_cb` | DEF | short-lived Zune press watch timer |
| `ui/library.c:2160` | `hold_hint_cb` | DEF | one-shot long-press hint |
| `ui/library.c:2553` | `lhint_timer_cb` | DEF | one-shot list-hint timer |
| `ui/lyrics.c:739` | `lyric_motion_tick` | VIS | lyrics motion tick; paused/resumed by lyrics visibility and uses slower cadence when static |
| `ui/ma.c:214` | `boot_cb` | DEF | one-shot Sendspin boot timer |
| `ui/ma.c:349` | `tick` | VIS | Sendspin pairing/status poll while MA is active |
| `ui/main.c:861` | `reapply_retry_cb` | DEF | one-shot settings reapply retry |
| `ui/main.c:2216` | `rtc_save_poll` | DEF | RTC save child poll; deleted when the save exits or times out |
| `ui/main.c:2987` | `sd_degraded_notice_cb` | KEEP | recurring SD protection warning (safety feedback) |
| `ui/main.c:3347` | `hwclock_save_tick` | KEEP | whitelisted RTC persistence (5 min) |
| `ui/main.c:3348` | `clock_tick` | KEEP | whitelisted wall-clock refresh (10 s) |
| `ui/main.c:3349` | `book_tick` | KEEP | audiobook session confirm/resume/checkpoint; core playback session state |
| `ui/main.c:3351` | `status_poll_cb` | KEEP | documented battery/status hardware keep-alive; never paused at screen-off |
| `ui/main.c:3354` | `weather_poll` | KEEP | whitelisted main poll; visual apply poll is paused only by polls_set_paused at panel-off |
| `ui/main.c:3356` | `lyrics_poll` | KEEP | whitelisted main poll; visual apply poll is paused only by polls_set_paused at panel-off |
| `ui/main.c:3358` | `lastfm_tick` | KEEP | whitelisted Last.fm playback/scrobble keep-alive |
| `ui/main.c:3359` | `scanner_poll` | KEEP | whitelisted library rescan completion poll |
| `ui/main.c:3361` | `migrate_books_retry_cb` | DEF | migration retry until success |
| `ui/main.c:3362` | `playlist_port_cb` | DEF | one-time playlist migration agreement poll |
| `ui/main.c:3363` | `sd_features_gate_cb` | KEEP | whitelisted SD feature gate; starts SD-backed features after launcher verdict |
| `ui/main.c:3364` | `ui_art_poll` | KEEP | whitelisted art apply poll; paused only by polls_set_paused at panel-off |
| `ui/main.c:3365` | `localplayer_workmode_cb` | DEF | one-time local-player work-mode handshake |
| `ui/main.c:3376` | `ipc_connect_retry_cb` | DEF | IPC initial-connect retry until connected |
| `ui/main.c:3389` | `state_sync_retry_cb` | KEEP | whitelisted startup state-sync retry (bounded, repeat 5) |
| `ui/main.c:3391` | `ipc_health_cb` | KEEP | whitelisted IPC keep-warm/self-heal (30 s) |
| `ui/main.c:3478` | `storage_tick` | KEEP | whitelisted storage maintenance/safety tick |
| `ui/main.c:3490` | `sd_degraded_notice_cb` | KEEP | recurring SD protection warning (safety feedback) |
| `ui/modes.c:170` | `out_recover_tick` | VIS | output-route recovery poll while recovery is pending |
| `ui/modes.c:189` | `osw_tick` | DEF | short-lived output switch window timer |
| `ui/modes.c:266` | `osw_tick` | DEF | short-lived output switch window timer |
| `ui/modes.c:424` | `settle_cb` | DEF | one-shot switch settle timer |
| `ui/modes.c:433` | `settle_cb` | DEF | one-shot switch settle timer |
| `ui/modes.c:788` | `mi_tick` | VIS | mode-info screen tick while visible |
| `ui/npfont.c:101` | `list_focus_update` | DEF | short-lived list focus update timer |
| `ui/npmenus.c:403` | `zs_tick` | VIS | ui_power_watch on SCR_NPMENU |
| `ui/npmenus.c:649` | `pick_toast_hide_cb` | DEF | one-shot picker toast hide |
| `ui/npmenus.c:935` | `fsart_deferred_cb` | DEF | one-shot deferred full-screen art |
| `ui/npshade.c:386` | `tick_cb` | VIS | ui_power_watch while the shade is active |
| `ui/null_menu.c:226` | `tick` | VIS | Null menu frame tick while the menu is open; paused when hidden |
| `ui/null_theme.c:325` | `track_tap_later` | DEF | one-shot tap disambiguation |
| `ui/null_theme.c:1195` | `heartbeat` | VIS | ui_power_watch; stops Music state reads while panel is off and resumes on wake |
| `ui/null_theme.c:1484` | `battery_motion` | VIS | battery charge animation only while charging and Quick Settings is shown |
| `ui/null_theme.c:1579` | `volume_timeout` | VIS | volume overlay auto-hide; paused while overlay is hidden |
| `ui/onboarding.c:166` | `timeout` | DEF | one-shot hint timeout |
| `ui/onboarding.c:174` | `offer` | DEF | one-shot hint offer |
| `ui/onboarding.c:199` | `lock_offer` | DEF | one-shot lock hint offer |
| `ui/onboarding.c:213` | `healthy_start` | DEF | one-shot 30 s startup healthy hint |
| `ui/quicksettings.c:535` | `prog_tick` | VIS | ui_power_watch on SCR_QUICK |
| `ui/quicksettings.c:839` | `br2qs_timer` | VIS | ui_power_watch on SCR_QUICK |
| `ui/roulette_spin.c:266` | `reap_cb` | DEF | transient loader reaper while a spin loader exists |
| `ui/roulette_spin.c:395` | `reap_cb` | DEF | transient loader reaper while a spin loader exists |
| `ui/roulette_spin.c:406` | `timer` | VIS | spin frame timer only while the spin screen is active; paused when settled/hidden |
| `ui/runner.c:263` | `tick` | VIS | game tick paused on screen-off/leave and resumed on wake |
| `ui/saver.c:286` | `vinyl_poll` | VIS | ui_power_watch on SCR_SAVER |
| `ui/saver.c:390` | `vspin_tick` | VIS | vinyl spin frame timer only while the saver is visible and playing |
| `ui/saver.c:554` | `saver_anim_cb` | VIS | ui_power_watch on SCR_SAVER |
| `ui/settings.c:76` | `rst_reaper_cb` | KEEP | restart child reaper safety timer |
| `ui/settings.c:185` | `reload_go` | DEF | one-shot theme/settings reload |
| `ui/settings.c:589` | `restart_tick` | DEF | restart progress timer while a restart is running |
| `ui/settings.c:1573` | `rescan_row_tick` | VIS | rescan progress row tick while the row is active |
| `ui/settings.c:2098` | `rescan_row_tick` | VIS | rescan progress row tick while the row is active |
| `ui/settings.c:2215` | `rescan_row_tick` | VIS | rescan progress row tick while the row is active |
| `ui/simple_theme.c:183` | `hub_close` | DEF | one-shot launcher hub close timeout |
| `ui/simple_theme.c:309` | `qs_tick` | VIS | paused/resumed by simple_qs_visible when Quick Settings leaves/enters |
| `ui/simple_theme.c:433` | `sv_timeout` | VIS | volume sheet auto-hide; paused while sheet is hidden |
| `ui/simple_theme.c:434` | `sv_retry_send` | VIS | volume send retry; paused when no retry is pending |
| `ui/songsphere/app.c:119` | `toast_del` | DEF | one-shot SongSphere toast hide |
| `ui/songsphere/app.c:428` | `quit_after_transition` | DEF | one-shot quit-after-transition timer |
| `ui/system.c:492` | `dl_tick` | VIS | update download/stage progress timer while download is active |
| `ui/system.c:507` | `dl_tick` | VIS | update download/stage progress timer while download is active |
| `ui/system.c:601` | `ota_health_cb` | KEEP | trial OTA health confirmation (update safety) |
| `ui/system.c:637` | `chk_tick` | VIS | update check progress timer while a check is active |
| `ui/tagfix.c:619` | `poll_cb` | DEF | tagging progress poll; deleted when tagging completes |
| `ui/toast.c:36` | `toast_hide_cb` | DEF | one-shot toast hide |
| `ui/toast.c:76` | `toast_hide_cb` | DEF | one-shot toast hide |
| `ui/toast.c:127` | `orb_tick` | VIS | toast orb animation only while the orb/toast is active |
| `ui/ui.c:525` | `skip_pace_cb` | DEF | skip-pacing timer only while rapid skips are active |
| `ui/ui.c:1284` | `imm_tick` | VIS | Immersive frame timer while Immersive is open; cadence drops when idle/static |
| `ui/ui.c:2218` | `np_settle_cb` | DEF | one-shot Now Playing settle timer; paused after firing |
| `ui/ui.c:5164` | `vol_hide_cb` | VIS | volume auto-hide; paused while volume is hidden |
| `ui/upnext.c:166` | `un_fill_cb` | DEF | incremental Up Next row fill; deleted when complete |
| `ui/upnext.c:204` | `un_watch_cb` | VIS | ui_power_watch on SCR_UPNEXT |
| `ui/usage.c:494` | `us_tick_cb` | VIS | ui_power_watch on SCR_USAGE |
| `ui/usage.c:556` | `us_tick_cb` | VIS | ui_power_watch on SCR_USAGE |
| `ui/wifi.c:701` | `conn_poll_cb` | VIS | Wi-Fi connect poll while connecting; connectivity may finish across screen-off |
| `ui/wifi.c:1083` | `scan_timer_cb` | VIS | bounded scan-step timer while scanning (repeat count 1) |
| `ui/wifi.c:1117` | `radio_on_poll_cb` | VIS | radio-on transition poll while turning on |
| `ui/zune_dial.c:642` | `zscan_tick` | VIS | Zune scan tick while the scan UI is active |
| `ui/zune_dial.c:687` | `ztake_spin` | VIS | Zune takeover spin frame timer while spinning |
| `ui/zune_dial.c:748` | `zrim_tick` | VIS | Zune rim gesture tick while a rim gesture is active |
| `ui/zune_dial.c:791` | `zat_timeout` | DEF | one-shot Zune action timeout |
| `ui/zune_saver.c:103` | `zsaver_prog_cb` | VIS | ui_power_watch on SCR_SAVER |

## Worker / poller threads (all 40 production `pthread_create` sites)

| File:line | Entry point | Class | Requirement and rationale |
| --- | --- | --- | --- |
| `ui/albumwall.c:204` | `aw_worker` | DEF | album-wall seed/prefetch worker; gated by album-wall/prewarm state |
| `ui/bt.c:1020` | `bt_codec_probe_thread` | DEF | short-lived codec probe |
| `ui/bt.c:1105` | `bt_live_thread` | DEF | short-lived live-radio/codec probe |
| `ui/bt.c:1430` | `cc_worker` | DEF | short-lived codec-capability worker |
| `ui/bt.c:1617` | `peer_worker` | DEF | short-lived peer identity worker |
| `ui/bt.c:1985` | `scan_worker` | DEF | bounded Bluetooth scan worker |
| `ui/bt.c:2196` | `bt_aptx_thread` | DEF | aptX probe worker |
| `ui/crashlog.c:137` | `stall_thread` | KEEP | crash stall reporter safety thread |
| `ui/debug_ui.c:197` | `debug_worker` | DEF | debug-only worker |
| `ui/discshelf/lifecycle.c:35` | `run` | DEF | short-lived Disc Shelf backend startup thread |
| `ui/eqcustom.c:104` | `save_worker` | DEF | one-shot EQ save worker |
| `ui/eqprofile.c:33` | `worker` | DEF | one-shot EQ profile load worker |
| `ui/eqrate.c:106` | `probe_worker` | DEF | one-shot sample-rate probe worker |
| `ui/fileops.c:194` | `worker` | DEF | one-shot file operation worker |
| `ui/ipc.c:425` | `ipc_thread` | KEEP | player IPC receive thread; required for playback state and commands |
| `ui/lastfm.c:488` | `lfm_worker` | DEF | on-demand scrobble/network worker |
| `ui/lastfm.c:814` | `lfm_setup_worker` | DEF | one-shot Last.fm setup worker |
| `ui/lyrics.c:365` | `lyrics_thread` | DEF | on-demand lyrics fetch worker |
| `ui/main.c:2418` | `log_maintenance` | DEF | log cleanup maintenance thread |
| `ui/main.c:2641` | `coldplug_thread` | DEF | on-demand device coldplug worker |
| `ui/musicdb.c:112` | `mdb_index_worker` | DEF | library index worker; entered on library open |
| `ui/musicdb.c:1501` | `history_worker` | DEF | one-shot play-history write worker |
| `ui/musicdb.c:1536` | `history_worker` | DEF | one-shot play-history write worker |
| `ui/netart.c:379` | `worker` | DEF | on-demand network art fetch worker |
| `ui/roulette_spin.c:410` | `loader_main` | DEF | Album Roulette loader worker while spinning |
| `ui/saver.c:290` | `vinyl_worker` | DEF | one-shot saver vinyl decode worker |
| `ui/scanner.c:1888` | `scan_thread` | DEF | library rescan worker while scanning |
| `ui/settings.c:504` | `boot_default_writer` | DEF | one-shot boot default write worker |
| `ui/songinfo.c:241` | `si_worker` | DEF | on-demand song info worker |
| `ui/sqlite3.c:34140` | `xTask` | DEF | bundled SQLite worker used only during database operations |
| `ui/system.c:488` | `dl_thread` | DEF | update download worker while downloading |
| `ui/system.c:503` | `sd_stage_thread` | DEF | SD update staging worker while staging |
| `ui/system.c:588` | `ota_health_thread` | DEF | one-shot trial OTA health worker |
| `ui/system.c:636` | `chk_thread` | DEF | on-demand update check worker |
| `ui/tagfix.c:617` | `worker` | DEF | tagging worker while tagging |
| `ui/ui.c:3901` | `art_worker` | DEF | on-demand artwork decode worker |
| `ui/ui.c:4136` | `art_prewarm_worker` | DEF | background art prewarm worker; self-gates on settings/battery/idle |
| `ui/weather.c:243` | `forecast_thread` | DEF | on-demand forecast fetch worker |
| `ui/weather.c:262` | `weather_thread` | DEF | on-demand weather fetch worker |
| `ui/zune_thumbs.c:187` | `worker` | DEF | on-demand Zune thumbnail worker |

## Redraw, animation and sleep triggers

- `ui/main.c` main loop: adaptive wait cap is 5 ms while animating or finger-down, 30 ms while lit/idle, and 200 ms while the panel is fully off, with `poll()`/wake-pipe rest (`loop_rest`). Screen-off still wakes immediately on the raw touch fd.
- `ui/main.c` `prof_loop` records busy/idle loops and LVGL slow-frame diagnostics (`slow UI frame: ... animations=... transition=... gen=...`).
- `ui/power_sched.c` watches persistent feature timers via `ui_power_watch`; `ui/main.c` calls `ui_power_sync()` every loop after `bl_state` is derived, and `screenmgr.c` calls it after every screen change. `ui_power_diag()` reports watched/paused/pause-events/resume-events/checks.
- LVGL display refresh defaults to the display timer; `ui/null_theme.c` tunes the display/indev timers while Null is active; `simple_refresh_budget()` caps refresh cadence when animating or touching.
- Hidden screen scroll labels stop their offset animations in `lv_label_refr_text` (`label_is_hidden`) and `screenmgr.c` `root_refresh_scroll_labels()` re-applies scroll modes only on visibility transitions, so hidden roots do not keep an animation/frame timer alive.
- Hidden/game/animated screens call their own timer pause/resume paths (`runner.c`, `flappy.c`, `invaders.c`, saver, album wall, overlays) and `ui_display_is_off()` guards visual updates.

## Preserved keep-alive and safety allowlist

`ui_power_is_keepalive_name()` in `ui/power_sched.c` documents the main-loop timers the visibility registry must never pause:

`status_poll_cb`, `storage_tick`, `hwclock_save_tick`, `clock_tick`, `sd_features_gate_cb`, `ipc_health_cb`, `state_sync_retry_cb`, `weather_poll`, `lyrics_poll`, `scanner_poll`, `lastfm_tick`, `ui_art_poll`, `power_tick`, `power_shutdown_tick`.

Preserved safety paths:

- Screen-off player/status keep-alive: `status_poll_cb` deliberately stays active (fuel-gauge I2C + timer wake prevents the documented device idle-freeze); `polls_set_paused()` pauses only visual art/lyrics/weather polls while fully off. Raw touch/backlight/power-key polling in `main.c` wakes immediately.
- Storage/SD safety: `storage_tick` and the SD guard/quiesce/drain/sync paths in `power.c`, `main.c`, `imagebuild.py`, and `payload/` remain unchanged; host `tests/test_sd_guards.py` and `ui/tests/idle_shutdown_test.py` cover the guard and shutdown/drain/reconnect cases.
- Lock/wake and idle power-off: `power_tick`/`power_shutdown_tick` and backlight/touch gating stay active; `ui/tests/idle_shutdown_test.py` runs the production `power.c` state machine with simulated hardware/time for idle, manual/sleep shutdown, drain retry, touch/input cancellation, reconnect and protected handoff.
- Network/audio/update: Bluetooth/Wi-Fi/weather/Last.fm/scanner and update workers remain feature-state based; they are not disabled by the UI visibility registry, and update health/trial paths stay active.

## Host diagnostics and boundaries

`host-render <preset> 0 power-test` (presets 8-15) verifies the keep-alive allowlist, runs `POWER_DIAG`/`POWER_SAVED`/`POWER_REDRAW` over lit Home, lit/hidden Quick Settings, saver, and screen-off states, and asserts watched timers pause/resume. Hidden game tick timers pause on leave/screen-off. The host renderer simulates panel-off via its wrapped `ui_display_is_off()`; true backlight dim, current draw and wake latency require the real Disc.

A classic implementation note: `ui_power_watch` only owns pause state it changed itself (`owned_pause`), leaving timers already paused by feature code untouched, and `ui_power_unwatch` must be called before deleting a watched timer.

## Measurement status

The battery-life work is **host-diagnostics only and theoretically expected to reduce idle
CPU/display activity; real-Disc battery-drain and wake-latency measurement was deferred**
(maintainer decision, 2026-12-17; archived change task 3.2 remains open). Host `power-test`
confirms timer pause/resume and redraw counts, but it is not a current/battery measurement and
no battery-drain improvement is claimed. The on-device protocol remains: compare the fixed
screen-off playback, dim/saver idle and lit static Home scenarios against a baseline on the
physical Disc; see the archived `2026-12-16-improve-battery-life` tasks.
