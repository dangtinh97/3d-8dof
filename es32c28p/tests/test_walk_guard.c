#include "walk_guard.h"
#include <assert.h>
#include <math.h>
#include <stdio.h>
int main(void){
    walk_joint_guard_t g;int16_t raw;
    walk_guard_reset(&g,0);
    for(int i=0;i<10;i++){
        assert(walk_guard_target(&g,10,1,200,&raw));assert(raw<=280&&raw>=120);
    }
    assert(raw==280);
    assert(walk_guard_feedback(&g,0));assert(walk_guard_feedback(&g,0));assert(!walk_guard_feedback(&g,0));
    walk_guard_reset(&g,0);
    assert(walk_guard_target(&g,.52f,-1,200,&raw)&&raw==180);
    assert(!walk_guard_feedback(&g,121));assert(!walk_guard_target(&g,NAN,1,0,&raw));
    assert(!walk_guard_target(&g,.2f,0,0,&raw));
    walk_guard_reset(&g,0);assert(!walk_guard_target(&g,1,1,32767,&raw));
    float upright[]={0,0,1},gyro[]={0,0,0},tilted[]={.6,0,.8};
    assert(walk_guard_imu(upright,gyro));assert(!walk_guard_imu(tilted,gyro));
    gyro[1]=3;assert(!walk_guard_imu(upright,gyro));
    // Upside-down horizontal sensor: level is native -Z.
    walk_imu_frame_t f={0};float upside[]={0,0,-1},stationary[]={0,0,0};
    assert(walk_frame_level(&f,upside,stationary)&&!f.front_valid);
    float level_copy[]={0,0,-1};
    assert(walk_frame_transform(&f,level_copy,stationary)&&walk_guard_imu(level_copy,stationary));
    float nose[]={0,.3420201f,-.9396926f}; // physical LCD end raised 20 deg
    assert(walk_frame_front(&f,nose,stationary)&&f.front_valid);
    assert(walk_frame_transform(&f,nose,stationary)&&fabsf(nose[1])<.001f&&nose[0]>.34f);
    float fall[]={0,.5f,-.8660254f};assert(walk_frame_transform(&f,fall,stationary));assert(!walk_guard_imu(fall,stationary));
    float nonlevel[]={1,0,0};walk_imu_frame_t side={0};
    assert(walk_frame_level(&side,nonlevel,stationary));assert(walk_frame_transform(&side,nonlevel,stationary)&&walk_guard_imu(nonlevel,stationary));
    float fast[]={1,0,0};assert(!walk_frame_level(&side,upside,fast));
    assert(!walk_frame_front(&f,upside,stationary));
    assert(walk_frame_valid(&f));assert(walk_frame_valid(&side));
    walk_imu_frame_t restored=f;restored.axis[1][0]=NAN;assert(!walk_frame_valid(&restored));
    restored=f;for(int i=0;i<3;i++)restored.axis[1][i]*=-1;assert(!walk_frame_valid(&restored));
    restored=f;restored.axis[0][0]=restored.axis[2][0];restored.axis[0][1]=restored.axis[2][1];restored.axis[0][2]=restored.axis[2][2];assert(!walk_frame_valid(&restored));
    puts("walk guard / IMU frame persistence-validation tests passed");return 0;
}
