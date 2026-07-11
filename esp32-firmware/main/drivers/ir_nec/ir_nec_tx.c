#include "ir_nec_tx.h"
#include "esp_check.h"
#include "esp_log.h"
#include "freertos/FreeRTOS.h"

static const char *TAG = "ir_nec_tx";

static rmt_channel_handle_t tx_chan = NULL;
static rmt_encoder_handle_t copy_enc = NULL;
static rmt_symbol_word_t sym_buf[256];

/** 把 NEC 帧编码为 RMT 符号，返回符号数量 */
static int nec_encode(nec_frame_t frame, rmt_symbol_word_t *syms)
{
    int n = 0;

    /* 引导码: 9ms mark + 4.5ms space */
    syms[n].duration0 = NEC_LEADER_MARK;
    syms[n].level0 = 1;
    syms[n].duration1 = NEC_LEADER_SPACE;
    syms[n].level1 = 0;
    n++;

    /* 32位 NEC 帧: addr | ~addr | cmd | ~cmd, MSB first */
    uint32_t bits = frame.address
                  | ((uint8_t)~frame.address << 8)
                  | (frame.command << 16)
                  | ((uint8_t)~frame.command << 24);

    for (int b = 31; b >= 0; b--) {
        syms[n].duration0 = NEC_BIT_MARK;
        syms[n].level0 = 1;
        syms[n].duration1 = (bits >> b) & 1 ? NEC_BIT1_SPACE : NEC_BIT0_SPACE;
        syms[n].level1 = 0;
        n++;
    }

    /* 停止位: 560us mark */
    syms[n].duration0 = NEC_STOP_MARK;
    syms[n].level0 = 1;
    syms[n].duration1 = 0;
    syms[n].level1 = 0;
    n++;

    return n;
}

esp_err_t ir_nec_tx_init(int gpio)
{
    rmt_tx_channel_config_t tx_cfg = {
        .clk_src = RMT_CLK_SRC_DEFAULT,
        .gpio_num = gpio,
        .mem_block_symbols = 64,
        .resolution_hz = 1000000, // 1 MHz → 1 us/tick
        .trans_queue_depth = 4,
        .intr_priority = 0,
        .flags = {
            .invert_out = false,
            .with_dma = false,
            .io_loop_back = false,
            .io_od_mode = false,
        },
    };
    ESP_RETURN_ON_ERROR(
        rmt_new_tx_channel(&tx_cfg, &tx_chan),
        TAG, "rmt_new_tx_channel");

    rmt_copy_encoder_config_t copy_cfg = {};
    ESP_RETURN_ON_ERROR(
        rmt_new_copy_encoder(&copy_cfg, &copy_enc),
        TAG, "rmt_new_copy_encoder");

    ESP_RETURN_ON_ERROR(
        rmt_enable(tx_chan),
        TAG, "rmt_enable");

    ESP_LOGI(TAG, "initialized on GPIO%d (no carrier)", gpio);
    return ESP_OK;
}

esp_err_t ir_nec_tx_send(uint8_t address, uint8_t command)
{
    if (!tx_chan || !copy_enc) {
        return ESP_ERR_INVALID_STATE;
    }

    nec_frame_t frame = { .address = address, .command = command };
    int count = nec_encode(frame, sym_buf);

    rmt_transmit_config_t tx_cfg = {
        .loop_count = 0,
        .flags = { .eot_level = 0 },
    };

    return rmt_transmit(tx_chan, copy_enc, sym_buf,
                        count * sizeof(rmt_symbol_word_t), &tx_cfg);
}

esp_err_t ir_nec_tx_send_raw(const uint16_t *timings, int count)
{
    if (!tx_chan || !copy_enc || !timings || count < 2 || count > 510)
        return ESP_ERR_INVALID_ARG;

    int n = 0;
    for (int i = 0; i + 1 < count; i += 2) {
        sym_buf[n].level0 = 1;
        sym_buf[n].duration0 = timings[i];     // mark
        sym_buf[n].level1 = 0;
        sym_buf[n].duration1 = timings[i + 1]; // space
        n++;
    }
    // 处理奇数尾部 mark
    if (count & 1) {
        sym_buf[n].level0 = 1;
        sym_buf[n].duration0 = timings[count - 1];
        sym_buf[n].level1 = 0;
        sym_buf[n].duration1 = 0;
        n++;
    }

    rmt_transmit_config_t tx_cfg = {
        .loop_count = 0,
        .flags = { .eot_level = 0 },
    };
    return rmt_transmit(tx_chan, copy_enc, sym_buf,
                        n * sizeof(rmt_symbol_word_t), &tx_cfg);
}

esp_err_t ir_nec_tx_deinit(void)
{
    if (copy_enc) {
        rmt_del_encoder(copy_enc);
        copy_enc = NULL;
    }
    if (tx_chan) {
        rmt_disable(tx_chan);
        rmt_del_channel(tx_chan);
        tx_chan = NULL;
    }
    return ESP_OK;
}
