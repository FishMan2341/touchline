"""Forecasts of how exposure splits over the 239 board metres. Every forecast sums to 1."""
import numpy as np
from scipy.optimize import curve_fit
from . import boards
from .boards import FAR_X, IS_FAR, N, POS

ZONE4 = np.where(IS_FAR, np.digitize(np.abs(POS), [17.5, 35]), 3)
ZONE6 = np.where(IS_FAR, np.digitize(np.abs(POS), [17.5, 35]), 3 + np.digitize(POS, [-11, 11]))
ZONE6_NAMES = ["halfway", "wing", "corner", "goal, camera side", "goal, middle", "goal, far side"]


def unit(v):
    return v / v.sum()


def flat(train):
    return np.full(N, 1 / N)


def tariff(train, zone):
    """One fitted price per metre in each zone."""
    o = np.zeros(N)
    for k in np.unique(zone):
        o[zone == k] = train[:, zone == k].mean()
    return unit(o)


def bell(train):
    y = train[:, IS_FAR].mean(0) * N
    p, _ = curve_fit(lambda x, a, b, s: a + b * np.exp(-x ** 2 / 2 / s ** 2), FAR_X, y, (1, 1, 20), maxfev=9000)
    o = np.full(N, train[:, ~IS_FAR].mean() * N)
    o[IS_FAR] = p[0] + p[1] * np.exp(-FAR_X ** 2 / 2 / p[2] ** 2)
    return unit(o)


def learned_map(train):
    """Average map of the training matches, left and right averaged."""
    return unit(boards.symmetric(train.mean(0)))


def replay(seat, aims, length, width):
    """Point a camera in `seat` at the same spots with the same framing; map what it shows."""
    seat = np.array([0., seat[1], seat[2]])
    a = np.concatenate([aims, aims * [-1, 1, 1]])
    dx, dy = a[:, 0], a[:, 1] - seat[1]
    pose = np.c_[np.arctan2(dx, dy), np.arctan2(seat[2], np.hypot(dx, dy)),
                 np.log(a[:, 2] * np.sqrt(dx ** 2 + dy ** 2 + seat[2] ** 2))]
    return unit(boards.symmetric(boards.totals(pose, seat, boards.segments(length, width))[1]))


def fit_stadium(train, train_aims, seats, sizes):
    """Correction for what replay misses, measured at the training stadiums."""
    own = np.mean([replay(s, train_aims, *z) for s, z in zip(seats, sizes)], 0)
    return np.clip(learned_map(train) / np.maximum(own, 1e-6), .3, 3)


def stadium(seat, aims, correction, length, width):
    return unit(replay(seat, aims, length, width) * correction)


def misplaced(forecast, actual):
    """Percent of a budget spread by `forecast` that sits on the wrong metres."""
    return 50 * np.abs(unit(forecast) - unit(actual)).sum()
