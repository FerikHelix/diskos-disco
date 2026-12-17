/* SPDX-License-Identifier: GPL-3.0-or-later */
/* Copyright (C) 2026 diskOS contributors */
#ifndef TOUCH_H
#define TOUCH_H
#include "lvgl/lvgl.h"

/* Shared effective-hit geometry. Visuals are never resized: callers expand the
 * invisible LVGL hit area so controls meet the 44 x 44 px minimum and the
 * same helpers drive press-time gesture ownership in main.c/theme predicates. */
#define UI_TOUCH_MIN 44

/* Extra click padding needed for a rectangular object to reach `min` in both axes. */
int  ui_touch_pad_for_rect(int w, int h, int min_px);
/* Extra click padding for an arc: LVGL's arc hit band thickness is
 * arc_width + 2 * ext_click_area. */
int  ui_touch_pad_for_arc(int arc_width, int min_px);
void ui_touch_min_rect(lv_obj_t *obj, int min_px);
void ui_touch_min_arc(lv_obj_t *obj, int min_px);

/* Hit geometry helpers shared by controls and ownership predicates. Rectangles
 * use half-open [x0, x0+w) x [y0, y0+h); rings use squared-distance bounds. */
int  ui_touch_box_hit(int x, int y, int x0, int y0, int w, int h);
int  ui_touch_circle_hit(int x, int y, int cx, int cy, int radius);
int  ui_touch_ring_hit(int x, int y, int cx, int cy, int inner_r, int outer_r);
int  ui_touch_arc_band_hit(int x, int y, int cx, int cy, int outer_r, int thickness);
#endif
