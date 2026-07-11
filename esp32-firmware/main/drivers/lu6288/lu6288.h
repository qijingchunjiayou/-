#pragma once

#include "driver/uart.h"
#include "esp_err.h"

#ifdef __cplusplus
extern "C" {
#endif

/** LU6288 TTS 初始化配置 */
typedef struct {
    uart_port_t uart_port;      // UART 端口号
    int tx_pin;                 // TX 引脚
    int rx_pin;                 // RX 引脚
    int baud_rate;              // 波特率（默认 9600）
} lu6288_config_t;

/** 默认配置：UART_NUM_2, TX=15, RX=16, 9600 */
#define LU6288_CONFIG_DEFAULT() \
    ((lu6288_config_t){         \
        .uart_port = UART_NUM_2,\
        .tx_pin = 15,           \
        .rx_pin = 16,           \
        .baud_rate = 9600,      \
    })

/** 初始化 LU6288 TTS 模块 */
esp_err_t lu6288_init(const lu6288_config_t *cfg);

/**
 * @brief 合成并播放语音（UTF-8 文本）
 *        实际协议: 发送 "<G>GBK文本" 到 LU6288
 */
esp_err_t lu6288_speak(const char *utf8_text);

/** 停止当前合成/播放 */
esp_err_t lu6288_stop(void);

#ifdef __cplusplus
}
#endif
