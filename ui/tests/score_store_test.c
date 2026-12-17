/* SPDX-License-Identifier: GPL-3.0-or-later */
#include "../score_store.h"
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <unistd.h>

int main(void){
    const char *dir = "/tmp/diskos_score_store_test";
    const char *path = "/tmp/diskos_score_store_test/game/scores.conf";
    char cmd[256];
    snprintf(cmd, sizeof cmd, "rm -rf %s", dir);
    assert(system(cmd) == 0);

    /* missing -> 0 */
    assert(score_store_load(path) == 0);
    /* save + reload */
    assert(score_store_save(path, 42) == 0);
    assert(score_store_load(path) == 42);

    /* corrupt / short / negative / trailing garbage -> zero and repaired */
    FILE *f = fopen(path, "w");
    assert(f);
    fputs("best=", f); fclose(f);
    assert(score_store_load(path) == 0);
    assert(score_store_load(path) == 0);
    f = fopen(path, "r"); assert(f);
    char buf[64] = {0}; assert(fread(buf, 1, sizeof buf - 1, f) > 0); fclose(f);
    assert(!strcmp(buf, "best=0\n"));

    f = fopen(path, "w");
    assert(f);
    fputs("best=-5\n", f); fclose(f);
    assert(score_store_load(path) == 0);
    f = fopen(path, "w");
    assert(f);
    fputs("garbage\n", f); fclose(f);
    assert(score_store_load(path) == 0);

    assert(score_store_save(path, 123456) == 0);
    assert(score_store_load(path) == 123456);
    snprintf(cmd, sizeof cmd, "rm -rf %s", dir);
    assert(system(cmd) == 0);
    puts("PASS: score store atomic save/reload and corrupt-file recovery");
    return 0;
}
