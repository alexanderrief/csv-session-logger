"""
sim_example.py — Spring-mass-damper system with P-controller.

Models a second-order system:
    m * x'' + c * x' + k * x = F(t)

Controlled by a proportional controller:
    F = Kp * (x_ref - x)

Logged channels:
    - t_sim   : simulation time [s]
    - x       : position [m]
    - x_dot   : velocity [m/s]
    - x_ref   : reference position [m]
    - error   : tracking error [m]
    - F       : control force [N]
"""

import numpy as np
from csv_session_logger import Logger


# --- System parameters ---
m   = 1.0    # mass [kg]
c   = 0.5    # damping coefficient [N·s/m]
k   = 2.0    # spring constant [N/m]
Kp  = 10.0   # proportional gain

# --- Simulation parameters ---
dt      = 0.01   # time step [s]
t_end   = 20.0   # simulation duration [s]
n_steps = int(t_end / dt)

# --- Reference trajectory: step at t=2s, then sine wave ---
def x_ref(t: float) -> float:
    if t < 2.0:
        return 0.0
    return 1.0 + 0.3 * np.sin(t - 2.0)


# --- Initial state ---
x     = 0.0   # position [m]
x_dot = 0.0   # velocity [m/s]

# --- Logger setup ---
log = Logger(session="spring_mass_damper", output_dir="logs/", fill="none")
log.register(["t_sim", "x", "x_dot", "x_ref", "error", "F"],
             ["s",     "m", "m/s",   "m",     "m",     "N"])

# --- Simulation loop ---
t = 0.0
for _ in range(n_steps):

    print(f"t={t}")  # debug

    ref   = x_ref(t)
    error = ref - x
    F     = Kp * error

    # Euler integration: x'' = (F - c*x' - k*x) / m
    x_ddot = (F - c * x_dot - k * x) / m
    x_dot  = x_dot + x_ddot * dt
    x      = x + x_dot * dt

    log.log_many({
        "t_sim" : t,
        "x"     : x,
        "x_dot" : x_dot,
        "x_ref" : ref,
        "error" : error,
        "F"     : F,
    })

    t += dt

# --- Save and summarize ---
path = log.save()
print(f"Saved to: {path}")
log.summary()
