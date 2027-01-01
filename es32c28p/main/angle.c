#include "angle.h"
#include <stdio.h>
void angle_update(angle_state_t *state,int16_t raw){
    state->raw=raw;state->valid=true;
}
void angle_set_zero(angle_state_t *state,int16_t fresh_raw){
    angle_update(state,fresh_raw);
    state->zero=fresh_raw;state->has_zero=true;
}
int32_t angle_display(const angle_state_t *state){
    return (int32_t)state->raw-(state->has_zero?(int32_t)state->zero:0);
}
bool angle_goal(const angle_state_t *state,int16_t relative,int16_t *raw_goal){
    if(!state||!state->has_zero||!raw_goal||(relative!=-300&&relative!=0&&relative!=300))return false;
    int32_t target=(int32_t)state->zero+relative;
    if(target<INT16_MIN||target>INT16_MAX)return false;
    *raw_goal=(int16_t)target;return true;
}
void angle_format(char *out,size_t n,int32_t tenths){
    // Actual range is -65535..65535 tenths, including relative offsets.
    unsigned magnitude=(unsigned)(tenths<0?-(int64_t)tenths:tenths);
    snprintf(out,n,"%s%u.%u",tenths<0?"-":"",magnitude/10,magnitude%10);
}
