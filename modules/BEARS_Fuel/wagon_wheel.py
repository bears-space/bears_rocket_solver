"""
Two-stage symmetric single wagon-wheel port geometry (Stages 1 and 2)

Matches Section 2 (Blocks 2.1-2.6) and Block 5.1 of the analytical port
derivation, including the coarea-verified correction (`tan(Theta/4)` instead
of `cot(Theta/4)`) to Wei et al. (2021) Eq. (15)
"""

#region Imports
from math import cos, pi, sin, tan

from ..Config import DiffFloat, WagonWheelPort, clamp_nonneg
from .star    import post_flank_half_sector
#endregion

#region Wagon-wheel port
def wagon_wheel_neutrality_chi(n_points: int, theta_rad: float) -> float:
	"""Post-fillet Stage 1 slope factor chi_ww(N_p, Theta) [-] (Eq. 5.1.6)"""
	return (
		pi / n_points
		+ 0.5 * pi
		- tan(0.25 * theta_rad)
		- 1.0 / sin(0.5 * theta_rad)
	)

def wagon_wheel_phase_breaks(port: WagonWheelPort) -> tuple[float, ...]:
	"""Internal web transition depths (r_2, r_3, y_spoke) above 0 [m]"""
	breaks = [b for b in (port.r_2_m, port.r_3_m, port.y_spoke) if b > 0.0]
	return tuple(sorted(set(breaks)))

def wagon_wheel_outer_radius(
	port : WagonWheelPort,
	y    : DiffFloat,
) -> DiffFloat:
	"""Minimum outer grain radius R_o(y) = l_s + r_1 + y [m]"""
	return port.l_s_m + port.r_1_m + y

def wagon_wheel_perimeter(port: WagonWheelPort, y: DiffFloat) -> DiffFloat:
	"""Active burning perimeter P_ww(y) across Stages 1-2 [m]"""
	r_val = port.r_1_m + y
	if y.real >= port.y_spoke:
		s_half, _ = post_flank_half_sector(
			port.n_points, port.l_s_m, port.eps, r_val,
		)
		return 2.0 * port.n_points * s_half

	qtr_t   = 0.25 * port.theta_rad
	half_t  = 0.5 * port.theta_rad
	ang_out = (1.0 - port.eps) * pi / port.n_points
	chi     = wagon_wheel_neutrality_chi(port.n_points, port.theta_rad)
	rho_2   = clamp_nonneg(port.r_2_m - y)
	rho_3   = clamp_nonneg(port.r_3_m - y)

	s_half = (
		port.d_perp / sin(half_t)
		+ port.l_s_m * ang_out
		+ port.h_m
		+ r_val * chi
		- 2.0 * rho_2 * (tan(qtr_t) - qtr_t)
		- rho_3 * (1.0 / tan(half_t) - 0.5 * pi + half_t)
	)
	return 2.0 * port.n_points * s_half

def wagon_wheel_area(port: WagonWheelPort, y: DiffFloat) -> DiffFloat:
	"""Port cross-sectional area A_p,ww(y) across Stages 1-2 [m^2]"""
	r_val = port.r_1_m + y
	if y.real > port.y_spoke:
		_, a_half = post_flank_half_sector(
			port.n_points, port.l_s_m, port.eps, r_val,
		)
		return 2.0 * port.n_points * a_half

	qtr_t   = 0.25 * port.theta_rad
	half_t  = 0.5 * port.theta_rad
	cot_h   = 1.0 / tan(half_t)
	csc_h   = 1.0 / sin(half_t)
	alpha_s = port.alpha_s
	sin_a   = sin(alpha_s)
	ang_out = (1.0 - port.eps) * pi / port.n_points
	chi     = wagon_wheel_neutrality_chi(port.n_points, port.theta_rad)
	rho_2   = clamp_nonneg(port.r_2_m - y)
	rho_3   = clamp_nonneg(port.r_3_m - y)

	a_half = (
		0.5 * port.l_s_m**2 * (
			ang_out
			+ sin_a * (
				cos(alpha_s)
				- sin_a * cot_h
				- 2.0 * port.h_m / port.l_s_m
			)
		)
		+ port.l_s_m * r_val * (
			ang_out + sin_a * csc_h + port.h_m / port.l_s_m
		)
		+ 0.5 * r_val**2 * chi
		+ rho_2**2 * (tan(qtr_t) - qtr_t)
		+ 0.5 * rho_3**2 * (cot_h - 0.5 * pi + half_t)
	)
	return 2.0 * port.n_points * a_half
#endregion
