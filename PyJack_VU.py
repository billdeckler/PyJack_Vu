#! /usr/bin/env python3

from pathlib import Path
import numpy as np
import jack
import pygame
import FadeColors

cwd = str(Path(__file__).parent) + "/"

# make a copy of imported "fades" array from "FadeColors.py"
fades = FadeColors.fades.copy()

WIN_DIMS = (512, 512)
CENTER = (WIN_DIMS[0] // 2, WIN_DIMS[1] // 2)

TL = (0, 0)
TR = (WIN_DIMS[0], 0)
BL = (0, WIN_DIMS[1])
BR = WIN_DIMS

LINE_WIDTH = 4
LINE_HEIGHT = 8

# 1. Initialize Pygame Mixer with standard settings
pygame.init()

SAMPLE_RATE = 48000
SAMPLE_SIZE = 1024

pygame.mixer.pre_init(frequency=SAMPLE_RATE, size=-16, channels=2, buffer=SAMPLE_SIZE)
pygame.mixer.init()

# Create a Pygame window for visualization/controls
screen = pygame.display.set_mode(WIN_DIMS)
pygame.display.set_caption("PyGame-jack VU_Meter")
clock = pygame.time.Clock()

# 2. Setup the JACK Client
client = jack.Client("PyJack_VU")

if client.status.server_started:
    print("JACK server was started automatically.")

# Register input ports
in_L = client.inports.register("input_L")
in_R = client.inports.register("input_R")

try:
    client.connect("USB-BH209A Analog Stereo:monitor_FL", "PyJack_VU:input_L")
    client.connect("USB-BH209A Analog Stereo:monitor_FR", "PyJack_VU:input_R")

    print("\nConnected to: USB-BH209A Analog Stereo\n")

except jack.JackError as e:
    print(f"\nSomething's fucked up!\n{e}\n")

try:
    client.connect("Built-in Audio Analog Stereo:monitor_FL", "PyJack_VU:input_L")
    client.connect("Built-in Audio Analog Stereo:monitor_FR", "PyJack_VU:input_R")

    print("\nConnected to: Built-in Audio Analog Stereo\n")

except jack.JackError as e:
    print(f"\nSomething's fucked up!\n{e}\n")

# Global variable to safely pass audio data from the JACK thread to the Pygame thread
latest_audio_buffer_L = np.zeros(SAMPLE_SIZE, dtype=np.float32)
latest_audio_buffer_R = np.zeros(SAMPLE_SIZE, dtype=np.float32)

# load image for cover plate and size for window
cover_img1 = pygame.image.load(f"{cwd}VU_Meter.png").convert_alpha()
cover_img = pygame.transform.scale(cover_img1, (WIN_DIMS))

cover_rect = cover_img.get_rect()
cover_rect.topleft = (0, 0)


@client.set_process_callback
def process(frames):
    global latest_audio_buffer_L, latest_audio_buffer_R
    # Read raw float32 buffer directly from JACK [-1.0, 1.0]
    buffer_L = in_L.get_array()
    buffer_R = in_R.get_array()

    # Store a copy for our Pygame loop to read
    latest_audio_buffer_L = buffer_L.copy()
    latest_audio_buffer_R = buffer_R.copy()


# 3. Activate JACK Client
with client:

    for port in client.get_ports():
        print(port)

    # create surface for fading image drawing, if you DON'T clear the screen, eg. screen.fill(color)
    surf = pygame.surface.Surface(WIN_DIMS).convert_alpha()
    surf_rect = surf.get_rect()

    surf_rect.topleft = (0, 0)

    # Main Pygame Event Loop
    running = True

    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

        # Snapshot of the current audio data
        audio_data_L = latest_audio_buffer_L
        audio_data_R = latest_audio_buffer_R

        # Calculate Peak Volume

        peak_L = np.max(np.abs(audio_data_L))

        if peak_L >= 1.0:
            peak_L = 1.0

        meter_height_L = int(peak_L * WIN_DIMS[1])  # Map to window height

        peak_R = np.max(np.abs(audio_data_R))

        if peak_R >= 1.0:
            peak_R = 1.0

        meter_height_R = int(peak_R * WIN_DIMS[1])

        # surface with low alpha creates image fading, lower values are slower fading
        surf.fill((0, 0, 0, 30))

        rectx1 = (WIN_DIMS[0] // 3)
        rectx2 = (rectx1 * 2)

        rectx1 = rectx1 - 15
        rectx2 = rectx2 - 15

        # Left

        for i in range(meter_height_L):
            # start y at bottom of window, sub next i until current meter height
            yl = WIN_DIMS[1] - i

            # get color from "fades" array
            iL = int(i / WIN_DIMS[1] * (len(fades) - 1))
            clr_L = fades[iL]

            if i % LINE_HEIGHT != 0:
                pygame.draw.line(surf, clr_L, (0, yl), (CENTER[0], yl))

        # Right

        for j in range(meter_height_R):
            # start y at bottom of window, sub next i until current meter height
            yr = WIN_DIMS[1] - j

            # get color from "fades" array
            iR = int(j / WIN_DIMS[1] * (len(fades) - 1))
            clr_R = fades[iR]

            if j % LINE_HEIGHT != 0:
                pygame.draw.line(surf, clr_R, (CENTER[0], yr), (WIN_DIMS[0], yr))

        screen.blit(surf, surf_rect)
        screen.blit(cover_img, cover_rect)

        pygame.display.flip()
        clock.tick(15)

pygame.quit()
