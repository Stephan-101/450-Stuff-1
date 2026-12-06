import os

import pygame

WIDTH = 1000
CARD_W = 90
CARD_H = 120
ROW_GAP = 10
TOP = 88
CENTER = WIDTH // 2
CENTER_GAP = 44
HAND_Y = TOP + 4 * (CARD_H + ROW_GAP) - ROW_GAP + 14
HAND_LEFT = CENTER - (5 * CARD_W + 4 * 12) // 2
DONE_RECT = pygame.Rect(CENTER - 65, 47, 130, 30)
LOG_RECT = pygame.Rect(CENTER - 280, HAND_Y + CARD_H + 10, 560, 72)
TEXT_RECT = pygame.Rect(CENTER - 280, LOG_RECT.bottom + 6, 560, 26)
HEIGHT = TEXT_RECT.bottom + 10
START_HP = 5
FOLDER = os.path.dirname(os.path.abspath(__file__))
IMAGE_FOLDER = os.path.join(FOLDER, "images")
FONT_FOLDER = os.path.join(FOLDER, "fonts")
ROLE_COLORS = {"attack": (170, 60, 60), "defense": (60, 100, 170), "support": (70, 150, 90), "wild": (140, 80, 170)}
art_cache = {}

def slot_rect(is_mine, lane, slot):
    y = TOP + (lane - 1) * (CARD_H + ROW_GAP)

    if is_mine:
        x = CENTER - CENTER_GAP - CARD_W if slot == "A" else CENTER - CENTER_GAP - 2 * CARD_W - 25
    else:
        x = CENTER + CENTER_GAP if slot == "A" else CENTER + CENTER_GAP + CARD_W + 25

    return pygame.Rect(x, y, CARD_W, CARD_H)

def hand_rect(index):
    return pygame.Rect(HAND_LEFT + index * (CARD_W + 12), HAND_Y, CARD_W, CARD_H)

def click_request(pos, current, selected, over):
    if current is None or over:
        return None, selected

    me = current["you"]
    my_turn = current["turn"] == me

    if my_turn and DONE_RECT.collidepoint(pos):
        return {"type": "done"}, None

    for index, card in enumerate(current["hand"]):
        if hand_rect(index).collidepoint(pos):
            return None, (None if card["id"] == selected else card["id"])

    if my_turn and selected is not None:
        taken = {(c["lane"], c["slot"]) for c in current[me]}

        for lane in (1, 2, 3, 4):
            for slot in ("A", "B"):
                if (lane, slot) not in taken and slot_rect(True, lane, slot).collidepoint(pos):
                    return {"type": "play_card", "card_id": selected, "lane": lane, "slot": slot}, None

    return None, selected

def wrap_text(text, font, width):
    lines = []
    current = ""

    for word in text.split(" "):
        trial = (current + " " + word).strip()

        if font.size(trial)[0] <= width or not current:
            current = trial
        else:
            lines.append(current)
            current = word

    if current:
        lines.append(current)

    return lines

def draw_text(screen, font, text, x, y, color = (255, 255, 255), center = False):
    shadow = font.render(text, True, (0, 0, 0))
    words = font.render(text, True, color)
    rect = words.get_rect()

    if center:
        rect.midtop = (x, y)
    else:
        rect.topleft = (x, y)

    screen.blit(shadow, (rect.x + 1, rect.y + 1))
    screen.blit(words, rect)

def get_art(card_type):
    if card_type not in art_cache:
        art_cache[card_type] = None
        name = card_type.lower().replace(" ", "_")

        for ext in ("png", "jpg", "jpeg"):
            path = os.path.join(IMAGE_FOLDER, f"{name}.{ext}")

            if os.path.exists(path):
                picture = pygame.image.load(path).convert_alpha()
                picture = pygame.transform.smoothscale(picture, (CARD_W, CARD_H))
                corners = pygame.Surface((CARD_W, CARD_H), pygame.SRCALPHA)
                pygame.draw.rect(corners, (255, 255, 255, 255), corners.get_rect(), border_radius = 8)
                picture.blit(corners, (0, 0), special_flags = pygame.BLEND_RGBA_MIN)
                art_cache[card_type] = picture
                break

    return art_cache[card_type]

def load_fonts():
    lexend = os.path.join(FONT_FOLDER, "Lexend-Regular.ttf")
    lexend_bold = os.path.join(FONT_FOLDER, "Lexend-Bold.ttf")

    def lex(size, bold = False):
        path = lexend_bold if bold else lexend

        if os.path.exists(path):
            return pygame.font.Font(path, size)
        return pygame.font.SysFont("arial", size, bold = bold)

    comic = "comicsansms,comic sans ms,comicsans"
    helvetica = "helvetica,helveticaneue,arial"

    return {
        "round": lex(30, True),
        "name": lex(21, True),
        "log": lex(14),
        "big": lex(40, True),
        "huge": lex(80, True),
        "medium": lex(22),
        "card": pygame.font.SysFont(comic, 17, bold = True),
        "stat": pygame.font.SysFont(comic, 15, bold = True),
        "done": pygame.font.SysFont(helvetica, 22, bold = True),
    }

def load_background():
    surface = pygame.Surface((WIDTH, HEIGHT))
    path = os.path.join(IMAGE_FOLDER, "background.jpg")

    if os.path.exists(path):
        picture = pygame.image.load(path).convert()
        surface.blit(pygame.transform.smoothscale(picture, (WIDTH + 24, HEIGHT)), (0, 0))
    else:
        surface.fill((40, 40, 40))

    return surface

def draw_stats(screen, fonts, card, rect):
    hp_text = fonts["stat"].render(f"HP {card['hp']}", True, (255, 255, 255))
    ap_text = fonts["stat"].render(f"AP {card['ap']}", True, (255, 255, 255))
    hp_w = hp_text.get_width() + 10
    ap_w = ap_text.get_width() + 10
    h = 19
    y = rect.bottom - h - 4

    hp_box = pygame.Rect(rect.x + 4, y, hp_w, h)

    if hp_w + ap_w + 12 <= rect.width:
        ap_box = pygame.Rect(rect.right - 4 - ap_w, y, ap_w, h)
    else:
        ap_box = pygame.Rect(rect.right - 4 - ap_w, y - h - 3, ap_w, h)

    pygame.draw.rect(screen, (190, 40, 40), hp_box, border_radius = 6)
    pygame.draw.rect(screen, (210, 120, 20), ap_box, border_radius = 6)
    screen.blit(hp_text, hp_text.get_rect(center = hp_box.center))
    screen.blit(ap_text, ap_text.get_rect(center = ap_box.center))

def draw_card(screen, fonts, card, rect, selected = False):
    art = get_art(card["type"])

    if art:
        screen.blit(art, rect)
        lines = wrap_text(card["type"], fonts["card"], CARD_W - 10)
        banner = pygame.Surface((CARD_W, len(lines) * 17 + 6), pygame.SRCALPHA)
        pygame.draw.rect(banner, (0, 0, 0, 150), banner.get_rect(), border_top_left_radius = 8, border_top_right_radius = 8)
        screen.blit(banner, rect.topleft)

        for i, line in enumerate(lines):
            draw_text(screen, fonts["card"], line, rect.centerx, rect.y + 3 + i * 17, center = True)
    else:
        pygame.draw.rect(screen, ROLE_COLORS.get(card.get("role"), (90, 90, 90)), rect, border_radius = 8)
        y = rect.y + 8

        for line in wrap_text(card["type"], fonts["card"], CARD_W - 10):
            draw_text(screen, fonts["card"], line, rect.centerx, y, center = True)
            y += 17

    if selected:
        border = (255, 220, 0)
    elif card["shield"]:
        border = (90, 190, 255)
    else:
        border = (20, 20, 20)

    pygame.draw.rect(screen, border, rect, 4 if (selected or card["shield"]) else 2, border_radius = 8)
    draw_stats(screen, fonts, card, rect)

    if card["shield"]:
        draw_text(screen, fonts["stat"], f"+{card['shield']} shield", rect.centerx, rect.centery - 8, (150, 220, 255), center = True)

def draw_health_bar(screen, hp, x, y):
    size = 24

    for i in range(START_HP):
        box = pygame.Rect(x + i * size, y, size, size)
        pygame.draw.rect(screen, (60, 200, 70) if i < hp else (35, 35, 35), box)
        pygame.draw.rect(screen, (0, 0, 0), box, 2)

    pygame.draw.rect(screen, (0, 0, 0), pygame.Rect(x - 1, y - 1, size * START_HP + 2, size + 2), 3)

def draw_frame(screen, fonts, background, current, selected, typed, log, result, disconnected):
    screen.blit(background, (0, 0))

    if current is None:
        draw_text(screen, fonts["big"], "Waiting For An Opponent To Join...", CENTER, HEIGHT // 2 - 40, center = True)
    else:
        me = current["you"]
        them = "right" if me == "left" else "left"
        my_turn = current["turn"] == me and result is None
        names = current.get("names", {})
        my_name = names.get(me, "You")[:14]
        their_name = names.get(them, "Opponent")[:14]
        right_edge = 936

        draw_text(screen, fonts["round"], f"Round {current['round']}", CENTER, 5, center = True)

        draw_text(screen, fonts["name"], my_name, 92, 8)
        draw_health_bar(screen, max(0, current["hp"][me]), 92, 42)
        draw_text(screen, fonts["name"], their_name, right_edge - fonts["name"].size(their_name)[0], 8)
        draw_health_bar(screen, max(0, current["hp"][them]), right_edge - 24 * START_HP, 42)

        for lane in (1, 2, 3, 4):
            for slot in ("A", "B"):
                for is_mine in (True, False):
                    rect = slot_rect(is_mine, lane, slot)
                    empty = pygame.Surface(rect.size, pygame.SRCALPHA)
                    pygame.draw.rect(empty, (255, 255, 255, 28), empty.get_rect(), border_radius = 8)
                    pygame.draw.rect(empty, (255, 255, 255, 110), empty.get_rect(), 1, border_radius = 8)
                    screen.blit(empty, rect)

        if my_turn and selected is not None:
            taken = {(c["lane"], c["slot"]) for c in current[me]}

            for lane in (1, 2, 3, 4):
                for slot in ("A", "B"):
                    if (lane, slot) not in taken:
                        rect = slot_rect(True, lane, slot)
                        glow = pygame.Surface(rect.size, pygame.SRCALPHA)
                        pygame.draw.rect(glow, (255, 170, 0, 70), glow.get_rect(), border_radius = 8)
                        screen.blit(glow, rect)
                        pygame.draw.rect(screen, (255, 165, 0), rect, 4, border_radius = 8)

        for card in current[me]:
            draw_card(screen, fonts, card, slot_rect(True, card["lane"], card["slot"]))

        for card in current[them]:
            draw_card(screen, fonts, card, slot_rect(False, card["lane"], card["slot"]))

        for index, card in enumerate(current["hand"]):
            draw_card(screen, fonts, card, hand_rect(index), card["id"] == selected)

        done_color = (137, 207, 240) if my_turn else (150, 165, 175)
        pygame.draw.rect(screen, done_color, DONE_RECT, border_radius = 4)
        pygame.draw.rect(screen, (80, 140, 180) if my_turn else (110, 120, 128), DONE_RECT, 2, border_radius = 4)
        words = fonts["done"].render("DONE", True, (25, 45, 75))
        screen.blit(words, words.get_rect(center = DONE_RECT.center))

    panel = pygame.Surface(LOG_RECT.size, pygame.SRCALPHA)
    panel.fill((0, 0, 0, 150))
    screen.blit(panel, LOG_RECT)

    lines = []
    for entry in log[-12:]:
        lines += wrap_text(entry, fonts["log"], LOG_RECT.width - 12)

    for i, line in enumerate(lines[-4:]):
        draw_text(screen, fonts["log"], line, LOG_RECT.x + 6, LOG_RECT.y + 5 + i * 16)

    bar = pygame.Surface(TEXT_RECT.size, pygame.SRCALPHA)
    bar.fill((0, 0, 0, 170))
    screen.blit(bar, TEXT_RECT)
    shown = "> " + typed if typed else "type: peers | chat name message"
    draw_text(screen, fonts["log"], shown, TEXT_RECT.x + 8, TEXT_RECT.y + 6, (255, 255, 255) if typed else (150, 150, 150))

    if result is not None or (disconnected and current is not None):
        shade = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        shade.fill((0, 0, 0, 150))
        screen.blit(shade, (0, 0))
        draw_text(screen, fonts["huge"], result or "DISCONNECTED", CENTER, HEIGHT // 2 - 60, center = True)
        draw_text(screen, fonts["medium"], "Close The Window To Quit", CENTER, HEIGHT // 2 + 40, center = True)