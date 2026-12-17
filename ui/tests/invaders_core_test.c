/* SPDX-License-Identifier: GPL-3.0-or-later */
#include "../invaders_core.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>

static void run_wave(inv_game_t *g, uint32_t seed){
    inv_game_init(g, seed);
    inv_game_start(g);
    for(int i = 0; i < 300 && g->state == INV_RUN && g->wave == 1; i++){
        if(i % 9 == 0){ inv_game_move_cannon(g, 70.0f + (float)(i % 7) * 35.0f); inv_game_fire(g); }
        inv_game_step(g, 0.02f);
    }
}

int main(void){
    inv_game_t a, b;
    run_wave(&a, 0xBEEF);
    run_wave(&b, 0xBEEF);
    assert(a.state == b.state && a.score == b.score && a.wave == b.wave && a.lives == b.lives);
    assert(a.formation_x == b.formation_x && a.formation_y == b.formation_y && a.dir == b.dir);
    assert(!memcmp(a.aliens, b.aliens, sizeof a.aliens));
    assert(!memcmp(a.shields, b.shields, sizeof a.shields));

    /* edge reversal and descent */
    inv_game_init(&a, 1);
    inv_game_start(&a);
    memset(a.aliens, 0, sizeof a.aliens);
    a.aliens[0][INV_COLS - 1] = 1;
    a.formation_x = (float)(INV_FIELD_X1 - INV_ALIEN_W - (INV_COLS - 1) * INV_ALIEN_DX - 1);
    a.dir = 1;
    float y0 = a.formation_y;
    inv_game_step(&a, 0.02f);
    assert(a.dir == -1 && a.formation_y == y0 + 12.0f);

    /* player bullet destroys an alien and increases score */
    inv_game_init(&a, 2);
    inv_game_start(&a);
    memset(a.aliens, 0, sizeof a.aliens);
    a.aliens[0][0] = 1;
    a.aliens[0][1] = 1;   /* keep the wave alive so the formation does not reset */
    a.formation_x = 80.0f; a.formation_y = 100.0f;
    memset(a.pbullets, 0, sizeof a.pbullets);
    a.pbullets[0].active = 1; a.pbullets[0].x = 90.0f; a.pbullets[0].y = 108.0f;
    int score0 = a.score;
    inv_game_step(&a, 0.02f);
    assert(a.aliens[0][0] == 0 && a.score > score0 && !a.pbullets[0].active);

    /* shield erosion from a bullet */
    inv_game_init(&a, 3);
    inv_game_start(&a);
    int ox = inv_shield_origin_x(0);
    assert(a.shields[0][0][0] == 1);
    memset(a.ebullets, 0, sizeof a.ebullets);
    a.ebullets[0].active = 1;
    a.ebullets[0].x = (float)(ox + INV_SHIELD_W / 2);
    a.ebullets[0].y = (float)(INV_SHIELD_Y - 8);
    inv_game_step(&a, 0.02f);
    assert(a.shields[0][0][0] == 0 && !a.ebullets[0].active);

    /* enemy bullet hits the cannon: lose a life, last life ends the run */
    inv_game_init(&a, 4);
    inv_game_start(&a);
    a.lives = 1;
    a.cannon_x = 180.0f;
    memset(a.ebullets, 0, sizeof a.ebullets);
    a.ebullets[0].active = 1; a.ebullets[0].x = 180.0f; a.ebullets[0].y = (float)(INV_CANNON_Y - 8);
    memset(a.shields, 0, sizeof a.shields);
    inv_game_step(&a, 0.02f);
    assert(a.lives == 0 && a.state == INV_OVER);

    /* clearing a wave advances with a faster formation */
    inv_game_init(&a, 5);
    inv_game_start(&a);
    float speed1 = inv_game_formation_speed(&a);
    memset(a.aliens, 0, sizeof a.aliens);
    a.aliens[0][0] = 1;
    a.formation_x = 80.0f; a.formation_y = 100.0f;
    memset(a.pbullets, 0, sizeof a.pbullets);
    a.pbullets[0].active = 1; a.pbullets[0].x = 90.0f; a.pbullets[0].y = 108.0f;
    inv_game_step(&a, 0.02f);
    assert(a.wave == 2 && inv_game_alive(&a) == INV_ROWS * INV_COLS);
    assert(inv_game_formation_speed(&a) > speed1);

    /* fire rate limit and fixed pools */
    inv_game_init(&a, 6);
    inv_game_start(&a);
    assert(inv_game_fire(&a) == 1);
    assert(inv_game_fire(&a) == 0);
    for(int i = 0; i < 20; i++) inv_game_step(&a, 0.02f);
    assert(inv_game_fire(&a) == 1);

    puts("PASS: invaders core deterministic replay, edge reversal, hits, shields, lives, waves and fire limit");
    return 0;
}
