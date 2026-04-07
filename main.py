# =====================================
# 项目3 成片微调版：
# 1. 多球系统
# 2. 球与球碰撞
# 3. 不同半径
# 4. 单球逃出后只移除自己
# 5. 所有球逃完后开始新一轮
# 6. 随机缺口
# 7. 录视频/成片导向微调：
#    - 墙碰撞更轻
#    - 球球碰撞适中
#    - 逃出最明显
#    - 画面更干净
#    - 颜色更统一
# =====================================

# ========= 1. 导入库 =========
import time
import pygame
import sys
import math
import random

# ========= 2. 初始化 pygame =========
pygame.init()

# ========= 3. 创建窗口 =========
WIDTH, HEIGHT = 800, 600
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("项目3 成片微调版")

# ========= 4. 创建拖尾图层 =========
fade_surface = pygame.Surface((WIDTH, HEIGHT))
fade_surface.set_alpha(38)   # 成片版：稍微更干净一点
fade_surface.fill((0, 0, 0))

# ========= 5. 圆环参数 =========
center_x = WIDTH // 2
center_y = HEIGHT // 2
circle_radius = 250

# ========= 6. 缺口参数 =========
gap_start = 0
gap_end = 0
GAP_SIZE = 54   # 成片版：略大，节奏更稳定

# ========= 7. 多球参数 =========
BALL_COUNT = 5
MIN_RADIUS = 8
MAX_RADIUS = 15

# ========= 8. 状态变量 =========
escaped_ball_count = 0
round_cleared = False
round_clear_time = 0

# ========= 9. 字体 =========
font = pygame.font.Font(None, 30)

# ========= 10. 帧率控制 =========
clock = pygame.time.Clock()

# =====================================
# ========= 11. 粒子系统 =========
# =====================================
particles = []
MAX_PARTICLES = 180   # 成片版：再保守一点，优先稳定流畅

def safe_add_particle(particle):
    """
    安全添加粒子，避免粒子过多导致掉帧
    """
    if len(particles) < MAX_PARTICLES:
        particles.append(particle)


def create_particles(x, y, color, nx, ny, strength=1.0, profile="ball"):
    """
    创建粒子特效

    profile:
    - wall   : 墙碰撞，最轻
    - ball   : 球球碰撞，中等
    - escape : 逃出，最明显
    """
    strength = max(0.5, min(strength, 8.0))
    base_angle = math.atan2(ny, nx)

    if profile == "wall":
        core_count = int(1 + strength * 0.5)
        spark_count = int(2 + strength * 0.8)
        core_speed_max = 2.1 + strength * 0.4
        spark_speed_max = 1.8 + strength * 0.4
        glow_enabled = False

    elif profile == "escape":
        core_count = int(5 + strength * 1.2)
        spark_count = int(8 + strength * 2.0)
        core_speed_max = 3.6 + strength * 0.7
        spark_speed_max = 3.0 + strength * 0.6
        glow_enabled = True

    else:  # ball
        core_count = int(2 + strength * 0.7)
        spark_count = int(4 + strength * 1.3)
        core_speed_max = 2.8 + strength * 0.5
        spark_speed_max = 2.3 + strength * 0.5
        glow_enabled = True

    # ---------- 白色核心粒子 ----------
    for _ in range(core_count):
        spread = random.uniform(-math.pi / 5, math.pi / 5)
        angle = base_angle + spread
        speed = random.uniform(1.5, core_speed_max)

        particle = {
            "x": x,
            "y": y,
            "prev_x": x,
            "prev_y": y,
            "vx": math.cos(angle) * speed,
            "vy": math.sin(angle) * speed,
            "life": random.randint(10, 18),
            "max_life": 18,
            "size": random.uniform(1.8, 3.4),
            "color": [255, 255, 255],
            "glow": glow_enabled
        }
        safe_add_particle(particle)

    # ---------- 彩色火花粒子 ----------
    for _ in range(spark_count):
        spread = random.uniform(-math.pi / 3, math.pi / 3)
        angle = base_angle + spread
        speed = random.uniform(0.9, spark_speed_max)

        particle = {
            "x": x,
            "y": y,
            "prev_x": x,
            "prev_y": y,
            "vx": math.cos(angle) * speed,
            "vy": math.sin(angle) * speed,
            "life": random.randint(14, 24),
            "max_life": 24,
            "size": random.uniform(1.4, 2.6),
            "color": color[:],
            "glow": False
        }
        safe_add_particle(particle)


def update_particles():
    """
    更新粒子
    """
    for particle in particles[:]:
        particle["prev_x"] = particle["x"]
        particle["prev_y"] = particle["y"]

        particle["x"] += particle["vx"]
        particle["y"] += particle["vy"]

        particle["vx"] *= 0.97
        particle["vy"] *= 0.97
        particle["vy"] += 0.03

        particle["size"] *= 0.95
        particle["life"] -= 1

        if particle["life"] <= 0 or particle["size"] < 0.5:
            particles.remove(particle)


def draw_particles(surface, offset_x=0, offset_y=0):
    """
    绘制粒子
    """
    for particle in particles:
        alpha = int(255 * (particle["life"] / particle["max_life"]))
        alpha = max(0, min(alpha, 255))
        size = max(1, int(particle["size"]))

        # ---------- 拖尾 ----------
        tail_surface = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        tail_alpha = alpha // 5

        pygame.draw.line(
            tail_surface,
            (*particle["color"], tail_alpha),
            (int(particle["prev_x"]) + offset_x, int(particle["prev_y"]) + offset_y),
            (int(particle["x"]) + offset_x, int(particle["y"]) + offset_y),
            max(1, size // 2)
        )
        surface.blit(tail_surface, (0, 0))

        # ---------- 光晕 ----------
        if particle["glow"]:
            glow_size = size * 2
            glow_surface = pygame.Surface((glow_size * 2, glow_size * 2), pygame.SRCALPHA)
            pygame.draw.circle(
                glow_surface,
                (255, 255, 255, alpha // 6),
                (glow_size, glow_size),
                glow_size
            )
            surface.blit(
                glow_surface,
                (particle["x"] - glow_size + offset_x, particle["y"] - glow_size + offset_y)
            )

        # ---------- 粒子本体 ----------
        particle_surface = pygame.Surface((size * 4, size * 4), pygame.SRCALPHA)
        pygame.draw.circle(
            particle_surface,
            (*particle["color"], alpha),
            (size * 2, size * 2),
            size
        )
        surface.blit(
            particle_surface,
            (particle["x"] - size * 2 + offset_x, particle["y"] - size * 2 + offset_y)
        )

# =====================================
# ========= 12. 冲击波系统 =========
# =====================================
shockwaves = []
MAX_SHOCKWAVES = 14

def create_shockwave(x, y, color, strength=1.0, profile="ball"):
    """
    创建冲击波
    """
    if len(shockwaves) >= MAX_SHOCKWAVES:
        return

    strength = max(0.5, min(strength, 8.0))

    if profile == "wall":
        radius = 3 + strength * 0.4
        max_radius = 10 + strength * 2.8
        width = 1
        life = 10

    elif profile == "escape":
        radius = 6 + strength * 0.8
        max_radius = 22 + strength * 4.8
        width = 3
        life = 15

    else:  # ball
        radius = 4 + strength * 0.6
        max_radius = 15 + strength * 3.8
        width = 2
        life = 12

    shockwave = {
        "x": x,
        "y": y,
        "radius": radius,
        "max_radius": max_radius,
        "life": life,
        "max_life": life,
        "color": color[:],
        "width": width
    }
    shockwaves.append(shockwave)


def update_shockwaves():
    """
    更新冲击波
    """
    for wave in shockwaves[:]:
        wave["radius"] += 1.6
        wave["life"] -= 1

        if wave["life"] <= 0 or wave["radius"] > wave["max_radius"]:
            shockwaves.remove(wave)


def draw_shockwaves(surface, offset_x=0, offset_y=0):
    """
    绘制冲击波
    """
    for wave in shockwaves:
        alpha = int(145 * (wave["life"] / wave["max_life"]))
        alpha = max(0, min(alpha, 255))

        radius = int(wave["radius"])
        size = radius * 2 + 10

        wave_surface = pygame.Surface((size, size), pygame.SRCALPHA)
        pygame.draw.circle(
            wave_surface,
            (*wave["color"], alpha),
            (size // 2, size // 2),
            radius,
            wave["width"]
        )

        surface.blit(
            wave_surface,
            (wave["x"] - size // 2 + offset_x, wave["y"] - size // 2 + offset_y)
        )

# =====================================
# ========= 13. 屏幕震动系统 =========
# =====================================
shake_timer = 0
shake_intensity = 0

def start_screen_shake(intensity, duration):
    """
    开始屏幕震动
    """
    global shake_timer, shake_intensity
    shake_timer = max(shake_timer, duration)
    shake_intensity = max(shake_intensity, intensity)


def update_screen_shake():
    """
    更新屏幕震动
    """
    global shake_timer, shake_intensity

    if shake_timer > 0:
        shake_timer -= 1

        current_intensity = max(0, round(shake_intensity))
        offset_x = random.randint(-current_intensity, current_intensity)
        offset_y = random.randint(-current_intensity, current_intensity)

        shake_intensity = max(0, shake_intensity - 0.32)
        return offset_x, offset_y

    return 0, 0

# =====================================
# ========= 14. 缺口系统 =========
# =====================================
def randomize_gap():
    """
    随机生成圆环缺口位置
    """
    global gap_start, gap_end
    gap_center = random.randint(0, 359)
    gap_start = (gap_center - GAP_SIZE // 2) % 360
    gap_end = (gap_center + GAP_SIZE // 2) % 360


def is_angle_in_gap(angle):
    """
    判断角度是否在缺口内
    """
    if gap_start <= gap_end:
        return gap_start <= angle <= gap_end
    else:
        return angle >= gap_start or angle <= gap_end

# =====================================
# ========= 15. 颜色系统 =========
# =====================================
PALETTE = [
    (255, 140, 140),
    (255, 190, 120),
    (255, 240, 140),
    (170, 255, 170),
    (140, 220, 255),
    (170, 180, 255),
    (230, 170, 255),
]

def random_soft_color():
    """
    从柔和色板中选择颜色
    成片版比纯随机 RGB 更统一
    """
    return list(random.choice(PALETTE))


def shift_color_softly():
    """
    碰撞后切换到柔和色板中的颜色
    """
    return random_soft_color()

# =====================================
# ========= 16. 球创建系统 =========
# =====================================
def create_ball():
    """
    创建一个球
    """
    radius = random.randint(MIN_RADIUS, MAX_RADIUS)

    ball = {
        "x": center_x + random.randint(-60, 60),
        "y": center_y + random.randint(-60, 60),
        "radius": radius,
        "vx": random.choice([-1, 1]) * random.uniform(2, 4),
        "vy": random.choice([-1, 1]) * random.uniform(2, 4),
        "color": random_soft_color()
    }
    return ball


def create_all_balls(count):
    """
    创建多个球
    """
    return [create_ball() for _ in range(count)]


balls = create_all_balls(BALL_COUNT)
randomize_gap()

# =====================================
# ========= 17. 辅助函数 =========
# =====================================
def move_ball(ball):
    """
    更新球的位置
    """
    ball["x"] += ball["vx"]
    ball["y"] += ball["vy"]


def mix_colors(color1, color2):
    """
    混合两个颜色
    """
    return [
        (color1[0] + color2[0]) // 2,
        (color1[1] + color2[1]) // 2,
        (color1[2] + color2[2]) // 2
    ]

# =====================================
# ========= 18. 特效触发 =========
# =====================================
def trigger_wall_collision_effect(ball, nx, ny, impact_strength):
    """
    墙碰撞特效：最轻，作为背景节拍
    """
    effect_strength = impact_strength * 0.35

    create_particles(ball["x"], ball["y"], ball["color"], nx, ny, effect_strength, profile="wall")
    create_shockwave(ball["x"], ball["y"], ball["color"], effect_strength, profile="wall")

    intensity = 1.0 + effect_strength * 0.18
    duration = 2
    start_screen_shake(intensity, duration)


def trigger_ball_collision_effect(ball1, ball2, nx, ny, impact_strength):
    """
    球球碰撞：可见但不抢戏
    """
    hit_x = (ball1["x"] + ball2["x"]) / 2
    hit_y = (ball1["y"] + ball2["y"]) / 2
    hit_color = mix_colors(ball1["color"], ball2["color"])

    effect_strength = impact_strength * 0.5

    create_particles(hit_x, hit_y, hit_color, nx, ny, effect_strength, profile="ball")
    create_shockwave(hit_x, hit_y, hit_color, effect_strength, profile="ball")

    intensity = 1.8 + effect_strength * 0.28
    duration = 3
    start_screen_shake(intensity, duration)


def trigger_escape_effect(ball):
    """
    逃出特效：成片版最明显的事件
    """
    speed = math.sqrt(ball["vx"] ** 2 + ball["vy"] ** 2)

    if speed == 0:
        nx, ny = 1, 0
    else:
        nx = ball["vx"] / speed
        ny = ball["vy"] / speed

    strength = max(2.0, min(speed + 1.2, 8.0))

    create_particles(ball["x"], ball["y"], ball["color"], nx, ny, strength, profile="escape")
    create_shockwave(ball["x"], ball["y"], ball["color"], strength, profile="escape")
    start_screen_shake(3.0 + strength * 0.35, 4 + int(strength * 0.5))

# =====================================
# ========= 19. 圆环碰撞 =========
# =====================================
def handle_wall_collision(ball):
    """
    处理球与圆环碰撞
    返回：
    - "escaped"
    - "bounced"
    - None
    """
    dx = ball["x"] - center_x
    dy = ball["y"] - center_y
    distance = math.sqrt(dx ** 2 + dy ** 2)

    angle = math.degrees(math.atan2(dy, dx))
    if angle < 0:
        angle += 360

    if distance >= circle_radius - ball["radius"]:
        if is_angle_in_gap(angle):
            return "escaped"
        else:
            nx = dx / distance
            ny = dy / distance

            dot = ball["vx"] * nx + ball["vy"] * ny
            impact_strength = abs(dot)

            ball["vx"] = ball["vx"] - 2 * dot * nx
            ball["vy"] = ball["vy"] - 2 * dot * ny

            ball["x"] = center_x + nx * (circle_radius - ball["radius"])
            ball["y"] = center_y + ny * (circle_radius - ball["radius"])

            ball["color"] = shift_color_softly()
            trigger_wall_collision_effect(ball, nx, ny, impact_strength)
            return "bounced"

    return None

# =====================================
# ========= 20. 球球碰撞 =========
# =====================================
def handle_ball_collisions(balls):
    """
    处理所有球之间的碰撞
    """
    for i in range(len(balls)):
        for j in range(i + 1, len(balls)):
            ball1 = balls[i]
            ball2 = balls[j]

            dx = ball2["x"] - ball1["x"]
            dy = ball2["y"] - ball1["y"]
            distance = math.sqrt(dx ** 2 + dy ** 2)
            min_distance = ball1["radius"] + ball2["radius"]

            if distance == 0:
                distance = 0.1

            if distance < min_distance:
                nx = dx / distance
                ny = dy / distance

                overlap = min_distance - distance
                ball1["x"] -= nx * (overlap / 2)
                ball1["y"] -= ny * (overlap / 2)
                ball2["x"] += nx * (overlap / 2)
                ball2["y"] += ny * (overlap / 2)

                rvx = ball2["vx"] - ball1["vx"]
                rvy = ball2["vy"] - ball1["vy"]
                speed_along_normal = rvx * nx + rvy * ny

                if speed_along_normal > 0:
                    continue

                impact_strength = abs(speed_along_normal)

                impulse = -speed_along_normal
                ball1["vx"] -= impulse * nx
                ball1["vy"] -= impulse * ny
                ball2["vx"] += impulse * nx
                ball2["vy"] += impulse * ny

                ball1["color"] = shift_color_softly()
                ball2["color"] = shift_color_softly()

                trigger_ball_collision_effect(ball1, ball2, nx, ny, impact_strength)

# =====================================
# ========= 21. 绘制 =========
# =====================================
def draw_ball(surface, ball, offset_x=0, offset_y=0):
    """
    绘制单个球
    """
    pygame.draw.circle(
        surface,
        ball["color"],
        (int(ball["x"]) + offset_x, int(ball["y"]) + offset_y),
        ball["radius"]
    )


def draw_ring(surface, offset_x=0, offset_y=0):
    """
    绘制带缺口圆环
    """
    for angle in range(0, 360, 2):
        if not is_angle_in_gap(angle):
            rad = math.radians(angle)
            x = int(center_x + circle_radius * math.cos(rad)) + offset_x
            y = int(center_y + circle_radius * math.sin(rad)) + offset_y
            pygame.draw.circle(surface, (215, 215, 215), (x, y), 2)

# =====================================
# ========= 22. 重置系统 =========
# =====================================
def reset_round():
    """
    开启新一轮
    """
    global balls, round_cleared, round_clear_time
    global escaped_ball_count
    global shake_timer, shake_intensity

    balls = create_all_balls(BALL_COUNT)
    randomize_gap()

    round_cleared = False
    round_clear_time = 0
    escaped_ball_count = 0

    particles.clear()
    shockwaves.clear()

    shake_timer = 0
    shake_intensity = 0

# =====================================
# ========= 23. 主循环 =========
# =====================================
while True:

    # ========= 23.1 处理事件 =========
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            pygame.quit()
            sys.exit()

    # ========= 23.2 更新逻辑 =========
    if not round_cleared:

        # ---------- 移动所有球 ----------
        for ball in balls:
            move_ball(ball)

        # ---------- 处理球与圆环碰撞 ----------
        for i in range(len(balls) - 1, -1, -1):
            result = handle_wall_collision(balls[i])

            if result == "escaped":
                trigger_escape_effect(balls[i])
                del balls[i]
                escaped_ball_count += 1

        # ---------- 处理球与球碰撞 ----------
        if len(balls) > 1:
            handle_ball_collisions(balls)

        # ---------- 全部逃完 ----------
        if len(balls) == 0 and not round_cleared:
            round_cleared = True
            round_clear_time = time.time()

    # ========= 23.3 清场后延迟开新一轮 =========
    if round_cleared:
        if time.time() - round_clear_time > 1:
            reset_round()

    # ========= 23.4 更新特效 =========
    update_particles()
    update_shockwaves()
    shake_x, shake_y = update_screen_shake()

    # ========= 23.5 绘制 =========
    screen.fill((0, 0, 0))
    screen.blit(fade_surface, (0, 0))

    draw_ring(screen, shake_x, shake_y)
    draw_shockwaves(screen, shake_x, shake_y)
    draw_particles(screen, shake_x, shake_y)

    for ball in balls:
        draw_ball(screen, ball, shake_x, shake_y)

    # 成片版：信息极简
    text1 = font.render(f"Balls Left: {len(balls)}", True, (255, 255, 255))
    text2 = font.render(f"Escaped: {escaped_ball_count}", True, (255, 255, 255))

    screen.blit(text1, (20 + shake_x, 20 + shake_y))
    screen.blit(text2, (20 + shake_x, 50 + shake_y))

    if round_cleared:
        text3 = font.render("New round starting...", True, (255, 195, 140))
        screen.blit(text3, (20 + shake_x, 80 + shake_y))

    pygame.display.flip()
    clock.tick(60)