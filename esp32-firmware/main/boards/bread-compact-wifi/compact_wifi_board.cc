#include "wifi_board.h"
#include "codecs/no_audio_codec.h"
#include "display/oled_display.h"
#include "system_reset.h"
#include "application.h"
#include "button.h"
#include "config.h"
#include "mcp_server.h"
#include "lamp_controller.h"
#include "led/single_led.h"
#include "assets/lang_config.h"

// 合并的外设驱动
#include "drivers/sht30/sht30.h"
#include "drivers/ir_nec/ir_nec_tx.h"
#include "drivers/ir_nec/ir_nec_rx.h"
#include "drivers/tjc_screen/tjc_screen.h"
#include "drivers/lu6288/lu6288.h"
#include "mcp/pc_control_tools.h"

#include <esp_log.h>
#include <driver/i2c.h>
#include <esp_lcd_panel_ops.h>
#include <esp_lcd_panel_vendor.h>

#ifdef SH1106
#include <esp_lcd_panel_sh1106.h>
#endif

#define TAG "CompactWifiBoard"

class CompactWifiBoard : public WifiBoard {
private:
    i2c_port_t display_i2c_port_ = I2C_NUM_0;
    esp_lcd_panel_io_handle_t panel_io_ = nullptr;
    esp_lcd_panel_handle_t panel_ = nullptr;
    Display* display_ = nullptr;
    Button boot_button_;
    Button touch_button_;
    Button volume_up_button_;
    Button volume_down_button_;

    void InitializeDisplayI2c() {
        i2c_config_t conf = {};
        conf.mode = I2C_MODE_MASTER;
        conf.sda_io_num = DISPLAY_SDA_PIN;
        conf.scl_io_num = DISPLAY_SCL_PIN;
        conf.sda_pullup_en = GPIO_PULLUP_ENABLE;
        conf.scl_pullup_en = GPIO_PULLUP_ENABLE;
        conf.master.clk_speed = 400000;
        ESP_ERROR_CHECK(i2c_param_config(display_i2c_port_, &conf));
        ESP_ERROR_CHECK(i2c_driver_install(display_i2c_port_, conf.mode, 0, 0, 0));
    }

    void InitializeSsd1306Display() {
        // SSD1306 config (v1 legacy API: scl_speed 已在 i2c_param_config 中设定)
        esp_lcd_panel_io_i2c_config_t io_config = {};
        io_config.dev_addr = 0x3C;
        io_config.control_phase_bytes = 1;
        io_config.dc_bit_offset = 6;
        io_config.lcd_cmd_bits = 8;
        io_config.lcd_param_bits = 8;

        ESP_ERROR_CHECK(esp_lcd_new_panel_io_i2c_v1((uint32_t)display_i2c_port_, &io_config, &panel_io_));

        ESP_LOGI(TAG, "Install SSD1306 driver");
        esp_lcd_panel_dev_config_t panel_config = {};
        panel_config.reset_gpio_num = -1;
        panel_config.bits_per_pixel = 1;

        esp_lcd_panel_ssd1306_config_t ssd1306_config = {
            .height = static_cast<uint8_t>(DISPLAY_HEIGHT),
        };
        panel_config.vendor_config = &ssd1306_config;

#ifdef SH1106
        ESP_ERROR_CHECK(esp_lcd_new_panel_sh1106(panel_io_, &panel_config, &panel_));
#else
        ESP_ERROR_CHECK(esp_lcd_new_panel_ssd1306(panel_io_, &panel_config, &panel_));
#endif
        ESP_LOGI(TAG, "SSD1306 driver installed");

        // Reset the display
        ESP_ERROR_CHECK(esp_lcd_panel_reset(panel_));
        if (esp_lcd_panel_init(panel_) != ESP_OK) {
            ESP_LOGE(TAG, "Failed to initialize display");
            display_ = new NoDisplay();
            return;
        }
        ESP_ERROR_CHECK(esp_lcd_panel_invert_color(panel_, false));

        // Set the display to on
        ESP_LOGI(TAG, "Turning display on");
        ESP_ERROR_CHECK(esp_lcd_panel_disp_on_off(panel_, true));

        display_ = new OledDisplay(panel_io_, panel_, DISPLAY_WIDTH, DISPLAY_HEIGHT, DISPLAY_MIRROR_X, DISPLAY_MIRROR_Y);
    }

    void InitializeButtons() {
        boot_button_.OnClick([this]() {
            auto& app = Application::GetInstance();
            if (app.GetDeviceState() == kDeviceStateStarting) {
                EnterWifiConfigMode();
                return;
            }
            app.ToggleChatState();
        });
        touch_button_.OnPressDown([this]() {
            Application::GetInstance().StartListening();
        });
        touch_button_.OnPressUp([this]() {
            Application::GetInstance().StopListening();
        });

        volume_up_button_.OnClick([this]() {
            auto codec = GetAudioCodec();
            auto volume = codec->output_volume() + 10;
            if (volume > 100) {
                volume = 100;
            }
            codec->SetOutputVolume(volume);
            GetDisplay()->ShowNotification(Lang::Strings::VOLUME + std::to_string(volume));
        });

        volume_up_button_.OnLongPress([this]() {
            GetAudioCodec()->SetOutputVolume(100);
            GetDisplay()->ShowNotification(Lang::Strings::MAX_VOLUME);
        });

        volume_down_button_.OnClick([this]() {
            auto codec = GetAudioCodec();
            auto volume = codec->output_volume() - 10;
            if (volume < 0) {
                volume = 0;
            }
            codec->SetOutputVolume(volume);
            GetDisplay()->ShowNotification(Lang::Strings::VOLUME + std::to_string(volume));
        });

        volume_down_button_.OnLongPress([this]() {
            GetAudioCodec()->SetOutputVolume(0);
            GetDisplay()->ShowNotification(Lang::Strings::MUTED);
        });
    }

    // 物联网初始化，逐步迁移到 MCP 协议
    void InitializeTools() {
        static LampController lamp(LAMP_GPIO);

        // ── SHT30 温湿度传感器 ──
        sht30_config_t sht30_cfg = {
            .i2c_port = I2C_NUM_1,
            .sda_pin = SHT30_I2C_SDA_PIN,
            .scl_pin = SHT30_I2C_SCL_PIN,
            .clk_speed_hz = 100000,
            .dev_addr = 0x44,
        };
        esp_err_t sht30_ret = sht30_init(&sht30_cfg);
        if (sht30_ret == ESP_OK) {
            ESP_LOGI(TAG, "SHT30 sensor ready");
        } else {
            ESP_LOGW(TAG, "SHT30 not connected (pin SDA=%d SCL=%d)", SHT30_I2C_SDA_PIN, SHT30_I2C_SCL_PIN);
        }

        // ── IR NEC 红外接收 (先于发射初始化，预留RMT通道) ──
        esp_err_t ir_rx_ret = ir_nec_rx_init(IR_NEC_RX_GPIO, GetIrLearnCallback());
        if (ir_rx_ret == ESP_OK) {
            ESP_LOGI(TAG, "IR NEC receiver ready on GPIO%d", IR_NEC_RX_GPIO);
            // 调试：读取 GPIO14 空闲电平（正常应为 HIGH）
            int gpio_level = gpio_get_level(IR_NEC_RX_GPIO);
            ESP_LOGI(TAG, "IR RX GPIO%d idle level = %d (%s)", IR_NEC_RX_GPIO, gpio_level,
                     gpio_level == 1 ? "HIGH-正常" : "LOW-异常！检查接线或模块");
        } else {
            ESP_LOGW(TAG, "IR NEC receiver not available on GPIO%d", IR_NEC_RX_GPIO);
        }

        // ── IR NEC 红外发射 ──
        esp_err_t ir_tx_ret = ir_nec_tx_init(IR_NEC_TX_GPIO);
        if (ir_tx_ret == ESP_OK) {
            ESP_LOGI(TAG, "IR NEC transmitter ready on GPIO%d", IR_NEC_TX_GPIO);
        } else {
            ESP_LOGW(TAG, "IR NEC transmitter not available on GPIO%d", IR_NEC_TX_GPIO);
        }

        // ── TJC 串口屏 ──
        tjc_screen_config_t tjc_cfg = {
            .uart_port = UART_NUM_1,
            .tx_pin = TJC_UART_TX_PIN,
            .rx_pin = TJC_UART_RX_PIN,
            .baud_rate = 9600,
        };
        tjc_screen_init(&tjc_cfg);
        tjc_screen_send("page 3");
        ESP_LOGI(TAG, "TJC screen ready on TX=%d RX=%d", TJC_UART_TX_PIN, TJC_UART_RX_PIN);

        // ── LU6288 TTS 语音合成 ──
        lu6288_config_t tts_cfg = {
            .uart_port = UART_NUM_2,
            .tx_pin = LU6288_UART_TX_PIN,
            .rx_pin = LU6288_UART_RX_PIN,
            .baud_rate = 9600,
        };
        esp_err_t tts_ret = lu6288_init(&tts_cfg);
        if (tts_ret == ESP_OK) {
            lu6288_speak("系统启动完成");
            ESP_LOGI(TAG, "LU6288 TTS ready on TX=%d RX=%d", LU6288_UART_TX_PIN, LU6288_UART_RX_PIN);
        } else {
            ESP_LOGW(TAG, "LU6288 TTS not available on TX=%d RX=%d", LU6288_UART_TX_PIN, LU6288_UART_RX_PIN);
        }
    }

public:
    CompactWifiBoard() :
        boot_button_(BOOT_BUTTON_GPIO),
        touch_button_(TOUCH_BUTTON_GPIO),
        volume_up_button_(VOLUME_UP_BUTTON_GPIO),
        volume_down_button_(VOLUME_DOWN_BUTTON_GPIO) {
        InitializeDisplayI2c();
        InitializeSsd1306Display();
        InitializeButtons();
        InitializeTools();
    }

    virtual Led* GetLed() override {
        static SingleLed led(BUILTIN_LED_GPIO);
        return &led;
    }

    virtual AudioCodec* GetAudioCodec() override {
#ifdef AUDIO_I2S_METHOD_SIMPLEX
        static NoAudioCodecSimplex audio_codec(AUDIO_INPUT_SAMPLE_RATE, AUDIO_OUTPUT_SAMPLE_RATE,
            AUDIO_I2S_SPK_GPIO_BCLK, AUDIO_I2S_SPK_GPIO_LRCK, AUDIO_I2S_SPK_GPIO_DOUT, AUDIO_I2S_MIC_GPIO_SCK, AUDIO_I2S_MIC_GPIO_WS, AUDIO_I2S_MIC_GPIO_DIN);
#else
        static NoAudioCodecDuplex audio_codec(AUDIO_INPUT_SAMPLE_RATE, AUDIO_OUTPUT_SAMPLE_RATE,
            AUDIO_I2S_GPIO_BCLK, AUDIO_I2S_GPIO_WS, AUDIO_I2S_GPIO_DOUT, AUDIO_I2S_GPIO_DIN);
#endif
        return &audio_codec;
    }

    virtual Display* GetDisplay() override {
        return display_;
    }
};

DECLARE_BOARD(CompactWifiBoard);
