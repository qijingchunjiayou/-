#pragma once

#include "driver/uart.h"
#include "esp_err.h"

#ifdef __cplusplus
extern "C" {
#endif

/** TJC 串口屏初始化配置 */
typedef struct {
    uart_port_t uart_port;      // UART 端口号
    int tx_pin;                 // TX 引脚
    int rx_pin;                 // RX 引脚
    int baud_rate;              // 波特率（默认 9600）
} tjc_screen_config_t;

/** 默认配置：UART_NUM_1, TX=6, RX=7, 9600（参考项目引脚） */
#define TJC_SCREEN_CONFIG_DEFAULT() \
    ((tjc_screen_config_t){         \
        .uart_port = UART_NUM_1,    \
        .tx_pin = 6,                \
        .rx_pin = 7,                \
        .baud_rate = 9600,          \
    })

/** 初始化串口屏 */
void tjc_screen_init(const tjc_screen_config_t *cfg);

/** 发送指令（printf 风格，自动加 0xFF 0xFF 0xFF 结束符） */
void tjc_screen_send(const char *fmt, ...);

/** 在屏幕上显示温湿度 */
void tjc_screen_display(float temperature, float humidity);

#ifdef __cplusplus
}
#endif
