#include "board.h"
#include "servo.h"
#include "protocol.h"
#include "angle.h"
#include "imu.h"
#include "calibration.h"
#include "policy_model.h"
#include "robot_map.h"
#include "telemetry.h"
#include "lan_web.h"
#include "walk_guard.h"
#include <stdlib.h>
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
#define WALK_HOME_STEP_TENTHS 600
#define WALK_HOME_TIMEOUT_US 30000000LL
typedef enum {READY,SCANNING,READING,ZEROING,MOVING,RELEASING,EDIT_ID,CHECK_ID,SAVE_ID,AI_MENU,AI_TEST,AI_SETUP,AI_HOME,AI_WALK,AI_JOG,AI_RELEASE} state_t;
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
static bool startup_read_pending;
static char id_write_result[40];
static policy_state_t ai_policy;
static float ai_target[8],ai_prev_q[8];
static int64_t ai_last_sample,ai_next_sample,ai_last_draw,ai_last_log;
static unsigned ai_frames;
static float ai_period_ms;
static bool ai_valid;
static char ai_status[48]="CAL 8 ZERO / TEST AI";
static int8_t walk_sign[8]; // Loaded from user-confirmed defaults or NVS. 0 = unconfirmed.
static walk_imu_frame_t walk_frame;
static char walk_setup_msg[48]="LEVEL BODY / TAP IMU LEVEL";
static bool walk_floor,walk_return_setup,jog_returning,remote_motion;
static char web_feedback[64];
static int64_t web_status_at,idle_sample_at;
static unsigned idle_frames;
static float idle_previous[8];
static int64_t jog_deadline;
static unsigned walk_select;
static uint8_t walk_torque_mask;
static walk_joint_guard_t walk_guard[8];
static int64_t walk_started,walk_release_retry;
static int64_t home_started,home_next_sample;
static int16_t home_target[8],home_last_angle[8];
static uint8_t home_stalled[8];
static bool walk_axes_confirmed(void){
    for(int i=0;i<8;i++)if(!walk_sign[i])return false;
    return walk_frame.front_valid;
}
static int sign_for(int i){return walk_sign[i]==-1?-1:1;}
static void choose_walk_sign(unsigned i,int8_t sign){
    if(i>=8||(sign!=1&&sign!=-1))return;
    if(walk_sign[i]==sign){snprintf(web_feedback,sizeof(web_feedback),"ID %u SIGN ALREADY SET",robot_joint_ids[i]);return;}
    walk_sign[i]=sign;idle_frames=0;idle_sample_at=0;
    bool saved=calibration_save_signs(walk_sign);
    snprintf(web_feedback,sizeof(web_feedback),"ID %u SIGN %s",robot_joint_ids[i],saved?"SAVED":"RAM ONLY / NVS ERROR");
    ESP_LOGI(TAG,"ID %u sign %d (%s)",robot_joint_ids[i],sign,saved?"NVS":"RAM");
}
static const char *const positive_motion[8]={"CCW FROM TOP","FOOT DOWN","CCW FROM TOP","FOOT UP","CCW FROM TOP","FOOT UP","CCW FROM TOP","FOOT DOWN"};
static bool robot_ids_ready(void){
    if(count!=8)return false;
    for(unsigned i=1;i<=8;i++)if(ids[i-1]!=i)return false;
    return true;
}
static unsigned robot_zero_count(void){
    unsigned n=0;for(unsigned i=0;i<8;i++)if(angles[robot_joint_ids[i]].has_zero)n++;return n;
}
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
    float body_g[3],body_gyro[3];
    bool body_ok=walk_frame.level_valid&&imu_state(body_g,body_gyro,esp_timer_get_time())&&walk_frame_transform(&walk_frame,body_g,body_gyro);
    bool angle_ok=body_ok;
    if(body_ok){roll=atan2f(body_g[1],body_g[2])*57.2957795f;pitch=atan2f(-body_g[0],sqrtf(body_g[1]*body_g[1]+body_g[2]*body_g[2]))*57.2957795f;}
    else if(!walk_frame.level_valid)angle_ok=imu_angles(&roll,&pitch);
    if(angle_ok){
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
static void draw_ai(void){
    char s[48],a[16],b[16],ip[16];
    snprintf(s,sizeof(s),"%s / ZERO %u/8",state==AI_HOME?"RETURN TO ZERO":state==AI_WALK?"AI WALK":state==AI_JOG?"JOG +5 DEG":state==AI_RELEASE?"TORQUE OFF":"AI READ ONLY",robot_zero_count());
    text_center(55,s,1,GREEN);
    const bool lan_ready=telemetry_get_ip(ip,sizeof(ip));
    snprintf(s,sizeof(s),"%s / %s / MQTT %s",policy_cad_matches_draft()?"CAD MATCH":"CAD OLD",lan_ready?"LAN ON":"LAN WAIT",telemetry_mqtt_connected()?"ON":"OFF");
    text_center(66,s,1,AMBER);
    for(unsigned i=0;i<8;i++){
        unsigned id=robot_joint_ids[i];angle_state_t *angle=&angles[id];
        int x=10+(i%2)*152,y=78+(i/2)*28;
        fill_rect(x,y,148,26,PANEL);
        snprintf(s,sizeof(s),"%s ID %u",robot_joint_labels[i],id);
        text_draw(x+5,y+3,s,1,WHITE);
        if(angle->valid)angle_format(a,sizeof(a),angle_display(angle));else snprintf(a,sizeof(a),"--");
        if(ai_valid)angle_format(b,sizeof(b),(int32_t)lroundf(ai_target[i]*572.957795f));else snprintf(b,sizeof(b),"--");
        snprintf(s,sizeof(s),"%s > %s",a,b);text_draw(x+5,y+15,s,1,GREEN);
    }
    if(state==AI_WALK||state==AI_TEST){
        snprintf(s,sizeof(s),"%u FRAMES / %.0F MS / %s",ai_frames,ai_period_ms,state==AI_WALK?"MOVE":"NO MOVE");
        text_center(192,s,1,MUTED);
    }else text_center(192,ai_status,1,MUTED);
    if(state==AI_HOME||state==AI_WALK||state==AI_TEST||state==AI_JOG||state==AI_RELEASE){
        draw_button(10,205,300,state==AI_RELEASE?"TORQUE OFF - CHECK":"STOP AI",2,state!=AI_RELEASE,true);
    }else{
        draw_button(10,205,72,"BACK",1,true,false);
        draw_button(86,205,72,"CAL 8 ZERO",1,robot_ids_ready(),false);
        draw_button(162,205,72,"TEST AI",1,robot_ids_ready()&&robot_zero_count()==8,false);
        draw_button(238,205,72,"AI WALK",1,robot_ids_ready()&&robot_zero_count()==8,false);
    }
}
static void draw_walk_setup(void){
    char s[48];
    text_center(55,"AI WALK SETUP / SUPPORT BODY",1,AMBER);
    text_center(68,walk_setup_msg,1,WHITE);
    for(int i=0;i<8;i++){
        int x=TILE_X+(i%4)*TILE_DX,y=TILE_Y+(i/4)*TILE_DY;
        fill_rect(x,y,TILE_W,TILE_H,walk_select==(unsigned)i?TEAL:PANEL);
        snprintf(s,sizeof(s),"ID %u  %s",robot_joint_ids[i],walk_sign[i]>0?"+":walk_sign[i]<0?"-":"?");
        label_center(x,y+4,TILE_W,s,1,WHITE);
        label_center(x,y+18,TILE_W,robot_joint_labels[i],1,MUTED);
    }
    snprintf(s,sizeof(s),"ID %u POSITIVE: %s",robot_joint_ids[walk_select],positive_motion[walk_select]);
    text_center(154,s,1,GREEN);
    draw_button(10,171,72,"BACK",1,true,false);
    draw_button(86,171,72,"JOG +5",1,walk_frame.level_valid,false);
    draw_button(162,171,72,"SIGN +",1,true,false);
    draw_button(238,171,72,"SIGN -",1,true,false);
    draw_button(10,205,98,walk_frame.front_valid?"IMU RECAL":walk_frame.level_valid?"IMU FRONT":"IMU LEVEL",1,true,walk_frame.front_valid);
    draw_button(111,205,98,"LIFT TEST",1,walk_frame.level_valid,false);
    draw_button(212,205,98,"FLOOR TEST",1,walk_axes_confirmed(),false);
}
static void draw_header(void){
    char ip[16],label[24];fill_rect(0,0,LCD_W,IMU_Y,BG);
    text_draw(10,6,lan_web_pending()?"WEB? TAP IP":lan_web_armed()?"WEB ACTIVE":"ROBOT 8DOF",1,WHITE);
    if(telemetry_get_ip(ip,sizeof(ip))){snprintf(label,sizeof(label),"IP %s",ip);text_draw(170,6,label,1,GREEN);}
    else text_draw(173,6,"NO IP / IMU",1,MUTED);
}
static void draw(void){
    char s[48];
    fill_rect(0,0,LCD_W,LCD_H,BG);
    draw_header();
    draw_imu();
    if(state==AI_SETUP){draw_walk_setup();lcd_present();return;}
    if(state==AI_MENU||state==AI_TEST||state==AI_SETUP||state==AI_HOME||state==AI_WALK||state==AI_JOG||state==AI_RELEASE){draw_ai();lcd_present();return;}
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
    else if(state==READY&&robot_ids_ready()){
        fill_rect(10,PAGE_Y,300,PAGE_H,TEAL);text_center(PAGE_Y+4,"AI MODE >",1,WHITE);
    }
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
    idle_frames=0;idle_sample_at=0;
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
    // ID reassignment invalidates any associated physical direction profile.
    bool signs_changed=false;
    for(int i=0;i<8;i++)if(robot_joint_ids[i]==old_id||robot_joint_ids[i]==new_id){walk_sign[i]=0;signs_changed=true;}
    if(signs_changed)calibration_save_signs(walk_sign);
    (void)calibration_save(angles);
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
        // Reference only, stored in the ESP32's NVS; no servo Flash write.
        // No servo write, torque change or movement is sent.
        angle_set_zero(a,raw);
        bool saved=calibration_save(angles);
        snprintf(status,sizeof(status),"ID %u: SET 0 %s",selected,saved?"SAVED":"RAM ONLY");
        status_error=!saved;
        ESP_LOGI(TAG,"ID %u zero offset = %d (0.1 deg)",selected,(int)raw);
    }else{
        a->valid=false;
        snprintf(status,sizeof(status),"ID %u: NO RESPONSE",selected);
        status_error=true;
    }
    state=READY;draw();
}
static void stop_ai(const char *reason){
    remote_motion=false;
    if(walk_torque_mask){
        // Send OFF to all armed joints immediately, then verify in the release state.
        for(int i=0;i<8;i++)if(walk_torque_mask&(1u<<i))servo_torque_off_now(robot_joint_ids[i]);
        state=AI_RELEASE;walk_release_retry=0;
        ESP_LOGW(TAG,"AI WALK STOP: %s",reason);
        char event[180];snprintf(event,sizeof(event),"{\"event\":\"walk_stop\",\"t_us\":%lld,\"reason\":\"%s\"}",(long long)esp_timer_get_time(),reason);
        telemetry_send(event);
    }else state=AI_MENU;
    snprintf(ai_status,sizeof(ai_status),"%s",reason);draw();
}
static void service_release(int64_t now){
    if(now<walk_release_retry)return;
    for(int i=0;i<8;i++)if(walk_torque_mask&(1u<<i)){
        if(servo_set_torque(robot_joint_ids[i],false))walk_torque_mask&=~(1u<<i);
    }
    if(!walk_torque_mask){state=walk_return_setup?AI_SETUP:AI_MENU;walk_return_setup=false;draw();return;}
    walk_return_setup=false;snprintf(ai_status,sizeof(ai_status),"OFF FAIL - CUT SERVO POWER");draw();
    walk_release_retry=esp_timer_get_time()+200000;
}

static void calibrate_all(void){
    if(!robot_ids_ready())return;
    idle_frames=0;idle_sample_at=0;
    // Servo-neutral calibration does not change the fixed sensor mounting frame.
    int16_t raw[8];
    // All-or-nothing sample; don't overwrite any zero if one ID is missing.
    for(unsigned i=0;i<8;i++)if(!servo_read_angle(robot_joint_ids[i],&raw[i])){
        snprintf(ai_status,sizeof(ai_status),"ID %u NO RESPONSE - NO SAVE",robot_joint_ids[i]);draw();return;
    }
    for(unsigned i=0;i<8;i++){
        unsigned id=robot_joint_ids[i];angle_set_zero(&angles[id],raw[i]);
        ESP_LOGI(TAG,"CAL ID %u: zero %d",id,(int)raw[i]);
    }
    bool saved=calibration_save(angles);
    ai_valid=false;snprintf(ai_status,sizeof(ai_status),"%s",saved?"8 ZERO SAVED TO ESP32":"8 ZERO RAM ONLY - NVS ERROR");draw();
}
static void start_ai(void){
    if(!robot_ids_ready()||robot_zero_count()!=8){
        snprintf(ai_status,sizeof(ai_status),"SCAN 8 IDS / CAL 8 ZERO FIRST");draw();return;
    }
    float g[3],gyro[3];
    if(!imu_state(g,gyro,esp_timer_get_time())){
        snprintf(ai_status,sizeof(ai_status),"IMU NOT READY");draw();return;
    }
    policy_reset(&ai_policy);ai_frames=0;ai_valid=false;ai_period_ms=0;
    ai_last_sample=ai_next_sample=ai_last_draw=ai_last_log=0;
    state=AI_TEST;draw();
}
static bool walk_safe_imu(void){
    float g[3],gyro[3];imu_poll(esp_timer_get_time());
    return imu_state(g,gyro,esp_timer_get_time())&&walk_frame_transform(&walk_frame,g,gyro)&&walk_guard_imu(g,gyro);
}
static bool walk_stop_pressed(void){return gpio_get_level(0)==0||lan_web_stop_pending()||(remote_motion&&!lan_web_motion_ok());}
static void start_walk(bool floor){
    if(!robot_ids_ready()||robot_zero_count()!=8||walk_torque_mask||
       (floor&&!walk_axes_confirmed()))return;
    if(!walk_frame.level_valid){snprintf(walk_setup_msg,sizeof(walk_setup_msg),"LEVEL BODY / TAP IMU LEVEL");draw();return;}
    state=AI_MENU;walk_return_setup=false;walk_floor=floor;ai_valid=false;
    snprintf(ai_status,sizeof(ai_status),"READ / RETURN TO SAVED ZERO");draw();
    if(!walk_safe_imu()){stop_ai("IMU TILT / RETURN TO LEVEL");return;}
    // Read every joint and validate its saved zero against servo limits before
    // enabling torque. The stored zero is never recalculated here.
    int16_t actual[8];
    for(int i=0;i<8;i++){
        unsigned id=robot_joint_ids[i];int32_t zero=angles[id].zero;
        if(walk_stop_pressed()||!walk_safe_imu()){stop_ai("ARM CANCELLED / IMU");return;}
        if(zero-WALK_MAX_TENTHS<INT16_MIN||zero+WALK_MAX_TENTHS>INT16_MAX){stop_ai("ZERO RANGE ERROR");return;}
        const char *error=servo_check_pose(id,(int16_t)(zero+WALK_MAX_TENTHS),&actual[i]);
        if(!error)error=servo_check_pose(id,(int16_t)(zero-WALK_MAX_TENTHS),&actual[i]);
        if(error){char msg[48];snprintf(msg,sizeof(msg),"ID %u: %s",id,error);stop_ai(msg);return;}
        home_target[i]=actual[i];
        home_last_angle[i]=actual[i];
        home_stalled[i]=0;
    }
    // Preload current positions with torque OFF, then arm all joints together.
    for(int i=0;i<8;i++){
        if(walk_stop_pressed()||!walk_safe_imu()||!servo_set_goal(robot_joint_ids[i],actual[i],20)){
            stop_ai("PRELOAD FAILED / CANCELLED");return;
        }
    }
    for(int i=0;i<8;i++){
        if(walk_stop_pressed()||!walk_safe_imu()){stop_ai("ARM CANCELLED / IMU");return;}
        walk_torque_mask|=1u<<i; // even if enable verification fails, attempt release
        if(!servo_set_torque(robot_joint_ids[i],true)){stop_ai("TORQUE ENABLE FAILED");return;}
    }
    for(int i=0;i<8;i++){
        int32_t delta=(int32_t)angles[robot_joint_ids[i]].zero-home_target[i];
        if(delta>WALK_HOME_STEP_TENTHS)delta=WALK_HOME_STEP_TENTHS;
        if(delta<-WALK_HOME_STEP_TENTHS)delta=-WALK_HOME_STEP_TENTHS;
        home_target[i]=(int16_t)(home_target[i]+delta);
        if(!servo_set_goal(robot_joint_ids[i],home_target[i],MOVE_TIME_TICKS)){
            stop_ai("HOME GOAL FAILED");return;
        }
    }
    home_started=esp_timer_get_time();home_next_sample=home_started+WALK_INTERVAL_US;
    state=AI_HOME;snprintf(ai_status,sizeof(ai_status),"RETURNING TO SAVED ZERO");draw();
}
static void service_home(int64_t now){
    if(now<home_next_sample)return;
    if(walk_stop_pressed()||!walk_safe_imu()){stop_ai("HOME STOP / IMU");return;}
    if(now-home_started>WALK_HOME_TIMEOUT_US){stop_ai("HOME TIMEOUT - CHECK SERVO");return;}
    bool complete=true;
    for(int i=0;i<8;i++){
        unsigned id=robot_joint_ids[i];int16_t raw;
        if(walk_stop_pressed()||!servo_read_angle_checked(id,&raw)){
            char msg[48];snprintf(msg,sizeof(msg),"ID %u HOME NO RESPONSE",id);stop_ai(msg);return;
        }
        angle_update(&angles[id],raw);
        int32_t error=(int32_t)home_target[i]-raw;
        if(abs(error)>20){
            complete=false;
            if(abs((int32_t)raw-home_last_angle[i])<=2)home_stalled[i]++;else home_stalled[i]=0;
            home_last_angle[i]=raw;
            if(home_stalled[i]>=4){char msg[48];snprintf(msg,sizeof(msg),"ID %u HOME STALLED",id);stop_ai(msg);return;}
            continue;
        }
        home_stalled[i]=0;home_last_angle[i]=raw;
        int32_t zero=angles[id].zero;
        if(home_target[i]!=(int16_t)zero){
            int32_t delta=zero-raw;
            if(delta>WALK_HOME_STEP_TENTHS)delta=WALK_HOME_STEP_TENTHS;
            if(delta<-WALK_HOME_STEP_TENTHS)delta=-WALK_HOME_STEP_TENTHS;
            home_target[i]=(int16_t)(raw+delta);
            if(!servo_set_goal(id,home_target[i],MOVE_TIME_TICKS)){char msg[48];snprintf(msg,sizeof(msg),"ID %u HOME GOAL FAILED",id);stop_ai(msg);return;}
            complete=false;
        }else if(abs((int32_t)raw-zero)>20)complete=false;
    }
    if(complete){
        for(int i=0;i<8;i++)walk_guard_reset(&walk_guard[i],(int16_t)(angle_display(&angles[robot_joint_ids[i]])));
        policy_reset(&ai_policy);ai_frames=0;ai_period_ms=0;
        ai_last_sample=ai_next_sample=ai_last_draw=ai_last_log=0;
        walk_started=esp_timer_get_time();state=AI_WALK;
        snprintf(ai_status,sizeof(ai_status),"SAVED ZERO REACHED / WALK");draw();return;
    }
    home_next_sample=now+WALK_INTERVAL_US;
    snprintf(ai_status,sizeof(ai_status),"MOVING TO SAVED ZERO");draw();
}
// Positive raw-angle pulse, suspended body only, for observing physical axes.
static void start_jog(void){
    unsigned i=walk_select,id=robot_joint_ids[i];int32_t zero=angles[id].zero;int16_t actual;
    if(!walk_frame.level_valid){snprintf(walk_setup_msg,sizeof(walk_setup_msg),"LEVEL BODY / TAP IMU LEVEL");draw();return;}
    state=AI_MENU;walk_return_setup=false;ai_valid=false;
    if(!robot_ids_ready()||robot_zero_count()!=8||!walk_safe_imu()||zero+50>INT16_MAX){stop_ai("JOG PRECHECK FAILED");return;}
    const char *error=servo_check_move(id,(int16_t)(zero+50),&actual);
    if(!error)error=servo_check_move(id,(int16_t)zero,&actual);
    if(error||abs((int32_t)actual-zero)>WALK_START_TENTHS||walk_stop_pressed()){
        stop_ai(error?error:"JOG: NOT NEAR ZERO / STOP");return;
    }
    if(!servo_set_goal(id,actual,20)||walk_stop_pressed()){stop_ai("JOG PRELOAD FAIL");return;}
    walk_torque_mask|=1u<<i;
    if(!servo_set_torque(id,true)||walk_stop_pressed()||!servo_set_goal(id,(int16_t)(zero+50),40)){
        stop_ai("JOG GOAL / TORQUE FAILED");return;
    }
    walk_guard_reset(&walk_guard[i],(int16_t)(actual-zero));
    walk_guard[i].target=50;jog_returning=false;jog_deadline=esp_timer_get_time()+900000;
    ai_next_sample=0;state=AI_JOG;
    snprintf(ai_status,sizeof(ai_status),"ID %u RAW +5 - OBSERVE",id);draw();
}
static void service_jog(int64_t now){
    if(now<ai_next_sample)return;
    if(walk_stop_pressed()||!walk_safe_imu()){stop_ai("JOG STOP / IMU");return;}
    unsigned i=walk_select,id=robot_joint_ids[i];int16_t raw;
    if(!servo_read_angle_checked(id,&raw)){stop_ai("JOG SERVO FAULT");return;}
    angle_update(&angles[id],raw);
    int32_t relative=angle_display(&angles[id]);
    if(abs(relative)>100){stop_ai("JOG ANGLE LIMIT");return;}
    if(now>=jog_deadline){
        if(abs(relative-walk_guard[i].target)>20){stop_ai("JOG JAM / TRACKING ERROR");return;}
        if(!jog_returning){
            if(!servo_set_goal(id,angles[id].zero,40)){stop_ai("JOG RETURN FAILED");return;}
            walk_guard[i].target=0;jog_returning=true;jog_deadline=esp_timer_get_time()+700000;
        }else{walk_return_setup=true;stop_ai("JOG DONE / CHOOSE SIGN");return;}
    }
    ai_next_sample=esp_timer_get_time()+80000;
}
static void publish_ai(int64_t now,const float g[3],const float gyro[3],const float q[8],const float qd[8],bool idle,unsigned frame,float period){
    char json[1100];
    int n=snprintf(json,sizeof(json),"{\"t_us\":%lld,\"frame\":%u,\"period_ms\":%.2f,\"cad_match\":%s,\"read_only\":%s,\"mode\":\"%s\",\"action_applied\":%s,\"target_valid\":%s,\"axes_confirmed\":%s,\"imu_level_calibrated\":%s,\"imu_front_calibrated\":%s,\"ids\":[7,6,5,2,4,1,8,3],\"gravity\":[%.4f,%.4f,%.4f],\"gyro_rad_s\":[%.4f,%.4f,%.4f],\"q_rad\":[",(long long)now,frame,period,policy_cad_matches_draft()?"true":"false",state==AI_WALK?"false":"true",idle?"idle":state==AI_WALK?(walk_floor?"walk_floor":"walk_lift"):"test",state==AI_WALK?"true":"false",idle?"false":"true",walk_axes_confirmed()?"true":"false",walk_frame.level_valid?"true":"false",walk_frame.front_valid?"true":"false",g[0],g[1],g[2],gyro[0],gyro[1],gyro[2]);
    for(int i=0;i<8&&n>0&&n<(int)sizeof(json);i++)n+=snprintf(json+n,sizeof(json)-n,"%s%.4f",i?",":"",q[i]);
    if(n>0&&n<(int)sizeof(json))n+=snprintf(json+n,sizeof(json)-n,"],\"qd_rad_s\":[");
    for(int i=0;i<8&&n>0&&n<(int)sizeof(json);i++)n+=snprintf(json+n,sizeof(json)-n,"%s%.4f",i?",":"",qd[i]);
    if(n>0&&n<(int)sizeof(json))n+=snprintf(json+n,sizeof(json)-n,"],\"target_rad\":[");
    for(int i=0;i<8&&n>0&&n<(int)sizeof(json);i++)n+=snprintf(json+n,sizeof(json)-n,"%s%.4f",i?",":"",idle?q[i]:ai_target[i]);
    if(n>0&&n<(int)sizeof(json))n+=snprintf(json+n,sizeof(json)-n,"],\"signs\":[%d,%d,%d,%d,%d,%d,%d,%d]}",sign_for(0),sign_for(1),sign_for(2),sign_for(3),sign_for(4),sign_for(5),sign_for(6),sign_for(7));
    if(n>0&&n<(int)sizeof(json))telemetry_send(json);
}
static void service_idle_telemetry(int64_t now){
    if(now-idle_sample_at<500000||!robot_ids_ready()||robot_zero_count()!=8||scan_angles)return;
    float q[8],qd[8],g[3],gyro[3];
    for(int i=0;i<8;i++){
        unsigned id=robot_joint_ids[i];int16_t raw;
        if(!servo_read_angle(id,&raw)){angles[id].valid=false;idle_sample_at=now;return;}
        angle_update(&angles[id],raw);q[i]=angle_display(&angles[id])*.001745329252f*sign_for(i);
    }
    imu_poll(esp_timer_get_time());now=esp_timer_get_time();
    if(!imu_state(g,gyro,now)){idle_sample_at=now;return;}
    if(walk_frame.level_valid&&!walk_frame_transform(&walk_frame,g,gyro)){idle_sample_at=now;return;}
    float dt=idle_frames&&now-idle_sample_at<2000000?(now-idle_sample_at)*1e-6f:0;
    for(int i=0;i<8;i++)qd[i]=dt>0?(q[i]-idle_previous[i])/dt:0;
    memcpy(idle_previous,q,sizeof(q));idle_sample_at=now;
    publish_ai(now,g,gyro,q,qd,true,++idle_frames,dt*1000);
}
static void service_ai(int64_t now){
    if(now<ai_next_sample)return;
    int64_t began=esp_timer_get_time();
    bool walking=state==AI_WALK;
    if(walking&&(walk_stop_pressed()||began-walk_started>=WALK_DURATION_US||
       (ai_last_sample&&began-ai_last_sample>WALK_MAX_PERIOD_US))){
        stop_ai(remote_motion&&!lan_web_motion_ok()?"WEB HEARTBEAT LOST":walk_stop_pressed()?"WALK STOPPED":began-walk_started>=WALK_DURATION_US?"WALK TEST DONE":"CONTROL TIMEOUT");return;
    }
    float q[8],qd[8],g[3],gyro[3];
    for(unsigned i=0;i<8;i++){
        unsigned id=robot_joint_ids[i];int16_t raw;
        if(walking&&walk_stop_pressed()){stop_ai("WALK STOPPED");return;}
        if(!(walking?servo_read_angle_checked(id,&raw):servo_read_angle(id,&raw))){angles[id].valid=false;char msg[48];snprintf(msg,sizeof(msg),"ID %u NO REPLY / FAULT",id);stop_ai(msg);return;}
        angle_update(&angles[id],raw);
        int32_t relative=angle_display(&angles[id]);
        if(walking&&!walk_guard_feedback(&walk_guard[i],relative)){
            char msg[48];snprintf(msg,sizeof(msg),"ID %u JAM / TRACKING ERROR",id);stop_ai(msg);return;
        }
        q[i]=relative*.001745329252f*sign_for(i);
    }
    imu_poll(esp_timer_get_time());now=esp_timer_get_time();
    if(!imu_state(g,gyro,now)){stop_ai("IMU STALE - STOP");return;}
    if(walk_frame.level_valid&&!walk_frame_transform(&walk_frame,g,gyro)){stop_ai("IMU FRAME INVALID");return;}
    if(walking&&(!walk_frame.level_valid||!walk_guard_imu(g,gyro))){stop_ai("IMU TILT - STOP");return;}
    float dt=ai_last_sample?(float)(now-ai_last_sample)*1e-6f:0;
    ai_period_ms=dt*1000;
    if(walking&&dt>WALK_MAX_PERIOD_US*1e-6f){stop_ai("CONTROL TIMEOUT");return;}
    for(int i=0;i<8;i++)qd[i]=dt>0?(q[i]-ai_prev_q[i])/dt:0;
    memcpy(ai_prev_q,q,sizeof(q));ai_last_sample=now;
    if(!policy_step(&ai_policy,g,gyro,q,qd,walking?.030f:.055f,ai_target)){stop_ai("POLICY INVALID - AI STOP");return;}
    if(walking){
        // At the deliberately slower bus rate, every command is verified.
        // Limit relative angle and slew independently of policy output.
        int16_t goals[8];
        for(int i=0;i<8;i++)if(!walk_guard_target(&walk_guard[i],ai_target[i],sign_for(i),angles[robot_joint_ids[i]].zero,&goals[i])){
            stop_ai("INVALID WALK TARGET");return;
        }
        for(int i=0;i<8;i++){
            if(walk_stop_pressed()||!walk_safe_imu()||esp_timer_get_time()-began>WALK_MAX_PERIOD_US){stop_ai("WALK SAFETY STOP");return;}
            if(!servo_set_goal(robot_joint_ids[i],goals[i],20)){
                char msg[48];snprintf(msg,sizeof(msg),"ID %u GOAL NOT VERIFIED",robot_joint_ids[i]);stop_ai(msg);return;
            }
            ai_target[i]=walk_guard[i].target*.001745329252f*sign_for(i);
        }
    }
    ai_valid=true;ai_frames++;
    if(now-ai_last_log>=200000){publish_ai(now,g,gyro,q,qd,false,ai_frames,ai_period_ms);ai_last_log=now;}
    if(now-ai_last_draw>=200000){draw();ai_last_draw=now;}
    ai_next_sample=began+(walking?WALK_INTERVAL_US:20000);
}
static void calibrate_imu_frame(void){
    bool changed=false;
    float g[3],gyro[3];imu_poll(esp_timer_get_time());
    if(!imu_state(g,gyro,esp_timer_get_time()))snprintf(walk_setup_msg,sizeof(walk_setup_msg),"IMU NOT READY - WAIT");
    else if(!walk_frame.level_valid||walk_frame.front_valid){
        if(walk_frame_level(&walk_frame,g,gyro)){changed=true;snprintf(walk_setup_msg,sizeof(walk_setup_msg),"LEVEL OK - LIFT / LCD UP FOR FRONT");}
        else snprintf(walk_setup_msg,sizeof(walk_setup_msg),"HOLD BODY LEVEL AND STILL");
    }else{
        if(walk_frame_front(&walk_frame,g,gyro)){changed=true;snprintf(walk_setup_msg,sizeof(walk_setup_msg),"FRONT OK - RETURN BODY TO LEVEL");}
        else snprintf(walk_setup_msg,sizeof(walk_setup_msg),"RAISE LCD END 12-35 DEG / HOLD STILL");
    }
    if(changed){
        bool saved=calibration_save_imu(&walk_frame);
        snprintf(web_feedback,sizeof(web_feedback),"IMU %s %s",walk_frame.front_valid?"FRONT":"LEVEL",saved?"SAVED TO NVS":"RAM ONLY / NVS ERROR");
        if(!saved)snprintf(walk_setup_msg,sizeof(walk_setup_msg),"IMU RAM ONLY - NVS ERROR");
    }
    draw();
}
static void handle_ai_touch(int x,int y){
    if(state==AI_HOME||state==AI_TEST||state==AI_WALK||state==AI_JOG){
        if(inside(x,y,10,205,300,BUTTON_H))stop_ai("AI STOPPED");
        return;
    }
    if(state==AI_SETUP){
        for(int i=0;i<8;i++)if(inside(x,y,TILE_X+(i%4)*TILE_DX,TILE_Y+(i/4)*TILE_DY,TILE_W,TILE_H)){
            walk_select=i;draw();return;
        }
        if(inside(x,y,10,171,72,BUTTON_H)){state=AI_MENU;draw();return;}
        if(inside(x,y,86,171,72,BUTTON_H)){start_jog();return;}
        else if(inside(x,y,162,171,72,BUTTON_H))choose_walk_sign(walk_select,1);
        else if(inside(x,y,238,171,72,BUTTON_H))choose_walk_sign(walk_select,-1);
        else if(inside(x,y,10,205,98,BUTTON_H))calibrate_imu_frame();
        else if(inside(x,y,111,205,98,BUTTON_H)){start_walk(false);return;}
        else if(inside(x,y,212,205,98,BUTTON_H)&&walk_axes_confirmed()){start_walk(true);return;}
        draw();return;
    }
    if(state!=AI_MENU)return;
    if(inside(x,y,10,205,72,BUTTON_H)){state=READY;draw();return;}
    if(inside(x,y,86,205,72,BUTTON_H)){calibrate_all();return;}
    if(inside(x,y,162,205,72,BUTTON_H)){start_ai();return;}
    if(inside(x,y,238,205,72,BUTTON_H)&&robot_ids_ready()&&robot_zero_count()==8){state=AI_SETUP;draw();}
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
    if(robot_ids_ready()&&inside(x,y,10,PAGE_Y,300,PAGE_H)){
        scan_angles=false;state=AI_MENU;ai_valid=false;
        snprintf(ai_status,sizeof(ai_status),"CAL 8 ZERO / TEST AI - NO MOVE");draw();return;
    }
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
static bool web_idle(void){return state==READY||state==AI_MENU||state==AI_SETUP;}
static const char *state_name(void){
    static const char *const names[]={"READY","SCANNING","READING","ZEROING","MOVING","RELEASING","EDIT_ID","CHECK_ID","SAVE_ID","AI_MENU","AI_TEST","AI_SETUP","AI_HOME","AI_WALK","AI_JOG","AI_RELEASE"};
    return (unsigned)state<sizeof(names)/sizeof(names[0])?names[state]:"UNKNOWN";
}
static void update_web_status(void){
    web_status_t ws={0};
    snprintf(ws.state,sizeof(ws.state),"%s",state_name());
    snprintf(ws.status,sizeof(ws.status),"%s",state==AI_SETUP?walk_setup_msg:state>=AI_MENU?ai_status:status);
    snprintf(ws.feedback,sizeof(ws.feedback),"%s",web_feedback);
    for(unsigned i=0;i<count;i++)if(ids[i]>=1&&ids[i]<=8)ws.ids|=1u<<(ids[i]-1);
    for(int i=0;i<8;i++){unsigned id=robot_joint_ids[i];ws.signs[i]=walk_sign[i];ws.angles[i]=angle_display(&angles[id]);if(angles[id].valid)ws.valid_angles|=1u<<i;}
    ws.zero_count=robot_zero_count();ws.selected=state==AI_SETUP?robot_joint_ids[walk_select]:selected;
    ws.ready=robot_ids_ready();ws.active=!web_idle();ws.level=walk_frame.level_valid;ws.front=walk_frame.front_valid;ws.remote_motion=remote_motion;
    lan_web_status(&ws);
}
static void handle_web_command(web_command_t cmd){
    if(!lan_web_control_ok()||!web_idle()){snprintf(web_feedback,sizeof(web_feedback),"BUSY / WEB NOT ARMED");return;}
    web_feedback[0]=0;
    if(cmd.action==WEB_SCAN&&state==READY){start_scan();return;}
    if(cmd.action==WEB_READ&&state==READY){start_read();return;}
    if(cmd.action==WEB_SCAN_ANGLES&&state==READY){toggle_scan_angles();return;}
    if(cmd.action==WEB_BACK){if(state==AI_SETUP)state=AI_MENU;else if(state==AI_MENU)state=READY;draw();return;}
    if(!robot_ids_ready()){snprintf(web_feedback,sizeof(web_feedback),"SCAN ALL 8 IDS FIRST");return;}
    if(cmd.action==WEB_AI){state=AI_MENU;scan_angles=false;draw();return;}
    if(cmd.action==WEB_CAL){state=AI_MENU;scan_angles=false;calibrate_all();return;}
    if(robot_zero_count()!=8){snprintf(web_feedback,sizeof(web_feedback),"CAL 8 ZERO FIRST");return;}
    if(cmd.action==WEB_SETUP){state=AI_SETUP;scan_angles=false;draw();return;}
    if(cmd.action==WEB_TEST){state=AI_MENU;scan_angles=false;start_ai();return;}
    if(state!=AI_SETUP){snprintf(web_feedback,sizeof(web_feedback),"OPEN AI WALK FIRST");return;}
    if(cmd.action==WEB_IMU){calibrate_imu_frame();return;}
    if(cmd.action==WEB_JOG||cmd.action==WEB_SIGN_PLUS||cmd.action==WEB_SIGN_MINUS){
        unsigned i;for(i=0;i<8;i++)if(robot_joint_ids[i]==cmd.id)break;
        if(i>=8)return;
        walk_select=i;
        if(cmd.action==WEB_SIGN_PLUS||cmd.action==WEB_SIGN_MINUS){choose_walk_sign(i,cmd.action==WEB_SIGN_PLUS?1:-1);draw();return;}
    }
    if(cmd.action==WEB_JOG||cmd.action==WEB_LIFT||cmd.action==WEB_FLOOR){
        if(!walk_frame.level_valid||!lan_web_motion_ok()||(cmd.action==WEB_FLOOR&&!walk_axes_confirmed())){snprintf(web_feedback,sizeof(web_feedback),"IMU / AXES / WEB HEARTBEAT REQUIRED");return;}
        remote_motion=true;
        if(cmd.action==WEB_JOG)start_jog();else start_walk(cmd.action==WEB_FLOOR);
        if(state!=AI_HOME&&state!=AI_WALK&&state!=AI_JOG)remote_motion=false;
        return;
    }
    snprintf(web_feedback,sizeof(web_feedback),"COMMAND NOT AVAILABLE IN THIS STATE");
}
void app_main(void){
    calibration_init(angles);memcpy(walk_sign,robot_default_signs,sizeof(walk_sign));calibration_load_signs(walk_sign);
    if(calibration_load_imu(&walk_frame))snprintf(walk_setup_msg,sizeof(walk_setup_msg),"%s",walk_frame.front_valid?"IMU SAVED - BODY LEVEL TO START":"LEVEL SAVED - LCD UP FOR FRONT");
    servo_init();
    for(int i=0;i<8;i++)servo_torque_off_now(robot_joint_ids[i]);
    board_init();telemetry_init();
    // Saved offsets were loaded above. On boot, only scan the bus and read
    // live positions; never recalibrate zero/IMU or enable servo torque here.
    startup_read_pending=true;
    start_scan();
    bool prev_touch=false,prev_boot=false;
    int64_t last_draw=0;
    while(1){
        imu_poll(esp_timer_get_time());
        int x=0,y=0;
        bool touched=touch_read(&x,&y),boot=gpio_get_level(0)==0;
        bool remote_stop=lan_web_take_stop();
        bool stop_motion=(boot&&!prev_boot)||remote_stop;
        if(stop_motion)lan_web_cancel_commands();
        web_command_t web_cmd;
        if(remote_stop){
            if(state==AI_HOME||state==AI_TEST||state==AI_WALK||state==AI_JOG)stop_ai("WEB STOP");
            else if(state==SCANNING||state==READING){state=READY;snprintf(status,sizeof(status),"STOPPED");draw();}
        }
        if(touched&&!prev_touch&&x>=160&&y<IMU_Y&&web_idle()){
            lan_web_local_toggle();draw();
        }else if(!stop_motion&&lan_web_take(&web_cmd)){
            handle_web_command(web_cmd);
        }else if(state==READY){
            if(touched&&!prev_touch)handle_touch(x,y);
            else if(boot&&!prev_boot)start_scan();
        }else if(state==EDIT_ID){
            if(touched&&!prev_touch)handle_id_touch(x,y);
            else if(stop_motion)cancel_id();
        }else if(state==AI_MENU||state==AI_SETUP||state==AI_HOME||state==AI_TEST||state==AI_WALK||state==AI_JOG){
            if(stop_motion){if(state==AI_HOME||state==AI_TEST||state==AI_WALK||state==AI_JOG)stop_ai("AI STOPPED");else if(!remote_stop){state=READY;draw();}}
            else if(touched&&!prev_touch)handle_ai_touch(x,y);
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
                if(startup_read_pending){
                    startup_read_pending=false;
                    if(robot_ids_ready())start_read();
                    else ESP_LOGW(TAG,"Startup scan did not find exactly servo IDs 1-8; motion remains unavailable");
                }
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
        }else if(state==AI_RELEASE){
            service_release(esp_timer_get_time());vTaskDelay(1);
        }else if(state==AI_HOME){
            service_home(esp_timer_get_time());vTaskDelay(1);
        }else if(state==AI_JOG){
            service_jog(esp_timer_get_time());vTaskDelay(1);
        }else if(state==AI_TEST||state==AI_WALK){
            service_ai(esp_timer_get_time());
            vTaskDelay(1);
        }else if(state==MOVING||state==RELEASING){
            service_motion(esp_timer_get_time(),stop_motion);
            vTaskDelay(pdMS_TO_TICKS(10)+1);
        }else{
            service_angle_scan(esp_timer_get_time());
            if(web_idle())service_idle_telemetry(esp_timer_get_time());
            vTaskDelay(pdMS_TO_TICKS(20)+1);
        }
        if(esp_timer_get_time()-last_imu_draw>=200000){
            draw_header();draw_imu();lcd_present_rows(0,IMU_Y+IMU_H);
        }
        if(esp_timer_get_time()-web_status_at>=100000){update_web_status();web_status_at=esp_timer_get_time();}
    }
}
