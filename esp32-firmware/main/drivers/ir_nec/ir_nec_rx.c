#include "ir_nec_rx.h"
#include "esp_log.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "freertos/queue.h"
#include "driver/gpio.h"
#include "esp_timer.h"
#include <string.h>

static const char *TAG = "ir_nec_rx";

#define EDGE_BUF         256
#define IDLE_TIMEOUT_US  150000  // 150ms 无变化 = 帧结束

static ir_nec_rx_callback_t user_callback;
static int s_gpio;
static uint32_t s_edges[EDGE_BUF];
static int s_edge_count;
static int64_t s_last_edge_us;

static void IRAM_ATTR gpio_isr(void *arg)
{
    uint32_t now = (uint32_t)esp_timer_get_time(); // 微秒
    if (s_edge_count < EDGE_BUF) {
        s_edges[s_edge_count++] = now;
    }
    s_last_edge_us = now;
}

static void nec_rx_task(void *arg)
{
    // ── 所有变量声明（C89 兼容，放在函数/块顶部） ──
    int64_t last_check, now;
    int n, i;
    uint16_t raw[512];
    int raw_n;
    int32_t dur;
    uint8_t bytes[64];
    int bit_count, byte_len;
    uint8_t byte_val;
    int bits_in_byte;
    uint32_t mark, space;
    char hex[128];
    char buf[320];
    int pos, end, offset;

    ESP_LOGI(TAG, "GPIO%d IR receiver started", s_gpio);

    while (1) {
        // 等待第一个边沿
        s_edge_count = 0;
        s_last_edge_us = 0;

        while (s_edge_count == 0) {
            vTaskDelay(pdMS_TO_TICKS(50));
        }

        // 持续收集边沿直到空闲超时
        last_check = s_last_edge_us;
        while (1) {
            vTaskDelay(pdMS_TO_TICKS(20));
            now = esp_timer_get_time();
            if (s_last_edge_us == last_check) {
                if (now - s_last_edge_us > IDLE_TIMEOUT_US) break;
            } else {
                last_check = s_last_edge_us;
            }
        }

        n = s_edge_count;
        if (n < 2) continue;

        // 将边沿时间戳转换为时长
        raw_n = 0;
        for (i = 1; i < n && raw_n < 500; i++) {
            dur = (int32_t)(s_edges[i] - s_edges[i - 1]);
            if (dur <= 0 || dur > 65535) dur = 65535;
            raw[raw_n++] = (uint16_t)dur;
        }

        // 尝试 NEC 解码
        bit_count = 0;
        byte_len = 0;
        if (raw_n >= 2) {
            byte_val = 0;
            bits_in_byte = 0;

            for (i = 0; i < raw_n && bit_count < 512; i += 2) {
                if (i + 1 >= raw_n) break;
                mark = raw[i];
                space = raw[i + 1];

                // 检测引导码: ~9000 + ~4500
                if (bit_count == 0 && mark >= 4000 && mark <= 14000
                    && space >= 1500 && space <= 6000) {
                    continue;
                }

                // 解码数据位
                if (mark >= 200 && mark <= 1200) {
                    bit_count++;
                    byte_val = (byte_val << 1) | (space > 1000 ? 1 : 0);
                    bits_in_byte++;
                    if (bits_in_byte == 8 && byte_len < (int)sizeof(bytes)) {
                        bytes[byte_len++] = byte_val;
                        byte_val = 0;
                        bits_in_byte = 0;
                    }
                } else {
                    break;
                }
            }

            if (byte_len > 0) {
                pos = 0;
                for (i = 0; i < byte_len; i++) {
                    pos += snprintf(hex + pos, sizeof(hex) - pos,
                                    "0x%02X ", bytes[i]);
                }
                ESP_LOGI(TAG, "NEC(%d bits, %d bytes): %s", bit_count, byte_len, hex);
            }

            // 打印完整时序数据（每行30个值）
            ESP_LOGI(TAG, "IR(%d timings):", raw_n);
            for (offset = 0; offset < raw_n; offset += 30) {
                pos = 0;
                end = (offset + 30 < raw_n) ? offset + 30 : raw_n;
                for (i = offset; i < end; i++) {
                    pos += snprintf(buf + pos, sizeof(buf) - pos,
                                    "%s%u", (i == offset ? "" : ","), raw[i]);
                }
                ESP_LOGI(TAG, "  [%d-%d]: %s", offset, end - 1, buf);
            }

            // 回调
            if (user_callback) {
                if (byte_len > 0) {
                    user_callback(bytes, byte_len, raw, raw_n);
                } else {
                    user_callback(NULL, 0, raw, raw_n);
                }
            }
        }
    }
}

esp_err_t ir_nec_rx_init(int gpio, ir_nec_rx_callback_t callback)
{
    s_gpio = gpio;
    user_callback = callback;

    gpio_config_t io_cfg = {
        .pin_bit_mask = (1ULL << gpio),
        .mode = GPIO_MODE_INPUT,
        .pull_up_en = GPIO_PULLUP_DISABLE,
        .pull_down_en = GPIO_PULLDOWN_ENABLE,   // 适配反相输出模块（空闲=LOW）
        .intr_type = GPIO_INTR_ANYEDGE,
    };
    gpio_config(&io_cfg);

    gpio_install_isr_service(0);
    gpio_isr_handler_add(gpio, gpio_isr, NULL);

    BaseType_t ret = xTaskCreate(nec_rx_task, "nec_rx", 4096,
                                 NULL, tskIDLE_PRIORITY + 2, NULL);
    if (ret != pdPASS) {
        gpio_isr_handler_remove(gpio);
        return ESP_ERR_NO_MEM;
    }

    ESP_LOGI(TAG, "GPIO%d IR receiver ready", gpio);
    return ESP_OK;
}

esp_err_t ir_nec_rx_deinit(void)
{
    gpio_isr_handler_remove(s_gpio);
    return ESP_OK;
}
