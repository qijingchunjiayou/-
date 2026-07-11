#include "lu6288.h"
#include "gen_gbk_table.h"
#include "esp_log.h"
#include <string.h>
#include <stdlib.h>

static const char *TAG = "lu6288";

static uart_port_t s_uart_port;

// ── GBK 转换 (二分查找映射表) ──────────────────────────────

static uint16_t unicode_to_gbk(uint32_t cp)
{
    // ASCII 直通
    if (cp < 0x80) return cp;

    // 二分查找 Unicode→GBK 映射表
    int lo = 0, hi = GBK_TABLE_SIZE - 1;
    while (lo <= hi) {
        int mid = lo + (hi - lo) / 2;
        uint16_t key = g_gbk_unicode[mid];
        if (key == (uint16_t)cp) {
            return g_gbk_code[mid];
        } else if (key < (uint16_t)cp) {
            lo = mid + 1;
        } else {
            hi = mid - 1;
        }
    }
    return 0xFFFF; // 未找到 → 输出 '?'
}

static int utf8_to_gbk(const char *utf8, uint8_t *gbk, int gbk_max)
{
    const uint8_t *p = (const uint8_t *)utf8;
    int out = 0;
    while (*p && out + 1 < gbk_max) {
        uint32_t cp;
        int len;
        if ((p[0] & 0x80) == 0) {
            cp = p[0]; len = 1;
        } else if ((p[0] & 0xE0) == 0xC0) {
            cp = ((uint32_t)(p[0] & 0x1F) << 6) | (p[1] & 0x3F); len = 2;
        } else if ((p[0] & 0xF0) == 0xE0) {
            cp = ((uint32_t)(p[0] & 0x0F) << 12) | ((uint32_t)(p[1] & 0x3F) << 6) | (p[2] & 0x3F); len = 3;
        } else {
            cp = '?'; len = 1;
        }
        uint16_t g = unicode_to_gbk(cp);
        if (g == 0xFFFF) {
            gbk[out++] = '?';
        } else if (g < 0x100) {
            gbk[out++] = (uint8_t)g;
        } else {
            if (out + 2 > gbk_max) break;
            gbk[out++] = (uint8_t)(g >> 8);
            gbk[out++] = (uint8_t)(g & 0xFF);
        }
        p += len;
    }
    return out;
}

// ── UART ────────────────────────────────────────────────────────

esp_err_t lu6288_init(const lu6288_config_t *cfg)
{
    if (!cfg) return ESP_ERR_INVALID_ARG;

    s_uart_port = cfg->uart_port;

    uart_config_t uart_cfg = {
        .baud_rate = cfg->baud_rate,
        .data_bits = UART_DATA_8_BITS,
        .parity    = UART_PARITY_DISABLE,
        .stop_bits = UART_STOP_BITS_1,
        .flow_ctrl = UART_HW_FLOWCTRL_DISABLE,
        .source_clk = UART_SCLK_DEFAULT,
    };
    esp_err_t ret = uart_driver_install(s_uart_port, 1024, 0, 0, NULL, 0);
    if (ret != ESP_OK) {
        ESP_LOGE(TAG, "UART driver install failed: %s", esp_err_to_name(ret));
        return ret;
    }
    ret = uart_param_config(s_uart_port, &uart_cfg);
    if (ret != ESP_OK) {
        ESP_LOGE(TAG, "UART param config failed: %s", esp_err_to_name(ret));
        return ret;
    }
    ret = uart_set_pin(s_uart_port, cfg->tx_pin, cfg->rx_pin, UART_PIN_NO_CHANGE, UART_PIN_NO_CHANGE);
    if (ret != ESP_OK) {
        ESP_LOGE(TAG, "UART set pin failed: %s", esp_err_to_name(ret));
        return ret;
    }
    ESP_LOGI(TAG, "Initialized GPIO%d(TX) GPIO%d(RX) @ %d baud",
             cfg->tx_pin, cfg->rx_pin, cfg->baud_rate);
    return ESP_OK;
}

// ── 公开 API ──────────────────────────────────────────────────

esp_err_t lu6288_speak(const char *utf8_text)
{
    if (!utf8_text || !*utf8_text) return ESP_ERR_INVALID_ARG;

    // UTF-8 → GBK 转换
    uint8_t gbk[768];
    int gbk_len = utf8_to_gbk(utf8_text, gbk, (int)sizeof(gbk));
    if (gbk_len <= 0) {
        ESP_LOGW(TAG, "GBK conversion produced empty output for: %s", utf8_text);
        return ESP_FAIL;
    }

    // LU6288 ASCII 协议: <G> + GBK payload
    int cmd_len = 3 + gbk_len;
    uint8_t *cmd = malloc(cmd_len);
    if (!cmd) return ESP_ERR_NO_MEM;

    cmd[0] = '<';
    cmd[1] = 'G';
    cmd[2] = '>';
    memcpy(&cmd[3], gbk, gbk_len);

    ESP_LOGI(TAG, "Speak: %s", utf8_text);
    int sent = uart_write_bytes(s_uart_port, cmd, cmd_len);
    free(cmd);

    if (sent != cmd_len) {
        ESP_LOGE(TAG, "UART send incomplete: %d/%d", sent, cmd_len);
        return ESP_FAIL;
    }
    ESP_LOGI(TAG, "Sent %d bytes OK (<G> + %d bytes GBK)", sent, gbk_len);
    return ESP_OK;
}

esp_err_t lu6288_stop(void)
{
    ESP_LOGI(TAG, "Stop (send <C>)");
    const char *stop_cmd = "<C>";
    int len = strlen(stop_cmd);
    int sent = uart_write_bytes(s_uart_port, stop_cmd, len);
    if (sent != len) {
        ESP_LOGE(TAG, "UART send incomplete: %d/%d", sent, len);
        return ESP_FAIL;
    }
    ESP_LOGI(TAG, "Stop command sent OK");
    return ESP_OK;
}
