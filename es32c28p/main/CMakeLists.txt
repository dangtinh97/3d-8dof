idf_component_register(SRCS "main.c" "board.c" "servo.c" "protocol.c" "angle.c" "imu.c" "tilt.c"
                       INCLUDE_DIRS "."
                       REQUIRES driver esp_timer)
