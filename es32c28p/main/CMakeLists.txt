idf_component_register(SRCS "main.c" "board.c" "servo.c" "protocol.c" "angle.c" "imu.c" "tilt.c" "policy_model.c" "calibration.c" "telemetry.c" "walk_guard.c" "lan_web.c"
                       INCLUDE_DIRS "."
                       EMBED_TXTFILES "dashboard.html"
                       REQUIRES driver esp_timer nvs_flash esp_wifi esp_event esp_netif mqtt esp_http_server)
