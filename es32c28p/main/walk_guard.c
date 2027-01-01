#include "walk_guard.h"
#include <math.h>
#include <stdlib.h>
#include <limits.h>
static int32_t clip(int32_t v,int32_t lo,int32_t hi){return v<lo?lo:v>hi?hi:v;}
void walk_guard_reset(walk_joint_guard_t *g,int16_t relative){
    *g=(walk_joint_guard_t){.target=relative,.last_actual=relative};
}
bool walk_guard_feedback(walk_joint_guard_t *g,int32_t relative){
    if(relative < -120 || relative > 120)return false;
    int32_t error=abs(g->target-relative),movement=abs(relative-g->last_actual);
    g->last_actual=(int16_t)relative;
    g->tracking_bad=error>50?g->tracking_bad+1:0;
    g->stalled=error>=30&&movement<=3?g->stalled+1:0;
    // A large deviation or sustained poor tracking/no movement aborts the run.
    return error<=100&&g->tracking_bad<3&&g->stalled<3;
}
bool walk_guard_target(walk_joint_guard_t *g,float radians,int sign,int16_t zero,int16_t *raw){
    if(!isfinite(radians)||(sign!=1&&sign!=-1)||!raw)return false;
    // Half the model amplitude, hard angle envelope and max increment.
    float tenths=radians*286.4788976f*sign;
    if(tenths>WALK_MAX_TENTHS)tenths=WALK_MAX_TENTHS;
    if(tenths<-WALK_MAX_TENTHS)tenths=-WALK_MAX_TENTHS;
    int32_t wanted=(int32_t)lroundf(tenths);
    int32_t next=clip(wanted,g->target-WALK_STEP_TENTHS,g->target+WALK_STEP_TENTHS);
    int32_t absolute=(int32_t)zero+next;
    if(absolute<INT16_MIN||absolute>INT16_MAX||abs(next)>WALK_MAX_TENTHS)return false;
    *raw=(int16_t)absolute;g->target=(int16_t)next;return true;
}
bool walk_guard_imu(const float gravity[3],const float gyro[3]){
    for(int i=0;i<3;i++)if(!isfinite(gravity[i])||!isfinite(gyro[i]))return false;
    float norm=gravity[0]*gravity[0]+gravity[1]*gravity[1]+gravity[2]*gravity[2];
    float speed=gyro[0]*gyro[0]+gyro[1]*gyro[1]+gyro[2]*gyro[2];
    // +Z up, tilt < ~20 degrees; high body angular velocity aborts.
    return norm>.81f&&norm<1.21f&&gravity[2]>.93969f&&speed<6.25f;
}

static float dot(const float a[3],const float b[3]){
    return a[0]*b[0]+a[1]*b[1]+a[2]*b[2];
}
static bool unit(float v[3]){
    float length=sqrtf(dot(v,v));
    if(!isfinite(length)||length<.001f)return false;
    for(int i=0;i<3;i++)v[i]/=length;
    return true;
}
static void cross(const float a[3],const float b[3],float out[3]){
    out[0]=a[1]*b[2]-a[2]*b[1];out[1]=a[2]*b[0]-a[0]*b[2];out[2]=a[0]*b[1]-a[1]*b[0];
}
static bool still(const float g[3],const float gyro[3]){
    float n=dot(g,g),w=dot(gyro,gyro);
    return isfinite(n)&&isfinite(w)&&n>.81f&&n<1.21f&&w<.04f;
}
bool walk_frame_level(walk_imu_frame_t *f,const float g[3],const float gyro[3]){
    if(!f||!still(g,gyro))return false;
    walk_imu_frame_t next={0};
    for(int i=0;i<3;i++)next.axis[2][i]=g[i];
    if(!unit(next.axis[2]))return false;
    // Provisional forward axis for lift only. Most horizontal native axis.
    int k=0;for(int i=1;i<3;i++)if(fabsf(next.axis[2][i])<fabsf(next.axis[2][k]))k=i;
    float projection=next.axis[2][k];
    for(int i=0;i<3;i++)next.axis[0][i]=(i==k?1.f:0.f)-projection*next.axis[2][i];
    if(!unit(next.axis[0]))return false;
    cross(next.axis[2],next.axis[0],next.axis[1]);
    if(!unit(next.axis[1]))return false;
    next.level_valid=true;*f=next;return true;
}
bool walk_frame_front(walk_imu_frame_t *f,const float g[3],const float gyro[3]){
    if(!f||!f->level_valid||!still(g,gyro))return false;
    float up[3]={g[0],g[1],g[2]};if(!unit(up))return false;
    float dz=dot(up,f->axis[2]);
    // 12-35 degrees between reference and LCD-end-up poses.
    if(dz>.9781476f||dz<.8191520f)return false;
    walk_imu_frame_t next=*f;
    for(int i=0;i<3;i++)next.axis[0][i]=up[i]-dz*next.axis[2][i];
    if(!unit(next.axis[0]))return false;
    cross(next.axis[2],next.axis[0],next.axis[1]);
    if(!unit(next.axis[1]))return false;
    next.front_valid=true;*f=next;return true;
}
bool walk_frame_transform(const walk_imu_frame_t *f,float g[3],float gyro[3]){
    if(!f||!f->level_valid)return false;
    float gn[3],wn[3];
    for(int i=0;i<3;i++){gn[i]=dot(f->axis[i],g);wn[i]=dot(f->axis[i],gyro);if(!isfinite(gn[i])||!isfinite(wn[i]))return false;}
    for(int i=0;i<3;i++){g[i]=gn[i];gyro[i]=wn[i];}
    return true;
}

bool walk_frame_valid(const walk_imu_frame_t *f){
    if(!f||!f->level_valid)return false;
    for(int i=0;i<3;i++){
        for(int j=0;j<3;j++)if(!isfinite(f->axis[i][j]))return false;
        if(fabsf(dot(f->axis[i],f->axis[i])-1.f)>.025f)return false;
    }
    for(int i=0;i<3;i++)for(int j=i+1;j<3;j++)if(fabsf(dot(f->axis[i],f->axis[j]))>.025f)return false;
    float normal[3];cross(f->axis[0],f->axis[1],normal);
    return dot(normal,f->axis[2])>.97f;
}
