#include "imu.h"
#include "tilt.h"
#include "esp_log.h"
#include "esp_timer.h"
#include <stddef.h>
#include <stdio.h>
static const char *TAG="IMU";
static i2c_master_bus_handle_t bus;
static i2c_master_dev_handle_t dev;
static tilt_filter_t filter;
static float gyro_rad[3];
static int64_t next_poll,prev_sample;
static bool detected;
static char status[32]="I2C INIT FAILED";
// Match play-youtube/main/mpu6050.cpp; GY-521 modules may use different chips.
static const char *chip_name(uint8_t who){
    switch(who){
        case 0x68:return "MPU6050";
        case 0x70:return "MPU6500";
        case 0x74:return "MPU6515";
        default:return NULL;
    }
}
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
    bool addressed=false;
    snprintf(status,sizeof(status),"NO ACK 68/69");
    for(unsigned i=0;i<2;i++){
        esp_err_t err=i2c_master_probe(bus,addresses[i],50);
        if(err!=ESP_OK){
            ESP_LOGW(TAG,"Probe 0x%02X: %s",addresses[i],esp_err_to_name(err));
            if(!addressed&&err!=ESP_ERR_NOT_FOUND)snprintf(status,sizeof(status),"I2C BUS ERROR");
            continue;
        }
        ESP_LOGI(TAG,"I2C ACK at 0x%02X",addresses[i]);
        addressed=true;
        i2c_device_config_t cfg={.dev_addr_length=I2C_ADDR_BIT_LEN_7,
            .device_address=addresses[i],.scl_speed_hz=100000};
        err=i2c_master_bus_add_device(bus,&cfg,&dev);
        if(err!=ESP_OK){
            dev=NULL;snprintf(status,sizeof(status),"DEVICE INIT FAILED");
            ESP_LOGW(TAG,"Add 0x%02X: %s",addresses[i],esp_err_to_name(err));continue;
        }
        uint8_t who=0;
        err=read_regs(0x75,&who,1);
        if(err!=ESP_OK){
            snprintf(status,sizeof(status),"WHO AM I READ FAILED");
            ESP_LOGW(TAG,"WHO_AM_I at 0x%02X: %s",addresses[i],esp_err_to_name(err));
        }else{
            ESP_LOGI(TAG,"0x%02X WHO_AM_I=0x%02X",addresses[i],who);
            const char *name=chip_name(who);
            if(!name){
                snprintf(status,sizeof(status),"WHO AM I 0X%02X",who);
                ESP_LOGW(TAG,"Unsupported WHO_AM_I; expected 0x68, 0x70 or 0x74");
            }else{
                // Wake with PLL X gyro clock; DLPF, 100 Hz, +/-250 deg/s, +/-2g.
                // Unlike play-youtube's accel-only games, keep all gyros enabled.
                // ACCEL_CONFIG2 (0x1D) exists on MPU6500/6515, not MPU6050.
                const uint8_t settings[][2]={{0x6B,0x01},{0x6C,0x00},{0x1A,0x03},
                                             {0x19,0x09},{0x1B,0x00},{0x1C,0x00},{0x1D,0x04}};
                const unsigned total=sizeof(settings)/sizeof(settings[0])-(who==0x68?1:0);
                for(unsigned j=0;j<total;j++){
                    err=write_reg(settings[j][0],settings[j][1]);
                    if(err!=ESP_OK){
                        ESP_LOGW(TAG,"Write reg 0x%02X: %s",settings[j][0],esp_err_to_name(err));break;
                    }
                }
                if(err==ESP_OK){
                    detected=true;snprintf(status,sizeof(status),"WAIT STABLE");
                    ESP_LOGI(TAG,"Found %s at 0x%02X, WHO_AM_I=0x%02X",name,addresses[i],who);return true;
                }
                snprintf(status,sizeof(status),"REGISTER INIT FAILED");
            }
        }
        disconnect();
        if(dev)return false;
    }
    return false;
}
void imu_init(i2c_master_bus_handle_t shared_bus){
    bus=shared_bus;next_poll=0;
    if(bus)snprintf(status,sizeof(status),"SEARCHING 68/69");
}
static int16_t be16(const uint8_t *p){
    uint16_t u=((uint16_t)p[0]<<8)|p[1];
    return (int16_t)(u<0x8000u?(int32_t)u:(int32_t)u-65536);
}
void imu_poll(int64_t now){
    if(!bus||now<next_poll)return;
    if(!detected){
        bool online=connect();
        next_poll=esp_timer_get_time()+(online?150000:2000000);
        return;
    }
    next_poll=now+20000;
    uint8_t p[14];
    esp_err_t err=read_regs(0x3B,p,sizeof(p));
    if(err!=ESP_OK){
        snprintf(status,sizeof(status),"SAMPLE READ FAILED");
        ESP_LOGW(TAG,"Read failed (%s); retrying",esp_err_to_name(err));
        disconnect();next_poll=esp_timer_get_time()+2000000;return;
    }
    int64_t t=esp_timer_get_time();
    float dt=prev_sample?(float)(t-prev_sample)/1000000.0f:0;
    prev_sample=t;
    // Native sensor axes. Mount with +Z up; change axis transform for a rotated mounting.
    float ax=be16(p)/16384.0f,ay=be16(p+2)/16384.0f,az=be16(p+4)/16384.0f;
    float gx=be16(p+8)/131.0f,gy=be16(p+10)/131.0f,gz=be16(p+12)/131.0f;
    gyro_rad[0]=gx*0.01745329252f;gyro_rad[1]=gy*0.01745329252f;gyro_rad[2]=gz*0.01745329252f;
    tilt_update(&filter,ax,ay,az,gx,gy,gz,dt);
}
bool imu_state(float gravity[3],float gyro_rad_s[3],int64_t now_us){
    if(!detected||!filter.valid||!prev_sample||now_us-prev_sample>100000)return false;
    gravity[0]=filter.x;gravity[1]=filter.y;gravity[2]=filter.z;
    for(int i=0;i<3;i++)gyro_rad_s[i]=gyro_rad[i];
    return true;
}
const char *imu_status(void){return status;}
bool imu_angles(float *roll,float *pitch){
    if(!detected||!filter.valid)return false;
    tilt_angles(&filter,roll,pitch);return true;
}
