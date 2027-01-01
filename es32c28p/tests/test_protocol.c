#include "protocol.h"
#include "angle.h"
#include <assert.h>
#include <string.h>
#include <stdio.h>

static void sum_reply(uint8_t *reply,size_t len){
    reply[len-1]=0;
    for(size_t i=2;i<len-1;i++)reply[len-1]^=reply[i];
}
int main(void){
    uint8_t request[8];
    rs_build_id_request(1,request);
    const uint8_t expected[]={0xFA,0xAF,1,0x0F,0x04,1,0,0x0B};
    assert(!memcmp(request,expected,8));
    rs_build_read_request(1,RS_REG_PRESENT_ANGLE,2,request);
    const uint8_t expected_angle[]={0xFA,0xAF,1,0x0F,0x2A,2,0,0x26};
    assert(!memcmp(request,expected_angle,8));
    uint8_t goal[RS_GOAL_PACKET_SIZE],torque[RS_TORQUE_PACKET_SIZE];
    const uint8_t expected_goal[]={0xFA,0xAF,1,0,0x1E,4,1,0xD4,0xFE,0x64,0,0x54};
    assert(rs_build_goal_request(1,-300,100,goal));
    assert(!memcmp(goal,expected_goal,sizeof(goal)));
    const uint8_t expected_torque[]={0xFA,0xAF,1,0,0x24,1,1,1,0x24};
    assert(rs_build_torque_request(1,true,torque));
    assert(!memcmp(torque,expected_torque,sizeof(torque)));
    assert(!rs_build_goal_request(0,-300,100,goal));
    assert(!rs_build_goal_request(128,300,100,goal));
    assert(!rs_build_goal_request(1,0,0,goal));
    assert(!rs_build_torque_request(255,true,torque));
    uint8_t change[RS_SET_ID_PACKET_SIZE],flash[RS_FLASH_PACKET_SIZE],reboot[RS_FLASH_PACKET_SIZE];
    const uint8_t expected_change[]={0xFA,0xAF,1,0,4,1,1,2,7};
    const uint8_t expected_flash[]={0xFA,0xAF,2,0x40,0xFF,0,0,0xBD};
    const uint8_t expected_reboot[]={0xFA,0xAF,2,0x20,0xFF,0,0,0xDD};
    assert(rs_build_set_id_request(1,2,change)&&!memcmp(change,expected_change,sizeof(change)));
    assert(rs_build_flash_request(2,flash)&&!memcmp(flash,expected_flash,sizeof(flash)));
    assert(rs_build_reboot_request(2,reboot)&&!memcmp(reboot,expected_reboot,sizeof(reboot)));
    assert(!rs_build_set_id_request(1,1,change));
    assert(!rs_build_set_id_request(1,0,change));
    assert(!rs_build_set_id_request(1,128,change));
    assert(!rs_build_set_id_request(0,2,change));
    assert(!rs_build_flash_request(255,flash));
    assert(!rs_build_reboot_request(0,reboot));
    for(unsigned id=1;id<=127;id++){
        rs_build_id_request(id,request);
        uint8_t reply[]={0xFD,0xDF,id,0,4,1,1,id,0};
        sum_reply(reply,sizeof(reply));
        uint8_t mixed[20]={0xAA};
        memcpy(mixed+1,request,8);memcpy(mixed+9,reply,9);
        assert(rs_find_id_reply(mixed,18,id));
        assert(!rs_find_id_reply(mixed,17,id));
        assert(!rs_find_id_reply(request,8,id));
        mixed[17]^=0x01;assert(!rs_find_id_reply(mixed,18,id));
        reply[7]=0;sum_reply(reply,sizeof(reply));assert(!rs_find_id_reply(reply,9,id));
        uint8_t angle[]={0xFD,0xDF,id,0,0x2A,2,1,0x85,0xFF,0};
        sum_reply(angle,sizeof(angle));
        uint8_t payload[2];
        assert(rs_find_read_reply(angle,sizeof(angle),id,0x2A,2,payload));
        assert(rs_decode_angle(payload)==-123);
        uint8_t with_echo[18];
        rs_build_read_request(id,0x2A,2,with_echo);
        memcpy(with_echo+8,angle,sizeof(angle));
        assert(rs_find_read_reply(with_echo,sizeof(with_echo),id,0x2A,2,payload));
        assert(!rs_find_read_reply(with_echo,17,id,0x2A,2,payload));
        assert(!rs_find_read_reply(angle,sizeof(angle),id,0x04,2,payload));
        assert(!rs_find_read_reply(angle,sizeof(angle),id,0x2A,1,payload));
        angle[9]^=1;assert(!rs_find_read_reply(angle,sizeof(angle),id,0x2A,2,payload));
    }
    angle_state_t a={0},b={0};
    angle_update(&a,-123);assert(angle_display(&a)==-123);
    angle_set_zero(&a,-123);assert(angle_display(&a)==0);
    angle_update(&a,-120);assert(angle_display(&a)==3);
    angle_update(&b,-120);assert(angle_display(&b)==-120);
    angle_update(&a,-124);assert(angle_display(&a)==-1);
    char text[20];
    angle_format(text,sizeof(text),angle_display(&a));assert(!strcmp(text,"-0.1"));
    angle_format(text,sizeof(text),0);assert(!strcmp(text,"0.0"));
    angle_format(text,sizeof(text),1500);assert(!strcmp(text,"150.0"));
    angle_set_zero(&a,-32768);angle_update(&a,32767);assert(angle_display(&a)==65535);
    int16_t target;
    assert(!angle_goal(&b,300,&target));
    assert(!angle_goal(&a,-300,&target));
    angle_set_zero(&a,123);
    assert(angle_goal(&a,0,&target)&&target==123);
    assert(angle_goal(&a,300,&target)&&target==423);
    assert(angle_goal(&a,-300,&target)&&target==-177);
    assert(!angle_goal(&a,301,&target));
    uint8_t faulty[]={0xFD,0xDF,1,0x20,0x24,1,1,0,0},value,flags;
    sum_reply(faulty,sizeof(faulty));
    assert(rs_find_read_reply_flags(faulty,sizeof(faulty),1,RS_REG_TORQUE,1,&value,&flags));
    assert(value==0&&(flags&RS_MOTION_FAULT_MASK));
    puts("PASS: scan/angle reads, motion and SET ID/Flash/reboot frames, fault flags and relative targets");
}
