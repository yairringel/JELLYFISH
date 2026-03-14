#include <Arduino.h>
#include <AccelStepper.h>

#define STEP_PIN 3
#define DIR_PIN 4

AccelStepper jellyfish(AccelStepper::DRIVER, STEP_PIN, DIR_PIN);

enum JellyState { IDLE, DIPPING, SNAPPING_UP, DRIFTING_UP, DRIFTING_DOWN };
JellyState currentState = IDLE; 

int cyclesRemaining = 0;

// Parameters for calibration (now mutable)
long dipPos = -800;     
long highPos = 4000;    
int fastAccel = 10000;  
int slowDecel = 1250;    
int returnSpeed = 800;
int maxSpeed = 6000;

// Parameters for JOG
int jogSteps = 100;     
int jogSpeed = 1000;    
int jogAccel = 2000;    

// Forward declarations
void startDipping();
void startSnappingUp();
void startDriftingUp();
void startDriftingDown();
void printParameters();
void setParameter(String cmd);

void setup() {
  Serial.begin(9600); 
  jellyfish.setMaxSpeed(maxSpeed);
  jellyfish.setAcceleration(jogAccel);
  
  Serial.println("System Ready.");
  Serial.println("Commands: 'G[n]' - Run n cycles, 'S' - STOP, 'P:param:value' - Set parameter");
  printParameters();
}

void printParameters() {
  Serial.print("PARAMS|DIP:"); Serial.print(dipPos);
  Serial.print("|HIGH:"); Serial.print(highPos);
  Serial.print("|FACCEL:"); Serial.print(fastAccel);
  Serial.print("|SDEC:"); Serial.print(slowDecel);
  Serial.print("|RSPD:"); Serial.print(returnSpeed);
  Serial.print("|MAXSPD:"); Serial.print(maxSpeed);
  Serial.print("|JSTEP:"); Serial.print(jogSteps);
  Serial.print("|JSPD:"); Serial.print(jogSpeed);
  Serial.print("|JACC:"); Serial.println(jogAccel);
}

void loop() {
  jellyfish.run();

  if (Serial.available() > 0) {
    String command = Serial.readStringUntil('\n');
    command.trim();
    
    if (command == "S" || command == "s") {
      cyclesRemaining = 0;
      currentState = IDLE;
      jellyfish.stop();
      Serial.println("!!! EMERGENCY STOP !!!");
    }
    
    else if (command.startsWith("G") || command.startsWith("g")) {
      if (currentState == IDLE) {
        int count = command.substring(1).toInt();
        cyclesRemaining = (count <= 0) ? 1 : count;
        Serial.print("Starting "); Serial.print(cyclesRemaining); Serial.println(" cycles.");
        startDipping();
      }
    }
    
    else if (command.startsWith("JOG") || command.startsWith("jog")) {
      if (currentState == IDLE) {
        int steps = command.substring(3).toInt();
        if (steps == 0) steps = jogSteps;
        jellyfish.setAcceleration(jogAccel);
        jellyfish.setMaxSpeed(jogSpeed);
        jellyfish.move(steps);
        Serial.print("Jogging "); Serial.print(steps); Serial.println(" steps.");
      }
    }
    
    else if (command.startsWith("P:")) {
      setParameter(command);
    }
    
    else if (command == "?") {
      printParameters();
    }
  }


  // --- State Machine ---
  switch (currentState) {
    case IDLE: break;

    case DIPPING: 
      if (jellyfish.distanceToGo() == 0) {
        startSnappingUp();
      }
      break;

    case SNAPPING_UP: 
      if (jellyfish.currentPosition() >= 0) {
        startDriftingUp();
      }
      break;

    case DRIFTING_UP: 
      if (jellyfish.distanceToGo() == 0) {
        cyclesRemaining--;
        startDriftingDown();
      }
      break;

    case DRIFTING_DOWN: 
      if (cyclesRemaining > 0 && jellyfish.currentPosition() <= 100) {
        Serial.println("Diving into next cycle...");
        startDipping(); 
      } 
      else if (jellyfish.distanceToGo() == 0) {
        currentState = IDLE;
        Serial.println("Sequence complete.");
      }
      break;
  }
}

void setParameter(String cmd) {
  // Format: P:DIP:-800 or P:HIGH:4000
  int first = cmd.indexOf(':');
  int second = cmd.indexOf(':', first + 1);
  
  if (first < 0 || second < 0) return;
  
  String param = cmd.substring(first + 1, second);
  int value = cmd.substring(second + 1).toInt();
  
  if (param == "DIP") {
    dipPos = value;
    Serial.print("Set DIP to "); Serial.println(dipPos);
  }
  else if (param == "HIGH") {
    highPos = value;
    Serial.print("Set HIGH to "); Serial.println(highPos);
  }
  else if (param == "FACCEL") {
    fastAccel = value;
    Serial.print("Set FACCEL to "); Serial.println(fastAccel);
  }
  else if (param == "SDEC") {
    slowDecel = value;
    Serial.print("Set SDEC to "); Serial.println(slowDecel);
  }
  else if (param == "RSPD") {
    returnSpeed = value;
    Serial.print("Set RSPD to "); Serial.println(returnSpeed);
  }
  else if (param == "MAXSPD") {
    maxSpeed = value;
    jellyfish.setMaxSpeed(maxSpeed);
    Serial.print("Set MAXSPD to "); Serial.println(maxSpeed);
  }
  else if (param == "JSTEP") {
    jogSteps = value;
    Serial.print("Set JSTEP to "); Serial.println(jogSteps);
  }
  else if (param == "JSPD") {
    jogSpeed = value;
    Serial.print("Set JSPD to "); Serial.println(jogSpeed);
  }
  else if (param == "JACC") {
    jogAccel = value;
    Serial.print("Set JACC to "); Serial.println(jogAccel);
  }
}

// --- Logic Functions ---

void startDipping() {
  currentState = DIPPING;
  jellyfish.setAcceleration(fastAccel);
  jellyfish.setMaxSpeed(4000);
  jellyfish.moveTo(dipPos); 
}

void startSnappingUp() {
  currentState = SNAPPING_UP;
  jellyfish.setAcceleration(fastAccel);
  jellyfish.setMaxSpeed(4500);
  jellyfish.moveTo(highPos);
}

void startDriftingUp() {
  currentState = DRIFTING_UP;
  jellyfish.setAcceleration(slowDecel); 
}

void startDriftingDown() {
  currentState = DRIFTING_DOWN;
  jellyfish.setAcceleration(400);
  jellyfish.setMaxSpeed(returnSpeed);
  jellyfish.moveTo(0);
}
