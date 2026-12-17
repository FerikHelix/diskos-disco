/* SPDX-License-Identifier: GPL-3.0-or-later */
/* Copyright (C) 2026 diskOS contributors */
#include "invaders_core.h"
#include <math.h>
#include <string.h>

#define INV_BULLET_W 4
#define INV_BULLET_H 10
#define INV_PLAYER_BULLET_VY (-220.0f)
#define INV_ENEMY_BULLET_VY 128.0f
#define INV_FIRE_CD 0.28f
#define INV_FORMATION_START_X 58.0f
#define INV_FORMATION_START_Y 88.0f
#define INV_DESCEND 12.0f

static uint32_t inv_rnd(inv_game_t *g){
    uint32_t x = g->rng ? g->rng : 1u;
    x ^= x << 13; x ^= x >> 17; x ^= x << 5;
    g->rng = x;
    return x;
}

int inv_shield_origin_x(int shield){
    if(shield < 0 || shield >= INV_SHIELDS) return 0;
    int width = INV_SHIELD_COLS * INV_SHIELD_W;
    int span = INV_FIELD_X1 - INV_FIELD_X0 - width;
    if(span <= 0) return INV_FIELD_X0;
    return INV_FIELD_X0 + span * shield / (INV_SHIELDS - 1);
}

static void inv_clear_shields(inv_game_t *g){
    memset(g->shields, 1, sizeof g->shields);
}
static void inv_clear_aliens(inv_game_t *g){
    memset(g->aliens, 1, sizeof g->aliens);
}
static void inv_reset_bullets(inv_game_t *g){
    memset(g->pbullets, 0, sizeof g->pbullets);
    memset(g->ebullets, 0, sizeof g->ebullets);
}
static void inv_begin_wave(inv_game_t *g){
    inv_clear_aliens(g);
    inv_clear_shields(g);
    inv_reset_bullets(g);
    g->formation_x = INV_FORMATION_START_X;
    g->formation_y = INV_FORMATION_START_Y;
    g->dir = 1;
    g->fire_cd = 0.0f;
    g->enemy_cd = 0.9f;
}

void inv_game_init(inv_game_t *g, uint32_t seed){
    if(!g) return;
    memset(g, 0, sizeof *g);
    g->rng = seed ? seed : 0x1A2B3C4Du;
    g->state = INV_READY;
    g->lives = INV_MAX_LIVES;
    g->wave = 1;
    g->score = 0;
    g->cannon_x = 180.0f;
    inv_begin_wave(g);
}

void inv_game_start(inv_game_t *g){
    if(g && g->state == INV_READY) g->state = INV_RUN;
}

void inv_game_pause(inv_game_t *g){
    if(g && g->state == INV_RUN) g->state = INV_PAUSED;
}

void inv_game_resume(inv_game_t *g){
    if(g && g->state == INV_PAUSED) g->state = INV_RUN;
}

void inv_game_move_cannon(inv_game_t *g, float x){
    if(!g) return;
    float lo = (float)(INV_FIELD_X0 + INV_CANNON_W / 2);
    float hi = (float)(INV_FIELD_X1 - INV_CANNON_W / 2);
    if(x < lo) x = lo;
    if(x > hi) x = hi;
    g->cannon_x = x;
}

int inv_game_alive(const inv_game_t *g){
    int n = 0;
    if(!g) return 0;
    for(int r = 0; r < INV_ROWS; r++) for(int c = 0; c < INV_COLS; c++) if(g->aliens[r][c]) n++;
    return n;
}

float inv_game_formation_speed(const inv_game_t *g){
    if(!g) return 0.0f;
    int alive = inv_game_alive(g);
    float s = 24.0f + (float)(g->wave - 1) * 8.0f + (float)(INV_ROWS * INV_COLS - alive) * 0.8f;
    if(g->wave > 8) s = 24.0f + 7.0f * 8.0f + (float)(INV_ROWS * INV_COLS - alive) * 0.8f;
    return s > 112.0f ? 112.0f : s;
}

int inv_game_fire(inv_game_t *g){
    if(!g || g->state != INV_RUN || g->fire_cd > 0.0f) return 0;
    for(int i = 0; i < INV_PLAYER_BULLETS; i++){
        if(g->pbullets[i].active) continue;
        g->pbullets[i].active = 1;
        g->pbullets[i].x = g->cannon_x;
        g->pbullets[i].y = (float)(INV_CANNON_Y - INV_BULLET_H);
        g->fire_cd = INV_FIRE_CD;
        return 1;
    }
    return 0;
}

void inv_game_erode_at(inv_game_t *g, float x, float y){
    if(!g) return;
    for(int s = 0; s < INV_SHIELDS; s++){
        int ox = inv_shield_origin_x(s);
        for(int c = 0; c < INV_SHIELD_COLS; c++) for(int r = 0; r < INV_SHIELD_ROWS; r++){
            if(!g->shields[s][c][r]) continue;
            int sx = ox + c * INV_SHIELD_W, sy = INV_SHIELD_Y + r * INV_SHIELD_H;
            if(x >= sx && x < sx + INV_SHIELD_W && y >= sy && y < sy + INV_SHIELD_H){
                g->shields[s][c][r] = 0;
                return;
            }
        }
    }
}

static int inv_shield_at(const inv_game_t *g, float x, float y){
    for(int s = 0; s < INV_SHIELDS; s++){
        int ox = inv_shield_origin_x(s);
        for(int c = 0; c < INV_SHIELD_COLS; c++) for(int r = 0; r < INV_SHIELD_ROWS; r++){
            if(!g->shields[s][c][r]) continue;
            int sx = ox + c * INV_SHIELD_W, sy = INV_SHIELD_Y + r * INV_SHIELD_H;
            if(x >= sx && x < sx + INV_SHIELD_W && y >= sy && y < sy + INV_SHIELD_H) return 1;
        }
    }
    return 0;
}

static void inv_lose_life(inv_game_t *g){
    if(g->lives > 0) g->lives--;
    if(g->lives <= 0){
        g->lives = 0;
        g->state = INV_OVER;
    }
}

static void inv_enemy_fire(inv_game_t *g){
    int slot = -1;
    for(int i = 0; i < INV_ENEMY_BULLETS; i++) if(!g->ebullets[i].active){ slot = i; break; }
    if(slot < 0) return;
    int cols[INV_COLS], nc = 0;
    for(int c = 0; c < INV_COLS; c++){
        for(int r = INV_ROWS - 1; r >= 0; r--) if(g->aliens[r][c]){ cols[nc++] = c; break; }
    }
    if(nc <= 0) return;
    int c = cols[inv_rnd(g) % (uint32_t)nc];
    int row = 0;
    for(int r = INV_ROWS - 1; r >= 0; r--) if(g->aliens[r][c]){ row = r; break; }
    g->ebullets[slot].active = 1;
    g->ebullets[slot].x = g->formation_x + (float)(c * INV_ALIEN_DX) + (float)INV_ALIEN_W / 2.0f;
    g->ebullets[slot].y = g->formation_y + (float)(row * INV_ALIEN_DY) + (float)INV_ALIEN_H;
}

void inv_game_step(inv_game_t *g, float dt){
    if(!g || g->state != INV_RUN || dt <= 0.0f) return;
    if(dt > 0.05f) dt = 0.05f;
    if(g->fire_cd > 0.0f){ g->fire_cd -= dt; if(g->fire_cd < 0.0f) g->fire_cd = 0.0f; }

    /* Formation: move horizontally, reverse and descend at the play-field edges. */
    int minc = INV_COLS, maxc = -1;
    for(int r = 0; r < INV_ROWS; r++) for(int c = 0; c < INV_COLS; c++) if(g->aliens[r][c]){
        if(c < minc) minc = c;
        if(c > maxc) maxc = c;
    }
    int alive = minc <= maxc;
    if(alive){
        float speed = inv_game_formation_speed(g);
        float left = g->formation_x + (float)(minc * INV_ALIEN_DX);
        float right = g->formation_x + (float)(maxc * INV_ALIEN_DX + INV_ALIEN_W);
        float dx = (float)g->dir * speed * dt;
        if((dx < 0.0f && left + dx < (float)INV_FIELD_X0) || (dx > 0.0f && right + dx > (float)INV_FIELD_X1)){
            g->dir = -g->dir;
            g->formation_y += INV_DESCEND;
        } else {
            g->formation_x += dx;
        }
        /* reaching the cannon line ends the run */
        float bottom = g->formation_y + (float)((INV_ROWS - 1) * INV_ALIEN_DY + INV_ALIEN_H);
        if(bottom >= (float)(INV_CANNON_Y - 4)){ g->lives = 0; g->state = INV_OVER; return; }
    }

    /* Player bullets */
    for(int i = 0; i < INV_PLAYER_BULLETS; i++){
        inv_bullet_t *b = &g->pbullets[i];
        if(!b->active) continue;
        b->y += INV_PLAYER_BULLET_VY * dt;
        if(b->y + INV_BULLET_H < (float)INV_FIELD_Y0){ b->active = 0; continue; }
        if(inv_shield_at(g, b->x, b->y)){
            inv_game_erode_at(g, b->x, b->y);
            b->active = 0;
            continue;
        }
        int hit = 0;
        for(int r = 0; r < INV_ROWS && !hit; r++) for(int c = 0; c < INV_COLS; c++){
            if(!g->aliens[r][c]) continue;
            float ax = g->formation_x + (float)(c * INV_ALIEN_DX);
            float ay = g->formation_y + (float)(r * INV_ALIEN_DY);
            if(b->x + INV_BULLET_W / 2.0f >= ax && b->x - INV_BULLET_W / 2.0f <= ax + INV_ALIEN_W &&
               b->y <= ay + INV_ALIEN_H && b->y + INV_BULLET_H >= ay){
                g->aliens[r][c] = 0;
                g->score += 10 * g->wave;
                b->active = 0;
                hit = 1;
                break;
            }
        }
        if(hit) continue;
    }

    /* Enemy fire cadence */
    g->enemy_cd -= dt;
    if(g->enemy_cd <= 0.0f){
        inv_enemy_fire(g);
        float base = 1.25f - (float)(g->wave - 1) * 0.08f;
        if(base < 0.42f) base = 0.42f;
        g->enemy_cd = base + (float)(inv_rnd(g) % 60) / 100.0f;
    }

    /* Enemy bullets */
    for(int i = 0; i < INV_ENEMY_BULLETS; i++){
        inv_bullet_t *b = &g->ebullets[i];
        if(!b->active) continue;
        float vy = INV_ENEMY_BULLET_VY + (float)(g->wave - 1) * 8.0f;
        if(vy > 196.0f) vy = 196.0f;
        b->y += vy * dt;
        if(b->y > (float)INV_FIELD_Y1){ b->active = 0; continue; }
        if(inv_shield_at(g, b->x, b->y + INV_BULLET_H)){
            inv_game_erode_at(g, b->x, b->y + INV_BULLET_H);
            b->active = 0;
            continue;
        }
        float cx = g->cannon_x, cy = (float)INV_CANNON_Y;
        if(b->x + INV_BULLET_W / 2.0f >= cx - INV_CANNON_W / 2.0f && b->x - INV_BULLET_W / 2.0f <= cx + INV_CANNON_W / 2.0f &&
           b->y + INV_BULLET_H >= cy && b->y <= cy + INV_CANNON_H){
            b->active = 0;
            inv_lose_life(g);
            if(g->state == INV_OVER) return;
        }
    }

    /* Wave cleared: advance with a fresh, faster formation. */
    if(inv_game_alive(g) == 0 && g->state == INV_RUN){
        g->wave++;
        inv_begin_wave(g);
    }
}
