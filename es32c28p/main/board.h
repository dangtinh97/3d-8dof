#pragma once
#include <stdbool.h>
#include <stdint.h>

#define LCD_W 320
#define LCD_H 240
#define SERVO_DIR 2
#define SERVO_TX 3
#define SERVO_RX 14
#define SERVO_BAUD 115200
#define LCD_MADCTL 0x28 // ILI9341 landscape, rotation 1 (MV | BGR)
#define LCD_INVERT 1
#define TOUCH_SWAP_XY 1
#define TOUCH_MIRROR_X 0
#define TOUCH_MIRROR_Y 1

#define RGB(r,g,b) ((uint16_t)((((r)&0xf8)<<8)|(((g)&0xfc)<<3)|((b)>>3)))
void board_init(void);
bool touch_ready(void);
bool touch_read(int *x, int *y);
void fill_rect(int x,int y,int w,int h,uint16_t color);
void text_draw(int x,int y,const char *s,int scale,uint16_t color);
void text_center(int y,const char *s,int scale,uint16_t color);
void lcd_present(void);
void lcd_present_rows(int start_y,int rows);
