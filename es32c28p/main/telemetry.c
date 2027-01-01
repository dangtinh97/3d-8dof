#include "telemetry.h"
#include "lan_web.h"
#include "sdkconfig.h"
#include "esp_log.h"
#include "esp_event.h"
#include "esp_netif.h"
#include "esp_wifi.h"
#include "mqtt_client.h"
#include <stdio.h>
#include <string.h>
#include <stdatomic.h>
static const char *TAG="TELEMETRY";
static esp_mqtt_client_handle_t mqtt;
static atomic_bool connected;
static atomic_uint ip_addr;
static void mqtt_event(void *args,esp_event_base_t base,int32_t id,void *data){
    (void)args;(void)base;(void)data;
    if(id==MQTT_EVENT_CONNECTED){atomic_store(&connected,true);ESP_LOGI(TAG,"MQTT telemetry connected");}
    else if(id==MQTT_EVENT_DISCONNECTED){atomic_store(&connected,false);ESP_LOGW(TAG,"MQTT disconnected");}
}
static void wifi_event(void *args,esp_event_base_t base,int32_t id,void *data){
    (void)args;(void)data;
    if(base==WIFI_EVENT&&id==WIFI_EVENT_STA_START)esp_wifi_connect();
    else if(base==WIFI_EVENT&&id==WIFI_EVENT_STA_DISCONNECTED){
        wifi_event_sta_disconnected_t *event=(wifi_event_sta_disconnected_t *)data;
        atomic_store(&connected,false);atomic_store(&ip_addr,0);
        ESP_LOGW(TAG,"Wi-Fi disconnected reason=%u; reconnecting",event?event->reason:0);
        esp_wifi_connect();
    }else if(base==IP_EVENT&&id==IP_EVENT_STA_GOT_IP){
        ip_event_got_ip_t *event=(ip_event_got_ip_t *)data;
        atomic_store(&ip_addr,event->ip_info.ip.addr);
        ESP_LOGI(TAG,"LAN dashboard http://" IPSTR,IP2STR(&event->ip_info.ip));
        lan_web_start();
        if(mqtt)return;
        const esp_mqtt_client_config_t cfg={
            .broker.address.uri=CONFIG_ROBOT_MQTT_URI,
            .credentials.username=CONFIG_ROBOT_MQTT_USERNAME[0]?CONFIG_ROBOT_MQTT_USERNAME:NULL,
            .credentials.authentication.password=CONFIG_ROBOT_MQTT_PASSWORD[0]?CONFIG_ROBOT_MQTT_PASSWORD:NULL,
            .network.reconnect_timeout_ms=5000,
            .buffer.size=2048
        };
        mqtt=esp_mqtt_client_init(&cfg);
        if(mqtt){esp_mqtt_client_register_event(mqtt,ESP_EVENT_ANY_ID,mqtt_event,NULL);esp_mqtt_client_start(mqtt);}
    }
}
void telemetry_init(void){
    if(!CONFIG_ROBOT_WIFI_SSID[0]){
        ESP_LOGI(TAG,"USB telemetry enabled; configure Wi-Fi in menuconfig for MQTT");
        return;
    }
    esp_err_t err=esp_netif_init();
    if(err!=ESP_OK&&err!=ESP_ERR_INVALID_STATE)goto fail;
    err=esp_event_loop_create_default();
    if(err!=ESP_OK&&err!=ESP_ERR_INVALID_STATE)goto fail;
    if(!esp_netif_create_default_wifi_sta()){ESP_LOGW(TAG,"Wi-Fi netif init failed");return;}
    wifi_init_config_t init=WIFI_INIT_CONFIG_DEFAULT();
    if((err=esp_wifi_init(&init))!=ESP_OK)goto fail;
    if((err=esp_event_handler_register(WIFI_EVENT,ESP_EVENT_ANY_ID,wifi_event,NULL))!=ESP_OK)goto fail;
    if((err=esp_event_handler_register(IP_EVENT,IP_EVENT_STA_GOT_IP,wifi_event,NULL))!=ESP_OK)goto fail;
    wifi_config_t wifi={0};
    if(strlen(CONFIG_ROBOT_WIFI_SSID)>=sizeof(wifi.sta.ssid)||strlen(CONFIG_ROBOT_WIFI_PASSWORD)>=sizeof(wifi.sta.password)){
        ESP_LOGW(TAG,"Wi-Fi SSID/password too long");return;
    }
    memcpy(wifi.sta.ssid,CONFIG_ROBOT_WIFI_SSID,strlen(CONFIG_ROBOT_WIFI_SSID));
    memcpy(wifi.sta.password,CONFIG_ROBOT_WIFI_PASSWORD,strlen(CONFIG_ROBOT_WIFI_PASSWORD));
    // The robot uses the fixed 2.4 GHz home WLAN. Make the security policy
    // explicit and leave PMF optional for compatibility with WPA2 routers.
    wifi.sta.scan_method=WIFI_ALL_CHANNEL_SCAN;
    wifi.sta.sort_method=WIFI_CONNECT_AP_BY_SIGNAL;
    wifi.sta.threshold.authmode=WIFI_AUTH_WPA2_PSK;
    wifi.sta.pmf_cfg.capable=true;
    wifi.sta.pmf_cfg.required=false;
    if((err=esp_wifi_set_storage(WIFI_STORAGE_RAM))!=ESP_OK)goto fail;
    if((err=esp_wifi_set_mode(WIFI_MODE_STA))!=ESP_OK)goto fail;
    if((err=esp_wifi_set_config(WIFI_IF_STA,&wifi))!=ESP_OK)goto fail;
    if((err=esp_wifi_set_ps(WIFI_PS_NONE))!=ESP_OK)goto fail;
    if((err=esp_wifi_start())!=ESP_OK)goto fail;
    ESP_LOGI(TAG,"Wi-Fi starting for telemetry (publish only)");
    return;
fail:
    ESP_LOGW(TAG,"Wi-Fi telemetry unavailable: %s",esp_err_to_name(err));
}
void telemetry_send(const char *json){
    lan_web_record(json);
    printf("AI_DATA %s\n",json);
    // QoS0, non-retained, only while connected; never block control awaiting a broker.
    if(atomic_load(&connected)&&mqtt)
        (void)esp_mqtt_client_enqueue(mqtt,CONFIG_ROBOT_MQTT_TOPIC,json,0,0,0,false);
}
bool telemetry_mqtt_connected(void){return atomic_load(&connected);}

bool telemetry_get_ip(char *out,size_t length){
    esp_ip4_addr_t address={.addr=atomic_load(&ip_addr)};
    if(!address.addr){if(length)out[0]=0;return false;}
    snprintf(out,length,IPSTR,IP2STR(&address));return true;
}
