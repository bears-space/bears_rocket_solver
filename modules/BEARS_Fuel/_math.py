"""
Complex-step safe math and Gauss-Legendre quadrature helpers for BEARS_Fuel

All functions are polymorphic over real floats and complex-step dual numbers
(`DiffFloat`) so OpenMDAO complex-step differentiation passes through cleanly
"""

#region Imports
import cmath
import math

from typing import Callable

from numpy.polynomial.legendre import leggauss

from ..Config import DiffFloat
#endregion

#region Quadrature nodes
_NODES_NP, _WEIGHTS_NP = leggauss(16)
_GL_NODES   : tuple[float, ...] = tuple(float(v) for v in _NODES_NP)
_GL_WEIGHTS : tuple[float, ...] = tuple(float(v) for v in _WEIGHTS_NP)
#endregion

#region Complex-step math
def cs_sin(x: DiffFloat) -> DiffFloat:
	"""Sine preserving complex-step derivatives"""
	if isinstance(x, (int, float)):
		return math.sin(x)
	return cmath.sin(x)

def cs_sqrt(x: DiffFloat) -> DiffFloat:
	"""Square root preserving complex-step derivatives"""
	if isinstance(x, (int, float)):
		return math.sqrt(x)
	return cmath.sqrt(x)

def cs_asin(x: DiffFloat) -> DiffFloat:
	"""Arcsine preserving complex-step derivatives"""
	if isinstance(x, (int, float)):
		return math.asin(x)
	return cmath.asin(x)

def cs_asinh(x: DiffFloat) -> DiffFloat:
	"""Inverse hyperbolic sine preserving complex-step derivatives"""
	if isinstance(x, (int, float)):
		return math.asinh(x)
	return cmath.asinh(x)
#endregion

#region Quadrature
def gauss_legendre(
	fn : Callable[[DiffFloat], DiffFloat],
	a  : DiffFloat,
	b  : DiffFloat,
) -> DiffFloat:
	"""16-point Gauss-Legendre integral of `fn` on `[a, b]`"""
	half = 0.5 * (b - a)
	mid  = 0.5 * (a + b)
	acc  : DiffFloat = 0.0
	for node, weight in zip(_GL_NODES, _GL_WEIGHTS):
		acc += weight * fn(mid + half * node)
	return half * acc

def piecewise_quad(
	fn     : Callable[[DiffFloat], DiffFloat],
	a      : DiffFloat,
	b      : DiffFloat,
	breaks : tuple[float, ...],
) -> DiffFloat:
	"""
	Gauss-Legendre integral of `fn` on `[a, b]`, split at internal `breaks`

	Splitting at phase boundaries keeps every sub-integrand smooth so 16-point
	quadrature reaches machine precision while preserving complex-step slopes
	"""
	pts: list[DiffFloat] = [a]
	for brk in breaks:
		if a.real < brk < b.real:
			pts.append(brk)
	pts.append(b)

	total: DiffFloat = 0.0
	for lo, hi in zip(pts, pts[1:]):
		total += gauss_legendre(fn, lo, hi)
	return total
#endregion
