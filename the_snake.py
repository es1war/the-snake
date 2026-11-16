import os
from random import choice, randint

import pygame as pg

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

# Состояния игры (избавляемся от магических строк):
STATE_START = 'START'
STATE_PLAYING = 'PLAYING'
STATE_GAME_OVER = 'GAME_OVER'

# Цвета:
BOARD_BACKGROUND_COLOR = (0, 0, 0)
GRID_LINE_COLOR = (25, 30, 35)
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

# Параметры змейки и яблока (магические числа вынесены):
EYE_OFFSET = 5
EYE_RADIUS = 3
PUPIL_RADIUS = 2
HEAD_BORDER_RADIUS = 8

TAIL_OFFSET = 5
TAIL_SIZE_REDUCTION = 10
BODY_OFFSET = 1
BODY_SIZE_REDUCTION = 2
TAIL_RADIUS = 4
BODY_RADIUS = 6

APPLE_RADIUS_OFFSET = 2
APPLE_Y_OFFSET = 2
STEM_WIDTH = 2
STEM_HEIGHT = 4
LEAF_WIDTH = 5
LEAF_HEIGHT = 3

# Скорость и FPS:
SPEED = 20
FPS = 60
MOVE_DELAY = 1000 // SPEED

# Настройка игрового окна:
screen = pg.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT), 0, 32)
pg.display.set_caption('Змейка')
clock = pg.time.Clock()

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
            f.write(f'{score}\n')


def update_leaderboard(new_score):
    """Обновляет таблицу рекордов, оставляя только Топ-3."""
    scores = load_scores()
    if new_score > 0:
        scores.append(new_score)
    scores = sorted(scores, reverse=True)[:3]
    save_scores(scores)
    return scores


def draw_text(surface, text, font, color, y_offset=0):
    """Вспомогательная функция для отрисовки текста по центру."""
    textobj = font.render(text, True, color)
    textrect = textobj.get_rect()
    textrect.center = (SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 + y_offset)
    surface.blit(textobj, textrect)


def draw_grid(surface):
    """Рисует тонкую, едва заметную сетку на игровом поле."""
    for x in range(0, SCREEN_WIDTH, GRID_SIZE):
        pg.draw.line(
            surface, GRID_LINE_COLOR, (x, 0), (x, SCREEN_HEIGHT)
        )
    for y in range(0, SCREEN_HEIGHT, GRID_SIZE):
        pg.draw.line(
            surface, GRID_LINE_COLOR, (0, y), (SCREEN_WIDTH, y)
        )


class GameObject:
    """Базовый класс для игровых объектов."""

    def __init__(self, body_color=None):
        """Инициализирует базовые атрибуты объекта."""
        self.position = (
            (SCREEN_WIDTH // 2) // GRID_SIZE * GRID_SIZE,
            (SCREEN_HEIGHT // 2) // GRID_SIZE * GRID_SIZE
        )
        self.body_color = body_color

    def draw(self):
        """Метод для отрисовки объекта (должен быть переопределен)."""
        raise NotImplementedError(
            'Метод draw должен быть переопределен в дочернем классе.'
        )


class Apple(GameObject):
    """Класс яблока."""

    def __init__(self, body_color=APPLE_COLOR, occupied_cells=None):
        """Инициализирует яблоко и не дает ему появиться в змейке."""
        super().__init__(body_color)
        self.randomize_position(occupied_cells)

    def randomize_position(self, occupied_cells=None):
        """Генерирует позицию, которой нет в occupied_cells."""
        # Используем set() для мгновенной проверки (O(1)) вместо списка (O(n))
        occupied = set(occupied_cells) if occupied_cells else set()

        while True:
            self.position = (
                randint(0, GRID_WIDTH - 1) * GRID_SIZE,
                randint(0, GRID_HEIGHT - 1) * GRID_SIZE
            )
            if self.position not in occupied:
                break

    def draw(self):
        """Отрисовывает яблоко."""
        center_x = self.position[0] + GRID_SIZE // 2
        center_y = self.position[1] + GRID_SIZE // 2
        radius = GRID_SIZE // 2 - APPLE_RADIUS_OFFSET

        pg.draw.circle(
            screen, self.body_color,
            (center_x, center_y + APPLE_Y_OFFSET), radius
        )

        stem_rect = (
            center_x - 1, center_y - GRID_SIZE // 2 + 2,
            STEM_WIDTH, STEM_HEIGHT
        )
        pg.draw.rect(screen, APPLE_STEM_COLOR, stem_rect)

        leaf_rect = (
            center_x + 1, center_y - GRID_SIZE // 2 + 2,
            LEAF_WIDTH, LEAF_HEIGHT
        )
        pg.draw.ellipse(screen, APPLE_LEAF_COLOR, leaf_rect)


class Snake(GameObject):
    """Класс змейки с плавной интерполяцией."""

    def __init__(self, body_color=SNAKE_COLOR):
        """Инициализирует змейку и вызывает reset()."""
        self.body_color = body_color
        self.reset()

    def reset(self):
        """Сбрасывает змейку в начальное состояние."""
        # Вызываем родительский init для сброса позиции в центр
        super().__init__(self.body_color)
        self.length = 1
        self.positions = [self.position]
        self.prev_positions = None
        self.direction = choice([UP, DOWN, LEFT, RIGHT])

    def get_head_position(self):
        """Возвращает координаты головы."""
        return self.positions[0]

    def update_direction(self, new_direction):
        """Обновляет направление движения."""
        if new_direction:
            self.direction = new_direction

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
            tail_rect = pg.Rect(
                int(tail_pos[0] + TAIL_OFFSET),
                int(tail_pos[1] + TAIL_OFFSET),
                GRID_SIZE - TAIL_SIZE_REDUCTION,
                GRID_SIZE - TAIL_SIZE_REDUCTION
            )
            pg.draw.rect(
                screen, SNAKE_BODY_COLOR, tail_rect,
                border_radius=TAIL_RADIUS
            )

        for pos in v_positions[1:-1]:
            body_rect = pg.Rect(
                int(pos[0] + BODY_OFFSET),
                int(pos[1] + BODY_OFFSET),
                GRID_SIZE - BODY_SIZE_REDUCTION,
                GRID_SIZE - BODY_SIZE_REDUCTION
            )
            pg.draw.rect(
                screen, SNAKE_BODY_COLOR, body_rect,
                border_radius=BODY_RADIUS
            )

        head_pos = v_positions[0]
        head_rect = pg.Rect(
            int(head_pos[0]), int(head_pos[1]),
            GRID_SIZE, GRID_SIZE
        )
        pg.draw.rect(
            screen, self.body_color, head_rect,
            border_radius=HEAD_BORDER_RADIUS
        )

        # Вынесли отрисовку глаз в отдельный метод для чистоты draw()
        self._draw_eyes(head_pos)

    def _draw_eyes(self, head_pos):
        """Вспомогательный метод для отрисовки глаз змейки."""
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

        pg.draw.circle(screen, SNAKE_EYE_COLOR, eye1, EYE_RADIUS)
        pg.draw.circle(screen, SNAKE_EYE_COLOR, eye2, EYE_RADIUS)

        px_offset, py_offset = self.direction
        pupil1 = (eye1[0] + px_offset, eye1[1] + py_offset)
        pupil2 = (eye2[0] + px_offset, eye2[1] + py_offset)

        pg.draw.circle(screen, SNAKE_PUPIL_COLOR, pupil1, PUPIL_RADIUS)
        pg.draw.circle(screen, SNAKE_PUPIL_COLOR, pupil2, PUPIL_RADIUS)


def handle_movement(key, current_direction):
    """Возвращает новое направление в зависимости от нажатой клавиши."""
    if key == pg.K_UP and current_direction != DOWN:
        return UP
    if key == pg.K_DOWN and current_direction != UP:
        return DOWN
    if key == pg.K_LEFT and current_direction != RIGHT:
        return LEFT
    if key == pg.K_RIGHT and current_direction != LEFT:
        return RIGHT
    return None


def handle_keys(current_direction, game_state):
    """Обрабатывает события клавиатуры. Guard block от вложенности."""
    for event in pg.event.get():
        if event.type == pg.QUIT:
            pg.quit()
            raise SystemExit

        if event.type != pg.KEYDOWN:
            continue

        if event.key == pg.K_ESCAPE:
            pg.quit()
            raise SystemExit

        if event.key == pg.K_SPACE and game_state in (
                STATE_START, STATE_GAME_OVER
        ):
            return STATE_PLAYING, None

        if game_state == STATE_PLAYING:
            new_dir = handle_movement(event.key, current_direction)
            if new_dir:
                return game_state, new_dir

    return game_state, None


def draw_start_screen(font_large, font_medium, font_small):
    """Отрисовывает стартовый экран."""
    screen.fill(BOARD_BACKGROUND_COLOR)
    draw_text(screen, 'Игра Змейка', font_large, SNAKE_COLOR, -80)
    draw_text(
        screen, 'Нажмите ПРОБЕЛ, чтобы начать',
        font_medium, TEXT_COLOR, 0
    )
    draw_text(
        screen, 'Управление: стрелки на клавиатуре. Выход: ESC',
        font_small, HINT_COLOR, 60
    )
    pg.display.update()


def draw_game_over_screen(snake, top_scores, fonts):
    """Отрисовывает экран проигрыша и таблицу рекордов."""
    font_large, font_medium, font_small, font_leaderboard = fonts
    screen.fill(BOARD_BACKGROUND_COLOR)

    draw_text(screen, 'Игра окончена', font_large, APPLE_COLOR, -170)
    draw_text(
        screen, f'Ваш счет: {snake.length - 1}',
        font_medium, TEXT_COLOR, -100
    )
    draw_text(
        screen, '--- ТОП-3 РЕКОРДОВ ---',
        font_medium, HINT_COLOR, -30
    )

    for i, score in enumerate(top_scores):
        # Ревьюер сказал: "a if a else b можно записать с помощью a or b"
        # (Если i == 0, то GOLD_COLOR, иначе TEXT_COLOR)
        color = (i == 0 and GOLD_COLOR) or TEXT_COLOR

        draw_text(
            screen, f'{i + 1}. {score} очков',
            font_leaderboard, color, 15 + i * 30
        )

    draw_text(
        screen, 'Нажмите ПРОБЕЛ, чтобы сыграть снова',
        font_small, HINT_COLOR, 140
    )
    pg.display.update()


def update_game_logic(snake, apple):
    """Обновляет позиции змейки и яблока. Возвращает True при проигрыше."""
    snake.move()

    if snake.get_head_position() == apple.position:
        snake.length += 1
        # Передаем змейку, чтобы яблоко не появилось внутри нее
        apple.randomize_position(snake.positions)

    return snake.get_head_position() in snake.positions[1:]


def draw_playing_screen(
    snake, apple, last_move_time, buffered_direction
):
    """Отрисовывает игру. Возвращает состояние, время и буфер."""
    screen.fill(BOARD_BACKGROUND_COLOR)
    draw_grid(screen)

    current_time = pg.time.get_ticks()
    time_passed = current_time - last_move_time
    progress = min(time_passed / MOVE_DELAY, 1.0)

    if time_passed >= MOVE_DELAY:
        snake.update_direction(buffered_direction)
        if update_game_logic(snake, apple):
            return STATE_GAME_OVER, current_time, None
        last_move_time = current_time
        progress = 0.0
        buffered_direction = None

    apple.draw()
    snake.draw(progress)
    pg.display.update()
    return STATE_PLAYING, last_move_time, buffered_direction


def transition_state(new_state, game_state, snake, apple):
    """Обрабатывает смену состояний и сброс объектов."""
    if new_state == game_state:
        return game_state, False

    if new_state == STATE_PLAYING and game_state == STATE_GAME_OVER:
        snake.reset()
        # Передаем змейку, чтобы яблоко не появилось внутри нее
        apple.randomize_position(snake.positions)

    return new_state, new_state == STATE_PLAYING


def main():
    """Основной игровой цикл."""
    pg.init()

    font_large = pg.font.Font(None, 72)
    font_medium = pg.font.Font(None, 36)
    font_small = pg.font.Font(None, 24)
    font_leaderboard = pg.font.Font(None, 30)
    fonts = (font_large, font_medium, font_small, font_leaderboard)

    snake = Snake()
    apple = Apple(occupied_cells=snake.positions)

    game_state = STATE_START
    last_move_time = pg.time.get_ticks()
    score_saved = False
    top_scores = load_scores()
    buffered_direction = None

    while True:
        clock.tick(FPS)

        new_state, new_dir = handle_keys(snake.direction, game_state)

        if new_dir:
            buffered_direction = new_dir

        game_state, reset_timer = transition_state(
            new_state, game_state, snake, apple
        )

        if reset_timer:
            last_move_time = pg.time.get_ticks()
            score_saved = False
            buffered_direction = None

        if game_state == STATE_START:
            draw_start_screen(font_large, font_medium, font_small)

        elif game_state == STATE_PLAYING:
            game_state, last_move_time, buffered_direction = (
                draw_playing_screen(
                    snake, apple, last_move_time, buffered_direction
                )
            )

        elif game_state == STATE_GAME_OVER:
            if not score_saved:
                current_score = snake.length - 1
                top_scores = update_leaderboard(current_score)
                score_saved = True
            draw_game_over_screen(snake, top_scores, fonts)


if __name__ == '__main__':
    main()
