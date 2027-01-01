#include "imu.h"
#include "tilt.h"
#include "esp_log.h"
#include "esp_timer.h"
#include <stddef.h>
static const char *TAG="MPU6050";
static i2c_master_bus_handle_t bus;
static i2c_master_dev_handle_t dev;
static tilt_filter_t filter;
static int64_t next_poll,prev_sample;
static bool detected;
static esp_err_t read_regs(uint8_t reg,uint8_t *bytes,size_t n){
    return i2c_master_transmit_receive(dev,&reg,1,bytes,n,20);
}
static esp_err_t write_reg(uint8_t reg,uint8_t val){
    uint8_t data[]={reg,val};
    return i2c_master_transmit(dev,data,sizeof(data),20);
}
static void disconnect(void){
    detected=false;filter.valid=false;prev_sample=0;
    if(dev){
        esp_err_t err=i2c_master_bus_rm_device(dev);
        if(err==ESP_OK)dev=NULL;
        else ESP_LOGW(TAG,"Cannot remove I2C device: %s",esp_err_to_name(err));
    }
}
static bool connect(void){
    if(dev){disconnect();if(dev)return false;}
    const uint8_t addresses[]={0x68,0x69};
    for(unsigned i=0;i<2;i++){
        if(i2c_master_probe(bus,addresses[i],20)!=ESP_OK)continue;
        i2c_device_config_t cfg={.dev_addr_length=I2C_ADDR_BIT_LEN_7,
            .device_address=addresses[i],.scl_speed_hz=100000};
        if(i2c_master_bus_add_device(bus,&cfg,&dev)!=ESP_OK){dev=NULL;continue;}
        uint8_t who=0;
        if(read_regs(0x75,&who,1)==ESP_OK&&(who&0x7e)==0x68&&
           write_reg(0x6B,0x01)==ESP_OK&& // wake, PLL X gyro clock
           write_reg(0x6C,0x00)==ESP_OK&&
           write_reg(0x1A,0x03)==ESP_OK&& // DLPF
           write_reg(0x19,0x09)==ESP_OK&& // 100 Hz sample rate
           write_reg(0x1B,0x00)==ESP_OK&& // gyro +/-250 deg/s
           write_reg(0x1C,0x00)==ESP_OK){ // accel +/-2g
            detected=true;
            ESP_LOGI(TAG,"Found at 0x%02X",addresses[i]);return true;
        }
        disconnect();
        if(dev)return false;
    }
    return false;
}
void imu_init(i2c_master_bus_handle_t shared_bus){bus=shared_bus;next_poll=0;}
static int16_t be16(const uint8_t *p){
    uint16_t u=((uint16_t)p[0]<<8)|p[1];
    return (int16_t)(u<0x8000u?(int32_t)u:(int32_t)u-65536);
}
void imu_poll(int64_t now){
    if(!bus||now<next_poll)return;
    if(!detected){
        bool online=connect();
        next_poll=esp_timer_get_time()+(online?100000:2000000);
        return;
    }
    next_poll=now+20000;
    uint8_t p[14];
    if(read_regs(0x3B,p,sizeof(p))!=ESP_OK){
        ESP_LOGW(TAG,"Read failed; retrying");
        disconnect();next_poll=esp_timer_get_time()+2000000;return;
    }
    int64_t t=esp_timer_get_time();
    float dt=prev_sample?(float)(t-prev_sample)/1000000.0f:0;
    prev_sample=t;
    // Native sensor axes. Mount with +Z up; change axis transform for a rotated mounting.
    float ax=be16(p)/16384.0f,ay=be16(p+2)/16384.0f,az=be16(p+4)/16384.0f;
    float gx=be16(p+8)/131.0f,gy=be16(p+10)/131.0f,gz=be16(p+12)/131.0f;
    tilt_update(&filter,ax,ay,az,gx,gy,gz,dt);
}
bool imu_angles(float *roll,float *pitch){
    if(!detected||!filter.valid)return false;
    tilt_angles(&filter,roll,pitch);return true;
}
