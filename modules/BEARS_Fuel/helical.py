"""
Helically twisted star ("Finocyl") 3D burning surface area and bounds

Matches Section 4 (Blocks 4.1-4.3) of the analytical port derivation,
evaluating the exact helicoidal first-fundamental-form area integral across
Phases 1-3 without Grefen (2017) Eq. (3.11)-(3.12) sign or linearity errors
"""

#region Imports
from math import cos, pi, sin, tan

from ..Config import DiffFloat, HelicalStarPort, clamp_nonneg
from ._math   import cs_asin, cs_asinh, cs_sin, cs_sqrt, gauss_legendre
from .star    import star_outer_radius, star_perimeter
#endregion

#region Helpers
def _flank_integral(
	tau_a : DiffFloat,
	tau_b : DiffFloat,
	omega : DiffFloat,
) -> DiffFloat:
	"""Exact integral of sqrt(1 + (omega * tau)^2) over [tau_a, tau_b]"""
	def antideriv(tau: DiffFloat) -> DiffFloat:
		wt = omega * tau
		return (
			0.5 * tau * cs_sqrt(1.0 + wt**2)
			+ cs_asinh(wt) / (2.0 * omega)
		)

	return antideriv(tau_b) - antideriv(tau_a)

def _offset_arc_integral(
	radius  : DiffFloat,
	offset  : DiffFloat,
	phi_max : DiffFloat,
	omega   : DiffFloat,
) -> DiffFloat:
	"""Helicoidal length of an arc of `radius` centered `offset` from axis"""
	def integrand(phi: DiffFloat) -> DiffFloat:
		term = omega * offset * cs_sin(phi)
		return cs_sqrt(1.0 + term**2)

	zero: DiffFloat = 0.0
	return radius * gauss_legendre(integrand, zero, phi_max)
#endregion

#region Helical star
def helical_burning_area(
	port   : HelicalStarPort,
	y      : DiffFloat,
	length : DiffFloat,
) -> DiffFloat:
	"""Exact 3D helicoidal burning surface area A_b,hel(y, L) [m^2]"""
	star = port.star
	if port.n_twists == 0.0:
		return length * star_perimeter(star, y)

	omega   = 2.0 * pi * port.n_twists / length
	r_val   = star.r_1_m + y
	alpha_s = star.alpha_s
	d_perp  = star.d_perp
	half_t  = 0.5 * star.theta_rad
	ang_out = (1.0 - star.eps) * pi / star.n_points

	# Concentric outer circular arc (dr/dsigma = 0 => J_hel = 1)
	s_arc = (star.l_s_m + r_val) * ang_out

	if y.real <= star.y_2:
		l_fl      = d_perp / sin(half_t) - r_val / tan(half_t)
		tau_1     : DiffFloat = star.l_s_m * cos(alpha_s - half_t)
		tau_3     = tau_1 - l_fl
		rho_3     = clamp_nonneg(star.r_3_m - y)
		tau_start = tau_3 + rho_3 / tan(half_t)
		s_fl      = _flank_integral(tau_start, tau_1, omega)
		phi_max   : DiffFloat = alpha_s + 0.5 * pi - half_t

		if y.real < star.r_3_m:
			u_t3  = (
				star.l_s_m * cos(alpha_s)
				- d_perp / tan(half_t)
				+ r_val / sin(half_t)
			)
			u_c3  = u_t3 + rho_3 / sin(half_t)
			psi_m : DiffFloat = 0.5 * pi - half_t
			s_tip = _offset_arc_integral(rho_3, u_c3, psi_m, omega)
		else:
			s_tip = 0.0
	else:
		s_fl    = 0.0
		s_tip   = 0.0
		phi_max = alpha_s + cs_asin(d_perp / r_val)

	offset: DiffFloat = star.l_s_m
	s_fil = _offset_arc_integral(r_val, offset, phi_max, omega)
	return 2.0 * star.n_points * length * (s_arc + s_fl + s_fil + s_tip)

def helical_area_gain(
	port   : HelicalStarPort,
	y      : DiffFloat,
	length : DiffFloat,
) -> DiffFloat:
	"""Relative helical area gain gamma_hel = A_b,hel / A_b,star - 1 [-]"""
	a_star = length * star_perimeter(port.star, y)
	return helical_burning_area(port, y, length) / a_star - 1.0

def helical_speed_bound(
	port   : HelicalStarPort,
	y      : DiffFloat,
	length : DiffFloat,
) -> DiffFloat:
	"""Upper bound sqrt(1 + (omega * R_o)^2) on 3D-to-2D speed ratio [-]"""
	omega = 2.0 * pi * port.n_twists / length
	r_out = star_outer_radius(port.star, y)
	return cs_sqrt(1.0 + (omega * r_out)**2)
#endregion
