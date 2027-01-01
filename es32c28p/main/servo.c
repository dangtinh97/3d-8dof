#include "servo.h"
#include "board.h"
#include "protocol.h"
#include "driver/uart.h"
#include "driver/gpio.h"
#include "esp_rom_sys.h"
#include "esp_timer.h"
#include "esp_log.h"
#include "freertos/FreeRTOS.h"
#include <string.h>
#define PORT UART_NUM_1
static const char *TAG="RS306MD";
void servo_init(void) {
    gpio_set_level(SERVO_DIR,0);
    ESP_ERROR_CHECK(gpio_set_direction(SERVO_DIR,GPIO_MODE_OUTPUT));
    gpio_set_level(SERVO_DIR,0);
    uart_config_t cfg={
        .baud_rate=SERVO_BAUD,.data_bits=UART_DATA_8_BITS,.parity=UART_PARITY_DISABLE,
        .stop_bits=UART_STOP_BITS_1,.flow_ctrl=UART_HW_FLOWCTRL_DISABLE,.source_clk=UART_SCLK_DEFAULT
    };
    ESP_ERROR_CHECK(uart_driver_install(PORT,512,0,0,NULL,0));
    ESP_ERROR_CHECK(uart_param_config(PORT,&cfg));
    ESP_ERROR_CHECK(uart_set_pin(PORT,SERVO_TX,SERVO_RX,UART_PIN_NO_CHANGE,UART_PIN_NO_CHANGE));
    ESP_ERROR_CHECK(uart_set_rx_timeout(PORT,2));
}
static bool transmit(uint8_t id,const uint8_t *tx,size_t len){
    uart_flush_input(PORT);
    gpio_set_level(SERVO_DIR,1); // active-high OE on 74HC126
    esp_rom_delay_us(2);
    int written=uart_write_bytes(PORT,tx,len);
    esp_err_t status=uart_wait_tx_done(PORT,pdMS_TO_TICKS(30)+1);
    gpio_set_level(SERVO_DIR,0); // release DATA immediately after TX
    if(written!=(int)len||status!=ESP_OK) {
        ESP_LOGW(TAG,"TX failed at ID %u",id);
        return false;
    }
    return true;
}
static bool read_registers(uint8_t id,uint8_t addr,uint8_t len,uint8_t *out,uint8_t *flags) {
    if(id<1 || id>RS_MAX_ID || len<1 || len>RS_MAX_READ_SIZE || !out) return false;
    uint8_t tx[RS_ID_REQUEST_SIZE], rx[96]; size_t n=0;
    rs_build_read_request(id,addr,len,tx);
    if(!transmit(id,tx,sizeof(tx)))return false;
    const int64_t until=esp_timer_get_time()+45000;
    while(esp_timer_get_time()<until) {
        uint8_t b;
        if(uart_read_bytes(PORT,&b,1,1)!=1) continue;
        if(n==sizeof(rx)){memmove(rx,rx+1,sizeof(rx)-1);n--;}
        rx[n++]=b;
        if(addr==RS_REG_ID && len==1){
            if(rs_find_id_reply(rx,n,id)){out[0]=id;return true;}
        }else if(rs_find_read_reply_flags(rx,n,id,addr,len,out,flags))return true;
    }
    if(n) ESP_LOGD(TAG,"ID %u: %u RX bytes but no valid response",id,(unsigned)n);
    return false;
}
bool servo_probe(uint8_t id){
    uint8_t data;
    bool ok=read_registers(id,RS_REG_ID,1,&data,NULL)&&data==id;
    if(ok) ESP_LOGI(TAG,"Found ID %u",id);
    return ok;
}
bool servo_read_angle(uint8_t id,int16_t *angle_tenths){
    uint8_t bytes[2];
    if(!angle_tenths||!read_registers(id,RS_REG_PRESENT_ANGLE,2,bytes,NULL))return false;
    *angle_tenths=rs_decode_angle(bytes);
    ESP_LOGD(TAG,"ID %u raw angle %d (0.1 deg)",id,(int)*angle_tenths);
    return true;
}
bool servo_read_angle_checked(uint8_t id,int16_t *angle_tenths){
    uint8_t bytes[2],flags=0;
    if(!angle_tenths||!read_registers(id,RS_REG_PRESENT_ANGLE,2,bytes,&flags)||
       (flags&RS_MOTION_FAULT_MASK))return false;
    *angle_tenths=rs_decode_angle(bytes);return true;
}
bool servo_torque_off_now(uint8_t id){
    uint8_t tx[RS_TORQUE_PACKET_SIZE];
    return rs_build_torque_request(id,false,tx)&&transmit(id,tx,sizeof(tx));
}
const char *servo_check_pose(uint8_t id,int16_t goal,int16_t *actual){
    uint8_t p[4],flags=0;
    if(!actual||!read_registers(id,RS_REG_PRESENT_ANGLE,2,p,&flags))return "NO RESPONSE";
    *actual=rs_decode_angle(p);
    if(flags&RS_MOTION_FAULT_MASK)return "SERVO FAULT";
    if(!read_registers(id,RS_REG_ANGLE_LIMITS,4,p,&flags))return "NO ANGLE LIMITS";
    if(flags&RS_MOTION_FAULT_MASK)return "SERVO FAULT";
    int16_t a=rs_decode_angle(p),b=rs_decode_angle(p+2);
    int16_t lo=a<b?a:b,hi=a>b?a:b;
    if(goal<lo||goal>hi||*actual<lo||*actual>hi)return "ANGLE LIMIT";
    if(!read_registers(id,RS_REG_TORQUE,1,p,&flags))return "NO TORQUE STATUS";
    if(flags&RS_MOTION_FAULT_MASK)return "SERVO FAULT";
    if(p[0]!=0)return "TORQUE NOT OFF"; // unloaded bench test; don't release previously active servo
    return NULL;
}
const char *servo_check_move(uint8_t id,int16_t goal,int16_t *actual){
    const char *error=servo_check_pose(id,goal,actual);
    if(error)return error;
    int32_t delta=(int32_t)goal-*actual;
    if(delta<-650||delta>650)return "MOVE TOO FAR - SET 0";
    return NULL;
}
bool servo_set_torque(uint8_t id,bool enable){
    uint8_t tx[RS_TORQUE_PACKET_SIZE],actual,flags=0;
    if(!rs_build_torque_request(id,enable,tx)||!transmit(id,tx,sizeof(tx)))return false;
    vTaskDelay(pdMS_TO_TICKS(3)+1);
    return read_registers(id,RS_REG_TORQUE,1,&actual,&flags)&&actual==(enable?1:0)&&
           (!enable||!(flags&RS_MOTION_FAULT_MASK));
}
bool servo_set_goal(uint8_t id,int16_t angle,uint16_t time_ticks){
    uint8_t tx[RS_GOAL_PACKET_SIZE],actual[4],flags=0;
    if(!rs_build_goal_request(id,angle,time_ticks,tx)||!transmit(id,tx,sizeof(tx)))return false;
    vTaskDelay(pdMS_TO_TICKS(3)+1);
    return read_registers(id,RS_REG_GOAL,4,actual,&flags)&&!memcmp(actual,tx+7,4)&&!(flags&RS_MOTION_FAULT_MASK);
}
const char *servo_change_id(uint8_t old_id,uint8_t new_id){
    uint8_t change[RS_SET_ID_PACKET_SIZE],save[RS_FLASH_PACKET_SIZE],reboot[RS_FLASH_PACKET_SIZE];
    if(!rs_build_set_id_request(old_id,new_id,change)||!rs_build_flash_request(new_id,save)||
       !rs_build_reboot_request(new_id,reboot))return "INVALID ID";
    if(!servo_probe(old_id))return "OLD ID NO RESPONSE";
    if(servo_probe(new_id))return "NEW ID IN USE";
    uint8_t torque,flags=0;
    if(!read_registers(old_id,RS_REG_TORQUE,1,&torque,&flags))return "NO TORQUE STATUS";
    if(torque!=0)return "TORQUE NOT OFF";
    if(flags&RS_MOTION_FAULT_MASK)return "SERVO FAULT";

    ESP_LOGI(TAG,"SET ID %u -> %u: write register 0x04",old_id,new_id);
    if(!transmit(old_id,change,sizeof(change)))return "ID WRITE TX FAILED";
    vTaskDelay(pdMS_TO_TICKS(30)+1);
    if(!servo_probe(new_id)||servo_probe(old_id))return "ID CHANGE NOT VERIFIED";

    // RS30x: the ID register is volatile until the separate 0x40 flash command.
    // Never reboot/issue another command during the flash write delay.
    ESP_LOGI(TAG,"SET ID %u: write Flash, do not disconnect power",new_id);
    bool save_sent=transmit(new_id,save,sizeof(save));
    vTaskDelay(pdMS_TO_TICKS(2000)+1);
    if(!save_sent)return "FLASH TX FAILED";
    ESP_LOGI(TAG,"SET ID %u: reboot servo",new_id);
    if(!transmit(new_id,reboot,sizeof(reboot)))return "REBOOT TX FAILED";
    vTaskDelay(pdMS_TO_TICKS(800)+1);
    bool verified=false;
    for(unsigned attempt=0;attempt<5;attempt++){
        if(servo_probe(new_id)){verified=true;break;}
        vTaskDelay(pdMS_TO_TICKS(150)+1);
    }
    if(!verified)return "NEW ID NOT FOUND AFTER REBOOT";
    if(servo_probe(old_id))return "OLD ID STILL RESPONDS";
    ESP_LOGI(TAG,"ID %u -> %u verified after reboot command; power-cycle to confirm persistence",old_id,new_id);
    return NULL;
}
