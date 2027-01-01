#pragma once
#include <stdint.h>
// id servo.png, LCD-facing side is forward (+X).
// Viewed from in front of the LCD: image-right legs are robot-left.
static const uint8_t robot_joint_ids[8]={7,6,5,2,4,1,8,3};
static const char *const robot_joint_labels[8]={"FL YAW","FL PITCH","FR YAW","FR PITCH","RL YAW","RL PITCH","RR YAW","RR PITCH"};
// User-observed JOG +5 profile (2027-01-01; servo_axis_profile.json).
// Reconfirm if mechanical assembly or servo ID assignments change.
static const int8_t robot_default_signs[8]={-1,1,-1,-1,-1,1,-1,-1};
