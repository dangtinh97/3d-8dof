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
#define TILE_Y 82
#define TILE_W 72
#define TILE_H 34
#define TILE_DX 76
#define TILE_DY 36
#define BUTTON_X 10
#define BUTTON_Y 171
#define BUTTON_W 72
#define BUTTON_H 30
#define BUTTON_DX 76
#define MOVE_Y 205
#define MOVE_W BUTTON_W
#define MOVE_DX BUTTON_DX
#define PAGE_Y 154
#define PAGE_H 15
#define IMU_Y 18
#define IMU_H 32

#define MOVE_TIME_TICKS 100 // 10 ms per unit = 1 second
typedef enum {READY,SCANNING,READING,ZEROING,MOVING,RELEASING,EDIT_ID,CHECK_ID,SAVE_ID} state_t;
static state_t state=READY;
static uint8_t ids[RS_MAX_ID];
static angle_state_t angles[RS_MAX_ID+1];
static unsigned count,scanned,page,read_index,read_ok;
static uint8_t selected;
static char status[40]="PRESS SCAN ID";
static bool status_error;
static const char *TAG="SERVO_UI";
static int64_t last_imu_draw;
static bool scan_angles,motion_ok;
static unsigned scan_angle_index;
static int64_t next_angle_scan,release_at;
static int16_t motion_goal,motion_relative;
static uint8_t new_id,old_id,id_check_next;
static bool id_check_found,id_verify_pending,id_write_ok;
static char id_write_result[40];
static unsigned pages(void){return count?(count+PAGE_SIZE-1)/PAGE_SIZE:1;}
static bool inside(int x,int y,int left,int top,int w,int h){
    return x>=left&&y>=top&&x<left+w&&y<top+h;
}
static void label_center(int x,int y,int width,const char *s,int scale,uint16_t color){
    int w=(int)strlen(s)*6*scale-scale;
    text_draw(x+(width-w)/2,y,s,scale,color);
}
static void draw_button(int x,int y,int w,const char *label,int scale,bool enabled,bool active){
    fill_rect(x,y,w,BUTTON_H,active?TEAL:enabled?TEAL:PANEL);
    label_center(x,y+(BUTTON_H-7*scale)/2,w,label,scale,enabled||active?WHITE:MUTED);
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
        text_center(IMU_Y+5,"IMU - NO DATA",1,AMBER);
        text_center(IMU_Y+17,imu_status(),1,MUTED);
    }
    last_imu_draw=esp_timer_get_time();
}
static void draw_tile(unsigned i){
    char s[24];
    uint8_t id=ids[page*PAGE_SIZE+i];
    angle_state_t *a=&angles[id];
    int x=TILE_X+(i%4)*TILE_DX,y=TILE_Y+(i/4)*TILE_DY;
    fill_rect(x,y,TILE_W,TILE_H,id==selected?TEAL:PANEL);
    snprintf(s,sizeof(s),"ID %u%s",id,a->has_zero?" Z":"");
    label_center(x,y+3,TILE_W,s,1,WHITE);
    if(a->valid){
        angle_format(s,sizeof(s),angle_display(a));
        int scale=strlen(s)<=6?2:1;
        label_center(x,y+16,TILE_W,s,scale,GREEN);
    }else label_center(x,y+16,TILE_W,"--",2,MUTED);
}
static void draw_id_editor(void){
    char s[48];
    snprintf(s,sizeof(s),"ID HIEN TAI: %u",old_id);
    text_center(57,s,2,MUTED);
    snprintf(s,sizeof(s),"ID MOI: %u",new_id);
    text_center(79,s,3,WHITE);
    if(state==EDIT_ID){
        const char *labels[]={"-10","-1","+1","+10"};
        for(int i=0;i<4;i++)draw_button(BUTTON_X+i*BUTTON_DX,108,BUTTON_W,labels[i],2,true,false);
        text_center(147,"CHI CAM 1 SERVO KHONG TAI",1,AMBER);
        text_center(159,"GIU NGUON KHI LUU FLASH",1,AMBER);
        text_center(179,"NHAN LUU DE XAC NHAN DOI ID",1,MUTED);
        draw_button(10,202,146,"HUY",2,true,false);
        draw_button(164,202,146,"LUU FLASH",2,new_id!=old_id,false);
    }else if(state==CHECK_ID){
        snprintf(s,sizeof(s),"KIEM TRA BUS %u/127",id_check_next-1);
        text_center(120,s,2,WHITE);
        fill_rect(10,154,300,6,PANEL);
        fill_rect(10,154,300*(id_check_next-1)/RS_MAX_ID,6,GREEN);
        text_center(178,"CHI DOC - BOOT DE HUY",1,MUTED);
    }else{
        text_center(120,"LUU FLASH / REBOOT",2,WHITE);
        text_center(154,"KHONG NGAT NGUON",2,AMBER);
        text_center(182,"CHO KIEM TRA ID MOI",1,MUTED);
    }
}
static void draw(void){
    char s[48];
    fill_rect(0,0,LCD_W,LCD_H,BG);
    text_draw(10,6,"ROBOT 8DOF",1,WHITE);
    text_draw(173,6,"IMU / DEG",1,MUTED);
    draw_imu();
    if(state==EDIT_ID||state==CHECK_ID||state==SAVE_ID){
        draw_id_editor();lcd_present();return;
    }
    snprintf(s,sizeof(s),"FOUND: %u",count);
    text_draw(10,55,s,1,GREEN);
    if(selected){
        snprintf(s,sizeof(s),"SEL: %u",selected);
        text_draw(212,55,s,1,WHITE);
    }else text_draw(212,55,"SEL: -",1,MUTED);
    if(state==SCANNING)snprintf(s,sizeof(s),"SCANNING %u/127",scanned);
    else if(state==READING)snprintf(s,sizeof(s),"READING %u/%u",read_index,count);
    else if(state==ZEROING)snprintf(s,sizeof(s),"SETTING ZERO: ID %u",selected);
    else if(state==MOVING)snprintf(s,sizeof(s),"ID %u MOVING: %+d DEG",selected,motion_relative/10);
    else snprintf(s,sizeof(s),"%s",status);
    text_center(68,s,1,status_error?AMBER:MUTED);
    fill_rect(10,77,300,3,PANEL);
    if(state==SCANNING)fill_rect(10,77,300*scanned/RS_MAX_ID,3,GREEN);
    else if(state==READING&&count)fill_rect(10,77,300*read_index/count,3,GREEN);

    for(unsigned i=0;i<PAGE_SIZE&&page*PAGE_SIZE+i<count;i++)draw_tile(i);
    if(count>PAGE_SIZE){
        // Page indicator is a navigation area, not a servo command.
        snprintf(s,sizeof(s),"PAGE %u/%u  NEXT >",page+1,pages());
        fill_rect(10,PAGE_Y,300,PAGE_H,PANEL);
        text_center(PAGE_Y+4,s,1,WHITE);
    }else if(!touch_ready())text_center(PAGE_Y+4,"TOUCH OFF - USE BOOT",1,MUTED);
    else if(state==MOVING||state==RELEASING)text_center(PAGE_Y+4,"BOOT: STOP / RELEASE",1,AMBER);
    else text_center(PAGE_Y+4,scan_angles?"LIVE ANGLES / Z: MOC 0":"CHON ID / SET 0 TRUOC KHI QUAY",1,MUTED);
    draw_button(BUTTON_X,BUTTON_Y,BUTTON_W,"SCAN ID",1,state==READY,state==SCANNING);
    draw_button(BUTTON_X+BUTTON_DX,BUTTON_Y,BUTTON_W,"DOC GOC",1,state==READY&&count>0,state==READING);
    draw_button(BUTTON_X+2*BUTTON_DX,BUTTON_Y,BUTTON_W,scan_angles?"STOP GOC":"SCAN GOC",1,state==READY&&count>0,scan_angles);
    draw_button(BUTTON_X+3*BUTTON_DX,BUTTON_Y,BUTTON_W,"SET 0",1,state==READY&&selected!=0,state==ZEROING);
    bool can_move=state==READY&&selected&&angles[selected].has_zero;
    draw_button(BUTTON_X,MOVE_Y,MOVE_W,"0",2,can_move,state==MOVING&&motion_relative==0);
    draw_button(BUTTON_X+MOVE_DX,MOVE_Y,MOVE_W,"+30",2,can_move,state==MOVING&&motion_relative==300);
    draw_button(BUTTON_X+2*MOVE_DX,MOVE_Y,MOVE_W,"-30",2,can_move,state==MOVING&&motion_relative==-300);
    draw_button(BUTTON_X+3*MOVE_DX,MOVE_Y,MOVE_W,"SET ID",1,state==READY&&count==1&&selected!=0,false);
    lcd_present();
}
static void start_scan(void){
    state=SCANNING;count=0;scanned=0;page=0;selected=0;status_error=false;
    scan_angles=false;scan_angle_index=0;
    id_verify_pending=false;
    // Keep session zero offsets, but invalidate old readings after a re-scan.
    for(unsigned id=1;id<=RS_MAX_ID;id++)angles[id].valid=false;
    ESP_LOGI(TAG,"Read-only scan ID 1-127");draw();
}
static void edit_id(void){
    if(count!=1||!selected){
        snprintf(status,sizeof(status),"CHI CAM 1 SERVO / SCAN ID");status_error=true;draw();return;
    }
    scan_angles=false;old_id=selected;new_id=old_id<RS_MAX_ID?old_id+1:1;
    state=EDIT_ID;draw();
}
static void cancel_id(void){
    state=READY;snprintf(status,sizeof(status),"SET ID CANCELLED");status_error=false;draw();
}
static void handle_id_touch(int x,int y){
    const int changes[]={-10,-1,1,10};
    for(int i=0;i<4;i++){
        if(inside(x,y,BUTTON_X+i*BUTTON_DX,108,BUTTON_W,BUTTON_H)){
            int v=(int)new_id+changes[i];
            new_id=(uint8_t)(v<1?1:v>RS_MAX_ID?RS_MAX_ID:v);draw();return;
        }
    }
    if(inside(x,y,10,202,146,BUTTON_H)){cancel_id();return;}
    if(inside(x,y,164,202,146,BUTTON_H)&&new_id!=old_id){
        // Save is an explicit confirmation that only one physical servo is connected.
        // A fresh read-only full scan checks for other responding IDs before any writes.
        id_check_next=1;id_check_found=false;state=CHECK_ID;draw();
    }
}
static void service_id_check(bool stop,int64_t *last_draw){
    if(stop){cancel_id();return;}
    uint8_t id=id_check_next;
    if(servo_probe(id)){
        if(id!=old_id){
            count=0;selected=0;state=READY;status_error=true;
            snprintf(status,sizeof(status),"EXTRA ID %u - SCAN AGAIN",id);draw();return;
        }
        id_check_found=true;
    }
    if(id<RS_MAX_ID){
        id_check_next++;
        int64_t now=esp_timer_get_time();
        if(now-*last_draw>=220000){draw();*last_draw=now;}
        return;
    }
    if(!id_check_found){
        count=0;selected=0;state=READY;status_error=true;
        snprintf(status,sizeof(status),"OLD ID LOST - SCAN AGAIN");draw();return;
    }
    state=SAVE_ID;draw();
    const char *reason=servo_change_id(old_id,new_id);
    id_write_ok=reason==NULL;
    if(reason)snprintf(id_write_result,sizeof(id_write_result),"%s",reason);
    else snprintf(id_write_result,sizeof(id_write_result),"ID %u TO %u SAVED",old_id,new_id);
    // IDs are being reassigned, so do not reuse angle-zero references keyed to either ID.
    memset(&angles[old_id],0,sizeof(angles[old_id]));
    memset(&angles[new_id],0,sizeof(angles[new_id]));
    start_scan();id_verify_pending=true;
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
static void toggle_scan_angles(void){
    if(!count)return;
    scan_angles=!scan_angles;scan_angle_index=0;next_angle_scan=0;
    snprintf(status,sizeof(status),"%s",scan_angles?"SCAN GOC ON":"SCAN GOC OFF");
    status_error=false;draw();
}
static void service_angle_scan(int64_t now){
    if(!scan_angles||!count||now<next_angle_scan)return;
    unsigned index=scan_angle_index;
    scan_angle_index=(scan_angle_index+1)%count;
    uint8_t id=ids[index];int16_t raw;
    if(servo_read_angle(id,&raw))angle_update(&angles[id],raw);
    else angles[id].valid=false;
    if(index/PAGE_SIZE==page){
        unsigned i=index%PAGE_SIZE;draw_tile(i);
        lcd_present_rows(TILE_Y+(i/4)*TILE_DY,TILE_H);
    }
    next_angle_scan=esp_timer_get_time()+80000;
}
static void start_move(int16_t relative){
    if(!selected){snprintf(status,sizeof(status),"SELECT ID FIRST");status_error=true;draw();return;}
    angle_state_t *a=&angles[selected];
    if(!angle_goal(a,relative,&motion_goal)){
        snprintf(status,sizeof(status),"%s",a->has_zero?"INVALID ANGLE":"SET 0 FIRST");status_error=true;draw();return;
    }
    int16_t current=0;
    const char *reason=servo_check_move(selected,motion_goal,&current);
    if(reason){snprintf(status,sizeof(status),"ID %u: %s",selected,reason);status_error=true;draw();return;}
    angle_update(a,current);
    motion_relative=relative;state=MOVING;status_error=false;motion_ok=false;
    draw();
    // Explicit button press only. Both failure paths still schedule a verified torque OFF.
    if(servo_set_torque(selected,true)&&servo_set_goal(selected,motion_goal,MOVE_TIME_TICKS)){
        motion_ok=true;
        release_at=esp_timer_get_time()+MOVE_TIME_TICKS*10000LL+100000;
        ESP_LOGI(TAG,"ID %u move: relative %d, raw %d (tenths)",selected,relative,motion_goal);
    }else{
        release_at=esp_timer_get_time();status_error=true;
        snprintf(status,sizeof(status),"MOVE FAILED - RELEASING");state=RELEASING;draw();
    }
}
static void service_motion(int64_t now,bool stop){
    if(stop&&state==MOVING){motion_ok=false;release_at=now;status_error=true;}
    if(now<release_at)return;
    state=RELEASING;
    if(!servo_set_torque(selected,false)){
        snprintf(status,sizeof(status),"ID %u: RELEASE FAILED - CUT POWER",selected);
        status_error=true;motion_ok=false;release_at=esp_timer_get_time()+250000;draw();return;
    }
    int16_t raw;
    bool read=servo_read_angle(selected,&raw);
    if(read)angle_update(&angles[selected],raw);else angles[selected].valid=false;
    if(!motion_ok)snprintf(status,sizeof(status),"ID %u: STOPPED / OFF",selected);
    else if(!read)snprintf(status,sizeof(status),"ID %u: OFF / NO ANGLE",selected);
    else if((int32_t)raw-motion_goal>30||(int32_t)raw-motion_goal<-30)
        snprintf(status,sizeof(status),"ID %u: TARGET DIFF / OFF",selected);
    else snprintf(status,sizeof(status),"ID %u: MOVE DONE / OFF",selected);
    status_error=!motion_ok||!read||(read&&((int32_t)raw-motion_goal>30||(int32_t)raw-motion_goal<-30));
    state=READY;draw();
}
static void handle_touch(int x,int y){
    if(inside(x,y,BUTTON_X,BUTTON_Y,BUTTON_W,BUTTON_H)){start_scan();return;}
    if(inside(x,y,BUTTON_X+BUTTON_DX,BUTTON_Y,BUTTON_W,BUTTON_H)){start_read();return;}
    if(inside(x,y,BUTTON_X+2*BUTTON_DX,BUTTON_Y,BUTTON_W,BUTTON_H)){toggle_scan_angles();return;}
    if(inside(x,y,BUTTON_X+3*BUTTON_DX,BUTTON_Y,BUTTON_W,BUTTON_H)){set_zero();return;}
    if(inside(x,y,BUTTON_X,MOVE_Y,MOVE_W,BUTTON_H)){start_move(0);return;}
    if(inside(x,y,BUTTON_X+MOVE_DX,MOVE_Y,MOVE_W,BUTTON_H)){start_move(300);return;}
    if(inside(x,y,BUTTON_X+2*MOVE_DX,MOVE_Y,MOVE_W,BUTTON_H)){start_move(-300);return;}
    if(inside(x,y,BUTTON_X+3*MOVE_DX,MOVE_Y,MOVE_W,BUTTON_H)){edit_id();return;}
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
        bool stop_motion=boot&&!prev_boot;
        if(state==READY){
            if(touched&&!prev_touch)handle_touch(x,y);
            else if(boot&&!prev_boot)start_scan();
        }else if(state==EDIT_ID){
            if(touched&&!prev_touch)handle_id_touch(x,y);
            else if(stop_motion)cancel_id();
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
                if(id_verify_pending){
                    if(id_write_ok&&count==1&&ids[0]==new_id){
                        snprintf(status,sizeof(status),"%s",id_write_result);status_error=false;
                    }else{
                        snprintf(status,sizeof(status),"%s",id_write_ok?"ID VERIFY FAILED":id_write_result);status_error=true;
                    }
                    id_verify_pending=false;
                }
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
        }else if(state==CHECK_ID){
            service_id_check(stop_motion,&last_draw);
        }else if(state==MOVING||state==RELEASING){
            service_motion(esp_timer_get_time(),stop_motion);
            vTaskDelay(pdMS_TO_TICKS(10)+1);
        }else{
            service_angle_scan(esp_timer_get_time());
            vTaskDelay(pdMS_TO_TICKS(20)+1);
        }
        if(esp_timer_get_time()-last_imu_draw>=200000){
            draw_imu();lcd_present_rows(IMU_Y,IMU_H);
        }
    }
}
