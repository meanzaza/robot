import zmq
import time
from pyfirmata2 import Arduino
import threading

# Connect to Arduino
board = Arduino('COM4')  # Update this to your port
servo_pin_right = board.get_pin('d:6:s')
servo_pin_left = board.get_pin('d:5:s')
servo_pin_base = board.get_pin('d:9:s')
servo_pin_grip = board.get_pin('d:2:s')\

# Initial angles
angle_left = 90
angle_right = 90
angle_base = 90
angle_grip = 90
delay_per_step = 0.01
angle_step = 1

# ─────────── Servo Control Functions ───────────

def move_servos(target_angle, step_delay=0.02, step_size=1):
    global angle_left, angle_right

    # Clamp target
    target_angle = max(0, min(180, target_angle))
    target_left = target_angle
    target_right = 180 - target_angle

    step_direction_left = 1 if target_left > angle_left else -1
    step_direction_right = 1 if target_right > angle_right else -1

    # Move left servo
    for angle in range(angle_left, target_left + step_direction_left, step_direction_left):
        angle = max(0, min(180, angle))
        servo_pin_left.write(angle)
        time.sleep(step_delay)
    angle_left = target_left

    # Move right servo
    for angle in range(angle_right, target_right + step_direction_right, step_direction_right):
        angle = max(0, min(180, angle))
        servo_pin_right.write(angle)
        time.sleep(step_delay)
    angle_right = target_right

    print(f"MOVED TO → L: {angle_left}, R: {angle_right}")


def rotate_to(target_angle, step_delay=0.02, step_size=1):
    global angle_base
    target_angle = max(0, min(180, target_angle))  # Clamp between 0-180
    step = step_size if target_angle > angle_base else -step_size

    for angle in range(angle_base, target_angle + step, step):
        angle = max(0, min(180, angle))  # Safety clamp
        board.digital[servo_pin_base].write(angle)
        time.sleep(step_delay)

    angle_base = target_angle
    print(f"ROTATED TO → {angle_base}")

def control_grip(direction):
    global angle_grip
    step_delay = 0.02
    step = 1

    if direction == "open":
        step = -step
        target_angle = 0
    elif direction == "close":
        step =step
        target_angle = 180

    for angle in range(angle_grip, target_angle + step, step):
        angle = max(0, min(180, angle))  # Safety clamp
        board.digital[servo_pin_base].write(angle)
        time.sleep(step_delay)

# ─────────── ZMQ Receive Thread ───────────
def zmq_listener():
    context = zmq.Context()
    socket = context.socket(zmq.SUB)
    socket.connect("tcp://localhost:5555")  # Replace with IP/Port as needed
    socket.setsockopt_string(zmq.SUBSCRIBE, "")  # Subscribe to all messages

location = (45,150,180)
color = ("","","")

while True:
    try:
        print(f"📩 ZMQ Received: {message}")
        for i in range(3):
            rotate_to(location(i), step_delay=0.02, step_size=1)
            time.sleep(0.5)
            message = socket.recv_string()
            color[i] = message

    except zmq.ZMQError:
        break

# ─────────── Start ZMQ Listener in Background ───────────
threading.Thread(target=zmq_listener, daemon=True).start()

# ─────────── Keep Main Loop Running ───────────
try:
    print("🤖 Ready to receive ZMQ commands")
    while True:
        time.sleep(0.1)

except KeyboardInterrupt:
    print("⛔ Interrupted by user")

finally:
    board.exit()
    print("🚪 Board disconnected")
