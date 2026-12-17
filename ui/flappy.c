/* SPDX-License-Identifier: GPL-3.0-or-later */
/* Copyright (C) 2026 diskOS contributors */
/* Flappy Bird style tap-to-flap game built into mq_ui (scr_flappy). */
#include "screens.h"
#include "theme.h"
#include "theme_kit.h"
#include "flappy_core.h"
#include "score_store.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#ifndef FLAPPY_SCORE_PATH
#define FLAPPY_SCORE_PATH "/usr/data/flappy/scores.conf"
#endif

#define FL_TOUCH_SLOP 14

static lv_obj_t *g_root, *g_bird, *g_pipe_top[FLAPPY_PIPES], *g_pipe_bot[FLAPPY_PIPES];
static lv_obj_t *g_score, *g_msg, *g_retry, *g_exit, *g_over_box;
static lv_timer_t *g_tick;
static flappy_game_t g_game;
static int g_best;
static uint32_t g_last_tick;
static float g_accum;
static lv_point_t g_press;
static int g_moved, g_have_root;

static void flappy_paint_labels(void){
    if(!g_score) return;
    char b[64];
    snprintf(b, sizeof b, "Score %d   Best %d", g_game.score, g_best);
    lv_label_set_text(g_score, b);
}

static void flappy_sync_objects(void){
    if(!g_root) return;
    lv_obj_set_pos(g_bird, FLAPPY_BIRD_X, (int)g_game.bird_y);
    for(int i = 0; i < FLAPPY_PIPES; i++){
        flappy_pipe_t *p = &g_game.pipes[i];
        if(!p->active){
            lv_obj_add_flag(g_pipe_top[i], LV_OBJ_FLAG_HIDDEN);
            lv_obj_add_flag(g_pipe_bot[i], LV_OBJ_FLAG_HIDDEN);
            continue;
        }
        int x = (int)p->x;
        int top_h = p->gap_y - FLAPPY_CEIL_Y;
        int bot_y = p->gap_y + p->gap_h;
        int bot_h = FLAPPY_GROUND_Y - bot_y;
        lv_obj_set_pos(g_pipe_top[i], x, FLAPPY_CEIL_Y);
        lv_obj_set_size(g_pipe_top[i], FLAPPY_PIPE_W, top_h > 0 ? top_h : 1);
        lv_obj_set_pos(g_pipe_bot[i], x, bot_y);
        lv_obj_set_size(g_pipe_bot[i], FLAPPY_PIPE_W, bot_h > 0 ? bot_h : 1);
        lv_obj_remove_flag(g_pipe_top[i], LV_OBJ_FLAG_HIDDEN);
        lv_obj_remove_flag(g_pipe_bot[i], LV_OBJ_FLAG_HIDDEN);
    }
}

static void flappy_timer_set(int on){
    if(!g_tick) return;
    if(on){ lv_timer_reset(g_tick); lv_timer_resume(g_tick); }
    else lv_timer_pause(g_tick);
}

static void flappy_show_over(void){
    if(!g_root) return;
    flappy_paint_labels();
    flappy_timer_set(0);
    lv_label_set_text(g_msg, "Game over");
    lv_obj_remove_flag(g_msg, LV_OBJ_FLAG_HIDDEN);
    lv_obj_remove_flag(g_over_box, LV_OBJ_FLAG_HIDDEN);
    lv_obj_move_foreground(g_over_box);
}

static void flappy_save_best(void){
    if(g_game.score > g_best){
        g_best = g_game.score;
        (void)score_store_save(FLAPPY_SCORE_PATH, g_best);
        flappy_paint_labels();
    }
}

static void flappy_on_over(void){
    flappy_save_best();
    flappy_show_over();
}

static void flappy_tick(lv_timer_t *t){
    (void)t;
    if(!g_have_root) return;
    if(screen_current() != SCR_FLAPPY || ui_display_is_off()){
        if(g_game.state == FLAPPY_RUN){ flappy_save_best(); flappy_game_pause(&g_game); }
        flappy_timer_set(0);
        return;
    }
    if(g_game.state != FLAPPY_RUN){ flappy_timer_set(0); return; }
    uint32_t now = lv_tick_get();
    uint32_t elapsed = now - g_last_tick;
    g_last_tick = now;
    if(elapsed > 60) elapsed = 60;                 /* never jump physics after a stall */
    g_accum += (float)elapsed / 1000.0f;
    if(g_accum > 0.06f) g_accum = 0.06f;
    while(g_accum >= 0.02f && g_game.state == FLAPPY_RUN){
        flappy_game_step(&g_game, 0.02f);
        g_accum -= 0.02f;
    }
    flappy_sync_objects();
    flappy_paint_labels();
    if(g_game.state == FLAPPY_OVER) flappy_on_over();
}

static void flappy_start_run(void){
    flappy_game_reset(&g_game);
    g_game.state = FLAPPY_RUN;
    g_game.vy = -360.0f;
    g_accum = 0.0f;
    g_last_tick = lv_tick_get();
    lv_obj_add_flag(g_msg, LV_OBJ_FLAG_HIDDEN);
    lv_obj_add_flag(g_over_box, LV_OBJ_FLAG_HIDDEN);
    flappy_paint_labels();
    flappy_sync_objects();
    flappy_timer_set(1);
}

static void flappy_retry_cb(lv_event_t *e){
    if(lv_event_get_code(e) != LV_EVENT_CLICKED) return;
    flappy_start_run();
}

static void flappy_exit_cb(lv_event_t *e){
    if(lv_event_get_code(e) != LV_EVENT_CLICKED) return;
    flappy_save_best();
    flappy_game_pause(&g_game);
    flappy_timer_set(0);
    screen_back();
}

static void flappy_touch_cb(lv_event_t *e){
    lv_event_code_t c = lv_event_get_code(e);
    if(lv_event_get_target(e) != g_root) return;
    lv_indev_t *in = lv_indev_active();
    lv_point_t p = { 0, 0 };
    if(in) lv_indev_get_point(in, &p);
    if(c == LV_EVENT_PRESSED){ g_press = p; g_moved = 0; return; }
    if(c == LV_EVENT_PRESSING){
        if(abs(p.x - g_press.x) > FL_TOUCH_SLOP || abs(p.y - g_press.y) > FL_TOUCH_SLOP) g_moved = 1;
        return;
    }
    if(c == LV_EVENT_PRESS_LOST){ g_moved = 0; return; }
    if(c != LV_EVENT_RELEASED || g_moved) return;
    if(g_game.state == FLAPPY_READY){
        flappy_game_flap(&g_game);
        g_last_tick = lv_tick_get(); g_accum = 0.0f;
        lv_obj_add_flag(g_msg, LV_OBJ_FLAG_HIDDEN);
        flappy_timer_set(1);
    } else if(g_game.state == FLAPPY_RUN){
        flappy_game_flap(&g_game);
    } else if(g_game.state == FLAPPY_PAUSED){
        flappy_game_resume(&g_game);
        g_last_tick = lv_tick_get(); g_accum = 0.0f;
        lv_obj_add_flag(g_msg, LV_OBJ_FLAG_HIDDEN);
        flappy_timer_set(1);
    }
}

static lv_obj_t *flappy_rect(lv_obj_t *parent, int x, int y, int w, int h, lv_color_t col, int radius){
    lv_obj_t *o = lv_obj_create(parent);
    lv_obj_remove_style_all(o); kit_keep(o);
    lv_obj_remove_flag(o, LV_OBJ_FLAG_CLICKABLE | LV_OBJ_FLAG_SCROLLABLE);
    lv_obj_set_pos(o, x, y); lv_obj_set_size(o, w, h);
    lv_obj_set_style_radius(o, radius, 0);
    lv_obj_set_style_bg_color(o, col, 0); lv_obj_set_style_bg_opa(o, LV_OPA_COVER, 0);
    return o;
}

static lv_obj_t *flappy_pill(lv_obj_t *parent, const char *text, int x, int y, lv_event_cb_t cb){
    lv_obj_t *b = lv_button_create(parent);
    lv_obj_remove_style_all(b); kit_keep(b);
    lv_obj_set_pos(b, x, y); lv_obj_set_size(b, 104, 40);
    lv_obj_set_style_radius(b, LV_RADIUS_CIRCLE, 0);
    lv_obj_set_style_bg_color(b, TC(ACCENT_PRIMARY), 0);
    lv_obj_set_style_bg_opa(b, LV_OPA_COVER, 0);
    lv_obj_set_style_bg_color(b, TC(PRIMARY_PRESSED), LV_STATE_PRESSED);
    lv_obj_add_event_cb(b, cb, LV_EVENT_CLICKED, NULL);
    lv_obj_t *l = lv_label_create(b); lv_label_set_text(l, text);
    lv_obj_set_style_text_font(l, TF(UI_16), 0); lv_obj_set_style_text_color(l, TC(ON_ACCENT), 0);
    lv_obj_center(l);
    return b;
}

void flappy_create(lv_obj_t *root){
    g_root = root; g_have_root = 1;
    lv_obj_set_style_bg_color(root, TC(CANVAS), 0);
    lv_obj_set_style_bg_opa(root, LV_OPA_COVER, 0);
    lv_obj_remove_flag(root, LV_OBJ_FLAG_SCROLLABLE);
    ui_header(root, "Flappy Bird");

    g_score = lv_label_create(root); kit_keep(g_score);
    lv_obj_set_style_text_font(g_score, TF(UI_14), 0);
    lv_obj_set_style_text_color(g_score, TC(TEXT_SECONDARY), 0);
    lv_obj_align(g_score, LV_ALIGN_TOP_MID, 0, 56);
    flappy_paint_labels();

    /* ground line and safe play field borders */
    flappy_rect(root, FLAPPY_FIELD_X0, FLAPPY_GROUND_Y, FLAPPY_FIELD_X1 - FLAPPY_FIELD_X0, 3, TC(TEXT_PRIMARY), 1);

    for(int i = 0; i < FLAPPY_PIPES; i++){
        g_pipe_top[i] = flappy_rect(root, 0, FLAPPY_CEIL_Y, FLAPPY_PIPE_W, 1, TC(TEXT_SECONDARY), 5);
        lv_obj_set_style_border_width(g_pipe_top[i], 2, 0);
        lv_obj_set_style_border_color(g_pipe_top[i], TC(TEXT_PRIMARY), 0);
        lv_obj_set_style_border_opa(g_pipe_top[i], 130, 0);
        lv_obj_add_flag(g_pipe_top[i], LV_OBJ_FLAG_HIDDEN);
        g_pipe_bot[i] = flappy_rect(root, 0, FLAPPY_CEIL_Y, FLAPPY_PIPE_W, 1, TC(TEXT_SECONDARY), 5);
        lv_obj_set_style_border_width(g_pipe_bot[i], 2, 0);
        lv_obj_set_style_border_color(g_pipe_bot[i], TC(TEXT_PRIMARY), 0);
        lv_obj_set_style_border_opa(g_pipe_bot[i], 130, 0);
        lv_obj_add_flag(g_pipe_bot[i], LV_OBJ_FLAG_HIDDEN);
    }

    g_bird = flappy_rect(root, FLAPPY_BIRD_X, 160, FLAPPY_BIRD_W, FLAPPY_BIRD_H, TC(ACCENT_PRIMARY), 7);
    lv_obj_set_style_border_width(g_bird, 2, 0);
    lv_obj_set_style_border_color(g_bird, TC(CANVAS), 0);
    lv_obj_t *eye = flappy_rect(g_bird, 14, 3, 5, 5, TC(CANVAS), LV_RADIUS_CIRCLE);
    (void)eye;

    g_msg = lv_label_create(root); kit_keep(g_msg);
    lv_obj_set_width(g_msg, 220);
    lv_obj_set_style_text_align(g_msg, LV_TEXT_ALIGN_CENTER, 0);
    lv_obj_set_style_text_font(g_msg, TF(UI_18), 0);
    lv_obj_set_style_text_color(g_msg, TC(TEXT_PRIMARY), 0);
    lv_label_set_text(g_msg, "Tap to flap");
    lv_obj_align(g_msg, LV_ALIGN_TOP_MID, 0, 132);

    g_over_box = lv_obj_create(root);
    lv_obj_remove_style_all(g_over_box); kit_keep(g_over_box);
    lv_obj_set_size(g_over_box, 232, 52);
    lv_obj_align(g_over_box, LV_ALIGN_TOP_MID, 0, 188);
    lv_obj_remove_flag(g_over_box, LV_OBJ_FLAG_SCROLLABLE);
    g_retry = flappy_pill(g_over_box, "Retry", 4, 6, flappy_retry_cb);
    g_exit = flappy_pill(g_over_box, "Exit", 124, 6, flappy_exit_cb);
    lv_obj_add_flag(g_over_box, LV_OBJ_FLAG_HIDDEN);

    lv_obj_add_flag(root, LV_OBJ_FLAG_CLICKABLE);
    lv_obj_clear_flag(root, LV_OBJ_FLAG_GESTURE_BUBBLE);
    lv_obj_add_event_cb(root, flappy_touch_cb, LV_EVENT_PRESSED, NULL);
    lv_obj_add_event_cb(root, flappy_touch_cb, LV_EVENT_PRESSING, NULL);
    lv_obj_add_event_cb(root, flappy_touch_cb, LV_EVENT_RELEASED, NULL);
    lv_obj_add_event_cb(root, flappy_touch_cb, LV_EVENT_PRESS_LOST, NULL);
    if(!g_tick){ g_tick = lv_timer_create(flappy_tick, FLAPPY_STEP_MS, NULL); flappy_timer_set(0); }
}

void flappy_open(void){
    if(!g_root) return;
    flappy_game_init(&g_game, (uint32_t)lv_tick_get() | 1u);
    g_best = score_store_load(FLAPPY_SCORE_PATH);
    g_accum = 0.0f; g_last_tick = lv_tick_get();
    lv_obj_remove_flag(g_msg, LV_OBJ_FLAG_HIDDEN);
    lv_label_set_text(g_msg, "Tap to flap");
    lv_obj_add_flag(g_over_box, LV_OBJ_FLAG_HIDDEN);
    flappy_paint_labels();
    flappy_sync_objects();
    flappy_timer_set(0);
    screen_show(SCR_FLAPPY);
}

/* Called by the main loop when the panel turns back on: resume a screen-off pause without a time jump. */
void flappy_display_wake(void){
    if(!g_root || screen_current() != SCR_FLAPPY || ui_display_is_off()) return;
    if(g_game.state == FLAPPY_PAUSED){
        flappy_game_resume(&g_game);
        g_last_tick = lv_tick_get(); g_accum = 0.0f;
        lv_obj_add_flag(g_msg, LV_OBJ_FLAG_HIDDEN);
        flappy_timer_set(1);
    }
}

void flappy_landing(void){
    applanding_show("Flappy Bird", "Tap to flap. Dodge the pipes.",
                    "Tap to flap through the pipes.\nGravity does the rest.", "Play", APP_BUILTIN_FLAPPY);
}

/* Host/render helpers: deterministic states without running the device loop. */
void flappy_test_begin(void){
    if(!g_root) return;
    g_best = score_store_load(FLAPPY_SCORE_PATH);
    flappy_game_init(&g_game, 0x1234567u);
    g_game.state = FLAPPY_RUN;
    g_game.bird_y = 156.0f;
    g_game.vy = 0.0f;
    g_game.score = 12;
    memset(g_game.pipes, 0, sizeof g_game.pipes);
    g_game.pipes[0].active = 1; g_game.pipes[0].x = 228.0f;
    g_game.pipes[0].gap_y = 112; g_game.pipes[0].gap_h = 128;
    g_game.pipes[1].active = 1; g_game.pipes[1].x = 62.0f;
    g_game.pipes[1].gap_y = 148; g_game.pipes[1].gap_h = 128;
    g_accum = 0.0f; g_last_tick = lv_tick_get();
    lv_obj_add_flag(g_msg, LV_OBJ_FLAG_HIDDEN);
    lv_obj_add_flag(g_over_box, LV_OBJ_FLAG_HIDDEN);
    flappy_paint_labels();
    flappy_sync_objects();
    flappy_timer_set(0);
}
void flappy_test_step(int frames, int flap_every){
    if(!g_root) return;
    if(g_game.state == FLAPPY_READY || g_game.state == FLAPPY_PAUSED) flappy_game_resume(&g_game);
    if(g_game.state == FLAPPY_RUN) g_game.state = FLAPPY_RUN;
    for(int i = 0; i < frames && g_game.state == FLAPPY_RUN; i++){
        if(flap_every > 0 && i % flap_every == 0) flappy_game_flap(&g_game);
        flappy_game_step(&g_game, 0.02f);
    }
    flappy_sync_objects();
    flappy_paint_labels();
}
void flappy_test_pause(void){
    if(!g_root) return;
    flappy_game_pause(&g_game);
    lv_label_set_text(g_msg, "Paused");
    lv_obj_remove_flag(g_msg, LV_OBJ_FLAG_HIDDEN);
    flappy_timer_set(0);
}
void flappy_test_set_best(int best){
    if(best > g_best) g_best = best;
    flappy_paint_labels();
}
void flappy_test_game_over(void){
    if(!g_root) return;
    if(g_game.score < 1) g_game.score = 9876;
    g_game.state = FLAPPY_OVER;
    flappy_show_over();
}
int flappy_test_state(void){ return g_game.state; }
int flappy_test_score(void){ return g_game.score; }
int flappy_test_vy(void){ return (int)(g_game.vy * 100.0f); }
int flappy_test_y(void){ return (int)(g_game.bird_y * 100.0f); }
