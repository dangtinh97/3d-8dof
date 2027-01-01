#pragma once
#include <stdbool.h>
#include <stdint.h>
void servo_init(void);
bool servo_probe(uint8_t id);
bool servo_read_angle(uint8_t id,int16_t *angle_tenths);
// Verified angle feedback and existing RS30x motion fault flags.
bool servo_read_angle_checked(uint8_t id,int16_t *angle_tenths);
// Emergency OFF transmission without waiting for response; verify afterwards.
bool servo_torque_off_now(uint8_t id);
// Validate the current pose and a saved home goal without writing anything.
const char *servo_check_pose(uint8_t id,int16_t goal,int16_t *actual);
// Like servo_check_pose, also rejects a single move larger than 65 degrees.
const char *servo_check_move(uint8_t id,int16_t goal,int16_t *actual);
bool servo_set_torque(uint8_t id,bool enable);
bool servo_set_goal(uint8_t id,int16_t angle,uint16_t time_ticks);
// Only call after confirming a single physical servo on the bus and obtaining
// a fresh single-ID scan. NULL means new ID responds after reboot command.
const char *servo_change_id(uint8_t old_id,uint8_t new_id);
