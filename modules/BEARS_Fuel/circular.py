"""
Circular monoport grain geometry and exact closed-form burn integration

Matches Section 1 (Block 1.3) of the analytical port derivation and
Jean-Philyppe (2023) Eqs. (2.1)-(2.8)
"""

#region Imports
from math import pi

from ..Config import CircularPort, DiffFloat
#endregion

#region Geometry
def circular_outer_radius(port: CircularPort, y: DiffFloat) -> DiffFloat:
	"""Port radius after burning web `y` [m]"""
	return port.r_0 + y

def circular_perimeter(port: CircularPort, y: DiffFloat) -> DiffFloat:
	"""Active burning perimeter P(y) = 2 * pi * (r_0 + y) [m]"""
	return 2.0 * pi * (port.r_0 + y)

def circular_area(port: CircularPort, y: DiffFloat) -> DiffFloat:
	"""Port cross-sectional area A_p(y) = pi * (r_0 + y)^2 [m^2]"""
	r = port.r_0 + y
	return pi * r**2
#endregion

#region Closed-form ballistics
def circular_burn_time(
	port    : CircularPort,
	y       : DiffFloat,
	a_eff   : DiffFloat,
	n       : DiffFloat,
	mdot_ox : DiffFloat,
	g_ref   : DiffFloat,
) -> DiffFloat:
	"""Exact burn time [s] to burn web `y` [m] at constant `mdot_ox`"""
	r_0     = port.r_0
	r_f     = r_0 + y
	r_dot_0 = a_eff * (mdot_ox / (pi * r_0**2 * g_ref))**n
	n_exp   = 2.0 * n + 1.0
	return (r_f**n_exp - r_0**n_exp) / (n_exp * r_0**(2.0 * n) * r_dot_0)

def circular_burned_web(
	port    : CircularPort,
	t_burn  : DiffFloat,
	a_eff   : DiffFloat,
	n       : DiffFloat,
	mdot_ox : DiffFloat,
	g_ref   : DiffFloat,
) -> DiffFloat:
	"""Exact burned web `y` [m] after `t_burn` [s] at constant `mdot_ox`"""
	r_0     = port.r_0
	r_dot_0 = a_eff * (mdot_ox / (pi * r_0**2 * g_ref))**n
	n_exp   = 2.0 * n + 1.0
	r_f     = (
		r_0**n_exp + n_exp * r_0**(2.0 * n) * r_dot_0 * t_burn
	)**(1.0 / n_exp)
	return r_f - r_0
#endregion
