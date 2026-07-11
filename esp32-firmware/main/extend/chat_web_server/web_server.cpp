/**
 * 小智AI 聊天网页服务器
 * 在 ESP32 上运行 HTTP 服务器，实时展示语音对话内容。
 * 手机/电脑浏览器打开 http://<ESP32_IP>:9000 即可查看。
 *
 * 基于 moss-xiaozhi chat_web_server 移植
 */

#include <stdio.h>
#include <string.h>
#include <sys/param.h>
#include "esp_log.h"
#include "esp_http_server.h"
#include <esp_netif.h>
#include <string>
#include <freertos/FreeRTOS.h>
#include <freertos/semphr.h>
#include <esp_timer.h>

static const char* TAG = "chat_web";
static httpd_handle_t server = NULL;

// ── 消息队列 ──
#define MAX_MESSAGES 20

typedef struct {
    char role[16];
    char content[512];
    char type[16];
    uint32_t id;
    uint32_t timestamp;
} chat_message_t;

static chat_message_t message_queue[MAX_MESSAGES];
static int queue_head = 0;
static int queue_tail = 0;
static uint32_t message_id_counter = 0;
static SemaphoreHandle_t queue_mutex = NULL;

static void json_escape(const char* input, char* output, size_t output_size)
{
    size_t j = 0;
    for (size_t i = 0; input[i] && j < output_size - 1; i++) {
        switch (input[i]) {
            case '"':  if (j + 2 < output_size) { output[j++] = '\\'; output[j++] = '"'; } break;
            case '\\': if (j + 2 < output_size) { output[j++] = '\\'; output[j++] = '\\'; } break;
            case '\n': if (j + 2 < output_size) { output[j++] = '\\'; output[j++] = 'n'; } break;
            case '\r': if (j + 2 < output_size) { output[j++] = '\\'; output[j++] = 'r'; } break;
            case '\t': if (j + 2 < output_size) { output[j++] = '\\'; output[j++] = 't'; } break;
            default:   output[j++] = input[i]; break;
        }
    }
    output[j] = '\0';
}

void add_message(const char* role, const char* content, const char* type)
{
    if (!queue_mutex || !role || !content) return;

    xSemaphoreTake(queue_mutex, portMAX_DELAY);

    strncpy(message_queue[queue_tail].role, role, sizeof(message_queue[queue_tail].role) - 1);
    strncpy(message_queue[queue_tail].content, content, sizeof(message_queue[queue_tail].content) - 1);
    strncpy(message_queue[queue_tail].type, type ? type : "text", sizeof(message_queue[queue_tail].type) - 1);
    message_queue[queue_tail].id = ++message_id_counter;
    message_queue[queue_tail].timestamp = esp_timer_get_time() / 1000000;

    queue_tail = (queue_tail + 1) % MAX_MESSAGES;
    if (queue_tail == queue_head) {
        queue_head = (queue_head + 1) % MAX_MESSAGES;
    }

    xSemaphoreGive(queue_mutex);
}

static char* get_messages_json()
{
    if (!queue_mutex) return NULL;

    xSemaphoreTake(queue_mutex, portMAX_DELAY);

    int json_size = 200;
    int i = queue_head;
    while (i != queue_tail) {
        json_size += strlen(message_queue[i].content) * 3 + 200;
        i = (i + 1) % MAX_MESSAGES;
    }

    char* json = (char*)malloc(json_size);
    if (!json) {
        xSemaphoreGive(queue_mutex);
        return NULL;
    }

    strcpy(json, "{\"messages\":[");
    i = queue_head;
    int first = 1;
    while (i != queue_tail) {
        if (!first) strcat(json, ",");

        char escaped[1024];
        json_escape(message_queue[i].content, escaped, sizeof(escaped));

        snprintf(json + strlen(json), json_size - strlen(json),
                "{\"id\":%lu,\"role\":\"%s\",\"content\":\"%s\",\"type\":\"%s\",\"timestamp\":%lu}",
                message_queue[i].id, message_queue[i].role, escaped,
                message_queue[i].type, message_queue[i].timestamp);
        i = (i + 1) % MAX_MESSAGES;
        first = 0;
    }
    strcat(json, "]}");

    xSemaphoreGive(queue_mutex);
    return json;
}

const char* get_local_ip()
{
    static std::string ip;
    esp_netif_t* netif = esp_netif_get_handle_from_ifkey("WIFI_STA_DEF");
    if (netif) {
        esp_netif_ip_info_t ip_info;
        if (esp_netif_get_ip_info(netif, &ip_info) == ESP_OK) {
            char buf[16];
            snprintf(buf, sizeof(buf), IPSTR, IP2STR(&ip_info.ip));
            ip = buf;
        } else {
            ip = "0.0.0.0";
        }
    } else {
        ip = "0.0.0.0";
    }
    return ip.c_str();
}

// ── 网页 HTML ──
static const char* INDEX_HTML =
#include "chat_page.html"
;

// HTTP 处理器
static esp_err_t index_handler(httpd_req_t *req)
{
    httpd_resp_set_type(req, "text/html");
    httpd_resp_set_hdr(req, "Cache-Control", "public, max-age=3600");
    httpd_resp_set_hdr(req, "Access-Control-Allow-Origin", "*");
    return httpd_resp_send(req, INDEX_HTML, strlen(INDEX_HTML));
}

static esp_err_t api_messages_handler(httpd_req_t *req)
{
    char* json = get_messages_json();
    if (!json) {
        httpd_resp_send_err(req, HTTPD_500_INTERNAL_SERVER_ERROR, "Failed to get messages");
        return ESP_FAIL;
    }

    httpd_resp_set_type(req, "application/json");
    httpd_resp_set_hdr(req, "Cache-Control", "no-cache");
    httpd_resp_set_hdr(req, "Access-Control-Allow-Origin", "*");

    esp_err_t ret = httpd_resp_send(req, json, strlen(json));
    free(json);
    return ret;
}

void forward_chat_message(const char *role, const char *content, const char *type)
{
    add_message(role, content, type);
}

void start_web_server(void)
{
    if (server) {
        ESP_LOGI(TAG, "Already running");
        return;
    }

    queue_mutex = xSemaphoreCreateMutex();
    if (!queue_mutex) {
        ESP_LOGE(TAG, "Failed to create mutex");
        return;
    }

    httpd_config_t config = HTTPD_DEFAULT_CONFIG();
    config.server_port = 9000;
    config.max_uri_handlers = 4;
    config.stack_size = 4096;
    config.core_id = tskNO_AFFINITY;
    config.max_open_sockets = 3;
    config.lru_purge_enable = true;
    config.recv_wait_timeout = 2;
    config.send_wait_timeout = 2;

    if (httpd_start(&server, &config) != ESP_OK) {
        ESP_LOGE(TAG, "Failed to start server");
        vSemaphoreDelete(queue_mutex);
        queue_mutex = NULL;
        return;
    }

    httpd_uri_t index_uri = {
        .uri = "/",
        .method = HTTP_GET,
        .handler = index_handler,
        .user_ctx = NULL
    };
    httpd_register_uri_handler(server, &index_uri);

    httpd_uri_t api_uri = {
        .uri = "/api/messages",
        .method = HTTP_GET,
        .handler = api_messages_handler,
        .user_ctx = NULL
    };
    httpd_register_uri_handler(server, &api_uri);

    ESP_LOGI(TAG, "Chat web server started on http://%s:9000", get_local_ip());
}

void stop_web_server(void)
{
    if (server) {
        httpd_stop(server);
        server = NULL;
        ESP_LOGI(TAG, "Stopped");
    }
    if (queue_mutex) {
        vSemaphoreDelete(queue_mutex);
        queue_mutex = NULL;
    }
    queue_head = 0;
    queue_tail = 0;
}
