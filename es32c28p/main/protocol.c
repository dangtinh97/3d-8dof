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
bool rs_find_read_reply(const uint8_t *buf,size_t n,uint8_t id,uint8_t addr,uint8_t len,uint8_t *out){
    if(!buf||!out||id<1||id>RS_MAX_ID||len<1||len>RS_MAX_READ_SIZE)return false;
    size_t frame_size=8u+len;
    if(n<frame_size)return false;
    for(size_t k=0;k<=n-frame_size;k++){
        const uint8_t *p=buf+k;
        if(p[0]==0xFD&&p[1]==0xDF&&p[2]==id&&p[4]==addr&&p[5]==len&&p[6]==1&&
            checksum(p+2,5u+len)==p[7u+len]){
            memcpy(out,p+7,len);
            return true;
        }
    }
    return false;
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
