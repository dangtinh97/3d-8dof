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
static bool read_registers(uint8_t id,uint8_t addr,uint8_t len,uint8_t *out) {
    if(id<1 || id>RS_MAX_ID || len<1 || len>RS_MAX_READ_SIZE || !out) return false;
    uint8_t tx[RS_ID_REQUEST_SIZE], rx[96]; size_t n=0;
    rs_build_read_request(id,addr,len,tx);
    uart_flush_input(PORT);
    gpio_set_level(SERVO_DIR,1); // active-high OE on 74HC126
    esp_rom_delay_us(2);
    int written=uart_write_bytes(PORT,tx,sizeof(tx));
    esp_err_t status=uart_wait_tx_done(PORT,pdMS_TO_TICKS(30)+1);
    gpio_set_level(SERVO_DIR,0); // release DATA immediately after TX
    if(written!=(int)sizeof(tx)||status!=ESP_OK) {
        ESP_LOGW(TAG,"TX failed at ID %u",id);
        return false;
    }
    const int64_t until=esp_timer_get_time()+45000;
    while(esp_timer_get_time()<until) {
        uint8_t b;
        if(uart_read_bytes(PORT,&b,1,1)!=1) continue;
        if(n==sizeof(rx)){memmove(rx,rx+1,sizeof(rx)-1);n--;}
        rx[n++]=b;
        if(addr==RS_REG_ID && len==1){
            if(rs_find_id_reply(rx,n,id)){out[0]=id;return true;}
        }else if(rs_find_read_reply(rx,n,id,addr,len,out))return true;
    }
    if(n) ESP_LOGD(TAG,"ID %u: %u RX bytes but no valid response",id,(unsigned)n);
    return false;
}
bool servo_probe(uint8_t id){
    uint8_t data;
    bool ok=read_registers(id,RS_REG_ID,1,&data)&&data==id;
    if(ok) ESP_LOGI(TAG,"Found ID %u",id);
    return ok;
}
bool servo_read_angle(uint8_t id,int16_t *angle_tenths){
    uint8_t bytes[2];
    if(!angle_tenths||!read_registers(id,RS_REG_PRESENT_ANGLE,2,bytes))return false;
    *angle_tenths=rs_decode_angle(bytes);
    ESP_LOGI(TAG,"ID %u raw angle %d (0.1 deg)",id,(int)*angle_tenths);
    return true;
}
