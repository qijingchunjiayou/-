#pragma once

#include "esp_err.h"
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

/** 红外接收回调: data=解码后的字节, len=字节数, raw=原始时序(us), raw_len=时序个数 */
typedef void (*ir_nec_rx_callback_t)(const uint8_t *data, int len,
                                     const uint16_t *raw, int raw_len);

/** 初始化红外接收器 */
esp_err_t ir_nec_rx_init(int gpio, ir_nec_rx_callback_t callback);

/** 反初始化 */
esp_err_t ir_nec_rx_deinit(void);

#ifdef __cplusplus
}
#endif
