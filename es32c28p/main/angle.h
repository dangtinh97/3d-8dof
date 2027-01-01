#pragma once
#include <stdbool.h>
#include <stdint.h>
#include <stddef.h>
typedef struct {
    int16_t raw;
    int16_t zero;
    bool valid;
    bool has_zero;
} angle_state_t;
void angle_update(angle_state_t *state,int16_t raw);
void angle_set_zero(angle_state_t *state,int16_t fresh_raw);
void angle_format(char *out,size_t n,int32_t tenths);
int32_t angle_display(const angle_state_t *state);
bool angle_goal(const angle_state_t *state,int16_t relative,int16_t *raw_goal);
