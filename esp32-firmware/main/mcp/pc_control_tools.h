#pragma once

#include "mcp_server.h"
#include "drivers/ir_nec/ir_nec_rx.h"

/**
 * @brief 多槽位红外学习槽位数量上限
 */
#define IR_MAX_SLOTS 16

/**
 * @brief 注册 ESP32 本地外设控制工具（红外、传感器、TTS）
 *
 * 红外工具（多槽位）：
 *   ir_learn(slot)      — 学习遥控器信号到指定槽位（10秒超时）
 *   ir_emit_slot(slot)  — 发射已学习槽位的红外信号
 *   ir_emit(addr, cmd)  — 发射标准NEC帧（兼容旧版）
 *   ir_list_slots()     — 列出所有已学习槽位
 *   ir_delete_slot(slot)— 删除指定槽位
 *
 * 传感器工具：
 *   sensor_temperature_humidity() — 读取SHT30温湿度
 *
 * TTS工具：
 *   tts_speak(text) — LU6288本地语音播报
 *
 * 这些工具让小智AI通过MCP协议调用ESP32的本地硬件
 */
void RegisterPcControlTools();

/**
 * @brief 获取红外学习回调函数指针，用于注册到 ir_nec_rx_init
 *
 * 必须在红外接收器初始化时传入（不能是 nullptr），
 * 否则 ir_learn 工具无法捕获学习到的红外信号。
 *
 * 回调会将数据写入当前正在学习的槽位（ir_slots[current_learning_slot]）。
 */
ir_nec_rx_callback_t GetIrLearnCallback();
