#pragma once
#include <stdbool.h>
#include <stdint.h>
#include "driver/i2c_master.h"
void imu_init(i2c_master_bus_handle_t shared_bus);
void imu_poll(int64_t now_us);
bool imu_angles(float *roll,float *pitch);
// Native sensor axes, body-up estimate and rad/s; sample must be fresh.
bool imu_state(float gravity[3],float gyro_rad_s[3],int64_t now_us);
const char *imu_status(void);
