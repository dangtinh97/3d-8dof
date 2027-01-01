#pragma once
#include <stdbool.h>
#include "angle.h"
#include "protocol.h"
#include "walk_guard.h"
// Persist zero references and confirmed sign settings, never physical angle samples.
bool calibration_init(angle_state_t angles[RS_MAX_ID+1]);
bool calibration_save(const angle_state_t angles[RS_MAX_ID+1]);

// Missing NVS sign profile retains the user-confirmed defaults supplied by caller.
// Invalid persisted profile clears signs, requiring reconfirmation.
bool calibration_load_signs(int8_t signs[8]);
bool calibration_save_signs(const int8_t signs[8]);

// Persist calibrated body rotation, never current attitude / dynamic IMU samples.
bool calibration_load_imu(walk_imu_frame_t *frame);
bool calibration_save_imu(const walk_imu_frame_t *frame);
