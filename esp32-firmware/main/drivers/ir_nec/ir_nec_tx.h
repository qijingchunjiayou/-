#pragma once

#include "driver/rmt_tx.h"
#include "esp_err.h"
#include "ir_nec.h"
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

/** 初始化 NEC 红外发射，gpio 接发射模块 DATA 脚 */
esp_err_t ir_nec_tx_init(int gpio);

/** 发送一条标准 NEC 帧 */
esp_err_t ir_nec_tx_send(uint8_t address, uint8_t command);

/** 发送原始时序（mark/space 交替的微秒数组，长度2~510） */
esp_err_t ir_nec_tx_send_raw(const uint16_t *timings, int count);

/** 反初始化 */
esp_err_t ir_nec_tx_deinit(void);

#ifdef __cplusplus
}
#endif
