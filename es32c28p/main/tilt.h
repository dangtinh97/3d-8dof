#pragma once
#include <stdbool.h>
typedef struct {
    float x,y,z;
    bool valid;
} tilt_filter_t;
// Acceleration in g, gyro in deg/s, time step in seconds. Sensor axes.
bool tilt_update(tilt_filter_t *f,float ax,float ay,float az,float gx,float gy,float gz,float dt);
void tilt_angles(const tilt_filter_t *f,float *roll,float *pitch);
