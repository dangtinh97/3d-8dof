#pragma once
#include <stdbool.h>
#include <stdint.h>
#define WALK_MAX_TENTHS 80
#define WALK_START_TENTHS 30
#define WALK_STEP_TENTHS 20
#define WALK_DURATION_US 12000000LL
#define WALK_INTERVAL_US 180000LL
#define WALK_MAX_PERIOD_US 400000LL
// Bounded, slow, supervised experimental gait. Not the original 50Hz policy deployment.
typedef struct {
    int16_t target, last_actual;
    uint8_t tracking_bad, stalled;
} walk_joint_guard_t;
void walk_guard_reset(walk_joint_guard_t *g,int16_t relative);
bool walk_guard_feedback(walk_joint_guard_t *g,int32_t relative);
bool walk_guard_target(walk_joint_guard_t *g,float radians,int sign,int16_t zero,int16_t *raw);
bool walk_guard_imu(const float gravity[3],const float gyro[3]);

// Transform native IMU axes to robot body axes from two stationary poses.
// First: body level on a stable support. Second (optional for lifted tests):
// raise the LCD/forward end 12-35 degrees without roll, then return level.
typedef struct {
    float axis[3][3]; // body X,Y,Z expressed in sensor coordinates
    bool level_valid,front_valid;
} walk_imu_frame_t;
bool walk_frame_level(walk_imu_frame_t *f,const float native_g[3],const float native_gyro[3]);
bool walk_frame_front(walk_imu_frame_t *f,const float native_g[3],const float native_gyro[3]);
bool walk_frame_transform(const walk_imu_frame_t *f,float gravity[3],float gyro[3]);

// Validate a restored body-frame rotation before using it for tilt protection.
bool walk_frame_valid(const walk_imu_frame_t *f);
