"""The contribution images live on the "output" branch, where the contributions workflow redraws them."""
from ..svg import Panel


def render(c, L):
    user = c["username"]
    return [Panel("contributions", c["title"],
                  remote=f"https://raw.githubusercontent.com/{user}/{user}/output")]
