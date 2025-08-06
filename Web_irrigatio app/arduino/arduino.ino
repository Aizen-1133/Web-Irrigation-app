const int sensorPins[3] = {A0, A1, A2};  // Analog pins for 3 soil moisture sensors
const int numSensors = 3;

unsigned long lastSendTime = 0;
const unsigned long sendInterval = 5000;  // Send data every 5 seconds

float lastAverageMoisture = 0;  // Store last average moisture

void setup() {
  Serial.begin(9600);
}

void loop() {
  int sumReadings = 0;
  
  // Read all 3 sensors and sum values
  for (int i = 0; i < numSensors; i++) {
    int sensorValue = analogRead(sensorPins[i]);
    sumReadings += sensorValue;
  }
  
  // Calculate average
  lastAverageMoisture = sumReadings / (float)numSensors;

  // Send average every sendInterval
  if (millis() - lastSendTime >= sendInterval) {
    lastSendTime = millis();

    Serial.println(lastAverageMoisture);  // Send average as a float
  }

  delay(1000);  // Read sensors every 1 second (adjust as needed)
}
