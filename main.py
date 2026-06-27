import pygame
import sys
import random
import math

pygame.init()

WIDTH, HEIGHT = 900, 600
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Traffic Light Simulation")
clock = pygame.time.Clock()

# Colors
SKY_BLUE     = (135, 206, 235)
ROAD_DARK    = (45, 45, 48)
ROAD_MID     = (60, 60, 65)
LANE_YELLOW  = (255, 220, 50)
WHITE        = (255, 255, 255)
GRAY         = (130, 130, 135)
DARK_GRAY    = (30, 30, 35)
GREEN_GRASS  = (80, 160, 80)
SIDEWALK     = (200, 195, 185)
POLE_COLOR   = (50, 50, 60)
HOUSING      = (25, 25, 30)
RED_OFF      = (80, 20, 20)
YELLOW_OFF   = (80, 70, 10)
GREEN_OFF    = (10, 60, 20)
RED_ON       = (255, 50, 50)
YELLOW_ON    = (255, 220, 0)
GREEN_ON     = (50, 255, 80)
ZEBRA_WHITE  = (240, 240, 240)
TREE_TRUNK   = (101, 67, 33)
TREE_LEAVES  = (34, 139, 34)
TREE_SHADOW  = (27, 110, 27)
CLOUD_WHITE  = (255, 255, 255)
SUN_YELLOW   = (255, 230, 80)

# Road geometry
ROAD_TOP    = 310
ROAD_BOTTOM = 460
ROAD_MID_Y  = (ROAD_TOP + ROAD_BOTTOM) // 2
LANE1_Y     = (ROAD_TOP + ROAD_MID_Y) // 2   # upper lane center
LANE2_Y     = (ROAD_MID_Y + ROAD_BOTTOM) // 2 # lower lane center

# Traffic light position — right on road edge
TL_X        = 560
STOP_LINE_X = TL_X - 8
ZEBRA_START = STOP_LINE_X + 4
ZEBRA_END   = ZEBRA_START + 52

TL_TIMINGS = {"red": 10000, "yellow":3000, "green": 10000}
tl_state    = "red"
tl_timer    = 0
tl_phase_ms = 0

font_small = pygame.font.SysFont("segoeui", 15, bold=True)
font_med   = pygame.font.SysFont("segoeui", 19, bold=True)

# Car class 
CAR_COLORS = [
    (220, 50,  50), (50, 120, 220), (240, 180, 30),
    (60, 200,  90), (200, 80, 200), (240, 130, 50),
    (60, 220, 210), (230, 230, 230),
]

class Car:
    W, H = 52, 24

    def __init__(self, lane):
        self.lane      = lane          # 1 or 2
        self.base_y    = LANE1_Y if lane == 1 else LANE2_Y
        self.color     = random.choice(CAR_COLORS)
        self.accent    = tuple(max(0, c - 55) for c in self.color)
        self.speed     = random.uniform(1.8, 3.0)
        self.x         = -self.W - random.randint(0, 200)
        self.y         = self.base_y - self.H // 2
        self.stopped   = False
        self.wheel_rot = 0.0

    @property
    def front(self):
        return self.x + self.W

    @property
    def rect(self):
        return pygame.Rect(self.x, self.y, self.W, self.H)

    def update(self, can_go, cars_ahead):
        # Distance to nearest car ahead in same lane
        min_gap = 9999
        for other in cars_ahead:
            if other is self or other.lane != self.lane:
                continue
            gap = other.x - self.front
            if 0 < gap < min_gap:
                min_gap = gap

        # Safe following distance
        SAFE_GAP = 14

        # Stop at red line
        dist_to_line = STOP_LINE_X - self.front
        must_stop_light = not can_go and 0 < dist_to_line < 130

        if must_stop_light:
            gap = dist_to_line
            if gap > SAFE_GAP:
                move = min(self.speed, (gap - SAFE_GAP) * 0.2)
                self.x += max(0, move)
            self.stopped = dist_to_line <= SAFE_GAP + 2
        elif min_gap < SAFE_GAP + 6:
            # Follow car ahead
            move = min(self.speed, (min_gap - SAFE_GAP) * 0.25)
            self.x += max(0, move)
            self.stopped = min_gap <= SAFE_GAP
        else:
            self.stopped = False
            self.x += self.speed

        self.wheel_rot += self.speed * 2.5

    def draw(self, surf):
        x, y = int(self.x), int(self.y)
        W, H = self.W, self.H

        # Shadow
        shad = pygame.Surface((W, 6), pygame.SRCALPHA)
        shad.fill((0, 0, 0, 45))
        surf.blit(shad, (x + 3, y + H))

        # Body
        pygame.draw.rect(surf, self.color, (x, y + 5, W, H - 5), border_radius=5)
        # Roof
        roof = [(x+7, y+5), (x+W-7, y+5), (x+W-12, y), (x+12, y)]
        pygame.draw.polygon(surf, self.accent, roof)

        # Windshield
        pygame.draw.polygon(surf, (180, 215, 255),
            [(x+12, y+1), (x+W-12, y+1), (x+W-9, y+5), (x+9, y+5)])
        # Rear window
        pygame.draw.polygon(surf, (160, 200, 240),
            [(x+9, y+5), (x+W-9, y+5), (x+W-7, y+9), (x+7, y+9)])

        # Headlights
        pygame.draw.rect(surf, (255, 255, 180), (x+W-4, y+6, 3, 4), border_radius=1)
        pygame.draw.rect(surf, (255, 255, 180), (x+W-4, y+H-9, 3, 4), border_radius=1)
        # Taillights
        pygame.draw.rect(surf, (220, 40, 40), (x+1, y+6, 3, 4), border_radius=1)
        pygame.draw.rect(surf, (220, 40, 40), (x+1, y+H-9, 3, 4), border_radius=1)

        # Wheels
        for wx, wy in [(x+9, y+H-2), (x+W-13, y+H-2)]:
            pygame.draw.circle(surf, DARK_GRAY, (wx, wy), 6)
            pygame.draw.circle(surf, GRAY, (wx, wy), 4)
     

BUILDINGS = [
    # (x, y, w, h, color, window_color, name)
    (20,  60, 110, 240, (180,160,140), (200,220,255), "HOTEL"),
    (145, 100, 90, 200, (160,140,120), (255,230,180), "SHOP"),
    (250,  50, 130, 250, (140,130,150), (200,220,255), "OFFICE"),
    (395,  80, 100, 220, (170,150,130), (255,230,180), "BANK"),
    (640, 70, 120, 240, (150,140,160), (200,220,255), "MALL"),
    (775, 90,  110, 210, (165,145,125), (255,240,190), "CAFE"),
]

def draw_buildings(surf):
    font_b = pygame.font.SysFont("segoeui", 11, bold=True)
    for bx, by, bw, bh, bc, wc, name in BUILDINGS:
        # Building body
        pygame.draw.rect(surf, bc, (bx, by, bw, bh))
        pygame.draw.rect(surf, tuple(max(0,c-30) for c in bc), (bx, by, bw, bh), 2)
        # Roof detail
        pygame.draw.rect(surf, tuple(max(0,c-20) for c in bc), (bx, by, bw, 8))
        # Windows grid
        win_cols = max(2, bw // 22)
        win_rows = max(3, bh // 28)
        ww, wh = 12, 14
        col_gap = (bw - win_cols * ww) // (win_cols + 1)
        row_gap = (bh - 18 - win_rows * wh) // (win_rows + 1)
        for row in range(win_rows):
            for col in range(win_cols):
                wx2 = bx + col_gap + col * (ww + col_gap)
                wy2 = by + 18 + row_gap + row * (wh + row_gap)
                # Random lit/unlit
                lit = ((row * 7 + col * 3) % 5) != 0
                c = wc if lit else tuple(max(0, x-80) for x in wc)
                pygame.draw.rect(surf, c, (wx2, wy2, ww, wh), border_radius=2)
                pygame.draw.rect(surf, tuple(max(0,x-40) for x in c), (wx2, wy2, ww, wh), 1, border_radius=2)
        # Door
        door_x = bx + bw//2 - 8
        door_y = by + bh - 22
        pygame.draw.rect(surf, DARK_GRAY, (door_x, door_y, 16, 22), border_radius=3)
       
        # Name sign (near top)
        sign_surf = font_b.render(name, True, WHITE)
        sw = sign_surf.get_width()
        pygame.draw.rect(surf, DARK_GRAY, (bx + bw//2 - sw//2 - 3, by + 10, sw+6, 14), border_radius=2)
        surf.blit(sign_surf, (bx + bw//2 - sw//2, by + 11))

# Scene helpers 
def draw_sky(surf):
    surf.fill(SKY_BLUE)
    pygame.draw.circle(surf, SUN_YELLOW, (820, 55), 38)
    pygame.draw.circle(surf, (255,245,130), (820, 55), 30)
    for cx, cy, sz in [(110,45,1.0),(290,30,0.8),(530,55,1.0),(710,35,0.75)]:
        for dx, dy, r in [(-28,0,20),(0,-9,26),(28,0,20),(0,7,18)]:
            pygame.draw.circle(surf, CLOUD_WHITE,
                (int(cx+dx*sz), int(cy+dy*sz)), int(r*sz))

def draw_ground(surf):
    # Sky area / grass above road
    pygame.draw.rect(surf, GREEN_GRASS, (0, ROAD_TOP - 20, WIDTH, 20))
    # Sidewalk above
    pygame.draw.rect(surf, SIDEWALK, (0, ROAD_TOP - 36, WIDTH, 16))
    # Sidewalk below
    pygame.draw.rect(surf, SIDEWALK, (0, ROAD_BOTTOM, WIDTH, 20))
    # # Grass below
    pygame.draw.rect(surf, GREEN_GRASS, (0, ROAD_BOTTOM + 20, WIDTH, HEIGHT - ROAD_BOTTOM - 20))

def draw_road(surf):
    pygame.draw.rect(surf, ROAD_DARK, (0, ROAD_TOP, WIDTH, ROAD_BOTTOM - ROAD_TOP))
    # Lane divider dashes
    for i in range(0, WIDTH, 40):
        if ZEBRA_START - 8 < i < ZEBRA_END + 8:
            continue
        pygame.draw.rect(surf, LANE_YELLOW, (i, ROAD_MID_Y - 2, 22, 4))
    # Edge lines
    pygame.draw.rect(surf, WHITE, (0, ROAD_TOP + 3, WIDTH, 3))
    pygame.draw.rect(surf, WHITE, (0, ROAD_BOTTOM - 6, WIDTH, 3))

def draw_zebra(surf):
    sw = 8
    for i in range((ZEBRA_END - ZEBRA_START) // (sw * 2) + 1):
        sx = ZEBRA_START + i * sw * 2
        if sx >= ZEBRA_END:
            break
        pygame.draw.rect(surf, ZEBRA_WHITE,
            (sx, ROAD_TOP + 3, sw, ROAD_BOTTOM - ROAD_TOP - 6))
    pygame.draw.rect(surf, WHITE, (STOP_LINE_X - 2, ROAD_TOP+3, 3, ROAD_BOTTOM-ROAD_TOP-6))


def draw_traffic_light(surf, state, phase_pct):
    # Pole planted at road top-right edge
    pole_x = TL_X + 18
    pole_base_y = ROAD_TOP          # sits ON the road edge
    pole_top_y  = pole_base_y - 100 # pole height above road

    # Vertical pole
    pygame.draw.rect(surf, POLE_COLOR, (pole_x - 3, pole_top_y, 6, pole_base_y - pole_top_y))

    # Horizontal arm pointing left over road
    arm_y = pole_top_y + 10
    pygame.draw.rect(surf, POLE_COLOR, (pole_x - 44, arm_y - 3, 44, 6))

    # Housing hangs from arm end
    hx = pole_x - 44 - 16
    hy = arm_y + 2
    hw, hh = 32, 90

    # Green glow
    if state == "green":
        gs = pygame.Surface((hw+14, hh+14), pygame.SRCALPHA)
        pygame.draw.rect(gs, (50,255,80,35), (0,0,hw+14,hh+14), border_radius=10)
        surf.blit(gs, (hx-7, hy-7))

    pygame.draw.rect(surf, HOUSING, (hx, hy, hw, hh), border_radius=7)
    pygame.draw.rect(surf, (70,70,82), (hx, hy, hw, hh), 2, border_radius=7)

    # Visor ribs
    for ly in [hy+12, hy+40, hy+68]:
        pygame.draw.rect(surf, DARK_GRAY, (hx-2, ly, hw+4, 4), border_radius=2)

    cx = hx + hw // 2
    for name, offset, off_c, on_c in [
        ("red",    18, RED_OFF,    RED_ON),
        ("yellow", 46, YELLOW_OFF, YELLOW_ON),
        ("green",  74, GREEN_OFF,  GREEN_ON),
    ]:
        active = (state == name)
        ly = hy + offset
        pygame.draw.circle(surf, on_c if active else off_c, (cx, ly), 11)
        if active:
            gs2 = pygame.Surface((36,36), pygame.SRCALPHA)
            pygame.draw.circle(gs2, (*on_c, 75), (18,18), 16)
            surf.blit(gs2, (cx-18, ly-18))
            pygame.draw.circle(surf, WHITE, (cx, ly), 4)

    # Countdown bar beside housing
    bar_h = int(82 * phase_pct)
    bar_col = RED_ON if state=="red" else (YELLOW_ON if state=="yellow" else GREEN_ON)
    pygame.draw.rect(surf, DARK_GRAY, (hx+hw+4, hy+4, 7, 82), border_radius=3)
    if bar_h > 0:
        pygame.draw.rect(surf, bar_col,
            (hx+hw+4, hy+4+(82-bar_h), 7, bar_h), border_radius=3)

def draw_hud(surf, state, cars):
    labels = {"red":"STOP","yellow":"SLOW","green":"GO"}
    colors = {"red":RED_ON,"yellow":YELLOW_ON,"green":GREEN_ON}
    txt = font_med.render(f"Signal: {labels[state]}", True, colors[state])
    surf.blit(txt, (12, 10))
    stopped = sum(1 for c in cars if c.stopped)
    surf.blit(font_small.render(f"Cars: {len(cars)}   Stopped: {stopped}", True, WHITE), (12, 34))
    surf.blit(font_small.render("ESC to quit", True, (170,170,170)), (WIDTH-95, HEIGHT-22))

# Main 
def main():
    global tl_state, tl_timer, tl_phase_ms
    cars        = []
    spawn_timer = 0
    tl_state    = "red"
    tl_phase_ms = TL_TIMINGS["red"]
    tl_timer    = 0

    # Stagger initial spawns per lane
    spawn_intervals = {1: 0, 2: 700}

    while True:
        dt = clock.tick(60)

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit(); sys.exit()
            if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                pygame.quit(); sys.exit()

        # Traffic light FSM
        tl_timer += dt
        if tl_timer >= tl_phase_ms:
            tl_timer = 0
            if tl_state == "red":
                tl_state, tl_phase_ms = "green", TL_TIMINGS["green"]
            elif tl_state == "green":
                tl_state, tl_phase_ms = "yellow", TL_TIMINGS["yellow"]
            else:
                tl_state, tl_phase_ms = "red", TL_TIMINGS["red"]

        phase_pct = 1.0 - tl_timer / tl_phase_ms
        can_go    = (tl_state == "green")

        # Spawn cars per lane (max 3 per lane = 6 total)
        spawn_timer += dt
        for lane in [1, 2]:
            lane_cars = [c for c in cars if c.lane == lane]
            # Don't spawn if last car is still too close to start
            last_too_close = any(c.x < 60 for c in lane_cars)
            if (not last_too_close and len(lane_cars) < 3
                    and spawn_timer > spawn_intervals[lane]):
                cars.append(Car(lane))
                spawn_intervals[lane] = spawn_timer + random.randint(1800, 3200)

        if spawn_timer > 4000:
            spawn_timer = 0
            spawn_intervals = {1: random.randint(0,400), 2: random.randint(400,900)}

        # Update — pass all cars so each can detect the one ahead
        for car in cars:
            car.update(can_go, cars)
        cars = [c for c in cars if c.x < WIDTH + 30]

        # Draw 
        draw_sky(surf=screen)
        # Buildings first (behind everything)
        draw_buildings(screen)
        draw_ground(screen)
        draw_road(screen)
        draw_zebra(screen)

        draw_traffic_light(screen, tl_state, phase_pct)

        for car in sorted(cars, key=lambda c: c.y):
            car.draw(screen)

        draw_hud(screen, tl_state, cars)
        pygame.display.flip()

if __name__ == "__main__":
    main()