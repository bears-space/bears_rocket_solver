"""
Fuel grain port geometry records and TOML loader

Each record represents one analytical port cross-section family and checks its
own geometric feasibility invariants in `__post_init__`. All stored dimensions
and angles use base SI units (`m` and `rad`)
"""

#region Imports
from dataclasses import dataclass
from math        import cos, pi, radians, sin, tan
from typing      import Any

from .validation import check_keys, require, require_positive
#endregion

#region Helpers
def _check_sector_params(
	label     : str,
	n_points  : int,
	l_s_m     : float,
	eps       : float,
	theta_rad : float,
) -> None:
	"""Validate shared dihedral-symmetry sector parameters"""
	require(
		isinstance(n_points, int)
		and not isinstance(n_points, bool)
		and n_points >= 2,
		f"{label} n_points must be an integer >= 2 (got {n_points})",
	)
	require(l_s_m > 0.0, f"{label} l_s_m must be > 0 (got {l_s_m})")
	require(
		0.0 < eps <= 1.0,
		f"{label} eps must be in (0, 1] (got {eps})",
	)
	alpha_s = eps * pi / n_points
	require(
		alpha_s < 0.5 * pi,
		f"{label} half-sector angle eps*pi/n_points must be < pi/2",
	)
	require(
		0.0 < theta_rad < pi,
		f"{label} theta must be in (0, 180) deg",
	)
#endregion

#region Port records
@dataclass(frozen=True)
class CircularPort:
	"""Single circular monoport"""
	port_diam_m : float  # Initial port diameter [m]

	def __post_init__(self) -> None:
		require_positive(self, "port_diam_m")

	@property
	def r_0(self) -> float:
		"""Initial port radius [m]"""
		return 0.5 * self.port_diam_m

@dataclass(frozen=True)
class StarPort:
	"""Three-phase symmetric star port"""
	n_points  : int    # Number of symmetric star points [-]
	l_s_m     : float  # Axis to valley-fillet center distance [m]
	eps       : float  # Angular spoke fraction of half-sector [-]
	theta_rad : float  # Full star-point opening angle [rad]
	r_1_m     : float  # Initial outer valley-fillet radius [m]
	r_3_m     : float  # Initial star-tip fillet radius [m]

	@property
	def alpha_s(self) -> float:
		"""Spoke half-sector offset angle eps*pi/N_p [rad]"""
		return self.eps * pi / self.n_points

	@property
	def d_perp(self) -> float:
		"""Perpendicular distance from valley center to spoke axis [m]"""
		return self.l_s_m * sin(self.alpha_s)

	@property
	def y_2(self) -> float:
		"""Phase 2 to Phase 3 flank-burnout web depth [m]"""
		return self.d_perp / cos(0.5 * self.theta_rad) - self.r_1_m

	@property
	def r_1_min(self) -> float:
		"""Minimum valley-fillet radius preventing tip overlap at axis [m]"""
		return self.l_s_m * sin(self.alpha_s - 0.5 * self.theta_rad)

	def __post_init__(self) -> None:
		_check_sector_params(
			"[star port]",
			self.n_points, self.l_s_m, self.eps, self.theta_rad,
		)
		require(
			self.r_1_m >= 0.0,
			f"[star port] r_1_m must be >= 0 (got {self.r_1_m})",
		)
		require(
			self.r_1_m >= self.r_1_min,
			f"[star port] r_1_m ({self.r_1_m}) must be >= r_1_min "
			f"({self.r_1_min:.6g}) to avoid center overlap",
		)
		require(
			0.0 <= self.r_3_m <= self.y_2,
			f"[star port] r_3_m ({self.r_3_m}) must be in "
			f"[0, y_2={self.y_2:.6g}]",
		)

@dataclass(frozen=True)
class WagonWheelPort:
	"""Two-stage symmetric single wagon-wheel port"""
	n_points  : int    # Number of symmetric spokes [-]
	l_s_m     : float  # Axis to valley-fillet center distance [m]
	h_m       : float  # Parallel spoke-flank skeleton length [m]
	eps       : float  # Angular spoke fraction of half-sector [-]
	theta_rad : float  # Full spoke-tip opening angle [rad]
	r_1_m     : float  # Initial outer valley-fillet radius [m]
	r_2_m     : float  # Initial spoke-shoulder fillet radius [m]
	r_3_m     : float  # Initial spoke-tip fillet radius [m]

	@property
	def alpha_s(self) -> float:
		"""Spoke half-sector offset angle eps*pi/N_p [rad]"""
		return self.eps * pi / self.n_points

	@property
	def d_perp(self) -> float:
		"""Perpendicular distance from valley center to spoke axis [m]"""
		return self.l_s_m * sin(self.alpha_s)

	@property
	def y_spoke(self) -> float:
		"""Stage 1 to Stage 2 spoke-burnout web depth [m]"""
		return self.d_perp - self.r_1_m

	@property
	def r_1_min(self) -> float:
		"""Minimum valley-fillet radius preventing tip overlap at axis [m]"""
		half = 0.5 * self.theta_rad
		return (
			self.l_s_m * sin(self.alpha_s - half) + self.h_m * sin(half)
		)

	def __post_init__(self) -> None:
		_check_sector_params(
			"[wagon_wheel port]",
			self.n_points, self.l_s_m, self.eps, self.theta_rad,
		)
		h_min = self.d_perp * tan(0.25 * self.theta_rad)
		h_max = self.l_s_m * cos(self.alpha_s)
		require(
			h_min <= self.h_m < h_max,
			f"[wagon_wheel port] h_m ({self.h_m}) must be in "
			f"[{h_min:.6g}, {h_max:.6g})",
		)
		require(
			self.r_1_m >= 0.0,
			f"[wagon_wheel port] r_1_m must be >= 0 (got {self.r_1_m})",
		)
		require(
			self.r_1_m >= self.r_1_min,
			f"[wagon_wheel port] r_1_m ({self.r_1_m}) must be >= r_1_min "
			f"({self.r_1_min:.6g}) to avoid center overlap",
		)
		require(
			self.y_spoke > 0.0,
			f"[wagon_wheel port] y_spoke ({self.y_spoke:.6g}) must be > 0",
		)
		require(
			0.0 <= self.r_2_m <= self.y_spoke,
			f"[wagon_wheel port] r_2_m ({self.r_2_m}) must be in "
			f"[0, y_spoke={self.y_spoke:.6g}]",
		)
		require(
			0.0 <= self.r_3_m <= self.y_spoke,
			f"[wagon_wheel port] r_3_m ({self.r_3_m}) must be in "
			f"[0, y_spoke={self.y_spoke:.6g}]",
		)

@dataclass(frozen=True)
class HelicalStarPort:
	"""Helically twisted star ("Finocyl") port"""
	star     : StarPort  # Base 2D star port cross-section
	n_twists : float     # Total helical turns over grain length [-]

	def __post_init__(self) -> None:
		require(
			self.n_twists >= 0.0,
			f"[helical_star port] n_twists must be >= 0 "
			f"(got {self.n_twists})",
		)

PortGeometry = CircularPort | StarPort | WagonWheelPort | HelicalStarPort
#endregion

#region Loader
_PORT_SHAPES = ("circular", "star", "wagon_wheel", "helical_star")

def _build_star(table: dict[str, Any]) -> StarPort:
	return StarPort(
		n_points  = table["n_points"],
		l_s_m     = table["l_s_m"],
		eps       = table["eps"],
		theta_rad = radians(table["theta_deg"]),
		r_1_m     = table["r_1_m"],
		r_3_m     = table["r_3_m"],
	)

def load_port_geometry(
	table   : dict[str, Any],
	section : str = "fuel.port",
) -> PortGeometry:
	"""Parse one `[fuel.port]` TOML table into a validated `PortGeometry`"""
	shape = table.get("shape")
	opts  = ", ".join(_PORT_SHAPES)
	require(
		shape in _PORT_SHAPES,
		f"[{section}] shape must be one of {opts} (got '{shape}')",
	)

	match shape:
		case "circular":
			check_keys(table, section, {"shape", "port_diam_m"})
			return CircularPort(port_diam_m=table["port_diam_m"])
		case "star":
			check_keys(table, section, {
				"shape", "n_points", "l_s_m", "eps",
				"theta_deg", "r_1_m", "r_3_m",
			})
			return _build_star(table)
		case "wagon_wheel":
			check_keys(table, section, {
				"shape", "n_points", "l_s_m", "h_m", "eps",
				"theta_deg", "r_1_m", "r_2_m", "r_3_m",
			})
			return WagonWheelPort(
				n_points  = table["n_points"],
				l_s_m     = table["l_s_m"],
				h_m       = table["h_m"],
				eps       = table["eps"],
				theta_rad = radians(table["theta_deg"]),
				r_1_m     = table["r_1_m"],
				r_2_m     = table["r_2_m"],
				r_3_m     = table["r_3_m"],
			)
		case "helical_star":
			check_keys(table, section, {
				"shape", "n_points", "l_s_m", "eps",
				"theta_deg", "r_1_m", "r_3_m", "n_twists",
			})
			return HelicalStarPort(
				star     = _build_star(table),
				n_twists = table["n_twists"],
			)
		case _:
			raise AssertionError(f"Unhandled port shape: {shape}")
#endregion
