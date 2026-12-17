/* SPDX-License-Identifier: GPL-3.0-or-later */
/* Copyright (C) 2026 diskOS contributors */
#ifndef INVADERS_CORE_H
#define INVADERS_CORE_H
#include <stdint.h>

/* Pure, LVGL-free fixed-shooter simulation with fixed object pools. */
#define INV_COLS 8
#define INV_ROWS 5
#define INV_ALIEN_W 20
#define INV_ALIEN_H 12
#define INV_ALIEN_DX 30
#define INV_ALIEN_DY 20
#define INV_FIELD_X0 44
#define INV_FIELD_X1 316
#define INV_FIELD_Y0 84
#define INV_FIELD_Y1 292
#define INV_CANNON_W 28
#define INV_CANNON_H 12
#define INV_CANNON_Y 274
#define INV_PLAYER_BULLETS 3
#define INV_ENEMY_BULLETS 4
#define INV_SHIELDS 4
#define INV_SHIELD_COLS 5
#define INV_SHIELD_ROWS 4
#define INV_SHIELD_W 6
#define INV_SHIELD_H 5
#define INV_SHIELD_Y 232
#define INV_STEP_MS 20
#define INV_MAX_LIVES 3

enum { INV_READY = 0, INV_RUN = 1, INV_PAUSED = 2, INV_OVER = 3 };

typedef struct { int active; float x, y; } inv_bullet_t;

typedef struct {
    int state;
    int dir;
    float formation_x, formation_y;
    uint8_t aliens[INV_ROWS][INV_COLS];
    uint8_t shields[INV_SHIELDS][INV_SHIELD_COLS][INV_SHIELD_ROWS];
    inv_bullet_t pbullets[INV_PLAYER_BULLETS];
    inv_bullet_t ebullets[INV_ENEMY_BULLETS];
    float cannon_x;
    int lives, wave, score;
    float fire_cd, enemy_cd;
    uint32_t rng;
} inv_game_t;

void inv_game_init(inv_game_t *g, uint32_t seed);
void inv_game_start(inv_game_t *g);
void inv_game_pause(inv_game_t *g);
void inv_game_resume(inv_game_t *g);
void inv_game_move_cannon(inv_game_t *g, float x);
int  inv_game_fire(inv_game_t *g);
void inv_game_step(inv_game_t *g, float dt);
int  inv_game_alive(const inv_game_t *g);
float inv_game_formation_speed(const inv_game_t *g);
int  inv_shield_origin_x(int shield);
void inv_game_erode_at(inv_game_t *g, float x, float y);

#endif
