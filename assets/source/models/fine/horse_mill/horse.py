"""The size of the horse for which the harness is cut. Seen from the horse's place: it looks to -y, x points away from the
middle of the ring."""
import math

# along y: height of the middle, half the width, half the height of the trunk
BODY = [(-.84, 1.10, .06, .10), (-.80, 1.11, .13, .19), (-.70, 1.13, .200, .285), (-.55, 1.15, .240, .370), (-.38, 1.16, .262, .425), (-.15, 1.135, .285, .385),
        (.10, 1.125, .305, .360), (.32, 1.150, .300, .358), (.52, 1.180, .285, .362), (.70, 1.195, .250, .320), (.82, 1.200, .190, .245), (.89, 1.200, .100, .140)]


def trunk(y):
    """Middle height, half width and half height at this place along the horse."""
    for a, b in zip(BODY, BODY[1:]):
        if a[0] <= y <= b[0]:
            t = (y - a[0]) / (b[0] - a[0])
            t = t * t * (3 - 2 * t) * .5 + t * .5
            return tuple(p + (q - p) * t for p, q in zip(a[1:], b[1:]))
    raise ValueError(y)


def ring(y, more=0.0, sides=28, lean=0.0):
    """The line round the trunk at y, `more` outside the skin. Starts at the outer side (+x) and goes over the back."""
    z, w, h = trunk(y)
    line = []
    for i in range(sides):
        a = 2 * math.pi * i / sides
        c, s = math.cos(a), math.sin(a)
        p = .88 if s > 0 else 1.0                       # narrower above, a deep round belly below
        line.append((math.copysign(abs(c) ** p, c) * (w + more) * (1 - .10 * max(0, s)), y + lean * s * h, z + s * (h + more)))
    return line
