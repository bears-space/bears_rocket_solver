"""
Three-phase symmetric star port geometry (Phases 1, 2 and 3)

Matches Section 3 (Blocks 3.1-3.5) and Block 5.1 of the analytical port
derivation, recovering Grefen (2017) Eqs. (3.5)-(3.9) and supplying the
closed-form port area and post-flank arc formulas shared with wagon-wheel
Stage 2
"""

#region Imports
from math import cos, pi, sin, tan

from ..Config import DiffFloat, StarPort, clamp_nonneg
from ._math   import cs_asin, cs_sqrt
#endregion

#region Shared post-flank regime
def post_flank_half_sector(
	n_points : int,
	l_s      : float,
	eps      : float,
	r_val    : DiffFloat,
) -> tuple[DiffFloat, DiffFloat]:
	"""
	Half-sector perimeter [m] and port area [m^2] after flank burnout

	Identical for star Phase 3 (y > y_2) and wagon-wheel Stage 2
	(y >= y_spoke) per Block 5.2 Eq. (5.2.4)
	"""
	alpha_s = eps * pi / n_points
	d_perp  = l_s * sin(alpha_s)
	ang_out = (1.0 - eps) * pi / n_points
	ang_sec = pi / n_points

	if r_val.real <= d_perp:
		arc_ang: DiffFloat = 0.5 * pi
		rad_len: DiffFloat = 0.0
	else:
		arc_ang = cs_asin(d_perp / r_val)
		rad_len = cs_sqrt(r_val**2 - d_perp**2)

	s_half = l_s * ang_out + r_val * (ang_sec + arc_ang)
	a_half = (
		0.5 * l_s**2 * (ang_out + sin(alpha_s) * cos(alpha_s))
		+ l_s * r_val * ang_out
		+ 0.5 * r_val**2 * (ang_sec + arc_ang)
		+ 0.5 * d_perp * rad_len
	)
	return s_half, a_half
#endregion

#region Star port
def star_neutrality_chi(n_points: int, theta_rad: float) -> float:
	"""Phase 2 slope factor chi_star(N_p, Theta) [-] (Eq. 5.1.5)"""
	half_t = 0.5 * theta_rad
	return pi / n_points + 0.5 * pi - half_t - 1.0 / tan(half_t)

def star_phase_breaks(port: StarPort) -> tuple[float, ...]:
	"""Internal web transition depths (r_3, y_2) strictly above 0 [m]"""
	breaks = [b for b in (port.r_3_m, port.y_2) if b > 0.0]
	return tuple(sorted(set(breaks)))

def star_outer_radius(port: StarPort, y: DiffFloat) -> DiffFloat:
	"""Minimum outer grain radius R_o(y) = l_s + r_1 + y [m]"""
	return port.l_s_m + port.r_1_m + y

def star_perimeter(port: StarPort, y: DiffFloat) -> DiffFloat:
	"""Active burning perimeter P_star(y) across Phases 1-3 [m]"""
	r_val = port.r_1_m + y
	if y.real > port.y_2:
		s_half, _ = post_flank_half_sector(
			port.n_points, port.l_s_m, port.eps, r_val,
		)
		return 2.0 * port.n_points * s_half

	half_t  = 0.5 * port.theta_rad
	cot_h   = 1.0 / tan(half_t)
	ang_out = (1.0 - port.eps) * pi / port.n_points
	chi     = star_neutrality_chi(port.n_points, port.theta_rad)
	rho_3   = clamp_nonneg(port.r_3_m - y)

	s_half = (
		port.l_s_m * ang_out
		+ port.d_perp / sin(half_t)
		+ r_val * chi
		+ rho_3 * (0.5 * pi - half_t - cot_h)
	)
	return 2.0 * port.n_points * s_half

def star_area(port: StarPort, y: DiffFloat) -> DiffFloat:
	"""Port cross-sectional area A_p,star(y) across Phases 1-3 [m^2]"""
	r_val = port.r_1_m + y
	if y.real > port.y_2:
		_, a_half = post_flank_half_sector(
			port.n_points, port.l_s_m, port.eps, r_val,
		)
		return 2.0 * port.n_points * a_half

	half_t  = 0.5 * port.theta_rad
	cot_h   = 1.0 / tan(half_t)
	csc_h   = 1.0 / sin(half_t)
	alpha_s = port.alpha_s
	sin_a   = sin(alpha_s)
	ang_out = (1.0 - port.eps) * pi / port.n_points
	chi     = star_neutrality_chi(port.n_points, port.theta_rad)
	rho_3   = clamp_nonneg(port.r_3_m - y)

	a_half = (
		0.5 * port.l_s_m**2 * (
			ang_out + sin_a * (cos(alpha_s) - sin_a * cot_h)
		)
		+ port.l_s_m * r_val * (ang_out + sin_a * csc_h)
		+ 0.5 * r_val**2 * chi
		+ 0.5 * rho_3**2 * (cot_h - 0.5 * pi + half_t)
	)
	return 2.0 * port.n_points * a_half
#endregion
