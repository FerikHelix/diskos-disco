/* SPDX-License-Identifier: GPL-3.0-or-later */
/* Copyright (C) 2026 diskOS contributors */
#ifndef FLAPPY_CORE_H
#define FLAPPY_CORE_H
#include <stdint.h>

/* Pure, LVGL-free Flappy Bird-style simulation. Coordinates are in the
 * 360x360 screen space, with the play field kept inside the round safe area. */
#define FLAPPY_FIELD_X0 52
#define FLAPPY_FIELD_X1 316
#define FLAPPY_CEIL_Y   76
#define FLAPPY_GROUND_Y 278
#define FLAPPY_BIRD_X   98
#define FLAPPY_BIRD_W   22
#define FLAPPY_BIRD_H   18
#define FLAPPY_PIPE_W   46
#define FLAPPY_PIPES    4
#define FLAPPY_STEP_MS  20

enum { FLAPPY_READY = 0, FLAPPY_RUN = 1, FLAPPY_PAUSED = 2, FLAPPY_OVER = 3 };

typedef struct {
    int active;
    float x;
    int gap_y;
    int gap_h;
    int passed;
} flappy_pipe_t;

typedef struct {
    int state;
    float bird_y, vy;
    float speed;
    int score;
    uint32_t rng;
    flappy_pipe_t pipes[FLAPPY_PIPES];
} flappy_game_t;

void flappy_game_init(flappy_game_t *g, uint32_t seed);
void flappy_game_reset(flappy_game_t *g);
void flappy_game_flap(flappy_game_t *g);
void flappy_game_pause(flappy_game_t *g);
void flappy_game_resume(flappy_game_t *g);
void flappy_game_step(flappy_game_t *g, float dt);
int  flappy_game_collides(const flappy_game_t *g);
float flappy_game_speed(const flappy_game_t *g);

#endif
