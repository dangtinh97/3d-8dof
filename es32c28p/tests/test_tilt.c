#include "tilt.h"
#include <assert.h>
#include <math.h>
#include <stdio.h>
static void near(float x,float y){assert(fabsf(x-y)<0.1f);}
int main(void){
    tilt_filter_t s={0};float r,p;
    assert(!tilt_update(&s,0,0,0,0,0,0,0));
    assert(tilt_update(&s,0,0,1,0,0,0,0));
    tilt_angles(&s,&r,&p);near(r,0);near(p,0);
    s.valid=false;tilt_update(&s,0,0.5f,0.8660254f,0,0,0,0);
    tilt_angles(&s,&r,&p);near(r,30);near(p,0);
    s.valid=false;tilt_update(&s,-0.5f,0,0.8660254f,0,0,0,0);
    tilt_angles(&s,&r,&p);near(r,0);near(p,30);
    s.valid=false;tilt_update(&s,0,0,1,0,0,0,0);
    for(int i=0;i<10;i++)tilt_update(&s,0,0,0,90,0,0,0.1f);
    tilt_angles(&s,&r,&p);near(r,90);near(p,0);
    // Sample gap: reinitialize on gravity, never integrate missing samples.
    tilt_update(&s,0,0,1,0,0,0,0.5f);tilt_angles(&s,&r,&p);near(r,0);
    puts("PASS: level, signed roll/pitch, gyro prediction, free-fall and stale samples");
}
