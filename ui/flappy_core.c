/* SPDX-License-Identifier: GPL-3.0-or-later */
/* Copyright (C) 2026 diskOS contributors */
#include "flappy_core.h"
#include <string.h>

#define FL_GRAVITY 1180.0f
#define FL_FLAP_VY (-360.0f)
#define FL_MAX_FALL 540.0f
#define FL_BASE_SPEED 138.0f
#define FL_MAX_SPEED 228.0f
#define FL_BASE_GAP 128
#define FL_MIN_GAP 94
#define FL_BASE_SPACING 166
#define FL_MIN_SPACING 132

static uint32_t fl_rnd(flappy_game_t *g){
    uint32_t x = g->rng ? g->rng : 1u;
    x ^= x << 13; x ^= x >> 17; x ^= x << 5;
    g->rng = x;
    return x;
}

float flappy_game_speed(const flappy_game_t *g){
    float s = FL_BASE_SPEED + (float)g->score * 3.2f;
    return s > FL_MAX_SPEED ? FL_MAX_SPEED : s;
}

static int fl_gap_h(const flappy_game_t *g){
    int h = FL_BASE_GAP - g->score * 2;
    return h < FL_MIN_GAP ? FL_MIN_GAP : h;
}

static int fl_spacing(const flappy_game_t *g){
    int s = FL_BASE_SPACING - g->score * 2;
    return s < FL_MIN_SPACING ? FL_MIN_SPACING : s;
}

static void fl_spawn(flappy_game_t *g, float x){
    flappy_pipe_t *p = NULL;
    for(int i = 0; i < FLAPPY_PIPES; i++) if(!g->pipes[i].active){ p = &g->pipes[i]; break; }
    if(!p) return;
    int gap_h = fl_gap_h(g);
    int lo = FLAPPY_CEIL_Y + 26;
    int hi = FLAPPY_GROUND_Y - gap_h - 26;
    if(hi < lo) hi = lo;
    int gap_y = lo + (int)(fl_rnd(g) % (uint32_t)(hi - lo + 1));
    p->active = 1; p->x = x; p->gap_y = gap_y; p->gap_h = gap_h; p->passed = 0;
}

void flappy_game_reset(flappy_game_t *g){
    if(!g) return;
    g->state = FLAPPY_READY;
    g->bird_y = (float)(FLAPPY_CEIL_Y + FLAPPY_GROUND_Y - FLAPPY_BIRD_H) / 2.0f;
    g->vy = 0.0f;
    g->speed = FL_BASE_SPEED;
    g->score = 0;
    memset(g->pipes, 0, sizeof g->pipes);
    if(!g->rng) g->rng = 0x9E3779B9u;
    fl_spawn(g, (float)(FLAPPY_FIELD_X1 - FLAPPY_PIPE_W));
}

void flappy_game_init(flappy_game_t *g, uint32_t seed){
    if(!g) return;
    memset(g, 0, sizeof *g);
    g->rng = seed ? seed : 0x9E3779B9u;
    flappy_game_reset(g);
}

void flappy_game_flap(flappy_game_t *g){
    if(!g) return;
    if(g->state == FLAPPY_READY) g->state = FLAPPY_RUN;
    if(g->state != FLAPPY_RUN) return;
    g->vy = FL_FLAP_VY;
}

void flappy_game_pause(flappy_game_t *g){
    if(g && g->state == FLAPPY_RUN) g->state = FLAPPY_PAUSED;
}

void flappy_game_resume(flappy_game_t *g){
    if(g && g->state == FLAPPY_PAUSED) g->state = FLAPPY_RUN;
}

int flappy_game_collides(const flappy_game_t *g){
    if(!g) return 0;
    int bx0 = FLAPPY_BIRD_X, bx1 = FLAPPY_BIRD_X + FLAPPY_BIRD_W;
    int by0 = (int)g->bird_y, by1 = by0 + FLAPPY_BIRD_H;
    if(by0 <= FLAPPY_CEIL_Y || by1 >= FLAPPY_GROUND_Y) return 1;
    for(int i = 0; i < FLAPPY_PIPES; i++){
        const flappy_pipe_t *p = &g->pipes[i];
        if(!p->active) continue;
        int px0 = (int)p->x, px1 = px0 + FLAPPY_PIPE_W;
        if(bx1 <= px0 || bx0 >= px1) continue;
        int gy0 = p->gap_y, gy1 = p->gap_y + p->gap_h;
        if(by1 > gy0 && by0 < gy1) continue;       /* inside the gap */
        return 1;
    }
    return 0;
}

void flappy_game_step(flappy_game_t *g, float dt){
    if(!g || g->state != FLAPPY_RUN) return;
    if(dt <= 0.0f) return;
    if(dt > 0.05f) dt = 0.05f;

    g->speed = flappy_game_speed(g);
    g->vy += FL_GRAVITY * dt;
    if(g->vy > FL_MAX_FALL) g->vy = FL_MAX_FALL;
    g->bird_y += g->vy * dt;

    int spacing = fl_spacing(g);
    float rightmost = -1e9f;
    for(int i = 0; i < FLAPPY_PIPES; i++){
        flappy_pipe_t *p = &g->pipes[i];
        if(!p->active) continue;
        p->x -= g->speed * dt;
        if(p->x + FLAPPY_PIPE_W < FLAPPY_FIELD_X0) p->active = 0;
        if(p->x > rightmost) rightmost = p->x;
        if(!p->passed && p->x + FLAPPY_PIPE_W < FLAPPY_BIRD_X){
            p->passed = 1;
            g->score++;
        }
    }
    if(rightmost < (float)(FLAPPY_FIELD_X1 - spacing)){
        int any = 0;
        for(int i = 0; i < FLAPPY_PIPES; i++) if(g->pipes[i].active) any = 1;
        if(!any || rightmost < (float)(FLAPPY_FIELD_X1 - spacing))
            fl_spawn(g, (float)FLAPPY_FIELD_X1);
    }

    if(flappy_game_collides(g)){
        g->state = FLAPPY_OVER;
        g->vy = 0.0f;
    }
}
