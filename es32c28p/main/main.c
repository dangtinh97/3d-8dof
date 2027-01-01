#include "board.h"
#include "servo.h"
#include "protocol.h"
#include "angle.h"
#include "imu.h"
#include <math.h>
#include "driver/gpio.h"
#include "esp_timer.h"
#include "esp_log.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include <stdio.h>
#include <stdint.h>
#include <string.h>
#define BG RGB(13,23,35)
#define PANEL RGB(27,42,57)
#define WHITE RGB(238,245,250)
#define MUTED RGB(153,175,192)
#define GREEN RGB(65,212,153)
#define TEAL RGB(25,108,104)
#define AMBER RGB(255,186,92)
#define PAGE_SIZE 8
#define TILE_X 10
#define TILE_Y 83
#define TILE_W 72
#define TILE_H 47
#define TILE_DX 76
#define TILE_DY 51
#define BUTTON_X 10
#define BUTTON_Y 202
#define BUTTON_W 98
#define BUTTON_H 32
#define BUTTON_DX 101
#define PAGE_Y 184
#define PAGE_H 15
#define IMU_Y 18
#define IMU_H 32

typedef enum {READY,SCANNING,READING,ZEROING} state_t;
static state_t state=READY;
static uint8_t ids[RS_MAX_ID];
static angle_state_t angles[RS_MAX_ID+1];
static unsigned count,scanned,page,read_index,read_ok;
static uint8_t selected;
static char status[40]="PRESS SCAN ID";
static bool status_error;
static const char *TAG="SERVO_UI";
static int64_t last_imu_draw;
static unsigned pages(void){return count?(count+PAGE_SIZE-1)/PAGE_SIZE:1;}
static bool inside(int x,int y,int left,int top,int w,int h){
    return x>=left&&y>=top&&x<left+w&&y<top+h;
}
static void label_center(int x,int y,int width,const char *s,int scale,uint16_t color){
    int w=(int)strlen(s)*6*scale-scale;
    text_draw(x+(width-w)/2,y,s,scale,color);
}
static void draw_button(int i,const char *label,bool enabled,bool active){
    int x=BUTTON_X+i*BUTTON_DX;
    fill_rect(x,BUTTON_Y,BUTTON_W,BUTTON_H,active?TEAL:enabled?TEAL:PANEL);
    label_center(x,BUTTON_Y+9,BUTTON_W,label,2,enabled||active?WHITE:MUTED);
}
static void draw_imu(void){
    float roll,pitch;
    char s[24],a[16];
    fill_rect(10,IMU_Y,300,IMU_H,PANEL);
    if(imu_angles(&roll,&pitch)){
        angle_format(a,sizeof(a),(int32_t)lroundf(roll*10));
        snprintf(s,sizeof(s),"ROLL %s",a);
        label_center(10,IMU_Y+9,148,s,2,GREEN);
        angle_format(a,sizeof(a),(int32_t)lroundf(pitch*10));
        snprintf(s,sizeof(s),"PITCH %s",a);
        label_center(162,IMU_Y+9,148,s,2,GREEN);
        fill_rect(159,IMU_Y+5,2,IMU_H-10,BG);
    }else{
        text_center(IMU_Y+5,"MPU6050 - NO DATA",1,AMBER);
        text_center(IMU_Y+17,"ROLL --     PITCH --",1,MUTED);
    }
    last_imu_draw=esp_timer_get_time();
}
static void draw(void){
    char s[48];
    fill_rect(0,0,LCD_W,LCD_H,BG);
    text_draw(10,6,"ROBOT 8DOF",1,WHITE);
    text_draw(173,6,"MPU6050 / DEG",1,MUTED);
    draw_imu();
    snprintf(s,sizeof(s),"FOUND: %u",count);
    text_draw(10,55,s,1,GREEN);
    if(selected){
        snprintf(s,sizeof(s),"SEL: %u",selected);
        text_draw(212,55,s,1,WHITE);
    }else text_draw(212,55,"SEL: -",1,MUTED);
    if(state==SCANNING)snprintf(s,sizeof(s),"SCANNING %u/127",scanned);
    else if(state==READING)snprintf(s,sizeof(s),"READING %u/%u",read_index,count);
    else if(state==ZEROING)snprintf(s,sizeof(s),"SETTING ZERO: ID %u",selected);
    else snprintf(s,sizeof(s),"%s",status);
    text_center(68,s,1,status_error?AMBER:MUTED);
    fill_rect(10,77,300,3,PANEL);
    if(state==SCANNING)fill_rect(10,77,300*scanned/RS_MAX_ID,3,GREEN);
    else if(state==READING&&count)fill_rect(10,77,300*read_index/count,3,GREEN);

    for(unsigned i=0;i<PAGE_SIZE&&page*PAGE_SIZE+i<count;i++){
        uint8_t id=ids[page*PAGE_SIZE+i];
        angle_state_t *a=&angles[id];
        int x=TILE_X+(i%4)*TILE_DX,y=TILE_Y+(i/4)*TILE_DY;
        fill_rect(x,y,TILE_W,TILE_H,id==selected?TEAL:PANEL);
        snprintf(s,sizeof(s),"ID %u%s",id,a->has_zero?" Z":"");
        label_center(x,y+6,TILE_W,s,1,WHITE);
        if(a->valid){
            angle_format(s,sizeof(s),angle_display(a));
            int scale=strlen(s)<=6?2:1;
            label_center(x,y+23,TILE_W,s,scale,GREEN);
        }else label_center(x,y+23,TILE_W,"--",2,MUTED);
    }
    if(count>PAGE_SIZE){
        // Page indicator is a navigation area, not a servo command.
        snprintf(s,sizeof(s),"PAGE %u/%u  NEXT >",page+1,pages());
        fill_rect(10,PAGE_Y,300,PAGE_H,PANEL);
        text_center(PAGE_Y+4,s,1,WHITE);
    }else if(!touch_ready())text_center(PAGE_Y+4,"TOUCH OFF - USE BOOT",1,MUTED);
    else text_center(PAGE_Y+4,"GOC: DO / Z: MOC 0",1,MUTED);
    draw_button(0,"SCAN ID",state==READY,state==SCANNING);
    draw_button(1,"DOC GOC",state==READY&&count>0,state==READING);
    draw_button(2,"SET 0",state==READY&&selected!=0,state==ZEROING);
    lcd_present();
}
static void start_scan(void){
    state=SCANNING;count=0;scanned=0;page=0;selected=0;status_error=false;
    // Keep session zero offsets, but invalidate old readings after a re-scan.
    for(unsigned id=1;id<=RS_MAX_ID;id++)angles[id].valid=false;
    ESP_LOGI(TAG,"Read-only scan ID 1-127");draw();
}
static void start_read(void){
    if(!count)return;
    state=READING;read_index=0;read_ok=0;status_error=false;
    for(unsigned i=0;i<count;i++)angles[ids[i]].valid=false;
    draw();
}
static void set_zero(void){
    if(!selected)return;
    state=ZEROING;status_error=false;draw();
    int16_t raw;
    angle_state_t *a=&angles[selected];
    if(servo_read_angle(selected,&raw)){
        // Match ESP8266 /api/zero: reference only, stored in controller RAM.
        // No servo write, torque change or movement is sent.
        angle_set_zero(a,raw);
        snprintf(status,sizeof(status),"ID %u: SET 0 OK - RAM",selected);
        ESP_LOGI(TAG,"ID %u zero offset = %d (0.1 deg)",selected,(int)raw);
    }else{
        a->valid=false;
        snprintf(status,sizeof(status),"ID %u: NO RESPONSE",selected);
        status_error=true;
    }
    state=READY;draw();
}
static void handle_touch(int x,int y){
    if(inside(x,y,BUTTON_X,BUTTON_Y,BUTTON_W,BUTTON_H)){start_scan();return;}
    if(inside(x,y,BUTTON_X+BUTTON_DX,BUTTON_Y,BUTTON_W,BUTTON_H)){start_read();return;}
    if(inside(x,y,BUTTON_X+2*BUTTON_DX,BUTTON_Y,BUTTON_W,BUTTON_H)){set_zero();return;}
    if(count>PAGE_SIZE&&inside(x,y,10,PAGE_Y,300,PAGE_H)){
        page=(page+1)%pages();selected=0;
        snprintf(status,sizeof(status),"SELECT ID");status_error=false;draw();return;
    }
    for(unsigned i=0;i<PAGE_SIZE&&page*PAGE_SIZE+i<count;i++){
        if(inside(x,y,TILE_X+(i%4)*TILE_DX,TILE_Y+(i/4)*TILE_DY,TILE_W,TILE_H)){
            selected=ids[page*PAGE_SIZE+i];
            snprintf(status,sizeof(status),"ID %u SELECTED",selected);status_error=false;
            draw();return;
        }
    }
}
void app_main(void){
    servo_init();board_init();draw();
    bool prev_touch=false,prev_boot=false;
    int64_t last_draw=0;
    while(1){
        imu_poll(esp_timer_get_time());
        int x=0,y=0;
        bool touched=touch_read(&x,&y),boot=gpio_get_level(0)==0;
        if(state==READY){
            if(touched&&!prev_touch)handle_touch(x,y);
            else if(boot&&!prev_boot)start_scan();
        }
        prev_touch=touched;prev_boot=boot;
        if(state==SCANNING){
            uint8_t id=scanned+1;
            bool found=servo_probe(id);
            if(found)ids[count++]=id;
            scanned=id;
            if(scanned==RS_MAX_ID){
                state=READY;
                // Auto-select only when exactly one servo is on the bus.
                if(count==1)selected=ids[0];
                snprintf(status,sizeof(status),"%s",count?"SCAN COMPLETE":"NO SERVO FOUND");
                status_error=count==0;
                ESP_LOGI(TAG,"Scan complete: %u unique responding IDs",count);
            }
            int64_t now=esp_timer_get_time();
            if(found||state==READY||now-last_draw>=220000){draw();last_draw=now;}
        }else if(state==READING){
            uint8_t id=ids[read_index++];
            int16_t raw;
            if(servo_read_angle(id,&raw)){angle_update(&angles[id],raw);read_ok++;}
            if(read_index==count){
                state=READY;
                snprintf(status,sizeof(status),"READ OK: %u/%u",read_ok,count);
                status_error=read_ok!=count;
            }
            draw();
        }else vTaskDelay(pdMS_TO_TICKS(20)+1);
        if(esp_timer_get_time()-last_imu_draw>=200000){
            draw_imu();lcd_present_rows(IMU_Y,IMU_H);
        }
    }
}
