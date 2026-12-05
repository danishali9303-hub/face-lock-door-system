#include <WiFi.h>
#include <PubSubClient.h>
#include <ESP32Servo.h>
#include <Wire.h>
#include <Adafruit_GFX.h>
#include <Adafruit_SSD1306.h>

const char* ssid = "YOUR_WIFI_SSID";
const char* password = "YOUR_WIFI_PASSWORD";
const char* mqtt_server = "192.168.X.X";

WiFiClient espClient;
PubSubClient client(espClient);
Servo doorServo;

#define SCREEN_WIDTH 128
#define SCREEN_HEIGHT 64
Adafruit_SSD1306 display(SCREEN_HEIGHT, SCREEN_WIDTH, &Wire, -1);

const int SERVO_PIN = 18;
const int LED_PIN = 4;
const int BUZZER_PIN = 5;

void setup_wifi() {
  delay(10);
  WiFi.begin(ssid, password);
  while (WiFi.status() != WL_CONNECTED) {
    delay(500);
  }
}

void callback(char* topic, byte* payload, unsigned int length) {
  String message = "";
  for (int i = 0; i < length; i++) {
    message += (char)payload[i];
  }
  if (message == "unlock") {
    display.clearDisplay();
    display.setCursor(0, 20);
    display.setTextSize(2);
    display.setTextColor(SSD1306_WHITE);
    display.println("GRANTED");
    display.display();
    
    doorServo.write(90);
    digitalWrite(LED_PIN, HIGH);
    delay(5000);
    doorServo.write(0);
    digitalWrite(LED_PIN, LOW);
    
    display.clearDisplay();
    display.display();
  } 
  else if (message == "deny") {
    display.clearDisplay();
    display.setCursor(0, 20);
    display.setTextSize(2);
    display.setTextColor(SSD1306_WHITE);
    display.println("DENIED");
    display.display();

    digitalWrite(LED_PIN, HIGH);
    digitalWrite(BUZZER_PIN, HIGH);
    delay(1000);
    digitalWrite(BUZZER_PIN, LOW);
    digitalWrite(LED_PIN, LOW);

    display.clearDisplay();
    display.display();
  }
}

void reconnect() {
  while (!client.connected()) {
    if (client.connect("ESP32Client")) {
      client.subscribe("door/cmd");
    } else {
      delay(5000);
    }
  }
}

void setup() {
  Serial.begin(115200);
  pinMode(LED_PIN, OUTPUT);
  pinMode(BUZZER_PIN, OUTPUT);
  
  doorServo.attach(SERVO_PIN);
  doorServo.write(0);

  display.begin(SSD1306_SWITCHCAPVCC, 0x3C);
  display.clearDisplay();

  setup_wifi();
  client.setServer(mqtt_server, 1883);
  client.setCallback(callback);
}

void loop() {
  if (!client.connected()) {
    reconnect();
  }
  client.loop();
}
