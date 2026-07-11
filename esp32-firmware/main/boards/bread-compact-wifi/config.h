#ifndef _BOARD_CONFIG_H_
#define _BOARD_CONFIG_H_

#include <driver/gpio.h>

#define AUDIO_INPUT_SAMPLE_RATE  16000
#define AUDIO_OUTPUT_SAMPLE_RATE 24000

// 如果使用 Duplex I2S 模式，请注释下面一行
// Simplex模式：麦克风和喇叭各用独立的I2S通道（推荐用于INMP441 + MAX98357）
#define AUDIO_I2S_METHOD_SIMPLEX

#ifdef AUDIO_I2S_METHOD_SIMPLEX

// ============================================================
// INMP441 麦克风引脚 (I2S Standard 模式, 32-bit, 左声道)
//   引脚来自组员参考项目: BCLK=41, WS=42, SD=2
//   INMP441 VDD → 3.3V    INMP441 L/R → GND (左声道)
// ============================================================
#define AUDIO_I2S_MIC_GPIO_WS   GPIO_NUM_42   // INMP441 WS  (字选信号)
#define AUDIO_I2S_MIC_GPIO_SCK  GPIO_NUM_41   // INMP441 SCK (位时钟)
#define AUDIO_I2S_MIC_GPIO_DIN  GPIO_NUM_2    // INMP441 SD  (数据输出)

// ============================================================
// MAX98357 I2S 喇叭输出引脚
//   因参考项目占用了 GPIO7/15/16，这里换到空闲引脚
//   暂时没接喇叭的话，程序仍可运行，只是听不到声音
// ============================================================
#define AUDIO_I2S_SPK_GPIO_DOUT GPIO_NUM_8    // 喇叭 DIN  (数据输入)
#define AUDIO_I2S_SPK_GPIO_BCLK GPIO_NUM_9    // 喇叭 BCLK (位时钟)
#define AUDIO_I2S_SPK_GPIO_LRCK GPIO_NUM_10   // 喇叭 LRC  (左右声道时钟)

#else

// Duplex 模式: 麦克风和喇叭共用一组 I2S 时钟
#define AUDIO_I2S_GPIO_WS    GPIO_NUM_42
#define AUDIO_I2S_GPIO_BCLK  GPIO_NUM_41
#define AUDIO_I2S_GPIO_DIN   GPIO_NUM_2
#define AUDIO_I2S_GPIO_DOUT  GPIO_NUM_8

#endif


#define BUILTIN_LED_GPIO        GPIO_NUM_48
#define BOOT_BUTTON_GPIO        GPIO_NUM_0
#define TOUCH_BUTTON_GPIO       GPIO_NUM_47
#define VOLUME_UP_BUTTON_GPIO   GPIO_NUM_40
#define VOLUME_DOWN_BUTTON_GPIO GPIO_NUM_39

// ============================================================
// OLED 显示屏 (I2C) — 原引脚 41/42 被 INMP441 占用，移到这里
// ============================================================
#define DISPLAY_SDA_PIN GPIO_NUM_11
#define DISPLAY_SCL_PIN GPIO_NUM_12
#define DISPLAY_WIDTH   128

#if CONFIG_OLED_SSD1306_128X32
#define DISPLAY_HEIGHT  32
#elif CONFIG_OLED_SSD1306_128X64
#define DISPLAY_HEIGHT  64
#elif CONFIG_OLED_SH1106_128X64
#define DISPLAY_HEIGHT  64
#define SH1106
#else
#error "OLED display type is not selected"
#endif

#define DISPLAY_MIRROR_X true
#define DISPLAY_MIRROR_Y true


// A MCP Test: Control a lamp
#define LAMP_GPIO GPIO_NUM_18

// ============================================================
// SHT30 温湿度传感器 (I2C) — 参考项目引脚
//   接线: VDD→3.3V, GND→GND, SDA→GPIO4, SCL→GPIO5
// ============================================================
#define SHT30_I2C_SDA_PIN     GPIO_NUM_4
#define SHT30_I2C_SCL_PIN     GPIO_NUM_5

// ============================================================
// IR NEC 红外收发 — 参考项目引脚
//   发射: GPIO21 (接红外发射管DATA脚)
//   接收: GPIO14 (接红外接收管OUT脚)
// ============================================================
#define IR_NEC_TX_GPIO        GPIO_NUM_21
#define IR_NEC_RX_GPIO        GPIO_NUM_14

// ============================================================
// TJC 串口屏 (UART) — 参考项目引脚
//   接线: TX→GPIO6, RX→GPIO7, VCC→5V, GND→GND
// ============================================================
#define TJC_UART_TX_PIN       GPIO_NUM_6
#define TJC_UART_RX_PIN       GPIO_NUM_7

// ============================================================
// LU6288 TTS 语音合成模块 (UART) — 参考项目引脚
//   接线: TX→GPIO15, RX→GPIO16, VCC→3.3V, GND→GND
// ============================================================
#define LU6288_UART_TX_PIN    GPIO_NUM_15
#define LU6288_UART_RX_PIN    GPIO_NUM_16

#endif // _BOARD_CONFIG_H_
