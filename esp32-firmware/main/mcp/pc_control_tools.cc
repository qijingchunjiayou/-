/**
 * ESP32 本地外设 MCP 工具（多槽位红外学习版）
 * - 红外学习/发射 (多槽位)
 * - SHT30 温湿度传感器
 * - LU6288 TTS 语音合成 (选配)
 *
 * 使用流程（空调控制）：
 *   1. 对着ESP32说"学习空调遥控器"
 *   2. 按提示依次学习：开机、关机、升温、降温、制冷、制热 等按键
 *   3. 学习完成后，直接说"打开空调""调到26度"即可
 */

#include "pc_control_tools.h"
#include "board.h"
#include "application.h"

#include <esp_log.h>
#include <cstring>
#include <string>
#include <cJSON.h>
#include "nvs_flash.h"
#include "nvs.h"

#define TAG "McpPcTools"
#define IR_NVS_NAMESPACE "ir_slots"

// ============================================================
// 红外驱动（之前合并的 drivers/ir_nec）
// ============================================================
extern "C" {
#include "drivers/ir_nec/ir_nec_tx.h"
#include "drivers/ir_nec/ir_nec_rx.h"
#include "drivers/sht30/sht30.h"
#include "drivers/lu6288/lu6288.h"
}

// ============================================================
// 多槽位红外学习系统
// ============================================================

#define IR_SLOT_NAME_MAX 32

struct ir_slot_t {
    char name[IR_SLOT_NAME_MAX];
    uint16_t raw[256];
    int count;
    bool learned;
};

static ir_slot_t ir_slots[IR_MAX_SLOTS];
static int ir_slot_count = 0;
static int ir_current_learning_slot = -1;  // -1 = 未在学习模式

// ── 初始化所有槽位 ──
static void ir_slots_init() {
    memset(ir_slots, 0, sizeof(ir_slots));
    ir_slot_count = 0;
    ir_current_learning_slot = -1;
}

// ── 从 NVS 加载所有槽位 ──
static void ir_slots_load_from_nvs() {
    nvs_handle_t handle;
    esp_err_t err = nvs_open(IR_NVS_NAMESPACE, NVS_READONLY, &handle);
    if (err != ESP_OK) {
        ESP_LOGW(TAG, "NVS: no saved IR slots (namespace not found)");
        return;
    }

    // 读取槽位数量
    uint8_t count = 0;
    err = nvs_get_u8(handle, "count", &count);
    if (err != ESP_OK || count == 0) {
        ESP_LOGI(TAG, "NVS: slot count = 0, nothing to load");
        nvs_close(handle);
        return;
    }
    if (count > IR_MAX_SLOTS) count = IR_MAX_SLOTS;

    // 逐个加载槽位
    int loaded = 0;
    for (int i = 0; i < count; i++) {
        char key_name[16], key_data[16], key_cnt[16];
        snprintf(key_name, sizeof(key_name), "name_%d", i);
        snprintf(key_data, sizeof(key_data), "data_%d", i);
        snprintf(key_cnt, sizeof(key_cnt), "cnt_%d", i);

        // 读取名称
        size_t name_len = IR_SLOT_NAME_MAX;
        err = nvs_get_str(handle, key_name, ir_slots[i].name, &name_len);
        if (err != ESP_OK) continue;

        // 读取时序数量
        uint16_t cnt = 0;
        err = nvs_get_u16(handle, key_cnt, &cnt);
        if (err != ESP_OK || cnt == 0 || cnt > 256) continue;

        // 读取时序数据
        size_t data_len = cnt * sizeof(uint16_t);
        err = nvs_get_blob(handle, key_data, ir_slots[i].raw, &data_len);
        if (err != ESP_OK) continue;

        ir_slots[i].count = cnt;
        ir_slots[i].learned = true;
        loaded++;
        ESP_LOGI(TAG, "NVS: loaded slot '%s' (%d timings)", ir_slots[i].name, cnt);
    }

    ir_slot_count = loaded;
    nvs_close(handle);
    ESP_LOGI(TAG, "NVS: loaded %d IR slots from flash", loaded);
}

// ── 保存所有槽位到 NVS ──
static void ir_slots_save_to_nvs() {
    nvs_handle_t handle;
    esp_err_t err = nvs_open(IR_NVS_NAMESPACE, NVS_READWRITE, &handle);
    if (err != ESP_OK) {
        ESP_LOGE(TAG, "NVS: failed to open namespace for writing");
        return;
    }

    // 先擦除全部旧数据
    nvs_erase_all(handle);

    // 写入槽位数量
    nvs_set_u8(handle, "count", (uint8_t)ir_slot_count);

    // 逐个写入槽位
    for (int i = 0; i < ir_slot_count; i++) {
        if (!ir_slots[i].learned || ir_slots[i].count <= 0) continue;

        char key_name[16], key_data[16], key_cnt[16];
        snprintf(key_name, sizeof(key_name), "name_%d", i);
        snprintf(key_data, sizeof(key_data), "data_%d", i);
        snprintf(key_cnt, sizeof(key_cnt), "cnt_%d", i);

        nvs_set_str(handle, key_name, ir_slots[i].name);
        nvs_set_u16(handle, key_cnt, (uint16_t)ir_slots[i].count);
        nvs_set_blob(handle, key_data, ir_slots[i].raw,
                     ir_slots[i].count * sizeof(uint16_t));
        ESP_LOGI(TAG, "NVS: saved slot '%s' (%d timings)", ir_slots[i].name, ir_slots[i].count);
    }

    nvs_commit(handle);
    nvs_close(handle);
    ESP_LOGI(TAG, "NVS: saved %d IR slots to flash", ir_slot_count);
}

// ── 查找槽位索引，-1 表示未找到 ──
static int ir_find_slot(const char* name) {
    for (int i = 0; i < ir_slot_count; i++) {
        if (strcmp(ir_slots[i].name, name) == 0) {
            return i;
        }
    }
    return -1;
}

// ── 红外接收回调：写入当前正在学习的槽位 ──
static void ir_learn_callback(const uint8_t *data, int len,
                              const uint16_t *raw, int raw_len)
{
    if (raw && raw_len > 0 && raw_len <= 256 && ir_current_learning_slot >= 0) {
        ir_slot_t& slot = ir_slots[ir_current_learning_slot];
        memcpy(slot.raw, raw, raw_len * sizeof(uint16_t));
        slot.count = raw_len;
        slot.learned = true;
        ESP_LOGI(TAG, "IR learned into slot '%s': %d timings", slot.name, raw_len);
    }
}

ir_nec_rx_callback_t GetIrLearnCallback() {
    return ir_learn_callback;
}

// ============================================================
// 注册所有 MCP 工具
// ============================================================

void RegisterPcControlTools() {
    auto& server = McpServer::GetInstance();
    ir_slots_init();
    ir_slots_load_from_nvs();  // 从 Flash 恢复已学习的槽位

    // ══════════════════════════════════════════════════════════
    // ir_learn — 学习红外信号到命名槽位（10秒超时）
    // ══════════════════════════════════════════════════════════
    server.AddTool(
        "ir_learn",
        "学习红外遥控器信号到指定槽位。学习时请将遥控器对准ESP32的接收头，在5秒内按下按钮。\n"
        "参数 slot 必填。空调常用槽位名：ac_power(开关) ac_temp_up(升温) ac_temp_down(降温) "
        "ac_cool(制冷) ac_heat(制热) ac_fan(送风) ac_dry(除湿)。\n"
        "槽位已存在则覆盖，不存在则自动创建（最多16个）。",
        PropertyList({
            Property("slot", kPropertyTypeString),
        }),
        [](const PropertyList& props) -> ReturnValue {
            std::string slot_name = props["slot"].value<std::string>();

            if (slot_name.empty()) {
                return std::string("错误：槽位名称不能为空。请指定槽位名，如 ir_learn slot=ac_power");
            }

            // 查找已有槽位
            int slot_idx = ir_find_slot(slot_name.c_str());
            if (slot_idx < 0) {
                if (ir_slot_count >= IR_MAX_SLOTS) {
                    return std::string("槽位已满（最多") +
                           std::to_string(IR_MAX_SLOTS) +
                           "个），请先调用 ir_delete_slot 删除不需要的槽位";
                }
                slot_idx = ir_slot_count++;
                strncpy(ir_slots[slot_idx].name, slot_name.c_str(), IR_SLOT_NAME_MAX - 1);
                ir_slots[slot_idx].name[IR_SLOT_NAME_MAX - 1] = '\0';
            }

            // 重置槽位状态，准备学习
            ir_slots[slot_idx].learned = false;
            ir_slots[slot_idx].count = 0;
            ir_current_learning_slot = slot_idx;

            ESP_LOGI(TAG, "Learning slot '%s' (idx=%d), waiting for IR signal...",
                     slot_name.c_str(), slot_idx);

            // 等待 5 秒（nec_rx_task 在后台持续接收）
            vTaskDelay(pdMS_TO_TICKS(5000));

            ir_current_learning_slot = -1;

            if (ir_slots[slot_idx].learned && ir_slots[slot_idx].count > 0) {
                ir_slots_save_to_nvs();  // 自动保存到 Flash
                return std::string("✅ 红外学习成功！槽位 '") + slot_name +
                       "' 已保存 " + std::to_string(ir_slots[slot_idx].count) +
                       " 个时序（已持久化到Flash）";
            }
            return std::string("❌ 红外学习超时（5秒），未检测到红外信号。"
                               "请确保遥控器对准ESP32的接收头，再试一次。");
        });

    // ══════════════════════════════════════════════════════════
    // ir_emit_slot — 发射已学习槽位的红外信号
    // ══════════════════════════════════════════════════════════
    server.AddTool(
        "ir_emit_slot",
        "发射指定槽位中已学习的红外信号。用于回放之前通过 ir_learn 学习的遥控器按键。\n"
        "典型用法：先通过 ir_list_slots 查看有哪些槽位，再调用此工具发射对应的红外信号。",
        PropertyList({
            Property("slot", kPropertyTypeString),
        }),
        [](const PropertyList& props) -> ReturnValue {
            std::string slot_name = props["slot"].value<std::string>();

            if (slot_name.empty()) {
                return std::string("错误：请指定槽位名称，如 ir_emit_slot slot=ac_power");
            }

            int slot_idx = ir_find_slot(slot_name.c_str());
            if (slot_idx < 0) {
                return std::string("❌ 未找到槽位 '") + slot_name +
                       "'。请先调用 ir_learn 学习红外信号。\n"
                       "可用 ir_list_slots 查看已有槽位。";
            }

            if (!ir_slots[slot_idx].learned || ir_slots[slot_idx].count <= 0) {
                return std::string("❌ 槽位 '") + slot_name +
                       "' 尚未学习红外信号。请先调用 ir_learn。";
            }

            esp_err_t ret = ir_nec_tx_send_raw(ir_slots[slot_idx].raw,
                                                ir_slots[slot_idx].count);
            if (ret == ESP_OK) {
                return std::string("✅ 红外已发射：槽位 '") + slot_name + "' (" +
                       std::to_string(ir_slots[slot_idx].count) + " timings)";
            }
            return std::string("❌ 红外发射失败，请检查红外发射模块是否连接");
        });

    // ══════════════════════════════════════════════════════════
    // ir_emit — 发射标准NEC帧（兼容旧版，用于简单设备）
    // ══════════════════════════════════════════════════════════
    server.AddTool(
        "ir_emit",
        "发射标准NEC红外信号。address=设备地址(0-255), command=命令码(0-255)。\n"
        "注意：大多数空调使用扩展协议，不适用此工具。请使用 ir_emit_slot 发射已学习的空调信号。\n"
        "此工具适用于红外LED灯、简单遥控开关等标准NEC设备。",
        PropertyList({
            Property("address", kPropertyTypeInteger, 0, 255),
            Property("command", kPropertyTypeInteger, 0, 255),
        }),
        [](const PropertyList& props) -> ReturnValue {
            int addr = props["address"].value<int>();
            int cmd = props["command"].value<int>();

            esp_err_t ret = ir_nec_tx_send((uint8_t)addr, (uint8_t)cmd);
            if (ret == ESP_OK) {
                char buf[64];
                snprintf(buf, sizeof(buf),
                         "✅ 红外NEC已发射：address=0x%02X, command=0x%02X", addr, cmd);
                return std::string(buf);
            }
            return std::string("❌ 红外发射失败，请检查红外模块是否连接");
        });

    // ══════════════════════════════════════════════════════════
    // ir_list_slots — 列出所有已学习槽位
    // ══════════════════════════════════════════════════════════
    server.AddTool(
        "ir_list_slots",
        "列出所有已学习的红外信号槽位及其状态。返回槽位名称、学习状态和时序数量。",
        PropertyList(),
        [](const PropertyList& props) -> ReturnValue {
            if (ir_slot_count == 0) {
                return std::string("📋 暂无已学习的红外槽位。\n"
                                   "请使用 ir_learn 学习遥控器信号，"
                                   "例如 ir_learn slot=ac_power。");
            }

            std::string result = "📋 已学习的红外槽位（共 " +
                                 std::to_string(ir_slot_count) + " 个）：\n";
            for (int i = 0; i < ir_slot_count; i++) {
                result += "  ";
                result += std::to_string(i + 1);
                result += ". ";
                result += ir_slots[i].name;
                if (ir_slots[i].learned) {
                    result += " ✅ 已学习（";
                    result += std::to_string(ir_slots[i].count);
                    result += " 时序）";
                } else {
                    result += " ⚠️ 未学习";
                }
                result += "\n";
            }
            return result;
        });

    // ══════════════════════════════════════════════════════════
    // ir_delete_slot — 删除指定槽位
    // ══════════════════════════════════════════════════════════
    server.AddTool(
        "ir_delete_slot",
        "删除指定的红外学习槽位。删除后槽位不可恢复，需要重新学习。",
        PropertyList({
            Property("slot", kPropertyTypeString),
        }),
        [](const PropertyList& props) -> ReturnValue {
            std::string slot_name = props["slot"].value<std::string>();

            int slot_idx = ir_find_slot(slot_name.c_str());
            if (slot_idx < 0) {
                return std::string("❌ 未找到槽位 '") + slot_name +
                       "'。请用 ir_list_slots 查看已有槽位。";
            }

            // 将后面的槽位前移
            for (int i = slot_idx; i < ir_slot_count - 1; i++) {
                ir_slots[i] = ir_slots[i + 1];
            }
            ir_slot_count--;

            // 如果正在学习被删槽位，取消学习
            if (ir_current_learning_slot == slot_idx) {
                ir_current_learning_slot = -1;
            } else if (ir_current_learning_slot > slot_idx) {
                ir_current_learning_slot--;
            }

            ir_slots_save_to_nvs();  // 自动保存到 Flash
            return std::string("✅ 已删除槽位 '") + slot_name + "'";
        });

    // ══════════════════════════════════════════════════════════
    // ir_delete_all_slots — 清空所有槽位
    // ══════════════════════════════════════════════════════════
    server.AddTool(
        "ir_delete_all_slots",
        "清空所有已学习的红外槽位。此操作不可撤销！",
        PropertyList(),
        [](const PropertyList& props) -> ReturnValue {
            int deleted = ir_slot_count;
            ir_slots_init();
            ir_slots_save_to_nvs();  // 同步清除 Flash
            return std::string("✅ 已清空所有 ") + std::to_string(deleted) +
                   " 个红外槽位";
        });

    // ══════════════════════════════════════════════════════════
    // ir_save_slots — 手动保存所有槽位到 Flash
    // ══════════════════════════════════════════════════════════
    server.AddTool(
        "ir_save_slots",
        "手动将所有已学习的红外槽位保存到Flash存储器，断电不丢失。"
        "正常情况下 ir_learn 和 ir_delete_slot 会自动保存，此工具用于手动触发。",
        PropertyList(),
        [](const PropertyList& props) -> ReturnValue {
            if (ir_slot_count == 0) {
                return std::string("⚠️ 没有可保存的槽位");
            }
            ir_slots_save_to_nvs();
            return std::string("✅ 已保存 ") + std::to_string(ir_slot_count) +
                   " 个槽位到 Flash";
        });

    // ══════════════════════════════════════════════════════════
    // ir_write_slot — 手动写入时序数据到槽位
    // ══════════════════════════════════════════════════════════
    server.AddTool(
        "ir_write_slot",
        "手动写入红外时序数据到指定槽位。不需要使用遥控器学习，直接将时序数值写入。\n"
        "timings 参数为逗号分隔的十进制时序值，例如从串口日志中复制的 IR 时序数据。\n"
        "典型用法：从串口日志复制 \"IR(199): 4309,4489,455,...\" 中的数值部分，\n"
        "然后调用 ir_write_slot slot=ac_off timings=\"4309,4489,455,1735,...\"",
        PropertyList({
            Property("slot", kPropertyTypeString),
            Property("timings", kPropertyTypeString),
        }),
        [](const PropertyList& props) -> ReturnValue {
            std::string slot_name = props["slot"].value<std::string>();
            std::string timings_str = props["timings"].value<std::string>();

            if (slot_name.empty()) {
                return std::string("错误：槽位名称不能为空");
            }
            if (timings_str.empty()) {
                return std::string("错误：时序数据不能为空");
            }

            // 解析逗号分隔的时序值
            uint16_t raw[256];
            int count = 0;
            const char* p = timings_str.c_str();
            while (*p && count < 256) {
                // 跳过空白和逗号
                while (*p == ' ' || *p == ',' || *p == '\n' || *p == '\r') p++;
                if (*p == '\0') break;

                // 解析数字
                char* end;
                long val = strtol(p, &end, 10);
                if (end == p) break;  // 解析失败
                if (val < 0 || val > 65535) val = 65535;
                raw[count++] = (uint16_t)val;
                p = end;
            }

            if (count < 2) {
                return std::string("错误：时序数据无效，至少需要2个值。请检查格式是否正确。");
            }

            // 查找或创建槽位
            int slot_idx = ir_find_slot(slot_name.c_str());
            if (slot_idx < 0) {
                if (ir_slot_count >= IR_MAX_SLOTS) {
                    return std::string("槽位已满（最多") +
                           std::to_string(IR_MAX_SLOTS) + "个）";
                }
                slot_idx = ir_slot_count++;
                strncpy(ir_slots[slot_idx].name, slot_name.c_str(), IR_SLOT_NAME_MAX - 1);
                ir_slots[slot_idx].name[IR_SLOT_NAME_MAX - 1] = '\0';
            }

            // 写入时序数据
            memcpy(ir_slots[slot_idx].raw, raw, count * sizeof(uint16_t));
            ir_slots[slot_idx].count = count;
            ir_slots[slot_idx].learned = true;
            ir_slots_save_to_nvs();

            return std::string("✅ 已手动写入槽位 '") + slot_name +
                   "'，共 " + std::to_string(count) + " 个时序（已保存到Flash）";
        });

    // ══════════════════════════════════════════════════════════
    // ir_dump_slot — 导出槽位的时序数据
    // ══════════════════════════════════════════════════════════
    server.AddTool(
        "ir_dump_slot",
        "导出指定槽位的原始时序数据，用于备份、分享或手动复制到其他设备。\n"
        "返回逗号分隔的时序值，可直接用于 ir_write_slot 的 timings 参数。",
        PropertyList({
            Property("slot", kPropertyTypeString),
        }),
        [](const PropertyList& props) -> ReturnValue {
            std::string slot_name = props["slot"].value<std::string>();

            int slot_idx = ir_find_slot(slot_name.c_str());
            if (slot_idx < 0) {
                return std::string("❌ 未找到槽位 '") + slot_name + "'";
            }
            if (!ir_slots[slot_idx].learned || ir_slots[slot_idx].count <= 0) {
                return std::string("❌ 槽位 '") + slot_name + "' 无数据";
            }

            std::string result = "槽位 '" + slot_name + "' (" +
                                 std::to_string(ir_slots[slot_idx].count) + " timings):\n";
            for (int i = 0; i < ir_slots[slot_idx].count; i++) {
                if (i > 0) result += ",";
                // 每 20 个值换行，便于阅读
                if (i > 0 && i % 20 == 0) result += "\n";
                result += std::to_string(ir_slots[slot_idx].raw[i]);
            }
            return result;
        });

    // ══════════════════════════════════════════════════════════
    // sensor_temperature_humidity — 读取温湿度
    // ══════════════════════════════════════════════════════════
    server.AddTool(
        "sensor_temperature_humidity",
        "读取SHT30温湿度传感器数据，返回当前温度和湿度。",
        PropertyList(),
        [](const PropertyList& props) -> ReturnValue {
            sht30_data_t data;
            esp_err_t ret = sht30_read(&data);
            if (ret == ESP_OK) {
                char buf[128];
                snprintf(buf, sizeof(buf),
                         "{\"temperature\": %.1f, \"humidity\": %.1f, \"unit\": \"celsius\"}",
                         data.temperature, data.humidity);
                return std::string(buf);
            }
            return std::string("传感器读取失败，请检查SHT30是否正确连接");
        });

    // ══════════════════════════════════════════════════════════
    // tts_speak — LU6288 本地TTS语音播报
    // ══════════════════════════════════════════════════════════
    server.AddTool(
        "tts_speak",
        "使用本地LU6288 TTS模块进行语音播报。如果TTS模块未连接，此工具无效。",
        PropertyList({
            Property("text", kPropertyTypeString, "要播报的文本内容（UTF-8中文）"),
        }),
        [](const PropertyList& props) -> ReturnValue {
            std::string text = props["text"].value<std::string>();
            esp_err_t ret = lu6288_speak(text.c_str());
            if (ret == ESP_OK) {
                return std::string("TTS播报成功: ") + text;
            }
            return std::string("TTS播报失败，LU6288模块可能未连接");
        });

    ESP_LOGI(TAG, "PC control tools registered: ir_learn, ir_write_slot, ir_emit_slot, ir_emit, ir_list_slots, ir_dump_slot, ir_delete_slot, ir_delete_all_slots, ir_save_slots, sensor_temperature_humidity, tts_speak");
}
