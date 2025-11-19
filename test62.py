import pygame
import sys
import numpy as np
import cv2
import pyttsx3
import time
from keras.models import load_model

# Initialize Pygame
pygame.init()

# Constants
WIDTH, HEIGHT = 500, 500
GRID_SIZE = 10
CELL_SIZE = WIDTH // GRID_SIZE
WHITE, BLACK, MAGENTA, CYAN, GREEN, YELLOW, ORANGE, PURPLE = (
    255, 255, 255), (0, 0, 0), (255, 0, 255), (0, 255, 255), (0, 200, 0), (255, 255, 0), (255, 165, 0), (128, 0, 128)
PLAYER_COLORS = [MAGENTA, CYAN,  YELLOW, GREEN, ORANGE, PURPLE]

# Snakes and Ladders dictionary
snakes = {99: 4, 92: 76, 67: 50, 31: 14, 41: 20, 59: 37, 83: 80}
ladders = {2: 23, 16: 93, 29: 54, 70: 89, 8: 12, 75: 96, 39: 80}

# Initialize game screen
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Snake and Ladder")
clock = pygame.time.Clock()

# Load the model
model = load_model("keras_model.h5", compile=False)

# Load the labels
with open("labels.txt", "r") as f:
    class_names = [line.split(maxsplit=1)[-1].strip() for line in f.readlines()]

# Load background image
background = pygame.image.load("background2.png")
background = pygame.transform.scale(background, (WIDTH, HEIGHT))


# Initialize webcam
camera = cv2.VideoCapture(1)
camera.set(3, 320)
camera.set(4, 240)

# Create a separate window for webcam
cv2.namedWindow("Webcam Preview", cv2.WINDOW_AUTOSIZE)

# Initialize text-to-speech
engine = pyttsx3.init()

def detect_dice_from_camera():
    """Detects the dice number using the camera."""
    predictions = []
    consecutive_count = 0
    last_prediction = None

    while consecutive_count < 3:
        ret, image = camera.read()
        if not ret:
            continue

        cv2.imshow("Webcam Preview", image)
        cv2.waitKey(1)

        image_resized = cv2.resize(image, (224, 224), interpolation=cv2.INTER_AREA)
        image_array = np.asarray(image_resized, dtype=np.float32).reshape(1, 224, 224, 3)
        image_array = (image_array / 127.5) - 1
        
        prediction = model.predict(image_array)
        index = np.argmax(prediction)
        confidence_score = prediction[0][index] * 100
        predicted_value = int(class_names[index])

        if confidence_score > 70:
            if predicted_value == last_prediction:
                consecutive_count += 1
            else:
                consecutive_count = 1
            last_prediction = predicted_value
            predictions.append(predicted_value)
        
        time.sleep(0.1)

    return last_prediction if predictions else None
def get_coordinates(position, index_in_cell=0):
    """Return screen coordinates for given board position with an offset for stacking players."""
    row = (position - 1) // GRID_SIZE
    col = (position - 1) % GRID_SIZE if row % 2 == 0 else GRID_SIZE - 1 - (position - 1) % GRID_SIZE
    base_x = col * CELL_SIZE + CELL_SIZE // 2
    base_y = (GRID_SIZE - 1 - row) * CELL_SIZE + CELL_SIZE // 2
    
    # Offset players slightly if multiple are in the same cell
    offset = 5 * index_in_cell  # Adjust spacing based on index
    return base_x + offset, base_y + offset

def draw_board(player_positions, player_colors):
    """Draw the game board and players."""
    screen.blit(background, (0, 0))  # Draw background image
    
    for j in range(GRID_SIZE):
        for i in range(GRID_SIZE):
            pygame.draw.rect(screen, BLACK, (i * CELL_SIZE, j * CELL_SIZE, CELL_SIZE, CELL_SIZE), 1)
            cell_number = j * GRID_SIZE + (i + 1) if j % 2 == 0 else (j + 1) * GRID_SIZE - i
            font = pygame.font.SysFont("Arial", 16)
            text = font.render(str(cell_number), True, BLACK)
            text_rect = text.get_rect(center=(i * CELL_SIZE + CELL_SIZE // 2, (GRID_SIZE - j - 1) * CELL_SIZE + CELL_SIZE // 2))
            #screen.blit(text, text_rect)

##    for start, end in snakes.items():
##        pygame.draw.line(screen, RED, get_coordinates(start), get_coordinates(end), 3)
##    for start, end in ladders.items():
##        pygame.draw.line(screen, GREEN, get_coordinates(start), get_coordinates(end), 3)
    
     # Draw players with slight offsets if they are in the same position
    position_counts = {pos: [] for pos in player_positions}
    for idx, pos in enumerate(player_positions):
        position_counts[pos].append(idx)
    
    for pos, indices in position_counts.items():
        for offset_index, player_idx in enumerate(indices):
            x, y = get_coordinates(pos, offset_index)
            pygame.draw.circle(screen, player_colors[player_idx], (x, y), 10)

def main():
    num_players = int(input("Enter number of players (2-6): "))
    player_names = [input(f"Enter Player {i+1} name: ") for i in range(num_players)]
    player_colors = PLAYER_COLORS[:num_players]
    player_positions = [1] * num_players
    finished_players = [] 
    turn = 0
    running = True

    while running:
        draw_board(player_positions, player_colors)
        pygame.display.update()

        print(f"\n{player_names[turn]}'s Turn! Rolling Dice...")
        dice = None
        while dice is None or dice not in range(1, 7):
            dice = detect_dice_from_camera()
            print(f"Detected dice number: {dice}")
        
        if dice == 0:
            turn = (turn + 1) % num_players
            continue

        engine.say(f"{player_names[turn]} rolled a {dice}")
        engine.runAndWait()

        new_pos = player_positions[turn] + dice
        if new_pos <= 100:
            new_pos = ladders.get(new_pos, new_pos)
            new_pos = snakes.get(new_pos, new_pos)
            player_positions[turn] = new_pos

        print(f"{player_names[turn]}'s new position: {player_positions[turn]}")

        if player_positions[turn] == 100:
            place = len(finished_players) + 1
            print(f"🏆 {player_names[turn]} Wins! 🏆")
            engine.say(f"{player_names[turn]} wins the game!")
            engine.runAndWait()
            finished_players.append((turn, player_names[turn]))
            
         # Wait for a zero to be detected before changing turn
        print("Waiting for 0 to change turn...")
        while True:
            zero_detected = detect_dice_from_camera() == 0
            if zero_detected:
                break

        # Change turn **only if the player didn't roll a 6**
        if dice != 6:
            turn = (turn + 1) % num_players    # Switch turn
            while turn in [p[0] for p in finished_players]:  # Skip players who have finished
                turn = (turn + 1) % num_players 
            print(f"🔄 Switching turn to {player_names[turn]}.")
         # Check if only one player remains
        if len(finished_players) == num_players - 1:
            print("Game Over! All players except one have finished.")
            print("Final Rankings:")
            for i, (_, name) in enumerate(finished_players, 1):
                print(f"{i} place: {name}")
            running = False



        

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

    camera.release()
    cv2.destroyAllWindows()
    pygame.quit()
    sys.exit()
    print("Game Over.")

if __name__ == "__main__":
    main()
