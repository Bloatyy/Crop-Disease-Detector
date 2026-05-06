/*
  Crop Disease Early Detection System
  ESP32-CAM Image Uploader
  
  Connections:
  - ESP32-CAM powered via Buck Converter (set to 5V) from 7V battery
  - FTDI programmer for flashing (GPIO0 -> GND during upload)
  - Remove GPIO0-GND jumper after flashing
  
  Board: AI Thinker ESP32-CAM
  Upload Speed: 115200
*/

#include "esp_camera.h"
#include <WiFi.h>
#include <HTTPClient.h>

// ========== CONFIGURE THESE ==========
const char* ssid     = "BB TOP FLOOR_5G";
const char* password = "9973206478";
const char* serverUrl = "http://192.168.0.110:5000/upload";
// =====================================

// AI Thinker ESP32-CAM pin map
#define PWDN_GPIO_NUM  32
#define RESET_GPIO_NUM -1
#define XCLK_GPIO_NUM   0
#define SIOD_GPIO_NUM  26
#define SIOC_GPIO_NUM  27
#define Y9_GPIO_NUM    35
#define Y8_GPIO_NUM    34
#define Y7_GPIO_NUM    39
#define Y6_GPIO_NUM    36
#define Y5_GPIO_NUM    21
#define Y4_GPIO_NUM    19
#define Y3_GPIO_NUM    18
#define Y2_GPIO_NUM     5
#define VSYNC_GPIO_NUM 25
#define HREF_GPIO_NUM  23
#define PCLK_GPIO_NUM  22

#define CAPTURE_INTERVAL_MS 10000  // Capture every 10 seconds

void setup() {
  Serial.begin(115200);
  Serial.println("Crop Disease Detector Starting...");

  // Camera config
  camera_config_t config;
  config.ledc_channel = LEDC_CHANNEL_0;
  config.ledc_timer   = LEDC_TIMER_0;
  config.pin_d0       = Y2_GPIO_NUM;
  config.pin_d1       = Y3_GPIO_NUM;
  config.pin_d2       = Y4_GPIO_NUM;
  config.pin_d3       = Y5_GPIO_NUM;
  config.pin_d4       = Y6_GPIO_NUM;
  config.pin_d5       = Y7_GPIO_NUM;
  config.pin_d6       = Y8_GPIO_NUM;
  config.pin_d7       = Y9_GPIO_NUM;
  config.pin_xclk     = XCLK_GPIO_NUM;
  config.pin_pclk     = PCLK_GPIO_NUM;
  config.pin_vsync    = VSYNC_GPIO_NUM;
  config.pin_href     = HREF_GPIO_NUM;
  config.pin_sscb_sda = SIOD_GPIO_NUM;
  config.pin_sscb_scl = SIOC_GPIO_NUM;
  config.pin_pwdn     = PWDN_GPIO_NUM;
  config.pin_reset    = RESET_GPIO_NUM;
  config.xclk_freq_hz = 20000000;
  config.pixel_format = PIXFORMAT_JPEG;
  config.frame_size   = FRAMESIZE_VGA;   // 640x480 — good balance
  config.jpeg_quality = 12;              // 0-63 lower = better quality
  config.fb_count     = 1;

  esp_err_t err = esp_camera_init(&config);
  if (err != ESP_OK) {
    Serial.printf("Camera init failed: 0x%x\n", err);
    return;
  }
  Serial.println("Camera ready.");

  // Connect WiFi
  WiFi.begin(ssid, password);
  Serial.print("Connecting to WiFi");
  while (WiFi.status() != WL_CONNECTED) {
    delay(500);
    Serial.print(".");
  }
  Serial.printf("\nConnected! IP: %s\n", WiFi.localIP().toString().c_str());
}

void loop() {
  if (WiFi.status() != WL_CONNECTED) {
    Serial.println("WiFi lost, reconnecting...");
    WiFi.reconnect();
    delay(5000);
    return;
  }

  captureAndUpload();
  delay(CAPTURE_INTERVAL_MS);
}

void captureAndUpload() {
  camera_fb_t* fb = esp_camera_fb_get();
  if (!fb) {
    Serial.println("Camera capture failed");
    return;
  }

  Serial.printf("Captured image: %u bytes\n", fb->len);

  HTTPClient http;
  http.begin(serverUrl);
  http.addHeader("Content-Type", "image/jpeg");

  int responseCode = http.POST(fb->buf, fb->len);
  if (responseCode > 0) {
    String response = http.getString();
    Serial.printf("Server response [%d]: %s\n", responseCode, response.c_str());
  } else {
    Serial.printf("Upload failed, error: %s\n", http.errorToString(responseCode).c_str());
  }

  http.end();
  esp_camera_fb_return(fb);
}
