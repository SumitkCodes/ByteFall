import pygame


MAX_MESSAGE_LENGTH = 120


def sanitize_message(value) -> str:
    # Called again by the host before chat is shared with every player.
    if not isinstance(value, str):
        return ""
    return " ".join(value.split())[:MAX_MESSAGE_LENGTH]


class ChatOverlay:
    def __init__(self):
        self.active = False
        self.text = ""
        self.font = pygame.font.Font(None, 23)

    def handle_event(self, event):
        if event.type != pygame.KEYDOWN:
            return False, None
        if not self.active:
            if event.key in (pygame.K_RETURN, pygame.K_t):
                self.active = True
                self.text = ""
                return True, None
            return False, None
        if event.key == pygame.K_ESCAPE:
            self.active = False
            self.text = ""
            return True, None
        if event.key == pygame.K_RETURN:
            message = sanitize_message(self.text)
            self.active = False
            self.text = ""
            return True, message or None
        if event.key == pygame.K_BACKSPACE:
            self.text = self.text[:-1]
        elif event.unicode and event.unicode.isprintable() and len(self.text) < MAX_MESSAGE_LENGTH:
            self.text += event.unicode
        return True, None

    def wrap_text(self, text, max_width):
        lines = []
        current = ""
        for char in str(text):
            candidate = current + char
            if current and self.font.size(candidate)[0] > max_width:
                lines.append(current.rstrip())
                current = char.lstrip()
            else:
                current = candidate
        if current or not lines:
            lines.append(current.rstrip())
        return lines

    def draw(self, screen, messages):
        visible = list(messages or [])[-6:]
        width, line_h = 430, 23
        if not visible and not self.active:
            hint = self.font.render("T or Enter: LAN chat", True, (170, 185, 195))
            screen.blit(hint, (14, screen.get_height() - 54))
            return
        message_lines = []
        for message in visible:
            text = f"{message.get('name', 'Player')}: {message.get('text', '')}"
            message_lines.extend(self.wrap_text(text, width - 18))
        message_lines = message_lines[-8:]
        height = line_h * len(message_lines) + (38 if self.active else 10)
        panel = pygame.Surface((width, max(42, height)), pygame.SRCALPHA)
        panel.fill((5, 10, 18, 185))
        for index, line in enumerate(message_lines):
            panel.blit(self.font.render(line, True, (225, 235, 242)), (9, 5 + index * line_h))
        if self.active:
            prompt_text = "> " + self.text + "_"
            while self.font.size(prompt_text)[0] > width - 18 and len(prompt_text) > 4:
                prompt_text = "…" + prompt_text[2:]
            prompt = self.font.render(prompt_text, True, (110, 235, 255))
            panel.blit(prompt, (9, 7 + len(message_lines) * line_h))
        screen.blit(panel, (12, screen.get_height() - panel.get_height() - 38))
