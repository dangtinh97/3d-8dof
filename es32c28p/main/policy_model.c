#include "policy_model.h"
#include "policy_weights.h"
#include <math.h>
#include <string.h>
#define PI 3.14159265358979323846f
static float clip(float x,float lo,float hi){return x<lo?lo:x>hi?hi:x;}
static void dense(const float *w,const float *b,const float *in,float *out,
                  unsigned ni,unsigned no,bool tanh_layer){
    for(unsigned o=0;o<no;o++){
        float v=b[o];
        for(unsigned j=0;j<ni;j++)v+=w[o*ni+j]*in[j];
        out[o]=tanh_layer?tanhf(v):v;
    }
}
void policy_reset(policy_state_t *state){memset(state,0,sizeof(*state));}
bool policy_predict(const float obs[POLICY_OBS],float actions[POLICY_JOINTS]){
    float x[POLICY_OBS],a[64],b[64];
    for(unsigned i=0;i<POLICY_OBS;i++){
        if(!isfinite(obs[i]))return false;
        x[i]=clip(obs[i],-10,10);
    }
    dense(policy_w1,policy_b1,x,a,33,64,true);
    dense(policy_w2,policy_b2,a,b,64,64,true);
    dense(policy_w3,policy_b3,b,actions,64,8,false);
    for(unsigned i=0;i<8;i++){
        if(!isfinite(actions[i]))return false;
        actions[i]=clip(actions[i],-1,1);
    }
    return true;
}
bool policy_step(policy_state_t *s,const float gravity[3],const float gyro[3],
                 const float q[8],const float qd[8],float command,float targets[8]){
    if(!s||!isfinite(command))return false;
    command=clip(command,-.08f,.08f);
    float obs[33],act[8];
    for(int i=0;i<3;i++){obs[i]=gravity[i];obs[i+3]=gyro[i]*.2f;}
    for(int i=0;i<8;i++){obs[i+6]=q[i]*2;obs[i+14]=qd[i]/6;obs[i+22]=s->previous[i];}
    obs[30]=command/.08f;obs[31]=sinf(2*PI*s->phase);obs[32]=cosf(2*PI*s->phase);
    if(!policy_predict(obs,act))return false;
    // Corresponds exactly to SpiderEnv._reference() and step() in train.py.
    float ref[8]={0};
    if(fabsf(command)>=.005f){
        const float stride=.022f*command/.055f;
        for(int i=0;i<4;i++){
            float phase=fmodf(s->phase+((i==1||i==2)?.5f:0),1),dx,dz;
            if(phase<.62f){dx=stride*(.5f-phase/.62f);dz=0;}
            else{
                float swing=(phase-.62f)/.38f,sine=sinf(PI*swing);
                dx=stride*(-.5f+.5f*(1-cosf(PI*swing)));dz=.011f*sine*sine;
            }
            ref[2*i]=clip(policy_ik[4*i]*dx+policy_ik[4*i+1]*dz,-.36f,.36f);
            ref[2*i+1]=clip(policy_ik[4*i+2]*dx+policy_ik[4*i+3]*dz,-.36f,.36f);
        }
    }
    for(int i=0;i<8;i++){
        float wanted=clip(ref[i]+.18f*act[i],-.52f,.52f);
        s->target[i]+=clip(wanted-s->target[i],-.12f,.12f);
        targets[i]=s->target[i];s->previous[i]=act[i];
    }
    s->phase=fmodf(s->phase+1.55f*POLICY_DT,1);
    return true;
}
bool policy_cad_matches_draft(void){return POLICY_CAD_MATCHES_DRAFT!=0;}
