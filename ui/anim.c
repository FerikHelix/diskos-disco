#include "theme.h"
/* SPDX-License-Identifier: GPL-3.0-or-later */
/* Copyright (C) 2026 diskOS contributors */
#include "anim.h"
#include "theme.h"
#include <stdlib.h>

/* ---- concurrency cap (use LVGL's running count so delete can't leak it) -- */
#define ANIM_MAX_ACTIVE 4

uint32_t anim_speed_ms(int speed){
    switch(speed){
    case ANIM_SPEED_FAST: return ANIM_FAST;
    case ANIM_SPEED_SLOW: return ANIM_SLOW;
    default: return ANIM_BASE;
    }
}
int anim_active_limit(void){ return th_simple() ? 8 : ANIM_MAX_ACTIVE; }
void anim_ease_apply(lv_anim_t *a, int ease){
    if(!a) return;
    switch(ease){
    case ANIM_EASE_EMPHASIS: lv_anim_set_path_cb(a, anim_path_spring_bouncy); break;
    case ANIM_EASE_EXIT: lv_anim_set_path_cb(a, lv_anim_path_ease_in); break;
    case ANIM_EASE_LINEAR: lv_anim_set_path_cb(a, lv_anim_path_linear); break;
    case ANIM_EASE_STANDARD:
    default:
        lv_anim_set_path_cb(a, lv_anim_path_custom_bezier3);
        LV_ANIM_SET_EASE_OUT_CUBIC(a);
        break;
    }
}

static unsigned g_anim_diag_starts, g_anim_diag_completions, g_anim_diag_cancels, g_anim_diag_fallbacks;
anim_diag_t anim_diag(void){
    anim_diag_t d = { g_anim_diag_starts, g_anim_diag_completions, g_anim_diag_cancels, g_anim_diag_fallbacks };
    return d;
}
typedef struct {
    anim_token_t *token;
    uint32_t generation;
    void (*done)(void *ctx);
    void *ctx;
} anim_token_run_t;

static void token_completed(lv_anim_t *a){
    anim_token_run_t *r = (anim_token_run_t *)a->user_data;
    if(!r || !r->token) return;
    if(r->token->generation != r->generation || !r->token->active) return;
    r->token->active = 0;
    g_anim_diag_completions++;
    if(r->done) r->done(r->ctx);
}
static void token_deleted(lv_anim_t *a){
    anim_token_run_t *r = (anim_token_run_t *)a->user_data;
    if(r && r->token && r->token->active){
        r->token->active = 0;
        g_anim_diag_cancels++;
    }
    free(r);
}
void anim_token_init(anim_token_t *t, lv_obj_t *target, lv_anim_exec_xcb_t exec_cb){
    if(!t) return;
    t->target = target; t->exec_cb = exec_cb; t->generation = 0; t->active = 0;
}
void anim_token_cancel(anim_token_t *t){
    if(!t) return;
    if(t->active) g_anim_diag_cancels++;
    t->generation++;
    t->active = 0;
    if(t->target && t->exec_cb) lv_anim_delete(t->target, t->exec_cb);
}
int anim_token_active(const anim_token_t *t){ return t && t->active; }
uint32_t anim_token_generation(const anim_token_t *t){ return t ? t->generation : 0; }

void anim_token_bind(anim_token_t *t, lv_obj_t *target, lv_anim_exec_xcb_t exec_cb){
    if(!t) return;
    if(t->target && t->exec_cb) lv_anim_delete(t->target, t->exec_cb);
    t->generation++;
    t->target = target; t->exec_cb = exec_cb; t->active = 0;
}
int anim_token_start_delayed(anim_token_t *t, int from, int to, uint32_t ms, int ease, uint32_t delay,
                             void (*done)(void *ctx), void *ctx){
    if(!t || !t->target || !t->exec_cb) return 0;
    /* replace our own running animation first; the deleted callback frees its context */
    if(t->exec_cb) lv_anim_delete(t->target, t->exec_cb);
    uint32_t gen = ++t->generation;
    t->active = 0;
    if(lv_anim_count_running() >= anim_active_limit()){
        g_anim_diag_fallbacks++;
        t->exec_cb(t->target, to);
        if(done) done(ctx);
        return 0;
    }
    anim_token_run_t *r = (anim_token_run_t *)calloc(1, sizeof *r);
    if(!r){
        t->exec_cb(t->target, to);
        if(done) done(ctx);
        return 0;
    }
    r->token = t; r->generation = gen; r->done = done; r->ctx = ctx;
    lv_anim_t a;
    lv_anim_init(&a);
    lv_anim_set_var(&a, t->target);
    lv_anim_set_values(&a, from, to);
    lv_anim_set_duration(&a, ms ? ms : 1);
    if(delay) lv_anim_set_delay(&a, delay);
    lv_anim_set_exec_cb(&a, t->exec_cb);
    if(ease == ANIM_EASE_EXIT) lv_anim_set_path_cb(&a, lv_anim_path_ease_in);
    else anim_ease_apply(&a, ease);
    lv_anim_set_user_data(&a, r);
    lv_anim_set_completed_cb(&a, token_completed);
    lv_anim_set_deleted_cb(&a, token_deleted);
    t->active = 1;
    g_anim_diag_starts++;
    lv_anim_start(&a);
    return 1;
}
int anim_token_start(anim_token_t *t, int from, int to, uint32_t ms, int ease,
                     void (*done)(void *ctx), void *ctx){
    return anim_token_start_delayed(t, from, to, ms, ease, 0, done, ctx);
}
static void token_exec_x(void *o, int32_t v){ lv_obj_set_x((lv_obj_t *)o, (int)v); }
static void token_exec_y(void *o, int32_t v){ lv_obj_set_y((lv_obj_t *)o, (int)v); }
static void token_exec_opa(void *o, int32_t v){ lv_obj_set_style_opa((lv_obj_t *)o, (lv_opa_t)v, 0); }
static void token_exec_zoom(void *o, int32_t v){
    lv_obj_set_style_transform_scale_x((lv_obj_t *)o, (int)v, 0);
    lv_obj_set_style_transform_scale_y((lv_obj_t *)o, (int)v, 0);
}
static void token_prepare(anim_token_t *t, lv_obj_t *o, lv_anim_exec_xcb_t cb){
    anim_token_bind(t, o, cb);
}
int anim_token_slide_x(anim_token_t *t, lv_obj_t *o, int from, int to, uint32_t ms, int ease,
                       void (*done)(void *ctx), void *ctx){
    token_prepare(t, o, token_exec_x);
    return anim_token_start(t, from, to, ms, ease, done, ctx);
}
int anim_token_slide_y(anim_token_t *t, lv_obj_t *o, int from, int to, uint32_t ms, int ease,
                       void (*done)(void *ctx), void *ctx){
    token_prepare(t, o, token_exec_y);
    return anim_token_start(t, from, to, ms, ease, done, ctx);
}
int anim_token_fade(anim_token_t *t, lv_obj_t *o, lv_opa_t from, lv_opa_t to, uint32_t ms, int ease,
                    void (*done)(void *ctx), void *ctx){
    token_prepare(t, o, token_exec_opa);
    return anim_token_start(t, (int)from, (int)to, ms, ease, done, ctx);
}
int anim_token_zoom(anim_token_t *t, lv_obj_t *o, int in, uint32_t ms, int ease,
                    void (*done)(void *ctx), void *ctx){
    token_prepare(t, o, token_exec_zoom);
    return anim_token_start(t, in ? 246 : 256, in ? 256 : 246, ms, ease, done, ctx);
}
static void on_done(lv_anim_t *a){
    if(a->user_data){ ((lv_anim_completed_cb_t)a->user_data)(a); }
}

/* ---- spring easing ------------------------------------------------------ */
/* smooth spring ~= ease-out cubic; bouncy ~= overshoot. Both are the built-in
 * O(1) path callbacks, wrapped so callers use one vocabulary. */
int32_t anim_path_spring(const lv_anim_t *a){ return lv_anim_path_ease_out(a); }
int32_t anim_path_spring_bouncy(const lv_anim_t *a){ return lv_anim_path_overshoot(a); }

/* ---- helpers ------------------------------------------------------------ */
static void exec_x(void *o, int32_t v){ lv_obj_set_x((lv_obj_t*)o, (int)v); }
static void exec_y(void *o, int32_t v){ lv_obj_set_y((lv_obj_t*)o, (int)v); }
static void exec_opa(void *o, int32_t v){ lv_obj_set_style_opa((lv_obj_t*)o, (lv_opa_t)v, 0); }
static void exec_zoom(void *o, int32_t v){
    lv_obj_set_style_transform_scale_x((lv_obj_t*)o, (int)v, 0);
    lv_obj_set_style_transform_scale_y((lv_obj_t*)o, (int)v, 0);
}

static void start(lv_obj_t *o, lv_anim_exec_xcb_t xcb, int from, int to,
                  uint32_t ms, lv_anim_path_cb_t path, lv_anim_completed_cb_t done){
    lv_anim_delete(o, xcb);   /* replace our OWN running anim first, so it frees a slot before the budget check */
    if(lv_anim_count_running() >= (th_simple()?8:ANIM_MAX_ACTIVE)){
        /* genuinely over budget (from OTHER objects): snap to end state, fire done synchronously */
        xcb(o, to);
        if(done){ lv_anim_t tmp; lv_anim_init(&tmp); tmp.var=o; done(&tmp); }
        return;
    }
    lv_anim_t a; lv_anim_init(&a);
    lv_anim_set_var(&a, o);
    lv_anim_set_values(&a, from, to);
    lv_anim_set_duration(&a, ms);
    lv_anim_set_exec_cb(&a, xcb);
    lv_anim_set_path_cb(&a, path ? path : anim_path_spring);
    a.user_data = (void*)done;
    lv_anim_set_completed_cb(&a, on_done);
    lv_anim_start(&a);
}

void anim_slide_x(lv_obj_t *o, int from, int to, uint32_t ms, lv_anim_completed_cb_t done){
    start(o, exec_x, from, to, ms, anim_path_spring, done);
}
void anim_slide_y(lv_obj_t *o, int from, int to, uint32_t ms, lv_anim_completed_cb_t done){
    start(o, exec_y, from, to, ms, anim_path_spring, done);
}
void anim_fade(lv_obj_t *o, lv_opa_t from, lv_opa_t to, uint32_t ms, lv_anim_completed_cb_t done){
    start(o, exec_opa, from, to, ms, anim_path_spring, done);
}
void anim_scale(lv_obj_t *o, int from_pct, int to_pct, uint32_t ms){
    start(o, exec_zoom, from_pct, to_pct, ms, anim_path_spring_bouncy, NULL);
}

static void press_up(lv_anim_t *a){ /* second leg: back to full size */
    lv_obj_t *o = (lv_obj_t*)a->var;
    start(o, exec_zoom, 240, 256, ANIM_FAST, anim_path_spring_bouncy, NULL);
}
void anim_press(lv_obj_t *o){
    start(o, exec_zoom, 256, 240, 90, anim_path_spring, press_up);
}
/* 3.2.0 polish (Disco, Squash, Null; Ring, Braun and Zune keep their motion) */
static int polish_on(void){ return (th_disco_family() || th_null()) && !th_zune(); }
static void exec_ty(void *o, int32_t v){ lv_obj_set_style_translate_y((lv_obj_t*)o, (int)v, 0); }
static void pop_done(lv_anim_t *a){ lv_obj_remove_local_style_prop((lv_obj_t*)a->var, LV_STYLE_OPA, 0); }
void anim_pop_in(lv_obj_t *o){
    if(!o || !polish_on()) return;
    start(o, exec_ty, 10, 0, 140, anim_path_spring, NULL);              /* rises 10 px into place */
    start(o, exec_opa, LV_OPA_TRANSP, LV_OPA_COVER, 140, anim_path_spring, pop_done);   /* and fades in */
}
void anim_toast_in(lv_obj_t *o){
    if(!o || !polish_on()) return;
    start(o, exec_ty, -14, 0, 200, anim_path_spring, NULL);             /* eases down from under the header */
}

/* Leading-edge card definition for a sliding full-screen panel. On a near-black UI a black drop-
 * shadow is invisible, so a slide reads as "content sprites sliding," not a clean card. Instead we
 * put a crisp 1px hairline (white @ ~10%) on the panel's LEFT edge: it's the card's leading edge as
 * it slides in, and at rest (x=0) it sits on the round bezel's extreme-left column (masked). */
void anim_panel_shadow(lv_obj_t *root){
    lv_obj_set_style_border_side(root, LV_BORDER_SIDE_LEFT, 0);
    lv_obj_set_style_border_width(root, 1, 0);
    lv_obj_set_style_border_color(root, TC(TEXT_PRIMARY), 0);
    lv_obj_set_style_border_opa(root, 26, 0);   /* ~10% */
    lv_obj_set_style_pad_left(root, -1, 0);     /* the hairline must not indent the screen: content stays truly centred */
}

/* Like start(), but with a cubic EASE-OUT path (cubic-bezier 0.33,1,0.68,1) - the "confident arrival"
 * curve: most of the distance is covered fast, then a gentle settle, but LESS front-loaded than expo so
 * it doesn't cram the motion into a couple of frames on this ~30fps software renderer. One curve for
 * every screen transition = a cohesive motion language. */
static void start_expo(lv_obj_t *o, lv_anim_exec_xcb_t xcb, int from, int to,
                       uint32_t ms, lv_anim_completed_cb_t done){
    lv_anim_delete(o, xcb);   /* replace our OWN running anim first, so it frees a slot before the budget check */
    if(lv_anim_count_running() >= (th_simple()?8:ANIM_MAX_ACTIVE)){
        xcb(o, to);
        if(done){ lv_anim_t tmp; lv_anim_init(&tmp); tmp.var=o; done(&tmp); }
        return;
    }
    lv_anim_t a; lv_anim_init(&a);
    lv_anim_set_var(&a, o);
    lv_anim_set_values(&a, from, to);
    lv_anim_set_duration(&a, ms);
    lv_anim_set_exec_cb(&a, xcb);
    lv_anim_set_path_cb(&a, lv_anim_path_custom_bezier3);
    LV_ANIM_SET_EASE_OUT_CUBIC(&a);           /* (0.33, 1, 0.68, 1) */
    a.user_data = (void*)done;
    lv_anim_set_completed_cb(&a, on_done);
    lv_anim_start(&a);
}

/* Page-transition slide: exponential ease-out, the confident-arrival curve. */
void anim_page_slide(lv_obj_t *o, int from, int to, uint32_t ms, lv_anim_completed_cb_t done){
    start_expo(o, exec_x, from, to, ms, done);
}

/* Depth scrim: a reusable full-screen translucent-black overlay that dims the screen BENEATH the
 * incoming panel during a push (0 -> ~14%) and lifts on back, so the covered screen reads as
 * receding. Cheap (one rect), no re-render of the heavy screen underneath. */
void anim_scrim_fade(lv_obj_t *scrim, int in, uint32_t ms){
    start_expo(scrim, exec_opa, in ? 0 : 36, in ? 36 : 0, ms, NULL);  /* 36/255 ~= 14% */
}

/* Sweep an lv_arc's value (expo-out) - a vector redraw, not a transform, so it's cheap/smooth on
 * the SW renderer. Used by the boot splash's signature ring drawing itself in. */
static void exec_arc(void *o, int32_t v){ lv_arc_set_value((lv_obj_t*)o, (int)v); }
void anim_arc_value(lv_obj_t *o, int from, int to, uint32_t ms, lv_anim_completed_cb_t done){
    start_expo(o, exec_arc, from, to, ms, done);
}

/* Zoom transition: scale + fade together (expo-out), pivot at the object's centre. No moving edge,
 * so no seam. in=1 = APPEAR (96%->100%, fade in) = a screen coming forward; in=0 = RECEDE
 * (100%->96%, fade out) = a screen going back. Two anims (scale + opacity) on the same object. */
void anim_zoom(lv_obj_t *o, int in, uint32_t ms, lv_anim_completed_cb_t done){
    start_expo(o, exec_zoom, in ? 246 : 256, in ? 256 : 246, ms, done);   /* 246/256 = 96% */
    start_expo(o, exec_opa,  in ? 0   : 255, in ? 255 : 0,   ms, NULL);
}
