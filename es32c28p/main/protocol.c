#include "protocol.h"
#include <string.h>
static uint8_t checksum(const uint8_t *p,size_t n){
    uint8_t sum=0;
    while(n--)sum^=*p++;
    return sum;
}
void rs_build_read_request(uint8_t id,uint8_t addr,uint8_t len,uint8_t out[RS_ID_REQUEST_SIZE]){
    // Read-only request from DuckMini_ESP8266.ino: flag=0x0F, count=0.
    out[0]=0xFA;out[1]=0xAF;out[2]=id;out[3]=0x0F;
    out[4]=addr;out[5]=len;out[6]=0;out[7]=checksum(out+2,5);
}
void rs_build_id_request(uint8_t id,uint8_t out[RS_ID_REQUEST_SIZE]){
    rs_build_read_request(id,RS_REG_ID,1,out);
}
static bool build_write(uint8_t id,uint8_t addr,const uint8_t *data,uint8_t len,uint8_t *out){
    if(id<1||id>RS_MAX_ID||!out)return false; // no broadcast writes
    out[0]=0xFA;out[1]=0xAF;out[2]=id;out[3]=0;
    out[4]=addr;out[5]=len;out[6]=1;
    memcpy(out+7,data,len);out[7+len]=checksum(out+2,5u+len);return true;
}
bool rs_build_goal_request(uint8_t id,int16_t angle,uint16_t time_ticks,uint8_t out[RS_GOAL_PACKET_SIZE]){
    if(!time_ticks)return false;
    uint16_t a=(uint16_t)angle;
    uint8_t data[]={a&255,a>>8,time_ticks&255,time_ticks>>8};
    return build_write(id,RS_REG_GOAL,data,sizeof(data),out);
}
bool rs_build_torque_request(uint8_t id,bool enable,uint8_t out[RS_TORQUE_PACKET_SIZE]){
    uint8_t val=enable?1:0;return build_write(id,RS_REG_TORQUE,&val,1,out);
}
bool rs_build_set_id_request(uint8_t old_id,uint8_t new_id,uint8_t out[RS_SET_ID_PACKET_SIZE]){
    if(new_id<1||new_id>RS_MAX_ID||new_id==old_id)return false;
    return build_write(old_id,RS_REG_ID,&new_id,1,out);
}
static bool build_servo_command(uint8_t id,uint8_t flag,uint8_t out[RS_FLASH_PACKET_SIZE]){
    if(id<1||id>RS_MAX_ID||!out)return false;
    out[0]=0xFA;out[1]=0xAF;out[2]=id;out[3]=flag;
    out[4]=0xFF;out[5]=0;out[6]=0;out[7]=checksum(out+2,5);return true;
}
bool rs_build_flash_request(uint8_t id,uint8_t out[RS_FLASH_PACKET_SIZE]){
    return build_servo_command(id,0x40,out);
}
bool rs_build_reboot_request(uint8_t id,uint8_t out[RS_FLASH_PACKET_SIZE]){
    return build_servo_command(id,0x20,out);
}
bool rs_find_read_reply_flags(const uint8_t *buf,size_t n,uint8_t id,uint8_t addr,uint8_t len,uint8_t *out,uint8_t *flags){
    if(!buf||!out||id<1||id>RS_MAX_ID||len<1||len>RS_MAX_READ_SIZE)return false;
    size_t frame_size=8u+len;
    if(n<frame_size)return false;
    for(size_t k=0;k<=n-frame_size;k++){
        const uint8_t *p=buf+k;
        if(p[0]==0xFD&&p[1]==0xDF&&p[2]==id&&p[4]==addr&&p[5]==len&&p[6]==1&&
            checksum(p+2,5u+len)==p[7u+len]){
            memcpy(out,p+7,len);
            if(flags)*flags=p[3];
            return true;
        }
    }
    return false;
}
bool rs_find_read_reply(const uint8_t *buf,size_t n,uint8_t id,uint8_t addr,uint8_t len,uint8_t *out){
    return rs_find_read_reply_flags(buf,n,id,addr,len,out,NULL);
}
bool rs_find_id_reply(const uint8_t *buf,size_t n,uint8_t id){
    // Keep scanning after a checksum-valid reply with a wrong ID payload.
    if(!buf||n<RS_ID_REPLY_SIZE)return false;
    for(size_t k=0;k<=n-RS_ID_REPLY_SIZE;k++){
        uint8_t data;
        if(rs_find_read_reply(buf+k,RS_ID_REPLY_SIZE,id,RS_REG_ID,1,&data)&&data==id)return true;
    }
    return false;
}
int16_t rs_decode_angle(const uint8_t data[2]){
    uint16_t raw=(uint16_t)data[0]|((uint16_t)data[1]<<8);
    // Signed little-endian, units of 0.1 degree.
    return (int16_t)(raw<0x8000u?(int32_t)raw:(int32_t)raw-65536);
}
