#include "calibration.h"
#include "nvs.h"
#include "nvs_flash.h"
#include "esp_log.h"
#include <stddef.h>
#include <string.h>
#define CAL_MAGIC 0x385A4552u
typedef struct {
    uint32_t magic;
    int16_t zero[RS_MAX_ID+1];
    uint8_t valid[RS_MAX_ID+1];
} zero_blob_t;
static nvs_handle_t handle;
static bool ready;
bool calibration_init(angle_state_t angles[RS_MAX_ID+1]){
    esp_err_t err=nvs_flash_init();
    // Never erase the partition automatically: other user settings may be stored there.
    if(err==ESP_OK)err=nvs_open("spider_zero",NVS_READWRITE,&handle);
    if(err!=ESP_OK){ESP_LOGW("CAL","NVS unavailable: %s",esp_err_to_name(err));return false;}
    ready=true;
    zero_blob_t b;
    size_t size=sizeof(b);
    err=nvs_get_blob(handle,"v1",&b,&size);
    if(err==ESP_ERR_NVS_NOT_FOUND)return true;
    if(err!=ESP_OK||size!=sizeof(b)||b.magic!=CAL_MAGIC){
        ESP_LOGW("CAL","Stored zero table unreadable; set zeros again");return true;
    }
    unsigned loaded=0;
    for(unsigned i=1;i<=RS_MAX_ID;i++)if(b.valid[i]==1){
        angles[i].has_zero=true;angles[i].zero=b.zero[i];loaded++;
    }
    ESP_LOGI("CAL","Loaded %u stored servo zero references",loaded);
    return true;
}
bool calibration_save(const angle_state_t angles[RS_MAX_ID+1]){
    if(!ready)return false;
    zero_blob_t b={.magic=CAL_MAGIC};
    for(unsigned i=1;i<=RS_MAX_ID;i++){
        b.zero[i]=angles[i].zero;b.valid[i]=angles[i].has_zero?1:0;
    }
    esp_err_t err=nvs_set_blob(handle,"v1",&b,sizeof(b));
    if(err==ESP_OK)err=nvs_commit(handle);
    if(err!=ESP_OK)ESP_LOGW("CAL","Save zero table failed: %s",esp_err_to_name(err));
    return err==ESP_OK;
}

#define SIGN_MAGIC 0x38534731u
typedef struct {uint32_t magic;int8_t signs[8];} sign_blob_t;
static bool valid_signs(const int8_t signs[8]){
    for(int i=0;i<8;i++)if(signs[i]<-1||signs[i]>1)return false;
    return true;
}
bool calibration_load_signs(int8_t signs[8]){
    if(!ready)return false;
    sign_blob_t b;size_t n=sizeof(b);
    esp_err_t err=nvs_get_blob(handle,"sign_v1",&b,&n);
    if(err==ESP_ERR_NVS_NOT_FOUND)return true;
    if(err!=ESP_OK||n!=sizeof(b)||b.magic!=SIGN_MAGIC||!valid_signs(b.signs)){
        memset(signs,0,8);ESP_LOGW("CAL","Sign profile invalid; reconfirm joints");return false;
    }
    memcpy(signs,b.signs,8);ESP_LOGI("CAL","Restored saved joint signs");return true;
}
bool calibration_save_signs(const int8_t signs[8]){
    if(!ready||!valid_signs(signs))return false;
    sign_blob_t b={.magic=SIGN_MAGIC};memcpy(b.signs,signs,8);
    esp_err_t err=nvs_set_blob(handle,"sign_v1",&b,sizeof(b));
    if(err==ESP_OK)err=nvs_commit(handle);
    if(err!=ESP_OK)ESP_LOGW("CAL","Sign save failed: %s",esp_err_to_name(err));
    return err==ESP_OK;
}

#define IMU_FRAME_MAGIC 0x38494D31u
typedef struct {
    uint32_t magic;
    float axis[3][3];
    uint8_t level,front;
} imu_blob_t;
bool calibration_load_imu(walk_imu_frame_t *frame){
    if(!frame||!ready)return false;
    imu_blob_t b={0};size_t n=sizeof(b);
    esp_err_t err=nvs_get_blob(handle,"imu_v1",&b,&n);
    if(err==ESP_ERR_NVS_NOT_FOUND){ESP_LOGW("CAL","No saved IMU frame; calibrate LEVEL and FRONT once");return false;}
    if(err==ESP_OK&&n==sizeof(b)&&b.magic==IMU_FRAME_MAGIC&&b.level==1&&b.front<=1){
        walk_imu_frame_t f={.level_valid=true,.front_valid=b.front==1};
        memcpy(f.axis,b.axis,sizeof(f.axis));
        if(walk_frame_valid(&f)){*frame=f;ESP_LOGI("CAL","Restored saved IMU frame (front=%d)",f.front_valid);return true;}
    }
    memset(frame,0,sizeof(*frame));ESP_LOGW("CAL","Saved IMU frame invalid; recalibrate");return false;
}
bool calibration_save_imu(const walk_imu_frame_t *frame){
    if(!ready||!walk_frame_valid(frame))return false;
    imu_blob_t b={.magic=IMU_FRAME_MAGIC,.level=1,.front=frame->front_valid?1:0};
    memcpy(b.axis,frame->axis,sizeof(b.axis));
    esp_err_t err=nvs_set_blob(handle,"imu_v1",&b,sizeof(b));
    if(err==ESP_OK)err=nvs_commit(handle);
    if(err!=ESP_OK)ESP_LOGW("CAL","IMU frame save failed: %s",esp_err_to_name(err));
    if(err!=ESP_OK)return false;
    imu_blob_t check={0};size_t n=sizeof(check);
    err=nvs_get_blob(handle,"imu_v1",&check,&n);
    bool verified=err==ESP_OK&&n==sizeof(check)&&check.magic==IMU_FRAME_MAGIC&&check.level==1&&check.front==b.front&&memcmp(check.axis,b.axis,sizeof(b.axis))==0;
    if(!verified)ESP_LOGW("CAL","IMU frame write verification failed: %s",esp_err_to_name(err));
    else ESP_LOGI("CAL","Saved and verified IMU frame (front=%d)",check.front);
    return verified;
}
