/* SPDX-License-Identifier: GPL-3.0-or-later */
/* Copyright (C) 2026 diskOS contributors */
/* Space Invaders style fixed shooter built into mq_ui (SCR_INVADERS). */
#include "screens.h"
#include "theme.h"
#include "theme_kit.h"
#include "invaders_core.h"
#include "score_store.h"
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#ifndef INVADERS_SCORE_PATH
#define INVADERS_SCORE_PATH "/usr/data/invaders/scores.conf"
#endif

#define INV_TOUCH_SLOP 12
#define INV_RENDER_MS 33

static lv_obj_t *g_root, *g_canvas, *g_hud, *g_msg, *g_over_box, *g_retry, *g_exit;
static lv_timer_t *g_tick;
static uint8_t *g_buf;
static inv_game_t g_game;
static int g_best, g_have_root, g_dirty = 1;
static uint32_t g_last_tick, g_render_acc;
static float g_step_acc;
static lv_point_t g_press;
static int g_drag, g_moved;
static lv_color_t g_c_bg, g_c_alien, g_c_cannon, g_c_bullet, g_c_ebullet, g_c_shield, g_c_line;

static void inv_paint_labels(void){
    if(!g_hud) return;
    char b[96];
    snprintf(b, sizeof b, "Score %d  Lives %d  Wave %d\nBest %d", g_game.score, g_game.lives, g_game.wave, g_best);
    lv_label_set_text(g_hud, b);
}

static void inv_rect(lv_layer_t *L, int x, int y, int w, int h, lv_color_t c, int radius){
    if(w <= 0 || h <= 0) return;
    lv_draw_rect_dsc_t d;
    lv_draw_rect_dsc_init(&d);
    d.bg_color = c; d.bg_opa = LV_OPA_COVER; d.radius = radius;
    lv_area_t a = { x, y, x + w - 1, y + h - 1 };
    lv_draw_rect(L, &d, &a);
}

static void inv_paint(void){
    if(!g_canvas) return;
    lv_canvas_fill_bg(g_canvas, g_c_bg, LV_OPA_COVER);
    lv_layer_t L;
    lv_canvas_init_layer(g_canvas, &L);
    /* safe-area field outline */
    inv_rect(&L, INV_FIELD_X0, INV_FIELD_Y0, INV_FIELD_X1 - INV_FIELD_X0, 2, g_c_line, 1);
    inv_rect(&L, INV_FIELD_X0, INV_FIELD_Y1 - 2, INV_FIELD_X1 - INV_FIELD_X0, 2, g_c_line, 1);
    /* aliens */
    for(int r = 0; r < INV_ROWS; r++) for(int c = 0; c < INV_COLS; c++){
        if(!g_game.aliens[r][c]) continue;
        int x = (int)(g_game.formation_x + (float)(c * INV_ALIEN_DX));
        int y = (int)(g_game.formation_y + (float)(r * INV_ALIEN_DY));
        inv_rect(&L, x, y, INV_ALIEN_W, INV_ALIEN_H, g_c_alien, 3);
        inv_rect(&L, x + 3, y + 3, 4, 4, g_c_bg, 1);
        inv_rect(&L, x + INV_ALIEN_W - 7, y + 3, 4, 4, g_c_bg, 1);
    }
    /* shields */
    for(int s = 0; s < INV_SHIELDS; s++){
        int ox = inv_shield_origin_x(s);
        for(int c = 0; c < INV_SHIELD_COLS; c++) for(int r = 0; r < INV_SHIELD_ROWS; r++){
            if(!g_game.shields[s][c][r]) continue;
            inv_rect(&L, ox + c * INV_SHIELD_W, INV_SHIELD_Y + r * INV_SHIELD_H, INV_SHIELD_W, INV_SHIELD_H, g_c_shield, 1);
        }
    }
    /* bullets */
    for(int i = 0; i < INV_PLAYER_BULLETS; i++){
        inv_bullet_t *b = &g_game.pbullets[i];
        if(b->active) inv_rect(&L, (int)b->x - 2, (int)b->y, 4, 10, g_c_bullet, 2);
    }
    for(int i = 0; i < INV_ENEMY_BULLETS; i++){
        inv_bullet_t *b = &g_game.ebullets[i];
        if(b->active) inv_rect(&L, (int)b->x - 2, (int)b->y, 4, 10, g_c_ebullet, 2);
    }
    /* cannon */
    int cx = (int)g_game.cannon_x;
    inv_rect(&L, cx - INV_CANNON_W / 2, INV_CANNON_Y, INV_CANNON_W, INV_CANNON_H, g_c_cannon, 3);
    inv_rect(&L, cx - 3, INV_CANNON_Y - 6, 6, 6, g_c_cannon, 2);
    lv_canvas_finish_layer(g_canvas, &L);
    lv_obj_invalidate(g_canvas);
    g_dirty = 0;
}

static void inv_timer_set(int on){
    if(!g_tick) return;
    if(on){ lv_timer_reset(g_tick); lv_timer_resume(g_tick); }
    else lv_timer_pause(g_tick);
}

static void inv_save_best(void){
    if(g_game.score > g_best){
        g_best = g_game.score;
        (void)score_store_save(INVADERS_SCORE_PATH, g_best);
        inv_paint_labels();
    }
}

static void inv_show_over(void){
    if(!g_root) return;
    inv_save_best();
    inv_timer_set(0);
    lv_label_set_text(g_msg, "Game over");
    lv_obj_remove_flag(g_msg, LV_OBJ_FLAG_HIDDEN);
    lv_obj_remove_flag(g_over_box, LV_OBJ_FLAG_HIDDEN);
    lv_obj_move_foreground(g_over_box);
    inv_paint();
}

static void inv_tick(lv_timer_t *t){
    (void)t;
    if(!g_have_root) return;
    if(screen_current() != SCR_INVADERS || ui_display_is_off()){
        if(g_game.state == INV_RUN){ inv_save_best(); inv_game_pause(&g_game); }
        inv_timer_set(0);
        return;
    }
    if(g_game.state != INV_RUN){ inv_timer_set(0); return; }
    uint32_t now = lv_tick_get();
    uint32_t elapsed = now - g_last_tick;
    g_last_tick = now;
    if(elapsed > 60) elapsed = 60;
    g_step_acc += (float)elapsed / 1000.0f;
    if(g_step_acc > 0.06f) g_step_acc = 0.06f;
    while(g_step_acc >= 0.02f && g_game.state == INV_RUN){
        inv_game_step(&g_game, 0.02f);
        g_step_acc -= 0.02f;
        g_dirty = 1;
    }
    g_render_acc += elapsed;
    if(g_dirty && g_render_acc >= INV_RENDER_MS){
        g_render_acc = 0;
        inv_paint();
        inv_paint_labels();
    }
    if(g_game.state == INV_OVER){ inv_paint_labels(); inv_show_over(); }
}

static void inv_start_game(void){
    inv_game_init(&g_game, (uint32_t)lv_tick_get() | 1u);
    inv_game_start(&g_game);
    g_step_acc = 0.0f; g_render_acc = 0; g_last_tick = lv_tick_get();
    lv_obj_add_flag(g_msg, LV_OBJ_FLAG_HIDDEN);
    lv_obj_add_flag(g_over_box, LV_OBJ_FLAG_HIDDEN);
    inv_paint_labels();
    inv_paint();
    inv_timer_set(1);
}

static void inv_retry_cb(lv_event_t *e){
    if(lv_event_get_code(e) != LV_EVENT_CLICKED) return;
    inv_start_game();
}

static void inv_exit_cb(lv_event_t *e){
    if(lv_event_get_code(e) != LV_EVENT_CLICKED) return;
    inv_save_best();
    inv_game_pause(&g_game);
    inv_timer_set(0);
    screen_back();
}

static void inv_touch_cb(lv_event_t *e){
    lv_event_code_t c = lv_event_get_code(e);
    if(lv_event_get_target(e) != g_root) return;
    lv_indev_t *in = lv_indev_active();
    lv_point_t p = { 0, 0 };
    if(in) lv_indev_get_point(in, &p);
    if(c == LV_EVENT_PRESSED){
        g_press = p; g_drag = 0; g_moved = 0;
        if(g_game.state == INV_READY){ inv_start_game(); g_moved = 1; }   /* start tick; this tap is not also a shot */
        return;
    }
    if(c == LV_EVENT_PRESSING){
        int dx = p.x - g_press.x, dy = p.y - g_press.y;
        if(abs(dx) > INV_TOUCH_SLOP || abs(dy) > INV_TOUCH_SLOP) g_drag = 1;
        if(g_drag && g_game.state == INV_RUN){
            inv_game_move_cannon(&g_game, (float)p.x);
            g_dirty = 1;
        }
        return;
    }
    if(c == LV_EVENT_PRESS_LOST){ g_drag = 0; g_moved = 0; return; }
    if(c != LV_EVENT_RELEASED) return;
    int dx = p.x - g_press.x, dy = p.y - g_press.y;
    if(abs(dx) > INV_TOUCH_SLOP || abs(dy) > INV_TOUCH_SLOP) g_moved = 1;
    if(g_drag && g_game.state == INV_RUN){
        inv_game_move_cannon(&g_game, (float)p.x);
        g_dirty = 1;
    } else if(!g_moved && g_game.state == INV_RUN){
        if(inv_game_fire(&g_game)) g_dirty = 1;
    }
    g_drag = 0; g_moved = 0;
}

static lv_obj_t *inv_pill(lv_obj_t *parent, const char *text, int x, int y, lv_event_cb_t cb){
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

void invaders_create(lv_obj_t *root){
    g_root = root; g_have_root = 1;
    lv_obj_set_style_bg_color(root, TC(CANVAS), 0);
    lv_obj_set_style_bg_opa(root, LV_OPA_COVER, 0);
    lv_obj_remove_flag(root, LV_OBJ_FLAG_SCROLLABLE);
    g_c_bg = TC(CANVAS); g_c_alien = TC(ACCENT_PRIMARY); g_c_cannon = TC(TEXT_PRIMARY);
    g_c_bullet = TC(TEXT_PRIMARY); g_c_ebullet = TC(STATUS_DANGER); g_c_shield = TC(TEXT_SECONDARY);
    g_c_line = TC(TEXT_SECONDARY);

    g_buf = malloc(LV_CANVAS_BUF_SIZE(360, 360, 32, LV_DRAW_BUF_STRIDE_ALIGN));
    if(g_buf){
        g_canvas = lv_canvas_create(root);
        lv_canvas_set_buffer(g_canvas, g_buf, 360, 360, LV_COLOR_FORMAT_XRGB8888);
        lv_obj_set_pos(g_canvas, 0, 0);
        lv_obj_clear_flag(g_canvas, LV_OBJ_FLAG_CLICKABLE | LV_OBJ_FLAG_SCROLLABLE);
    }
    ui_header(root, "Space Invaders");
    g_hud = lv_label_create(root); kit_keep(g_hud);
    lv_obj_set_width(g_hud, 236);
    lv_obj_set_style_text_align(g_hud, LV_TEXT_ALIGN_CENTER, 0);
    lv_obj_set_style_text_font(g_hud, TF(UI_12), 0);
    lv_obj_set_style_text_color(g_hud, TC(TEXT_SECONDARY), 0);
    lv_obj_align(g_hud, LV_ALIGN_TOP_MID, 0, 47);
    inv_paint_labels();

    g_msg = lv_label_create(root); kit_keep(g_msg);
    lv_obj_set_width(g_msg, 220);
    lv_obj_set_style_text_align(g_msg, LV_TEXT_ALIGN_CENTER, 0);
    lv_obj_set_style_text_font(g_msg, TF(UI_18), 0);
    lv_obj_set_style_text_color(g_msg, TC(TEXT_PRIMARY), 0);
    lv_label_set_text(g_msg, "Drag to move, tap to fire");
    lv_obj_align(g_msg, LV_ALIGN_TOP_MID, 0, 130);

    g_over_box = lv_obj_create(root);
    lv_obj_remove_style_all(g_over_box); kit_keep(g_over_box);
    lv_obj_set_size(g_over_box, 232, 52);
    lv_obj_align(g_over_box, LV_ALIGN_TOP_MID, 0, 188);
    lv_obj_remove_flag(g_over_box, LV_OBJ_FLAG_SCROLLABLE);
    g_retry = inv_pill(g_over_box, "Retry", 4, 6, inv_retry_cb);
    g_exit = inv_pill(g_over_box, "Exit", 124, 6, inv_exit_cb);
    lv_obj_add_flag(g_over_box, LV_OBJ_FLAG_HIDDEN);

    lv_obj_add_flag(root, LV_OBJ_FLAG_CLICKABLE);
    lv_obj_clear_flag(root, LV_OBJ_FLAG_GESTURE_BUBBLE);
    lv_obj_add_event_cb(root, inv_touch_cb, LV_EVENT_PRESSED, NULL);
    lv_obj_add_event_cb(root, inv_touch_cb, LV_EVENT_PRESSING, NULL);
    lv_obj_add_event_cb(root, inv_touch_cb, LV_EVENT_RELEASED, NULL);
    lv_obj_add_event_cb(root, inv_touch_cb, LV_EVENT_PRESS_LOST, NULL);
    if(!g_tick){ g_tick = lv_timer_create(inv_tick, 10, NULL); inv_timer_set(0); }
}

void invaders_open(void){
    if(!g_root) return;
    g_best = score_store_load(INVADERS_SCORE_PATH);
    inv_game_init(&g_game, (uint32_t)lv_tick_get() | 1u);
    g_step_acc = 0.0f; g_render_acc = 0; g_dirty = 1;
    lv_label_set_text(g_msg, "Drag to move, tap to fire");
    lv_obj_remove_flag(g_msg, LV_OBJ_FLAG_HIDDEN);
    lv_obj_add_flag(g_over_box, LV_OBJ_FLAG_HIDDEN);
    inv_paint_labels();
    inv_paint();
    inv_timer_set(0);
    screen_show(SCR_INVADERS);
}

void invaders_display_wake(void){
    if(!g_root || screen_current() != SCR_INVADERS || ui_display_is_off()) return;
    if(g_game.state == INV_PAUSED){
        inv_game_resume(&g_game);
        g_last_tick = lv_tick_get(); g_step_acc = 0.0f;
        inv_timer_set(1);
    }
}

/* Host/render helpers: deterministic pause and game-over framing without real hardware. */
void invaders_test_begin(void){
    if(!g_root) return;
    g_best = score_store_load(INVADERS_SCORE_PATH);
    inv_game_init(&g_game, 0x1234567u);
    inv_game_start(&g_game);
    lv_obj_add_flag(g_msg, LV_OBJ_FLAG_HIDDEN);
    lv_obj_add_flag(g_over_box, LV_OBJ_FLAG_HIDDEN);
    inv_paint_labels();
    inv_paint();
}
void invaders_test_step(int frames){
    for(int i = 0; i < frames; i++){
        inv_game_step(&g_game, 0.02f);
        if(g_game.state != INV_RUN) break;
    }
    inv_paint_labels();
    inv_paint();
}
void invaders_test_pause(void){
    inv_game_pause(&g_game);
    lv_label_set_text(g_msg, "Paused");
    lv_obj_remove_flag(g_msg, LV_OBJ_FLAG_HIDDEN);
    inv_paint();
}
void invaders_test_game_over(void){
    g_game.score += 120;
    g_game.lives = 0;
    g_game.state = INV_OVER;
    inv_show_over();
}
void invaders_test_scene_play(void){
    if(!g_root) return;
    g_best = score_store_load(INVADERS_SCORE_PATH);
    inv_game_init(&g_game, 0x1234567u);
    inv_game_start(&g_game);
    g_game.score = 120;
    g_game.wave = 2;
    g_game.lives = 2;
    inv_game_move_cannon(&g_game, 176.0f);
    inv_game_fire(&g_game);
    g_game.fire_cd = 0.0f;
    inv_game_fire(&g_game);
    g_game.ebullets[0].active = 1; g_game.ebullets[0].x = 120.0f; g_game.ebullets[0].y = 190.0f;
    g_game.ebullets[1].active = 1; g_game.ebullets[1].x = 250.0f; g_game.ebullets[1].y = 150.0f;
    g_game.pbullets[0].y = 206.0f; g_game.pbullets[1].y = 170.0f;
    for(int c = 1; c < 4; c++) for(int r = 1; r < 3; r++) g_game.shields[0][c][r] = 0;
    g_game.state = INV_RUN;
    lv_obj_add_flag(g_msg, LV_OBJ_FLAG_HIDDEN);
    lv_obj_add_flag(g_over_box, LV_OBJ_FLAG_HIDDEN);
    inv_paint_labels();
    inv_paint();
    inv_timer_set(0);
}
void invaders_test_set_scores(int score, int best){
    if(score >= 0) g_game.score = score;
    if(best >= 0) g_best = best;
    inv_paint_labels();
    inv_paint();
}
int invaders_test_state(void){ return g_game.state; }
int invaders_test_score(void){ return g_game.score; }
int invaders_test_cannon_x(void){ return (int)g_game.cannon_x; }
int invaders_test_bullets_active(void){
    int n = 0;
    for(int i = 0; i < INV_PLAYER_BULLETS; i++) if(g_game.pbullets[i].active) n++;
    return n;
}

void invaders_landing(void){
    applanding_show("Space Invaders", "Drag to move. Tap to fire.",
                    "Clear each wave and protect the shields.\nEvery wave gets faster.", "Play", APP_BUILTIN_INVADERS);
}
