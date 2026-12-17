/* SPDX-License-Identifier: GPL-3.0-or-later */
#include "../flappy_core.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>

static void run_script(flappy_game_t *g){
    flappy_game_init(g, 0xC0FFEEu);
    flappy_game_flap(g);
    for(int i = 0; i < 600 && g->state == FLAPPY_RUN; i++){
        if(i % 11 == 0) flappy_game_flap(g);
        flappy_game_step(g, 0.02f);
    }
}

int main(void){
    flappy_game_t a, b;
    run_script(&a);
    run_script(&b);
    assert(a.state == b.state && a.score == b.score && a.bird_y == b.bird_y && a.vy == b.vy);
    assert(a.rng == b.rng && a.speed == b.speed);
    for(int i = 0; i < FLAPPY_PIPES; i++)
        assert(a.pipes[i].active == b.pipes[i].active && a.pipes[i].x == b.pipes[i].x && a.pipes[i].gap_y == b.pipes[i].gap_y);

    /* ceiling / ground / pipe collisions end the run */
    flappy_game_init(&a, 1);
    flappy_game_flap(&a);
    a.pipes[0].active = 0;
    a.bird_y = (float)FLAPPY_CEIL_Y;
    assert(flappy_game_collides(&a));
    flappy_game_step(&a, 0.02f);
    assert(a.state == FLAPPY_OVER);

    flappy_game_init(&a, 1);
    flappy_game_flap(&a);
    a.pipes[0].active = 0;
    a.bird_y = (float)(FLAPPY_GROUND_Y - FLAPPY_BIRD_H);
    a.vy = 0.0f;
    assert(flappy_game_collides(&a));
    flappy_game_step(&a, 0.02f);
    assert(a.state == FLAPPY_OVER);

    flappy_game_init(&a, 1);
    flappy_game_flap(&a);
    memset(a.pipes, 0, sizeof a.pipes);
    a.bird_y = 160.0f;
    a.pipes[0].active = 1; a.pipes[0].x = (float)FLAPPY_BIRD_X; a.pipes[0].gap_y = 80; a.pipes[0].gap_h = 20;
    assert(flappy_game_collides(&a));
    flappy_game_step(&a, 0.02f);
    assert(a.state == FLAPPY_OVER);

    /* passing a pipe pair increments the score */
    flappy_game_init(&a, 7);
    flappy_game_flap(&a);
    memset(a.pipes, 0, sizeof a.pipes);
    a.bird_y = 160.0f; a.vy = 0.0f;
    a.pipes[0].active = 1; a.pipes[0].x = (float)(FLAPPY_BIRD_X - FLAPPY_PIPE_W - 1);
    a.pipes[0].gap_y = 100; a.pipes[0].gap_h = 140; a.pipes[0].passed = 0;
    flappy_game_step(&a, 0.02f);
    assert(a.state == FLAPPY_RUN && a.score == 1 && a.pipes[0].passed == 1);

    /* pause does not advance */
    flappy_game_init(&a, 3);
    flappy_game_flap(&a);
    flappy_game_pause(&a);
    float y0 = a.bird_y;
    flappy_game_step(&a, 0.02f);
    assert(a.state == FLAPPY_PAUSED && a.bird_y == y0);
    flappy_game_resume(&a);
    flappy_game_step(&a, 0.02f);
    assert(a.state == FLAPPY_RUN && a.bird_y != y0);

    /* difficulty increases within a cap */
    flappy_game_init(&a, 4);
    a.score = 0; float s0 = flappy_game_speed(&a);
    a.score = 50; float s1 = flappy_game_speed(&a);
    a.score = 1000; float s2 = flappy_game_speed(&a);
    assert(s1 > s0 && s2 >= s1 && s2 <= 228.0f + 0.01f);

    puts("PASS: flappy core deterministic replay, collisions, scoring, pause and difficulty");
    return 0;
}
