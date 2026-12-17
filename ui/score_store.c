/* SPDX-License-Identifier: GPL-3.0-or-later */
/* Copyright (C) 2026 diskOS contributors */
#include "score_store.h"
#include <errno.h>
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <unistd.h>

#define SCORE_MAX 999999999

static int parent_dirs(const char *path){
    char buf[512];
    if(!path || !path[0] || strlen(path) >= sizeof buf) return -1;
    snprintf(buf, sizeof buf, "%s", path);
    char *slash = strrchr(buf, '/');
    if(!slash) return 0;
    *slash = 0;
    for(char *p = buf + 1; *p; p++){
        if(*p != '/') continue;
        *p = 0;
        if(mkdir(buf, 0755) != 0 && errno != EEXIST) return -1;
        *p = '/';
    }
    if(buf[0] && mkdir(buf, 0755) != 0 && errno != EEXIST) return -1;
    return 0;
}

int score_store_load(const char *path){
    if(!path || !path[0]) return 0;
    FILE *f = fopen(path, "r");
    if(!f){
        if(errno == ENOENT) return 0;
        score_store_save(path, 0);              /* unreadable: leave a valid entry if we can */
        return 0;
    }
    char buf[64];
    size_t n = fread(buf, 1, sizeof buf - 1, f);
    int bad = ferror(f) != 0;
    fclose(f);
    buf[n] = 0;
    int value = -1;
    if(!bad && n > 0 && sscanf(buf, "best=%d", &value) == 1 && value >= 0 && value <= SCORE_MAX){
        char canon[32];
        int m = snprintf(canon, sizeof canon, "best=%d\n", value);
        if(m > 0 && (size_t)m == n && !memcmp(buf, canon, (size_t)m)) return value;
    }
    /* malformed or truncated: recover to zero and repair the file */
    score_store_save(path, 0);
    return 0;
}

int score_store_save(const char *path, int best){
    if(!path || !path[0]) return -1;
    if(best < 0) best = 0;
    if(best > SCORE_MAX) best = SCORE_MAX;
    if(parent_dirs(path) != 0) return -1;
    char tmp[560];
    static unsigned counter;
    snprintf(tmp, sizeof tmp, "%s.tmp.%ld.%u", path, (long)getpid(), ++counter);
    int fd = open(tmp, O_WRONLY | O_CREAT | O_EXCL | O_CLOEXEC, 0644);
    if(fd < 0) return -1;
    char buf[48];
    int n = snprintf(buf, sizeof buf, "best=%d\n", best);
    int ok = n > 0 && write(fd, buf, (size_t)n) == n;
    if(ok && fsync(fd) != 0) ok = 0;
    if(close(fd) != 0) ok = 0;
    if(!ok || rename(tmp, path) != 0){ unlink(tmp); return -1; }
    char dir[560];
    snprintf(dir, sizeof dir, "%s", path);
    char *slash = strrchr(dir, '/');
    if(slash){
        if(slash == dir) slash[1] = 0; else *slash = 0;
        int dfd = open(dir, O_RDONLY | O_DIRECTORY | O_CLOEXEC);
        if(dfd >= 0){ (void)fsync(dfd); close(dfd); }
    }
    return 0;
}
