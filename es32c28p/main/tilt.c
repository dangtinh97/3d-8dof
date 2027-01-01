#include "tilt.h"
#include <math.h>
#define RAD 0.017453292519943295f
#define DEG 57.29577951308232f
static bool normalize(float *x,float *y,float *z){
    float n=sqrtf((*x)*(*x)+(*y)*(*y)+(*z)*(*z));
    if(!isfinite(n)||n<0.00001f)return false;
    *x/=n;*y/=n;*z/=n;return true;
}
bool tilt_update(tilt_filter_t *f,float ax,float ay,float az,float gx,float gy,float gz,float dt){
    const float a=sqrtf(ax*ax+ay*ay+az*az);
    bool gravity_ok=isfinite(a)&&a>0.8f&&a<1.2f;
    if(!f->valid||dt<=0||dt>0.30f){
        if(!gravity_ok){f->valid=false;return false;}
        f->x=ax/a;f->y=ay/a;f->z=az/a;f->valid=true;return true;
    }
    // Predict body-frame gravity direction by inverse rotation (Rodrigues).
    float wx=gx*RAD,wy=gy*RAD,wz=gz*RAD;
    float w=sqrtf(wx*wx+wy*wy+wz*wz);
    float x=f->x,y=f->y,z=f->z;
    if(w>0.00001f&&isfinite(w)){
        wx/=w;wy/=w;wz/=w;
        float c=cosf(w*dt),s=sinf(w*dt),d=wx*x+wy*y+wz*z;
        float nx=x*c-(wy*z-wz*y)*s+wx*d*(1-c);
        float ny=y*c-(wz*x-wx*z)*s+wy*d*(1-c);
        float nz=z*c-(wx*y-wy*x)*s+wz*d*(1-c);
        x=nx;y=ny;z=nz;
    }
    // Correct drift with acceleration only when its magnitude resembles gravity.
    if(gravity_ok){
        const float blend=dt/(0.4f+dt);
        x=x*(1-blend)+(ax/a)*blend;
        y=y*(1-blend)+(ay/a)*blend;
        z=z*(1-blend)+(az/a)*blend;
    }
    if(!normalize(&x,&y,&z)){f->valid=false;return false;}
    f->x=x;f->y=y;f->z=z;return true;
}
void tilt_angles(const tilt_filter_t *f,float *roll,float *pitch){
    *roll=atan2f(f->y,f->z)*DEG;
    *pitch=atan2f(-f->x,sqrtf(f->y*f->y+f->z*f->z))*DEG;
}
