"""Every colour, size and timing used by the page. Change the look here."""
BG = "#000000"          # dark text on blue buttons
PANEL, EDGE = "#0B0E13", "#242B36"   # section panels
CHIP, RULE = "#161C26", "#222935"   # tags and tiles, dividing lines
TEXT = "#E6E6E6"
WHITE = "#FFFFFF"
MUTED = "#A6A6A6"
BLUE = "#5EA2EF"
LEVELS = ["#19202B", "#14385F", "#1F5B99", "#3A86D6", "#8DC0F7"]  # contribution cells, none to most

EASE = "cubic-bezier(.16,1,.3,1)"
LEAD = .35             # how long a card moves before what is inside it starts
SNAKE, SNAKE_HEAD = "#39D353", "#9BF0A8"   # body, head
SNAKE_STEP = .3        # seconds per cell; a larger number is a slower snake
WORD_SPACE = 1.22      # Manrope's own word space is narrow

FONTS = {  # style: (file in assets/fonts, weight)
    "display": ("CormorantGaramond.ttf", 500),
    "body": ("Manrope.ttf", 400),
    "bold": ("Manrope.ttf", 500),    # words between **stars**, in blue
    "label": ("Manrope.ttf", 500),
    "head": ("Manrope.ttf", 600),
}


SIDE, GAP, RADIUS = 16, 7, 12   # empty margin around panels, half the space between them, corner radius


class Layout:
    def __init__(self, name, width, pad, body, leading):
        self.name, self.w, self.x = name, width, SIDE + pad
        self.body, self.leading = body, leading
        self.mobile = name == "mobile"
        self.inner = width - 2 * self.x     # width of the text inside a panel


DESKTOP = Layout("desktop", 860, 26, 15, 23)
MOBILE = Layout("mobile", 420, 18, 16, 24)
LAYOUTS = [DESKTOP, MOBILE]
