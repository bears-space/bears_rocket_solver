"""
Unified polymorphic dispatch over fuel grain port geometries

Maps any `PortGeometry` record (`CircularPort`, `StarPort`, `WagonWheelPort`,
or `HelicalStarPort`) to its area, burning perimeter, 3D burning surface area,
outer radius, sliver area, volumetric efficiency, and hydraulic diameter
"""

#region Imports
from math import pi

from ..Config import (
	CircularPort,
	DiffFloat,
	HelicalStarPort,
	PortGeometry,
	StarPort,
	WagonWheelPort,
)

from .circular    import (
	circular_area,
	circular_outer_radius,
	circular_perimeter,
)
from .helical     import helical_burning_area
from .star        import (
	star_area,
	star_outer_radius,
	star_perimeter,
	star_phase_breaks,
)
from .wagon_wheel import (
	wagon_wheel_area,
	wagon_wheel_outer_radius,
	wagon_wheel_perimeter,
	wagon_wheel_phase_breaks,
)
#endregion

#region Geometry dispatch
def port_phase_breaks(port: PortGeometry) -> tuple[float, ...]:
	"""Internal non-smooth web transition depths strictly above 0 [m]"""
	match port:
		case CircularPort():
			return ()
		case StarPort():
			return star_phase_breaks(port)
		case WagonWheelPort():
			return wagon_wheel_phase_breaks(port)
		case HelicalStarPort():
			return star_phase_breaks(port.star)

def port_outer_radius(port: PortGeometry, y: DiffFloat) -> DiffFloat:
	"""Minimum outer grain radius R_o(y) enclosing the burned port [m]"""
	match port:
		case CircularPort():
			return circular_outer_radius(port, y)
		case StarPort():
			return star_outer_radius(port, y)
		case WagonWheelPort():
			return wagon_wheel_outer_radius(port, y)
		case HelicalStarPort():
			return star_outer_radius(port.star, y)

def port_perimeter(port: PortGeometry, y: DiffFloat) -> DiffFloat:
	"""2D cross-sectional burning perimeter P(y) = dA_p/dy [m]"""
	match port:
		case CircularPort():
			return circular_perimeter(port, y)
		case StarPort():
			return star_perimeter(port, y)
		case WagonWheelPort():
			return wagon_wheel_perimeter(port, y)
		case HelicalStarPort():
			return star_perimeter(port.star, y)

def port_area(port: PortGeometry, y: DiffFloat) -> DiffFloat:
	"""2D port flow cross-sectional area A_p(y) [m^2]"""
	match port:
		case CircularPort():
			return circular_area(port, y)
		case StarPort():
			return star_area(port, y)
		case WagonWheelPort():
			return wagon_wheel_area(port, y)
		case HelicalStarPort():
			return star_area(port.star, y)

def port_burning_area(
	port   : PortGeometry,
	y      : DiffFloat,
	length : DiffFloat,
) -> DiffFloat:
	"""3D active burning surface area A_b(y, L) [m^2]"""
	match port:
		case HelicalStarPort():
			return helical_burning_area(port, y, length)
		case _:
			return length * port_perimeter(port, y)
#endregion

#region Derived diagnostics
def port_sliver_area(port: PortGeometry, y: DiffFloat) -> DiffFloat:
	"""Unburned residual fuel sliver area pi*R_o(y)^2 - A_p(y) [m^2]"""
	if isinstance(port, CircularPort):
		return 0.0
	r_out = port_outer_radius(port, y)
	return pi * r_out**2 - port_area(port, y)

def port_volumetric_efficiency(port: PortGeometry, y: DiffFloat) -> DiffFloat:
	"""Burned fuel area over initial solid grain area eta_v(y) [-]"""
	if isinstance(port, CircularPort):
		return 1.0
	zero  : DiffFloat = 0.0
	a_0   = port_area(port, zero)
	a_y   = port_area(port, y)
	r_out = port_outer_radius(port, y)
	return (a_y - a_0) / (pi * r_out**2 - a_0)

def port_hydraulic_diameter(port: PortGeometry, y: DiffFloat) -> DiffFloat:
	"""Port hydraulic diameter D_h(y) = 4 * A_p(y) / P(y) [m]"""
	return 4.0 * port_area(port, y) / port_perimeter(port, y)
#endregion
