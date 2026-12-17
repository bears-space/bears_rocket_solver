"""
Universal 0D hybrid fuel grain ballistics for arbitrary 2D port shapes

Implements Marxman regression rate, piecewise Gauss-Legendre burn-time
quadrature (Block 1.2), and complex-step safe Brent-plus-Newton inversion
for burned web depth at constant oxidizer mass flow
"""

#region Imports
from scipy.optimize import brentq

from ..Config            import CircularPort, DiffFloat, PortGeometry
from ..Config.validation import require

from ._math    import piecewise_quad
from .circular import circular_burn_time, circular_burned_web
from .ports    import port_area, port_phase_breaks
#endregion

_Y_MAX = 1e3  # Upper bracket limit for web depth root search [m]

#region Ballistics
def regression_rate(
	port    : PortGeometry,
	y       : DiffFloat,
	a_eff   : DiffFloat,
	n       : DiffFloat,
	mdot_ox : DiffFloat,
	g_ref   : DiffFloat,
) -> DiffFloat:
	"""Instantaneous Marxman regression rate r_dot(y) [m/s]"""
	g_ox = mdot_ox / port_area(port, y)
	return a_eff * (g_ox / g_ref)**n

def burn_time(
	port    : PortGeometry,
	y       : DiffFloat,
	a_eff   : DiffFloat,
	n       : DiffFloat,
	mdot_ox : DiffFloat,
	g_ref   : DiffFloat,
) -> DiffFloat:
	"""Time [s] to burn web depth `y` [m] at constant `mdot_ox` [kg/s]"""
	if isinstance(port, CircularPort):
		return circular_burn_time(port, y, a_eff, n, mdot_ox, g_ref)

	pref   = (g_ref / mdot_ox)**n / a_eff
	breaks = port_phase_breaks(port)

	def integrand(xi: DiffFloat) -> DiffFloat:
		return port_area(port, xi)**n

	zero: DiffFloat = 0.0
	return pref * piecewise_quad(integrand, zero, y, breaks)

def burned_web(
	port    : PortGeometry,
	t_burn  : DiffFloat,
	a_eff   : DiffFloat,
	n       : DiffFloat,
	mdot_ox : DiffFloat,
	g_ref   : DiffFloat,
) -> DiffFloat:
	"""
	Burned web thickness `y_f` [m] after `t_burn` [s] at constant `mdot_ox`

	Uses the closed-form solution for circular ports. For general ports,
	solves the real root with Brent's method and propagates complex-step
	derivatives with one exact analytic Newton step (`dt/dy = 1 / r_dot`)
	"""
	require(
		t_burn.real >= 0.0,
		f"Burn time must be >= 0 (got {t_burn})",
	)
	if isinstance(port, CircularPort):
		return circular_burned_web(port, t_burn, a_eff, n, mdot_ox, g_ref)

	t_r = t_burn.real
	a_r = a_eff.real
	n_r = n.real
	m_r = mdot_ox.real
	g_r = g_ref.real

	if t_r == 0.0:
		zero    : DiffFloat = 0.0
		r_dot_0 = regression_rate(port, zero, a_eff, n, mdot_ox, g_ref)
		return t_burn * r_dot_0

	def residual(y_val: float) -> float:
		return burn_time(port, y_val, a_r, n_r, m_r, g_r) - t_r

	r_dot_0_r = regression_rate(port, 0.0, a_r, n_r, m_r, g_r)
	y_hi      = max(1e-4, r_dot_0_r * t_r)
	while residual(y_hi) < 0.0:
		y_hi *= 2.0
		if y_hi > _Y_MAX:
			raise ValueError(
				f"No burned web depth found for t_burn = {t_r} s"
			)

	y_r = float(brentq(residual, 0.0, y_hi, xtol=1e-14, rtol=1e-14))

	is_complex = any(
		isinstance(v, complex) for v in (t_burn, a_eff, n, mdot_ox, g_ref)
	)
	if is_complex:
		y_c     : DiffFloat = y_r
		t_at_yr = burn_time(port, y_c, a_eff, n, mdot_ox, g_ref)
		r_dot_r = regression_rate(port, y_r, a_r, n_r, m_r, g_r)
		return y_r - (t_at_yr - t_burn) * r_dot_r

	return y_r
#endregion
