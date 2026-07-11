#pragma once

#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

/* NEC 红外协议时序（微秒） */
#define NEC_LEADER_MARK   9000
#define NEC_LEADER_SPACE  4500
#define NEC_BIT_MARK      560
#define NEC_BIT0_SPACE    560
#define NEC_BIT1_SPACE    1690
#define NEC_STOP_MARK     560
#define NEC_REPEAT_SPACE  2250

/** NEC 帧: address + ~address + command + ~command (共32位) */
typedef struct {
    uint8_t address;
    uint8_t command;
} nec_frame_t;

#ifdef __cplusplus
}
#endif
