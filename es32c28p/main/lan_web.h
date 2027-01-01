#pragma once
#include <stdbool.h>
#include <stdint.h>
#include <stddef.h>
typedef enum {WEB_NONE,WEB_SCAN,WEB_READ,WEB_SCAN_ANGLES,WEB_AI,WEB_CAL,WEB_SETUP,WEB_BACK,WEB_IMU,WEB_JOG,WEB_SIGN_PLUS,WEB_SIGN_MINUS,WEB_TEST,WEB_LIFT,WEB_FLOOR} web_action_t;
typedef struct {web_action_t action;uint8_t id;} web_command_t;
typedef struct {
    char state[20],status[64],feedback[64];
    uint8_t ids,zero_count,valid_angles,selected;
    int8_t signs[8];
    int32_t angles[8];
    bool level,front,ready,active,remote_motion;
} web_status_t;
void lan_web_start(void);
void lan_web_record(const char *json);
void lan_web_status(const web_status_t *status);
bool lan_web_take(web_command_t *cmd);
void lan_web_cancel_commands(void);
bool lan_web_stop_pending(void);
bool lan_web_take_stop(void);
bool lan_web_control_ok(void);
bool lan_web_motion_ok(void);
void lan_web_local_toggle(void);
bool lan_web_pending(void);
bool lan_web_armed(void);
