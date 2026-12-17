/* SPDX-License-Identifier: GPL-3.0-or-later */
/* Copyright (C) 2026 diskOS contributors */
#ifndef SCORE_STORE_H
#define SCORE_STORE_H
#include <stddef.h>

/* Small atomic best-score file helper shared by the built-in games.
 * A missing, short, unreadable or malformed file loads as 0; a corrupt file is
 * rewritten as a valid zero entry on the next load (best effort). */
int score_store_load(const char *path);
int score_store_save(const char *path, int best);

#endif
