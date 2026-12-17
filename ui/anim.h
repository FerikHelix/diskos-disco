/* SPDX-License-Identifier: GPL-3.0-or-later */
/* Copyright (C) 2026 diskOS contributors */
#ifndef ANIM_H
#define ANIM_H
#include "lvgl/lvgl.h"

/* Reusable animation helpers tuned for the 360x360 software-rendered panel.
 * A global concurrency cap keeps simultaneous value-anims low so FULL-mode
 * redraws don't tank the frame rate on the MIPS core. */

#define ANIM_FAST   180
#define ANIM_BASE   260
#define ANIM_SLOW   340

/* Shared motion vocabulary. Theme modules may override values where motion is
 * part of the theme identity, but lifecycle rules (replace, cancel, completion)
 * stay in this module. */
enum { ANIM_SPEED_FAST = 0, ANIM_SPEED_BASE = 1, ANIM_SPEED_SLOW = 2 };
enum { ANIM_EASE_STANDARD = 0, ANIM_EASE_EMPHASIS = 1, ANIM_EASE_EXIT = 2, ANIM_EASE_LINEAR = 3 };
uint32_t anim_speed_ms(int speed);
void anim_ease_apply(lv_anim_t *a, int ease);
int anim_active_limit(void);

/* Generation-safe animation token: replacing or cancelling an animation
 * invalidates its pending completion callback. The target only needs to live
 * while the callback is pending; cancellation is idempotent. */
typedef struct {
    lv_obj_t *target;
    lv_anim_exec_xcb_t exec_cb;
    uint32_t generation;
    int active;
} anim_token_t;

void anim_token_init(anim_token_t *t, lv_obj_t *target, lv_anim_exec_xcb_t exec_cb);
void anim_token_bind(anim_token_t *t, lv_obj_t *target, lv_anim_exec_xcb_t exec_cb);
void anim_token_cancel(anim_token_t *t);
int  anim_token_active(const anim_token_t *t);
uint32_t anim_token_generation(const anim_token_t *t);
int  anim_token_start(anim_token_t *t, int from, int to, uint32_t ms, int ease,
                      void (*done)(void *ctx), void *ctx);
int  anim_token_start_delayed(anim_token_t *t, int from, int to, uint32_t ms, int ease, uint32_t delay,
                              void (*done)(void *ctx), void *ctx);
/* Host/profile diagnostics: token starts, completions, cancellations/replacements and cap fallbacks. */
typedef struct { unsigned starts, completions, cancels, fallbacks; } anim_diag_t;
anim_diag_t anim_diag(void);
int  anim_token_slide_x(anim_token_t *t, lv_obj_t *o, int from, int to, uint32_t ms, int ease,
                        void (*done)(void *ctx), void *ctx);
int  anim_token_slide_y(anim_token_t *t, lv_obj_t *o, int from, int to, uint32_t ms, int ease,
                        void (*done)(void *ctx), void *ctx);
int  anim_token_fade(anim_token_t *t, lv_obj_t *o, lv_opa_t from, lv_opa_t to, uint32_t ms, int ease,
                     void (*done)(void *ctx), void *ctx);
int  anim_token_zoom(anim_token_t *t, lv_obj_t *o, int in, uint32_t ms, int ease,
                     void (*done)(void *ctx), void *ctx);

/* spring-ish easing paths (no custom bezier tables, cheap O(1) callbacks) */
int32_t anim_path_spring(const lv_anim_t *a);        /* smooth, settles, no overshoot */
int32_t anim_path_spring_bouncy(const lv_anim_t *a); /* slight overshoot */

void anim_slide_x(lv_obj_t *o, int from, int to, uint32_t ms, lv_anim_completed_cb_t done);
void anim_slide_y(lv_obj_t *o, int from, int to, uint32_t ms, lv_anim_completed_cb_t done);
void anim_fade(lv_obj_t *o, lv_opa_t from, lv_opa_t to, uint32_t ms, lv_anim_completed_cb_t done);
void anim_scale(lv_obj_t *o, int from_pct, int to_pct, uint32_t ms); /* 256 = 1.0 (LVGL zoom) */
void anim_press(lv_obj_t *o);
void anim_pop_in(lv_obj_t *o);    /* pop-ups: a quick fade-and-rise (Disco, Squash, Null) */
void anim_toast_in(lv_obj_t *o);  /* notices: ease down into place (Disco, Squash, Null) */  /* quick 100%->94%->100% tactile feedback */

/* Give a full-screen panel a crisp 1px hairline on its LEADING (left) edge - the card boundary for
 * a push transition, visible on a near-black UI where a drop-shadow would not be. */
void anim_panel_shadow(lv_obj_t *root);
/* iOS-style ease-in-out page slide (gentle start + stop). */
void anim_page_slide(lv_obj_t *o, int from, int to, uint32_t ms, lv_anim_completed_cb_t done);
/* Fade the depth scrim in (over the covered screen) on push / out on back. */
void anim_scrim_fade(lv_obj_t *scrim, int in, uint32_t ms);
/* Zoom (scale+fade) transition - no moving edge, no seam. in=1 appear, in=0 recede. */
void anim_zoom(lv_obj_t *o, int in, uint32_t ms, lv_anim_completed_cb_t done);
/* Sweep an lv_arc's value from->to (expo-out) - the boot splash's ring drawing itself in. */
void anim_arc_value(lv_obj_t *o, int from, int to, uint32_t ms, lv_anim_completed_cb_t done);

#endif
