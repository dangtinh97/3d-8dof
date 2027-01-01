#pragma once
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#define RS_MAX_ID 127
#define RS_ID_REQUEST_SIZE 8
#define RS_ID_REPLY_SIZE 9
#define RS_REG_ID 0x04
#define RS_REG_PRESENT_ANGLE 0x2A
#define RS_REG_ANGLE_LIMITS 0x08
#define RS_REG_GOAL 0x1E
#define RS_REG_TORQUE 0x24
#define RS_MOTION_FAULT_MASK 0xA0
#define RS_GOAL_PACKET_SIZE 12
#define RS_TORQUE_PACKET_SIZE 9
#define RS_SET_ID_PACKET_SIZE 9
#define RS_FLASH_PACKET_SIZE 8
#define RS_MAX_READ_SIZE 16
void rs_build_id_request(uint8_t id, uint8_t out[RS_ID_REQUEST_SIZE]);
void rs_build_read_request(uint8_t id,uint8_t addr,uint8_t len,uint8_t out[RS_ID_REQUEST_SIZE]);
bool rs_find_read_reply(const uint8_t *buf,size_t n,uint8_t id,uint8_t addr,uint8_t len,uint8_t *out);
bool rs_find_read_reply_flags(const uint8_t *buf,size_t n,uint8_t id,uint8_t addr,uint8_t len,uint8_t *out,uint8_t *flags);
bool rs_build_goal_request(uint8_t id,int16_t angle,uint16_t time_ticks,uint8_t out[RS_GOAL_PACKET_SIZE]);
bool rs_build_torque_request(uint8_t id,bool enable,uint8_t out[RS_TORQUE_PACKET_SIZE]);
bool rs_build_set_id_request(uint8_t old_id,uint8_t new_id,uint8_t out[RS_SET_ID_PACKET_SIZE]);
bool rs_build_flash_request(uint8_t id,uint8_t out[RS_FLASH_PACKET_SIZE]);
bool rs_build_reboot_request(uint8_t id,uint8_t out[RS_FLASH_PACKET_SIZE]);
bool rs_find_id_reply(const uint8_t *buf,size_t n,uint8_t id);
int16_t rs_decode_angle(const uint8_t data[2]);
