/* SPDX-License-Identifier: GPL-3.0-or-later */
/* Copyright (C) 2026 diskOS contributors */
#include "power_sched.h"
#include "screens.h"
#include <string.h>

#define POWER_SCHED_MAX 32
typedef struct {
    lv_timer_t *timer;
    ui_power_want_cb want;
    void *ctx;
    unsigned char owned_pause;
} power_slot_t;
static power_slot_t g_slots[POWER_SCHED_MAX];
static ui_power_diag_t g_diag;

static int wanted(const power_slot_t *s){
    return s && s->timer && s->want && s->want(s->ctx) && !ui_display_is_off();
}
static void apply_slot(power_slot_t *s){
    if(!s || !s->timer) return;
    g_diag.checks++;
    if(!s->want) return;
    int on = wanted(s);
    if(!on){
        if(!s->owned_pause && !lv_timer_get_paused(s->timer)){
            lv_timer_pause(s->timer);
            s->owned_pause = 1;
            g_diag.pauses++;
        }
    } else if(s->owned_pause){
        lv_timer_resume(s->timer);
        s->owned_pause = 0;
        g_diag.resumes++;
    }
}
void ui_power_watch(lv_timer_t *timer, ui_power_want_cb want, void *ctx){
    if(!timer || !want){ g_diag.ignored++; return; }
    for(int i = 0; i < POWER_SCHED_MAX; i++) if(g_slots[i].timer == timer){
        g_slots[i].want = want; g_slots[i].ctx = ctx; apply_slot(&g_slots[i]); return;
    }
    for(int i = 0; i < POWER_SCHED_MAX; i++) if(!g_slots[i].timer){
        g_slots[i].timer = timer; g_slots[i].want = want; g_slots[i].ctx = ctx; g_slots[i].owned_pause = 0;
        g_diag.watched++;
        apply_slot(&g_slots[i]);
        return;
    }
    g_diag.ignored++;
}
void ui_power_unwatch(lv_timer_t *timer){
    for(int i = 0; i < POWER_SCHED_MAX; i++) if(g_slots[i].timer == timer){
        memset(&g_slots[i], 0, sizeof g_slots[i]);
        if(g_diag.watched) g_diag.watched--;
        return;
    }
}
void ui_power_sync(void){
    for(int i = 0; i < POWER_SCHED_MAX; i++) apply_slot(&g_slots[i]);
}
ui_power_diag_t ui_power_diag(void){ return g_diag; }
void ui_power_diag_reset(void){ memset(&g_diag, 0, sizeof g_diag); }
int ui_power_is_keepalive_name(const char *name){
    if(!name) return 0;
    static const char *const KEEP[] = {
        "status_poll_cb", "storage_tick", "hwclock_save_tick", "clock_tick",
        "sd_features_gate_cb", "ipc_health_cb", "state_sync_retry_cb",
        "weather_poll", "lyrics_poll", "scanner_poll", "lastfm_tick",
        "ui_art_poll", "power_tick", "power_shutdown_tick"
    };
    for(unsigned i = 0; i < sizeof KEEP / sizeof KEEP[0]; i++) if(!strcmp(name, KEEP[i])) return 1;
    return 0;
}
