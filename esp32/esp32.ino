#include <WiFi.h>
#include <HTTPClient.h>
#include <ESP32Servo.h>   // ✅ ADDED

const char* ssid = "Firmware";
const char* password = "Solutions@12345";
const char* serverURL = "http://esskay-012024.live/plant/get_relay_status.php";

#define RELAY_FORWARD 22
#define RELAY_LEFT    21
#define RELAY_RIGHT   19
#define RELAY_STOP    18

int weed=4;
// ---------- WATER MOTOR ----------
#define WATER_RELAY   23

// ---------- SERVO ----------
#define SERVO_PIN 5  // Servo signal pin
Servo myServo;

int servoAngle = 0;
bool servoDir = true;
unsigned long lastServoMove = 0;
const int servoDelay = 25;   // speed

String lastValue = "";

// ---------------- VEHICLE ----------------
void vehicleStop() {
  digitalWrite(RELAY_FORWARD, LOW);
  digitalWrite(RELAY_LEFT, LOW);
  digitalWrite(RELAY_RIGHT, LOW);
  digitalWrite(RELAY_STOP, LOW);
}

void forward() {
  digitalWrite(RELAY_FORWARD, LOW);
  digitalWrite(RELAY_LEFT, HIGH);
  digitalWrite(RELAY_RIGHT, LOW);
  digitalWrite(RELAY_STOP, HIGH);
}

void left() {
  digitalWrite(RELAY_FORWARD, HIGH);
  digitalWrite(RELAY_LEFT, LOW);
  digitalWrite(RELAY_RIGHT, LOW);
  digitalWrite(RELAY_STOP, HIGH);
}

void right() {
  digitalWrite(RELAY_FORWARD, LOW);
  digitalWrite(RELAY_LEFT, HIGH);
  digitalWrite(RELAY_RIGHT, HIGH);
  digitalWrite(RELAY_STOP, LOW);
}

// ---------------- SERVO AUTO MOVE ----------------
void servoAutoMove() {
  
    myServo.write(0);
    delay(1000);
    myServo.write(90);
}

// ---------------- SETUP ----------------
void setup() {
  Serial.begin(115200);

  pinMode(weed, OUTPUT);

  pinMode(RELAY_FORWARD, OUTPUT);
  pinMode(RELAY_LEFT, OUTPUT);
  pinMode(RELAY_RIGHT, OUTPUT);
  pinMode(RELAY_STOP, OUTPUT);
  pinMode(WATER_RELAY, OUTPUT);

  digitalWrite(WATER_RELAY, LOW);

  digitalWrite(weed, LOW);

  
  vehicleStop();

  // ✅ SERVO INIT (ADDED)
  myServo.attach(SERVO_PIN);
  myServo.write(0);

  WiFi.begin(ssid, password);
  Serial.print("Connecting WiFi");

  while (WiFi.status() != WL_CONNECTED) {
    delay(500);
    Serial.print(".");
  }

  Serial.println("\n✅ WiFi Connected");
}

// ---------------- LOOP ----------------
void loop() {

  String val = get_value1();

     if (val == "2") {
      // 🚨 STOP VEHICLE + WATER ON + SERVO STOP
      vehicleStop();
     digitalWrite(WATER_RELAY, HIGH);
      delay(5000);
      digitalWrite(WATER_RELAY, LOW);
      Serial.println("⛔ Vehicle STOP | 💧 Weeder Motor ON | 🛑 Servo STOP");
    }

    else if (val == "1") {
      // 🚨 STOP VEHICLE + WATER ON + SERVO STOP
      vehicleStop();
     digitalWrite(weed, HIGH);
      delay(2000);
      digitalWrite(weed, LOW);
      Serial.println("⛔ Vehicle STOP | 💧 Weeder Motor ON | 🛑 Servo STOP");
    }
    else if (val == "0") {
      // 🚗 VEHICLE RUN + WATER OFF + SERVO MOVE
      digitalWrite(WATER_RELAY, LOW);
      forward();
      delay(500);
      vehicleStop();
      servoAutoMove();
      delay(500);
      digitalWrite(WATER_RELAY, HIGH);
      delay(5000);
      digitalWrite(WATER_RELAY, LOW);
      delay(500);
      Serial.println("🚗 Vehicle RUN | 💧 Water Motor ON | 🔄 Servo MOVING");
    }

   
  



  

  delay(20);   // small delay only
}

// ---------------- HTTP READ ----------------
String get_value1() {
  String payload = "0";

  if (WiFi.status() == WL_CONNECTED) {
    HTTPClient http;
    http.begin(serverURL);

    int code = http.GET();
    if (code > 0) {
      payload = http.getString();
      payload.trim();
    }

    http.end();
  }

  return payload;
}
