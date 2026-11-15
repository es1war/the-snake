from random import choice, randint
import os
import pygame

# Константы для размеров поля и сетки:
SCREEN_WIDTH, SCREEN_HEIGHT = 640, 480
GRID_SIZE = 20
GRID_WIDTH = SCREEN_WIDTH // GRID_SIZE
GRID_HEIGHT = SCREEN_HEIGHT // GRID_SIZE

# Направления движения:
UP = (0, -1)
DOWN = (0, 1)
LEFT = (-1, 0)
RIGHT = (1, 0)

# Цвета:
BOARD_BACKGROUND_COLOR = (0, 0, 0)
GRID_LINE_COLOR = (25, 30, 35)
BORDER_COLOR = (93, 216, 228)
APPLE_COLOR = (255, 0, 0)
SNAKE_COLOR = (0, 255, 0)
TEXT_COLOR = (255, 255, 255)
HINT_COLOR = (150, 150, 150)
GOLD_COLOR = (255, 215, 0)

# Цвета для деталей:
SNAKE_BODY_COLOR = (0, 180, 0)
SNAKE_EYE_COLOR = (255, 255, 255)
SNAKE_PUPIL_COLOR = (0, 0, 0)
APPLE_STEM_COLOR = (139, 69, 19)
APPLE_LEAF_COLOR = (34, 139, 34)

# Параметры змейки и яблока:
EYE_OFFSET = 5
EYE_RADIUS = 3
PUPIL_RADIUS = 2
HEAD_BORDER_RADIUS = 8

# Скорость и FPS:
SPEED = 20
FPS = 60
MOVE_DELAY = 1000 // SPEED

# Настройка игрового окна (это должно быть на глобальном уровне):
screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT), 0, 32)
pygame.display.set_caption('Змейка')
clock = pygame.time.Clock()

# Имя файла для сохранения рекордов
SCORE_FILE = 'highscores.txt'


def load_scores():
    """Загружает список рекордов из файла."""
    if not os.path.exists(SCORE_FILE):
        return []
    try:
        with open(SCORE_FILE, 'r', encoding='utf-8') as f:
            return [
                int(line.strip()) for line in f if line.strip().isdigit()
            ]
    except (ValueError, OSError):
        return []


def save_scores(scores):
    """Сохраняет список рекордов в файл."""
    with open(SCORE_FILE, 'w', encoding='utf-8') as f:
        for score in scores:
            f.write(f"{score}\n")


def update_leaderboard(new_score):
    """Обновляет таблицу рекордов, оставляя только Топ-3."""
    scores = load_scores()
    if new_score > 0:
        scores.append(new_score)
    scores = sorted(scores, reverse=True)[:3]
    save_scores(scores)
    return scores


def draw_text(surface, text, font, color, y_offset=0):
    """Вспомогательная функция для отрисовки текста по центру экрана."""
    textobj = font.render(text, True, color)
    textrect = textobj.get_rect()
    textrect.center = (SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 + y_offset)
    surface.blit(textobj, textrect)


def draw_grid(surface):
    """Рисует тонкую, едва заметную сетку на игровом поле."""
    for x in range(0, SCREEN_WIDTH, GRID_SIZE):
        pygame.draw.line(
            surface, GRID_LINE_COLOR, (x, 0), (x, SCREEN_HEIGHT)
        )
    for y in range(0, SCREEN_HEIGHT, GRID_SIZE):
        pygame.draw.line(
            surface, GRID_LINE_COLOR, (0, y), (SCREEN_WIDTH, y)
        )


class GameObject:
    """Базовый класс для игровых объектов."""

    def __init__(self):
        """Инициализирует базовые атрибуты объекта."""
        self.position = (
            (SCREEN_WIDTH // 2) // GRID_SIZE * GRID_SIZE,
            (SCREEN_HEIGHT // 2) // GRID_SIZE * GRID_SIZE
        )
        self.body_color = None

    def draw(self):
        """Метод для отрисовки объекта."""
        pass


class Apple(GameObject):
    """Класс яблока."""

    def __init__(self):
        """Инициализирует яблоко."""
        super().__init__()
        self.body_color = APPLE_COLOR
        self.randomize_position()

    def randomize_position(self):
        """Генерирует новую случайную позицию для яблока."""
        self.position = (
            randint(0, GRID_WIDTH - 1) * GRID_SIZE,
            randint(0, GRID_HEIGHT - 1) * GRID_SIZE
        )

    def draw(self):
        """Отрисовывает яблоко."""
        center_x = self.position[0] + GRID_SIZE // 2
        center_y = self.position[1] + GRID_SIZE // 2
        radius = GRID_SIZE // 2 - 2

        pygame.draw.circle(
            screen, self.body_color, (center_x, center_y + 2), radius
        )

        stem_rect = (
            center_x - 1, center_y - GRID_SIZE // 2 + 2, 2, 4
        )
        pygame.draw.rect(screen, APPLE_STEM_COLOR, stem_rect)

        leaf_rect = (
            center_x + 1, center_y - GRID_SIZE // 2 + 2, 5, 3
        )
        pygame.draw.ellipse(screen, APPLE_LEAF_COLOR, leaf_rect)


class Snake(GameObject):
    """Класс змейки с плавной интерполяцией."""

    def __init__(self):
        """Инициализирует змейку."""
        super().__init__()
        self.length = 1
        self.positions = [self.position]
        self.prev_positions = None
        self.direction = RIGHT
        self.next_direction = None
        self.body_color = SNAKE_COLOR

    def get_head_position(self):
        """Возвращает координаты головы."""
        return self.positions[0]

    def update_direction(self):
        """Обновляет направление движения."""
        if self.next_direction:
            self.direction = self.next_direction
            self.next_direction = None

    def move(self):
        """Двигает змейку на одну клетку."""
        self.prev_positions = list(self.positions)

        head_x, head_y = self.get_head_position()
        dx, dy = self.direction

        new_head = (
            (head_x + dx * GRID_SIZE) % SCREEN_WIDTH,
            (head_y + dy * GRID_SIZE) % SCREEN_HEIGHT
        )

        self.positions.insert(0, new_head)

        if len(self.positions) > self.length:
            self.positions.pop()

    def reset(self):
        """Сбрасывает змейку."""
        self.length = 1
        self.position = (
            (SCREEN_WIDTH // 2) // GRID_SIZE * GRID_SIZE,
            (SCREEN_HEIGHT // 2) // GRID_SIZE * GRID_SIZE
        )
        self.positions = [self.position]
        self.prev_positions = None
        self.direction = choice([UP, DOWN, LEFT, RIGHT])
        self.next_direction = None

    def get_visual_positions(self, progress):
        """Вычисляет промежуточные координаты для плавной отрисовки."""
        if not self.prev_positions:
            return self.positions

        visual_positions = []
        for i, (new_x, new_y) in enumerate(self.positions):
            if i < len(self.prev_positions):
                old_x, old_y = self.prev_positions[i]

                if (abs(new_x - old_x) > GRID_SIZE
                        or abs(new_y - old_y) > GRID_SIZE):
                    vis_x, vis_y = new_x, new_y
                else:
                    vis_x = old_x + (new_x - old_x) * progress
                    vis_y = old_y + (new_y - old_y) * progress

                visual_positions.append((vis_x, vis_y))
            else:
                visual_positions.append((new_x, new_y))

        return visual_positions

    def draw(self, progress=1.0):
        """Отрисовывает змейку с учетом прогресса движения."""
        v_positions = self.get_visual_positions(progress)

        if len(v_positions) > 1:
            tail_pos = v_positions[-1]
            tail_rect = pygame.Rect(
                int(tail_pos[0] + 5), int(tail_pos[1] + 5),
                GRID_SIZE - 10, GRID_SIZE - 10
            )
            pygame.draw.rect(
                screen, SNAKE_BODY_COLOR, tail_rect, border_radius=4
            )

        for pos in v_positions[1:-1]:
            body_rect = pygame.Rect(
                int(pos[0] + 1), int(pos[1] + 1),
                GRID_SIZE - 2, GRID_SIZE - 2
            )
            pygame.draw.rect(
                screen, SNAKE_BODY_COLOR, body_rect, border_radius=6
            )

        head_pos = v_positions[0]
        head_rect = pygame.Rect(
            int(head_pos[0]), int(head_pos[1]), GRID_SIZE, GRID_SIZE
        )
        pygame.draw.rect(
            screen, self.body_color, head_rect,
            border_radius=HEAD_BORDER_RADIUS
        )

        # Глаза
        center_x = int(head_pos[0]) + GRID_SIZE // 2
        center_y = int(head_pos[1]) + GRID_SIZE // 2

        if self.direction == RIGHT:
            eye1 = (center_x + EYE_OFFSET, center_y - EYE_OFFSET)
            eye2 = (center_x + EYE_OFFSET, center_y + EYE_OFFSET)
        elif self.direction == LEFT:
            eye1 = (center_x - EYE_OFFSET, center_y - EYE_OFFSET)
            eye2 = (center_x - EYE_OFFSET, center_y + EYE_OFFSET)
        elif self.direction == UP:
            eye1 = (center_x - EYE_OFFSET, center_y - EYE_OFFSET)
            eye2 = (center_x + EYE_OFFSET, center_y - EYE_OFFSET)
        else:
            eye1 = (center_x - EYE_OFFSET, center_y + EYE_OFFSET)
            eye2 = (center_x + EYE_OFFSET, center_y + EYE_OFFSET)

        pygame.draw.circle(screen, SNAKE_EYE_COLOR, eye1, EYE_RADIUS)
        pygame.draw.circle(screen, SNAKE_EYE_COLOR, eye2, EYE_RADIUS)

        px_offset, py_offset = self.direction
        pupil1 = (eye1[0] + px_offset, eye1[1] + py_offset)
        pupil2 = (eye2[0] + px_offset, eye2[1] + py_offset)

        pygame.draw.circle(
            screen, SNAKE_PUPIL_COLOR, pupil1, PUPIL_RADIUS
        )
        pygame.draw.circle(
            screen, SNAKE_PUPIL_COLOR, pupil2, PUPIL_RADIUS
        )


def handle_movement(snake, key):
    """Обновляет направление змейки в зависимости от нажатой клавиши."""
    if key == pygame.K_UP and snake.direction != DOWN:
        snake.next_direction = UP
    elif key == pygame.K_DOWN and snake.direction != UP:
        snake.next_direction = DOWN
    elif key == pygame.K_LEFT and snake.direction != RIGHT:
        snake.next_direction = LEFT
    elif key == pygame.K_RIGHT and snake.direction != LEFT:
        snake.next_direction = RIGHT


def handle_keys(snake, game_state):
    """Обрабатывает события клавиатуры и возвращает состояние игры."""
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            pygame.quit()
            raise SystemExit

        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_SPACE:
                if game_state in ('START', 'GAME_OVER'):
                    return 'PLAYING'
            elif game_state == 'PLAYING':
                handle_movement(snake, event.key)

    return game_state


def draw_start_screen(font_large, font_medium, font_small):
    """Отрисовывает стартовый экран."""
    screen.fill(BOARD_BACKGROUND_COLOR)
    draw_text(screen, "Игра Змейка", font_large, SNAKE_COLOR, -80)
    draw_text(
        screen, "Нажмите ПРОБЕЛ, чтобы начать",
        font_medium, TEXT_COLOR, 0
    )
    draw_text(
        screen, "Управление: стрелки на клавиатуре",
        font_small, HINT_COLOR, 60
    )
    pygame.display.update()


def draw_game_over_screen(snake, top_scores, fonts):
    """Отрисовывает экран проигрыша и таблицу рекордов."""
    font_large, font_medium, font_small, font_leaderboard = fonts
    screen.fill(BOARD_BACKGROUND_COLOR)

    draw_text(screen, "Игра окончена", font_large, APPLE_COLOR, -170)
    draw_text(
        screen, f"Ваш счет: {snake.length - 1}",
        font_medium, TEXT_COLOR, -100
    )
    draw_text(
        screen, "--- ТОП-3 РЕКОРДОВ ---",
        font_medium, HINT_COLOR, -30
    )

    for i, score in enumerate(top_scores):
        color = GOLD_COLOR if i == 0 else TEXT_COLOR
        draw_text(
            screen, f"{i + 1}. {score} очков",
            font_leaderboard, color, 15 + i * 30
        )

    draw_text(
        screen, "Нажмите ПРОБЕЛ, чтобы сыграть снова",
        font_small, HINT_COLOR, 140
    )
    pygame.display.update()


def update_game_logic(snake, apple):
    """Обновляет позиции змейки и яблока. Возвращает True при проигрыше."""
    snake.update_direction()
    snake.move()

    if snake.get_head_position() == apple.position:
        snake.length += 1
        apple.randomize_position()

    return snake.get_head_position() in snake.positions[1:]


def draw_playing_screen(snake, apple, last_move_time):
    """Отрисовывает игру, возвращает состояние и время шага."""
    screen.fill(BOARD_BACKGROUND_COLOR)
    draw_grid(screen)

    current_time = pygame.time.get_ticks()
    time_passed = current_time - last_move_time
    progress = min(time_passed / MOVE_DELAY, 1.0)

    if time_passed >= MOVE_DELAY:
        if update_game_logic(snake, apple):
            return 'GAME_OVER', current_time
        last_move_time = current_time
        progress = 0.0

    apple.draw()
    snake.draw(progress)
    pygame.display.update()
    return 'PLAYING', last_move_time


def transition_state(new_state, game_state, snake, apple):
    """Обрабатывает смену состояний и сброс объектов."""
    if new_state == game_state:
        return game_state, False

    if new_state == 'PLAYING' and game_state == 'GAME_OVER':
        snake.reset()
        apple.randomize_position()

    return new_state, new_state == 'PLAYING'


def main():
    """Основной игровой цикл."""
    # Инициализация PyGame должна происходить здесь, а не в глобальной зоне!
    pygame.init()

    font_large = pygame.font.Font(None, 72)
    font_medium = pygame.font.Font(None, 36)
    font_small = pygame.font.Font(None, 24)
    font_leaderboard = pygame.font.Font(None, 30)
    fonts = (font_large, font_medium, font_small, font_leaderboard)

    snake = Snake()
    apple = Apple()

    game_state = 'START'
    last_move_time = pygame.time.get_ticks()
    score_saved = False
    top_scores = load_scores()

    while True:
        clock.tick(FPS)

        new_state = handle_keys(snake, game_state)
        game_state, reset_timer = transition_state(
            new_state, game_state, snake, apple
        )

        if reset_timer:
            last_move_time = pygame.time.get_ticks()
            score_saved = False

        if game_state == 'START':
            draw_start_screen(font_large, font_medium, font_small)

        elif game_state == 'PLAYING':
            game_state, last_move_time = draw_playing_screen(
                snake, apple, last_move_time
            )

        elif game_state == 'GAME_OVER':
            if not score_saved:
                current_score = snake.length - 1
                top_scores = update_leaderboard(current_score)
                score_saved = True
            draw_game_over_screen(snake, top_scores, fonts)


if __name__ == '__main__':
    main()
