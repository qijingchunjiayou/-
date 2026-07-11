#pragma once

#include "driver/i2c.h"
#include "esp_err.h"

#ifdef __cplusplus
extern "C" {
#endif

/** SHT30 初始化配置 */
typedef struct {
    i2c_port_t i2c_port;        // I2C 端口号
    int sda_pin;                // SDA 引脚
    int scl_pin;                // SCL 引脚
    uint32_t clk_speed_hz;      // I2C 时钟频率（默认 100000）
    uint8_t dev_addr;           // 设备地址（默认 0x44）
} sht30_config_t;

/** 默认配置：I2C_NUM_1, GPIO4(SDA), GPIO5(SCL), 100kHz, 0x44（参考项目引脚） */
#define SHT30_CONFIG_DEFAULT()  \
    ((sht30_config_t){          \
        .i2c_port = I2C_NUM_1,  \
        .sda_pin = 4,           \
        .scl_pin = 5,           \
        .clk_speed_hz = 100000, \
        .dev_addr = 0x44,       \
    })

typedef struct {
    float temperature;   // 摄氏度
    float humidity;      // 相对湿度 %
} sht30_data_t;

/** 初始化 SHT30 传感器 */
esp_err_t sht30_init(const sht30_config_t *cfg);

/** 读取一次温湿度数据 */
esp_err_t sht30_read(sht30_data_t *data);

#ifdef __cplusplus
}
#endif
