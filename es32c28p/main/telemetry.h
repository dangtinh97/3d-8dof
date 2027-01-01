#pragma once
#include <stdbool.h>
#include <stddef.h>
void telemetry_init(void);
void telemetry_send(const char *json);
bool telemetry_mqtt_connected(void);

bool telemetry_get_ip(char *out,size_t length);
