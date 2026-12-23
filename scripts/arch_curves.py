"""Where the wheel arches are cut, and the tools that cut a body mesh along a curve seen from the side.

Curves are (z, y) points in the GLB files' axes: x spans the car, y is up, the nose is towards -z.
Each cut starts and ends inside the stock wheel opening and crosses its edge just above the bumper or
skirt that carries the arch on down, so those parts are never cut.
"""
import numpy as np

FRONT_CUT = [(-125.8, -8.8), (-129.8, -7.5), (-131.2, -6.0), (-131.4, -3.4), (-130.1, -.8), (-127.3, .4), (-123.6, 1.3),
             (-119.8, 1.9), (-116.7, 2.2), (-113.9, 1.8), (-111.3, .4), (-109.2, -1.6), (-108, -3.6),
             (-108, -5.0), (-109.8, -6.1), (-114, -7.6)]
REAR_CUT = [(-32, -6.8), (-36.6, -5.5), (-38.5, -4.6), (-38.7, -2.8), (-37.1, -.5), (-34, 2.0), (-30.8, 3.2),
            (-27, 3.7), (-24.2, 3.7), (-21, 3.2), (-18, 2.2), (-15.4, .6), (-14.1, -1.4), (-14.6, -3.4),
            (-16.6, -5.0), (-20.6, -6.2)]
# The NB's, front and rear: rounder openings, whose lower ends belong to the bumpers and skirts too.
NB_FRONT_CUT = [(-125.8, -8.0), (-129.2, -6.2), (-130.9, -5.2), (-131.2, -3.2), (-130, -.8), (-127.3, .4), (-123.6, 1.3),
                (-119.8, 1.9), (-116.7, 2.1), (-113.5, 1.6), (-110.8, .3), (-108.2, -1.8), (-106.4, -4.2),
                (-105.2, -6.8), (-105.2, -8.4), (-107.6, -9.2), (-113, -9)]
NB_REAR_CUT = [(-32, -8), (-37.5, -7.8), (-39.6, -6.8), (-40, -4.4), (-38.2, -1.6), (-35, 1.2), (-31.2, 2.6), (-27, 3),
               (-23.5, 2.8), (-20.4, 2.1), (-17.6, .9), (-15.6, -.8), (-14.9, -2.4), (-15.3, -3.6), (-17.5, -4.5),
               (-21, -6)]
CURVE_SMOOTHING, CURVE_STEP = 1.1, .55
DENSE_STEP = .05


def resample(points, step):
    """The same open curve through evenly spaced points."""
    points = np.asarray(points, float)
    lengths = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(points, axis=0), axis=1))])
    stations = np.linspace(0, lengths[-1], max(2, round(lengths[-1] / step)) + 1)
    return np.column_stack([np.interp(stations, lengths, column) for column in points.T])


def smooth_curve(points, smoothing=CURVE_SMOOTHING, step=CURVE_STEP):
    """An open curve with its corners relaxed and its two ends kept in place."""
    dense = resample(points, DENSE_STEP)
    reach = round(3 * smoothing / DENSE_STEP)
    kernel = np.exp(-.5 * (np.arange(-reach, reach + 1) * DENSE_STEP / smoothing) ** 2)
    padded = np.pad(dense, ((reach, reach), (0, 0)), mode='reflect', reflect_type='odd')
    rounded = np.column_stack([np.convolve(column, kernel / kernel.sum(), 'valid') for column in padded.T])
    return resample(rounded, step)


def inside(points, loop):
    """Which (z, y) points lie in a closed loop."""
    result = np.zeros(len(points), bool)
    for (az, ay), (bz, by) in zip(loop, np.roll(loop, -1, axis=0)):
        if ay != by:
            crosses = (ay > points[:, 1]) != (by > points[:, 1])
            result ^= crosses & (points[:, 0] < (bz - az) * (points[:, 1] - ay) / (by - ay) + az)
    return result


def ear_clip(loop):
    """Triangles filling a simple flat loop, given in any two coordinates."""
    def turn(a, b, c):
        (bz, by), (cz, cy) = loop[b] - loop[a], loop[c] - loop[a]
        return bz * cy - by * cz

    order = list(range(len(loop)))
    following = np.roll(loop, -1, axis=0)
    winding = np.sign(np.sum(loop[:, 0] * following[:, 1] - following[:, 0] * loop[:, 1]))
    triangles = []
    while len(order) > 3:
        for k in range(len(order)):
            a, b, c = order[k - 1], order[k], order[(k + 1) % len(order)]
            others = [loop[i] for i in order if i not in (a, b, c)]
            if turn(a, b, c) * winding > 0 and not inside(np.array(others), loop[[a, b, c]]).any():
                triangles.append((a, b, c))
                order.pop(k)
                break
        else:
            raise ValueError('The outline crosses itself')
    return np.array([*triangles, order])


def split_by_line(polygon, start, end):
    """A flat polygon of vertex rows, cut in two by the side-view line through two points."""
    (az, ay), (bz, by) = start, end
    offsets = (bz - az) * (polygon[:, 1] - ay) - (by - ay) * (polygon[:, 2] - az)
    offsets[np.abs(offsets) < 1e-7] = 0
    if (offsets >= 0).all() or (offsets <= 0).all():
        return [polygon]
    halves = [[], []]
    for i, j in zip(range(len(polygon)), np.roll(np.arange(len(polygon)), -1)):
        for half, side in zip(halves, (1, -1)):
            if offsets[i] * side >= 0:
                half.append(polygon[i])
            if offsets[i] * offsets[j] < 0:
                half.append(polygon[i] + (polygon[j] - polygon[i]) * offsets[i] / (offsets[i] - offsets[j]))
    # The new points come out of both walks in the same place, so the two halves still meet.
    return [np.array(half) for half in halves]


def cut_triangles(corners, curve):
    """Triangles (n, 3, columns) with everything inside the closed curve taken away."""
    kept = []
    starts, ends = curve, np.roll(curve, -1, axis=0)
    low, high = np.minimum(starts, ends), np.maximum(starts, ends)
    for triangle in corners:
        side_view = triangle[:, [2, 1]]
        near = (low <= side_view.max(axis=0)).all(axis=1) & (high >= side_view.min(axis=0)).all(axis=1)
        pieces = [triangle]
        for index in np.flatnonzero(near):
            pieces = [part for piece in pieces for part in split_by_line(piece, starts[index], ends[index])]
        centres = np.array([piece[:, [2, 1]].mean(axis=0) for piece in pieces])
        for piece, gone in zip(pieces, inside(centres, curve)):
            if not gone:
                kept += [piece[[0, i, i + 1]] for i in range(1, len(piece) - 1)]
    return np.array(kept)
