#pragma once
#include <stdbool.h>
#include <stdint.h>
#define POLICY_OBS 33
#define POLICY_JOINTS 8
#define POLICY_DT 0.02f
typedef struct {
    float phase;
    float previous[POLICY_JOINTS];
    float target[POLICY_JOINTS];
} policy_state_t;
void policy_reset(policy_state_t *state);
bool policy_predict(const float obs[POLICY_OBS],float actions[POLICY_JOINTS]);
// gravity is body-frame world +Z, gyro is rad/s, q is rad, qd is rad/s.
// command is m/s; this function has no actuator access.
bool policy_step(policy_state_t *state,const float gravity[3],const float gyro[3],
                 const float q[8],const float qd[8],float command,float targets[8]);
bool policy_cad_matches_draft(void);
