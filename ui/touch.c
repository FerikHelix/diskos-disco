/* SPDX-License-Identifier: GPL-3.0-or-later */
/* Copyright (C) 2026 diskOS contributors */
#include "touch.h"

int ui_touch_pad_for_rect(int w, int h, int min_px){
    int m = w < h ? w : h;
    if(m >= min_px) return 0;
    return (min_px - m + 1) / 2;
}
int ui_touch_pad_for_arc(int arc_width, int min_px){
    if(arc_width < 0) arc_width = 0;
    if(arc_width >= min_px) return 0;
    return (min_px - arc_width + 1) / 2;
}
void ui_touch_min_rect(lv_obj_t *obj, int min_px){
    if(!obj) return;
    lv_obj_set_ext_click_area(obj, ui_touch_pad_for_rect(lv_obj_get_width(obj), lv_obj_get_height(obj), min_px));
}
void ui_touch_min_arc(lv_obj_t *obj, int min_px){
    if(!obj) return;
    int w = lv_obj_get_style_arc_width(obj, LV_PART_MAIN);
    lv_obj_set_ext_click_area(obj, ui_touch_pad_for_arc(w, min_px));
}
int ui_touch_box_hit(int x, int y, int x0, int y0, int w, int h){
    return w > 0 && h > 0 && x >= x0 && y >= y0 && x < x0 + w && y < y0 + h;
}
int ui_touch_circle_hit(int x, int y, int cx, int cy, int radius){
    int dx = x - cx, dy = y - cy;
    return dx * dx + dy * dy <= radius * radius;
}
int ui_touch_ring_hit(int x, int y, int cx, int cy, int inner_r, int outer_r){
    int dx = x - cx, dy = y - cy, d2 = dx * dx + dy * dy;
    if(dx == 0 && dy == 0) return 0;
    return d2 >= inner_r * inner_r && d2 <= outer_r * outer_r;
}
int ui_touch_arc_band_hit(int x, int y, int cx, int cy, int outer_r, int thickness){
    if(thickness < 0) thickness = 0;
    int inner_r = outer_r - thickness;
    if(inner_r < 0) inner_r = 0;
    return ui_touch_ring_hit(x, y, cx, cy, inner_r, outer_r);
}
