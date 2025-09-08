from ugot import ugot  # Thư viện điều khiển robot UGOT
import time  # Thư viện xử lý thời gian
import cv2  # Thư viện OpenCV cho xử lý ảnh
import numpy as np  # Thư viện NumPy để xử lý mảng

# Các hằng số đại diện cho các hướng di chuyển của robot
LEFT = 2       # Hằng số để quay trái
RIGHT = 3      # Hằng số để quay phải
FORWARD = 0    # Hằng số để đi thẳng
BACKWARD = 1   # Hằng số để đi lùi

# Các hằng số cho độ cao khung gầm của robot
BASE_HEIGHT = 4  # Độ cao mặc định của khung gầm (cm)
LOWER_HEIGHT = 3  # Độ cao khung gầm thấp hơn (cm)
UPPER_HEIGHT = 7  # Độ cao khung gầm cao hơn (cm)

# Khởi tạo robot và các cấu hình của nó
robot = ugot.UGOT()  # Tạo một đối tượng của robot UGOT
robot.initialize("192.168.31.151")  # Khởi tạo robot với địa chỉ IP đã cho
robot.open_camera()  # Mở camera của robot để chụp ảnh
robot.load_models(["line_recognition", "apriltag_qrcode", "color_recognition"])  # Tảai các mô hình nhận dạng
robot.set_track_recognition_line(0)  # Đặt nhận diện vạch theo chế độ một vạch (0: một vạch, 1: hai vạch)
robot.screen_clear()  # Xóa màn hình của robot
robot.screen_display_background(0)  # Đặt màu nền cho màn hình của robot

# Hàm để robot đi theo vạch trong một khoảng cách nhất định
def follow_line_for_distance(target_distance):
    speed = 5  # Đặt tốc độ mặc định của robot
    time_interval = 0.1  # Khoảng thời gian giữa các lần kiểm tra vị trí vạch
    traveled_distance = 0  # Khởi tạo khoảng cách đã đi được

    while traveled_distance < target_distance:  # Lặp lại cho đến khi robot đi hết khoảng cách yêu cầu
        line_info = robot.get_single_track_total_info()  # Lấy thông tin về vạch mà robot đang đi theo
        offset = line_info[0]  # Lấy giá trị lệch của vạch, giá trị từ -320 (trái) đến 320 (phải)

        if offset > 50:  # Nếu độ lệch lớn về bên phải
            robot.transform_turn_speed(LEFT, 4)  # Điều chỉnh quay trái
        elif offset < -50:  # Nếu độ lệch lớn về bên trái
            robot.transform_turn_speed(RIGHT, 4)  # Điều chỉnh quay phải
        else:  # Nếu độ lệch nhỏ, tiếp tục di chuyển thẳng
            robot.transform_move_speed(FORWARD, speed)
            traveled_distance += speed * time_interval  # Cập nhật khoảng cách đã đi được

        time.sleep(time_interval)  # Chờ khoảng thời gian trước khi kiểm tra tiếp

# Hàm để robot quay trái nhiều lần
def turn_robot_left():
    for _ in range(3):  # Lặp lại 3 lần để thực hiện nhiều lần quay nhỏ
        robot.transform_turn_speed_times(LEFT, 15, 2, 0)  # Quay trái với tốc độ và thời gian nhất định
        robot.transform_move_speed_times(FORWARD, 5, 5, 1)  # Đi thẳng sau mỗi lần quay

# Hàm để robot quay phải nhiều lần
def turn_robot_right():
    for _ in range(3):  # Lặp lại 3 lần để thực hiện nhiều lần quay nhỏ
        robot.transform_turn_speed_times(RIGHT, 15, 2, 0)  # Quay phải với tốc độ và thời gian nhất định
        robot.transform_move_speed_times(FORWARD, 5, 5, 1)  # Đi thẳng sau mỗi lần quay
    time.sleep(1)  # Chờ 1 giây sau khi quay

# Hàm để robot di chuyển tiến hoặc lùi dựa trên khoảng cách đã cho
def move_forward_or_backward(distance, speed):
    if distance > 0:  # Nếu khoảng cách là dương, di chuyển tiến
        robot.transform_move_speed_times(FORWARD, speed, distance, 1)
    else:  # Nếu khoảng cách là âm, di chuyển lùi
        robot.transform_move_speed_times(BACKWARD, speed, -distance, 1)

# Hàm để điều chỉnh vị trí của robot bằng PID khi đi theo vạch
def correct_line_offset():
    pid_controller = ugot.PID()  # Tạo bộ điều khiển PID
    pid_controller.set_pid(0.23, 0, 0)  # Cài đặt các giá trị PID (P, I, D)
    correction_duration = 5  # Cài đặt thời gian điều chỉnh
    start_time = time.time()  # Lưu thời gian bắt đầu

    while time.time() - start_time < correction_duration:  # Chạy vòng lặp trong khoảng thời gian đã chỉ định
        current_offset = pid_controller.update(robot.get_single_track_total_info()[0])  # Cập nhật giá trị lệch
        correction_value = round(current_offset)  # Làm tròn giá trị điều chỉnh để dễ xử lý

        if correction_value > 0:  # Nếu giá trị điều chỉnh dương (quay phải)
            robot.transform_turn_speed(RIGHT, int(correction_value * 0.5))  # Quay phải để điều chỉnh
        else:  # Nếu giá trị điều chỉnh âm (quay trái)
            robot.transform_turn_speed(LEFT, int(abs(correction_value * 0.5)))  # Quay trái để điều chỉnh

# Hàm để điều chỉnh vị trí robot dựa trên vị trí quả bóng vàng
def adjust_ball_offset():
    offset_threshold = 50  # Cài đặt ngưỡng điều chỉnh vị trí quả bóng
    start_time = time.time()  # Lưu thời gian bắt đầu
    adjustment_duration = 20  # Cài đặt thời gian cho điều chỉnh

    while True:
        if time.time() - start_time >= adjustment_duration:  # Dừng điều chỉnh sau thời gian đã đặt
            robot.transform_stop()  # Dừng robot
            break

        ball_info = robot.get_color_total_info()  # Lấy thông tin màu sắc và vị trí của quả bóng
        color, shape, x_pos, _ = ball_info[:4]  # Lấy màu sắc, hình dạng và tọa độ x của quả bóng

        if color == "Yellow" and shape == "Ball" and x_pos != -1:  # Nếu phát hiện quả bóng vàng
            if x_pos < (320 - offset_threshold):  # Nếu quả bóng lệch về bên trái, điều chỉnh phải
                robot.transform_turn_speed(LEFT, 5)
            elif x_pos > (320 + offset_threshold):  # Nếu quả bóng lệch về bên phải, điều chỉnh trái
                robot.transform_turn_speed(RIGHT, 5)
            else:  # Quả bóng ở giữa, dừng lại
                robot.transform_stop()
                break

# Hàm để di chuyển robot lên dốc cao
def move_up_steep_slope():
    robot.transform_set_chassis_height(6)  # Nâng khung gầm lên để vượt dốc
    time.sleep(1)
    robot.transform_adaption_control(True)  # Bật chế độ thích nghi để di chuyển dốc
    time.sleep(1)

    while True:
        ball_info = robot.get_color_total_info()  # Lấy thông tin vị trí quả bóng
        _, _, _, y_ball_pos = ball_info[:4]  # Lấy tọa độ y của quả bóng

        if y_ball_pos == -1 or y_ball_pos < 105:  # Nếu không phát hiện quả bóng hoặc bóng ở vị trí cao
            robot.transform_move_speed(FORWARD, 5)  # Di chuyển về phía trước
        else:
            robot.transform_stop()  # Dừng lại khi bóng trong phạm vi
            break

    robot.transform_adaption_control(False)  # Tắt chế độ thích nghi
    time.sleep(1)

# Hàm để xoay hình ảnh một góc nhất định
def rotate_image(image, angle):
    (height, width) = image.shape[:2]  # Lấy kích thước của hình ảnh
    center = (width // 2, height // 2)  # Tính tâm của hình ảnh
    rotation_matrix = cv2.getRotationMatrix2D(center, angle, 1.0)  # Tạo ma trận xoay
    rotated_image = cv2.warpAffine(image, rotation_matrix, (width, height))  # Áp dụng phép xoay
    return rotated_image  # Trả về hình ảnh đã xoay

# Hàm để tính thời gian ngủ dựa trên tốc độ khung hình
def adaptive_sleep(frame_rate):
    return 1.0 / frame_rate  # Tính thời gian ngủ dựa trên tốc độ khung hình



# Hàm để di chuyển robot lên dốc cao dựa trên dữ liệu con quay hồi chuyển
def move_up_steep_with_gyro():
    is_moving = True
    robot.transform_adaption_control(False)  # Tắt chế độ thích nghi

    while is_moving:
        current_tilt_angle = robot.read_gyro_data()[1]  # Đọc góc nghiêng của con quay hồi chuyển
        if current_tilt_angle >= 14:  # Nếu góc nghiêng vượt quá ngưỡng
            is_moving = False  # Dừng di chuyển
            robot.transform_stop()  # Dừng robot
        else:
            robot.transform_move_speed(FORWARD, 3)  # Di chuyển về phía trước nếu góc nghiêng nhỏ hơn ngưỡng

# Hàm để đi theo vạch trong một khoảng thời gian nhất định bằng cách sử dụng PID
def follow_line_for_time(target_time):
    pid_controller = ugot.PID()  # Tạo bộ điều khiển PID
    pid_controller.set_pid(0.23, 0, 0)  # Cài đặt các giá trị PID
    total_time = 0  # Khởi tạo bộ đếm thời gian
    time_interval = 0.015  # Cài đặt khoảng thời gian
    speed = 5  # Cài đặt tốc độ của robot

    while total_time < target_time:  # Chạy cho đến khi đạt thời gian mục tiêu
        current_offset = pid_controller.update(robot.get_single_track_total_info()[0])  # Lấy độ lệch của vạch
        if current_offset >= 0:  # Nếu độ lệch dương, quay phải
            robot.transform_move_turn(0, speed, RIGHT, int(current_offset * 0.5))
        else:  # Nếu độ lệch âm, quay trái
            robot.transform_move_turn(0, speed, LEFT, int(abs(current_offset * 0.5)))

        total_time += time_interval  # Tăng thời gian
        time.sleep(time_interval)  # Chờ khoảng thời gian giữa các bước

# Danh sách hành động cho các nhiệm vụ của robot, mỗi phần tử gồm một hàm và các tham số của nó

# == Action queue (đã sửa cú pháp) ==
action_queue = [
#     #  Khởi động
    (robot.transform_set_chassis_height, (4,)), 
    (robot.transform_adaption_control, (False,)),  
# #     # 1 -> 2
    (move_forward_or_backward, (18, 8)),
# #     # 2 -> 3
    (move_forward_or_backward, (146, 50)),

    (robot.transform_turn_speed_times, (LEFT, 40, 2, 0)),
    (move_forward_or_backward, (64, 35)),
    (robot.transform_turn_speed_times, (LEFT, 80, 1, 0)),
    (move_forward_or_backward, (57, 20)),
    (robot.transform_turn_speed_times, (LEFT, 40, 2, 0)),
    # 4-5
    (move_forward_or_backward, (25, 20)),
    (robot.transform_turn_speed_times, (RIGHT, 44, 2, 0)),
    (move_forward_or_backward, (26, 8)),
    (robot.transform_turn_speed_times, (RIGHT, 30, 2, 0)),
    (move_forward_or_backward, (5, 8)),
    (robot.transform_turn_speed_times, (RIGHT,27, 1, 0)),
    (robot.transform_set_chassis_height, (2,)), 
     (robot.transform_turn_speed_times, (LEFT,10, 1, 0)),
    (move_forward_or_backward, (127, 70)),
    (time.sleep, (2,)), 
      (robot.transform_set_chassis_height, (4,)), 
    (robot.transform_turn_speed_times, (RIGHT, 40, 2, 0)),
    (move_forward_or_backward, (33, 20)),
    (robot.transform_turn_speed_times, (RIGHT, 45, 2, 0)),

#     # 7 -> 8
    (move_forward_or_backward, (40, 20)),
    (robot.transform_turn_speed_times, (LEFT, 60, 1, 0)),
    (move_forward_or_backward, (25, 20)),
    (robot.transform_turn_speed_times, (RIGHT, 60, 1, 0)),
    (move_forward_or_backward, (20, 20)),
    (robot.transform_turn_speed_times, (LEFT, 88, 1, 0)),

    # 8 -> 9
    (move_forward_or_backward, (40, 20)),
    (time.sleep, (2,)), 
    (robot.transform_turn_speed_times, (LEFT, 40, 2, 0)),
    
    # ĐI TỚI 9, ĐI LÊN CẦU ĐỌC QR, ĐI TỚI 10,ĐI THẲNG TỚI 11
      (robot.transform_set_chassis_height, (2,)),  # Hạ khung gầm xuống 2
       (move_forward_or_backward, (75, 60)),  (time.sleep, (2,)), 
       (robot.transform_turn_speed_times, (LEFT, 40, 2, 0)),
# #  11/13
   (move_forward_or_backward, (120, 70)),
  (time.sleep, (2,)), 
   (robot.transform_turn_speed_times, (LEFT, 30, 2, 0)),
# # 12 ->14
#  (move_forward_or_backward, (44, 70)),
#   (move_forward_or_backward, (-44, 70)),
#    (robot.transform_turn_speed_times, (RIGHT, 45, 2, 0)),
# (move_forward_or_backward, (50, 70)),
#    (robot.transform_turn_speed_times, (LEFT, 45, 2, 0)),
# # 14-15
# (move_forward_or_backward, (78, 70)),
# (robot.transform_turn_speed_times, (LEFT, 45, 2, 0)),
# # 15-16
# (move_forward_or_backward, (83, 70)),
# (robot.transform_turn_speed_times, (RIGHT, 48, 2, 0)),
# # 16-17
# (move_forward_or_backward, (41, 30)),
# (robot.transform_turn_speed_times, (RIGHT, 46, 2, 0)),
# (move_forward_or_backward, (80, 30)),
# (robot.transform_turn_speed_times, (RIGHT, 360, 1, 0)),
# (robot.transform_set_chassis_height, (4,)),  # Đặt khung gầm lên 6 để vượt dốc
 
]
while True:
    if len(action_queue) > 0:  # Nếu còn yêu cầu hành động trong action queue
        action_function, parameters = action_queue.pop(0)  
    else:
        robot.transform_stop()  # Dừng robot khi hoàn thành tất cả các hành động
        break  

    if parameters is not None:  # Nếu có tham số, gọi hàm với tham số
        action_function(*parameters)
    else:  # Nếu không có tham số, chỉ gọi hàm
        action_function()