#pragma once
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#define RS_MAX_ID 127
#define RS_ID_REQUEST_SIZE 8
#define RS_ID_REPLY_SIZE 9
#define RS_REG_ID 0x04
#define RS_REG_PRESENT_ANGLE 0x2A
#define RS_MAX_READ_SIZE 16
void rs_build_id_request(uint8_t id, uint8_t out[RS_ID_REQUEST_SIZE]);
void rs_build_read_request(uint8_t id,uint8_t addr,uint8_t len,uint8_t out[RS_ID_REQUEST_SIZE]);
bool rs_find_read_reply(const uint8_t *buf,size_t n,uint8_t id,uint8_t addr,uint8_t len,uint8_t *out);
bool rs_find_id_reply(const uint8_t *buf,size_t n,uint8_t id);
int16_t rs_decode_angle(const uint8_t data[2]);
