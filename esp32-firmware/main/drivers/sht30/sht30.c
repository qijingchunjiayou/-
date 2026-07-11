#include "sht30.h"
#include "esp_log.h"
#include <string.h>

static const char *TAG = "sht30";

/* 运行时配置（init 时保存） */
static i2c_port_t s_port;
static uint8_t s_addr;

#define SHT30_CMD_MEASURE_HIGH  0x2C
#define SHT30_CMD_MEASURE       0x06

static uint8_t sht30_crc8(const uint8_t *data, int len)
{
    uint8_t crc = 0xFF;
    for (int i = 0; i < len; i++) {
        crc ^= data[i];
        for (int j = 0; j < 8; j++) {
            if (crc & 0x80) {
                crc = (uint8_t)((crc << 1) ^ 0x31);
            } else {
                crc <<= 1;
            }
        }
    }
    return crc;
}

static esp_err_t sht30_soft_reset(void)
{
    i2c_cmd_handle_t handle = i2c_cmd_link_create();
    i2c_master_start(handle);
    i2c_master_write_byte(handle, (s_addr << 1) | I2C_MASTER_WRITE, true);
    i2c_master_write_byte(handle, 0x30, true);
    i2c_master_write_byte(handle, 0xA2, true);
    i2c_master_stop(handle);
    esp_err_t ret = i2c_master_cmd_begin(s_port, handle, pdMS_TO_TICKS(10));
    i2c_cmd_link_delete(handle);
    vTaskDelay(pdMS_TO_TICKS(2));
    return ret;
}

esp_err_t sht30_init(const sht30_config_t *cfg)
{
    if (!cfg) return ESP_ERR_INVALID_ARG;

    s_port = cfg->i2c_port;
    s_addr = cfg->dev_addr;

    i2c_config_t conf = {
        .mode = I2C_MODE_MASTER,
        .sda_io_num = cfg->sda_pin,
        .scl_io_num = cfg->scl_pin,
        .sda_pullup_en = GPIO_PULLUP_ENABLE,
        .scl_pullup_en = GPIO_PULLUP_ENABLE,
        .master.clk_speed = cfg->clk_speed_hz,
    };
    esp_err_t ret = i2c_param_config(s_port, &conf);
    if (ret != ESP_OK) {
        ESP_LOGE(TAG, "I2C param config failed: %s", esp_err_to_name(ret));
        return ret;
    }
    ret = i2c_driver_install(s_port, conf.mode, 0, 0, 0);
    if (ret != ESP_OK) {
        ESP_LOGE(TAG, "I2C driver install failed: %s", esp_err_to_name(ret));
        return ret;
    }

    sht30_soft_reset();

    ESP_LOGI(TAG, "Initialized on I2C%d GPIO%d(SDA) GPIO%d(SCL)",
             s_port, cfg->sda_pin, cfg->scl_pin);
    return ESP_OK;
}

static esp_err_t sht30_read_raw(uint8_t buf[6])
{
    uint8_t cmd[] = {SHT30_CMD_MEASURE_HIGH, SHT30_CMD_MEASURE};

    i2c_cmd_handle_t handle = i2c_cmd_link_create();
    i2c_master_start(handle);
    i2c_master_write_byte(handle, (s_addr << 1) | I2C_MASTER_WRITE, true);
    i2c_master_write(handle, cmd, sizeof(cmd), true);
    i2c_master_stop(handle);
    esp_err_t ret = i2c_master_cmd_begin(s_port, handle, pdMS_TO_TICKS(100));
    i2c_cmd_link_delete(handle);
    if (ret != ESP_OK) return ret;

    vTaskDelay(pdMS_TO_TICKS(20));

    handle = i2c_cmd_link_create();
    i2c_master_start(handle);
    i2c_master_write_byte(handle, (s_addr << 1) | I2C_MASTER_READ, true);
    i2c_master_read(handle, buf, 6, I2C_MASTER_LAST_NACK);
    i2c_master_stop(handle);
    ret = i2c_master_cmd_begin(s_port, handle, pdMS_TO_TICKS(100));
    i2c_cmd_link_delete(handle);
    return ret;
}

esp_err_t sht30_read(sht30_data_t *data)
{
    if (!data) return ESP_ERR_INVALID_ARG;

    uint8_t buf[6] = {0};

    esp_err_t ret = sht30_read_raw(buf);
    if (ret != ESP_OK) {
        ESP_LOGW(TAG, "First attempt failed: %s, resetting...", esp_err_to_name(ret));
        sht30_soft_reset();
        vTaskDelay(pdMS_TO_TICKS(10));
        ret = sht30_read_raw(buf);
        if (ret != ESP_OK) {
            ESP_LOGE(TAG, "Retry failed: %s", esp_err_to_name(ret));
            return ret;
        }
        ESP_LOGI(TAG, "Recovered after reset");
    }

    uint8_t temp_data[] = {buf[0], buf[1]};
    if (sht30_crc8(temp_data, 2) != buf[2]) {
        ESP_LOGE(TAG, "Temperature CRC mismatch");
        return ESP_ERR_INVALID_CRC;
    }
    uint8_t hum_data[] = {buf[3], buf[4]};
    if (sht30_crc8(hum_data, 2) != buf[5]) {
        ESP_LOGE(TAG, "Humidity CRC mismatch");
        return ESP_ERR_INVALID_CRC;
    }

    uint16_t temp_raw = ((uint16_t)buf[0] << 8) | buf[1];
    uint16_t hum_raw  = ((uint16_t)buf[3] << 8) | buf[4];

    data->temperature = -45.0f + 175.0f * (temp_raw / 65535.0f);
    data->humidity    = 100.0f * (hum_raw / 65535.0f);

    return ESP_OK;
}
