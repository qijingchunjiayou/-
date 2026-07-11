#include "tjc_screen.h"
#include "esp_log.h"
#include "freertos/FreeRTOS.h"
#include <stdarg.h>
#include <stdio.h>
#include <string.h>

static const char *TAG = "tjc_screen";

static uart_port_t s_uart_port;

void tjc_screen_init(const tjc_screen_config_t *cfg)
{
    if (!cfg) return;

    s_uart_port = cfg->uart_port;

    uart_config_t uart_config = {
        .baud_rate = cfg->baud_rate,
        .data_bits = UART_DATA_8_BITS,
        .parity    = UART_PARITY_DISABLE,
        .stop_bits = UART_STOP_BITS_1,
        .flow_ctrl = UART_HW_FLOWCTRL_DISABLE,
        .source_clk = UART_SCLK_DEFAULT,
    };
    esp_err_t ret = uart_driver_install(s_uart_port, 256, 256, 0, NULL, 0);
    if (ret != ESP_OK) {
        ESP_LOGE(TAG, "UART driver install failed: %s", esp_err_to_name(ret));
        return;
    }
    ret = uart_param_config(s_uart_port, &uart_config);
    if (ret != ESP_OK) {
        ESP_LOGE(TAG, "UART param config failed: %s", esp_err_to_name(ret));
        return;
    }
    ret = uart_set_pin(s_uart_port, cfg->tx_pin, cfg->rx_pin, UART_PIN_NO_CHANGE, UART_PIN_NO_CHANGE);
    if (ret != ESP_OK) {
        ESP_LOGE(TAG, "UART set pin failed: %s", esp_err_to_name(ret));
        return;
    }
    ESP_LOGI(TAG, "Initialized on GPIO%d(TX) GPIO%d(RX) @ %d baud",
             cfg->tx_pin, cfg->rx_pin, cfg->baud_rate);
}

void tjc_screen_send(const char *fmt, ...)
{
    char buf[128];
    va_list args;
    va_start(args, fmt);
    int len = vsnprintf(buf, sizeof(buf) - 3, fmt, args);
    va_end(args);

    if (len < 0) {
        ESP_LOGE(TAG, "vsnprintf error");
        return;
    }
    if (len >= (int)(sizeof(buf) - 3)) {
        ESP_LOGE(TAG, "Command too long: %d", len);
        len = sizeof(buf) - 4;
    }

    // 追加陶晶驰结束符
    buf[len++] = 0xFF;
    buf[len++] = 0xFF;
    buf[len++] = 0xFF;

    int sent = uart_write_bytes(s_uart_port, buf, len);
    uart_wait_tx_done(s_uart_port, pdMS_TO_TICKS(50));

    // 读取屏幕响应
    uint8_t rx[64];
    int rx_len = 0;
    esp_err_t rx_ret = uart_get_buffered_data_len(s_uart_port, (size_t *)&rx_len);
    if (rx_ret == ESP_OK && rx_len > 0) {
        if (rx_len > (int)sizeof(rx)) rx_len = sizeof(rx);
        uart_read_bytes(s_uart_port, rx, rx_len, 0);
        char hex[128] = {0};
        for (int i = 0; i < rx_len && i * 3 < (int)sizeof(hex) - 3; i++) {
            snprintf(hex + i * 3, 4, "%02X ", rx[i]);
        }
        ESP_LOGI(TAG, "RX %d bytes: %s", rx_len, hex);
    }

    ESP_LOGI(TAG, "Sent %d bytes, first cmd: \"%.*s\"", sent, len - 3, buf);
}

void tjc_screen_display(float temperature, float humidity)
{
    tjc_screen_send("t2.txt=\"%.1f\"", temperature);
    tjc_screen_send("t3.txt=\"%.1f\"", humidity);
}
