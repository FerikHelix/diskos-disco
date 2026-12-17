/* SPDX-License-Identifier: GPL-3.0-or-later */
/* Copyright (C) 2026 diskOS contributors */
#ifndef POWER_SCHED_H
#define POWER_SCHED_H
#include "lvgl/lvgl.h"

/* Visibility/state-gated timer registry. A watched persistent timer is paused while
 * its predicate is false or the panel is fully off, and resumed immediately when
 * the predicate becomes true again. Modules keep ownership of timer lifetime and
 * must call ui_power_unwatch() before deleting a watched timer. */
typedef int (*ui_power_want_cb)(void *ctx);

void ui_power_watch(lv_timer_t *timer, ui_power_want_cb want, void *ctx);
void ui_power_unwatch(lv_timer_t *timer);
void ui_power_sync(void);

/* Diagnostics for host gate/contract tests and profiling. */
typedef struct {
    unsigned watched;
    unsigned paused;
    unsigned checks;
    unsigned pauses;
    unsigned resumes;
    unsigned ignored;
} ui_power_diag_t;
ui_power_diag_t ui_power_diag(void);
void ui_power_diag_reset(void);

/* Preserved keep-alive/safety contract (documented allowlist). These timers are
 * never paused by the visibility registry: main status poll (fuel-gauge I2C),
 * storage maintenance, RTC/clock, SD feature gate/update, IPC health, and the
 * screen-off player/status/input paths live in main.c. */
int ui_power_is_keepalive_name(const char *name);
#endif
