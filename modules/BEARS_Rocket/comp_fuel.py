#region Imports
from openmdao.api import ExplicitComponent

from ..Config     import (
	CircularPort,
	HelicalStarPort,
	StarPort,
	WagonWheelPort,
)
from ..BEARS_Fuel import (
	burned_web,
	port_area,
	port_burning_area,
	port_hydraulic_diameter,
	port_outer_radius,
	port_sliver_area,
	port_volumetric_efficiency,
	regression_rate,
)
#endregion

PORT_TYPES = (CircularPort, StarPort, WagonWheelPort, HelicalStarPort)

class FuelComponent(ExplicitComponent):
	"""
	Hybrid fuel grain with configurable port geometry, sized ballistically

	Supports circular, three-phase star, two-stage single wagon-wheel, and
	helical-star ("Finocyl") ports via `BEARS_Fuel`. The instantaneous
	regression rate follows the normalized Marxman law

	  r_dot(y) = eta_reg * a * (G_ox(y) / G_ref)^n,
	  G_ox(y)  = mdot_ox / A_p(y)

	Integrating dy / dt = r_dot(y) at constant oxidizer mass flow gives the
	burned web depth `y_f` over `[0, t_burn]`. Grain length follows from the
	exact burned cross-sectional area `A_p(y_f) - A_p(0)`, ensuring mass
	conservation for every port shape and exponent n > 0:

	  length = m_fuel / (rho_fuel * (A_p(y_f) - A_p(0)))

	Ignition and burnout mixture ratios follow from the active 3D burning
	surface area `A_b(y, length)` and `r_dot(y)` at `y = 0` and `y = y_f`.

	TODO: the chamber is modeled in 0D, so regression is uniform along the
	      port and ignores axial taper and corner flow stagnation
	"""

	def initialize(self):
		# Fuel grain density [kg/m^3]
		self.options.declare("rho_fuel", types=float)
		# Port cross-section geometry record
		self.options.declare("port",     types=PORT_TYPES)

	def setup(self):
		# Oxidizer mass flow [kg/s]
		self.add_input("mdot_ox",       val=1.0,    units="kg/s")
		# Burned propellant mass [kg]
		self.add_input("m_prop_i",      val=10.0,   units="kg")
		# Oxidizer over fuel mass flow [-]
		self.add_input("mixture_ratio", val=6.0)
		# Regression law exponent n [-]
		self.add_input("n_reg",         val=0.5)
		# Regression rate a at the reference flux [m/s]
		self.add_input("reg_ref",       val=1.0e-4, units="m/s")
		# Reference oxidizer mass flux G_ref [kg/(m^2*s)]
		self.add_input("g_ox_ref",      val=1.0,    units="kg/(m**2*s)")
		# Real over modeled regression rate [-]
		self.add_input("eta_reg",       val=1.0)

		# Initial regression rate at y = 0 [m/s]
		self.add_output("r_dot",               val=0.002, units="m/s")
		# Grain length [m]
		self.add_output("length",              val=0.4,   units="m")
		# Grain outer diameter 2 * R_o(y_f) [m]
		self.add_output("grain_diam",          val=0.1,   units="m")
		# Burn-averaged fuel mass flow [kg/s]
		self.add_output("mdot_fuel",           val=0.15,  units="kg/s")
		# Ignition mixture ratio at y = 0 [-]
		self.add_output("mixture_ratio_init",  val=6.0)
		# Burnout mixture ratio at y = y_f [-]
		self.add_output("mixture_ratio_final", val=6.0)
		# Burned web thickness y_f [m]
		self.add_output("web_burned",          val=0.01,  units="m")
		# Residual unburned fuel sliver area at y_f [m^2]
		self.add_output("sliver_area",         val=0.0,   units="m**2")
		# Burned fuel volume over initial solid volume [-]
		self.add_output("vol_efficiency",      val=1.0)
		# Initial port hydraulic diameter 4 * A_p(0) / P(0) [m]
		self.add_output("hydraulic_diam_init", val=0.05,  units="m")

	def setup_partials(self):
		self.declare_partials("*", "*", method="cs")

	def compute(self, inputs, outputs):
		mdot_ox = inputs["mdot_ox"][0]
		mr      = inputs["mixture_ratio"][0]
		n       = inputs["n_reg"][0]
		eta     = inputs["eta_reg"][0]
		a_ref   = inputs["reg_ref"][0]
		g_ref   = inputs["g_ox_ref"][0]
		m_0     = inputs["m_prop_i"][0]

		rho_fuel = self.options["rho_fuel"]
		port     = self.options["port"]

		# Newton iterations can reverse the oxidizer flow. The flux is held
		# positive so the fractional power stays real, except under complex
		# step, where the derivative has to pass through
		if isinstance(mdot_ox, complex):
			mdot_ox_pos = mdot_ox
		else:
			mdot_ox_pos = max(1e-6, mdot_ox)

		a_eff   = eta * a_ref
		r_dot_0 = regression_rate(port, 0.0, a_eff, n, mdot_ox_pos, g_ref)

		mdot_fuel = mdot_ox / mr
		m_fuel    = m_0 / (mr + 1.0)
		t_burn    = (m_0 * mr) / ((mr + 1.0) * mdot_ox_pos)

		# Integrate dy / dt = r_dot(y) over [0, t_burn] for burned web y_f
		y_f = burned_web(port, t_burn, a_eff, n, mdot_ox_pos, g_ref)

		# Size grain length from the exact burned cross-sectional area
		a_0         = port_area(port, 0.0)
		a_f         = port_area(port, y_f)
		area_burned = a_f - a_0
		length      = m_fuel / (rho_fuel * area_burned)

		# Ignition and burnout mixture ratios from active 3D burning area
		r_dot_f  = regression_rate(port, y_f, a_eff, n, mdot_ox_pos, g_ref)
		a_b_0    = port_burning_area(port, 0.0, length)
		a_b_f    = port_burning_area(port, y_f, length)
		mr_init  = mdot_ox_pos / (rho_fuel * a_b_0 * r_dot_0)
		mr_final = mdot_ox_pos / (rho_fuel * a_b_f * r_dot_f)

		outputs["r_dot"]               = r_dot_0
		outputs["length"]              = length
		outputs["grain_diam"]          = 2.0 * port_outer_radius(port, y_f)
		outputs["mdot_fuel"]           = mdot_fuel
		outputs["mixture_ratio_init"]  = mr_init
		outputs["mixture_ratio_final"] = mr_final
		outputs["web_burned"]          = y_f
		outputs["sliver_area"]         = port_sliver_area(port, y_f)
		outputs["vol_efficiency"]      = port_volumetric_efficiency(port, y_f)
		outputs["hydraulic_diam_init"] = port_hydraulic_diameter(port, 0.0)
