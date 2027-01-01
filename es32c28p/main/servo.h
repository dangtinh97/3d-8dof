#pragma once
#include <stdbool.h>
#include <stdint.h>
void servo_init(void);
bool servo_probe(uint8_t id);
bool servo_read_angle(uint8_t id,int16_t *angle_tenths);
