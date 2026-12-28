"""Closed periodic signed-stress cycle exposure; no fatigue curve or life law."""

import hashlib
import json
import math
from pathlib import Path
from copy import deepcopy
from fractions import Fraction

VERSION = "closed-blade-cycle-exposure/1.0.0"
PRODUCER_VERSION = "nominal-blade-stress-history/1.0.0"
IMPLEMENTATION_SHA256 = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
FROZEN_SOURCES = {
    "successors/spanwise-blade-v1/src/spanwise_blade.py": "e2e80f65eff60f1245895fb49c6ebb19618f0592e2c1696732ade6288f2ed7fb",
    "successors/propeller-material-v1/src/propeller_materials.py": "3f0134d78908d0456b065743def6ec03094d85979dc7ff99769a6a593cc37de9",
    "successors/nasa6061-reference-v1/src/nasa6061_reference.py": "6a80927a7b519aaa6f7127ea5210cc160b451ffc23b4740e651f357742192d51",
    "successors/nasa6061-reference-v1/parameters.json": "0e523cabe19f9cbf2a11ab87769b0e610bf633a41410127f5fc1f9ac05f699ef",
}
PRODUCER_SOURCE = "successors/blade-stress-history-v1/src/blade_stress_history.py"
NASA_288_15_REFERENCE_SHA256 = "3d076b6cc62e7c4aa23d435446a4d931c444848809dccfc862204b848f39a26e"
ASSUMPTIONS = {"quasi_static": True, "dynamics_validation": "not_established",
               "history_kind": "authored_closed_periodic_load_block",
               "interpolation": "piecewise_linear_load_scale", "frame": "fixed_blade_material_point"}
UNITS = {"time_s": "s", "normal_stress_Pa": "Pa", "force_N": "N", "moment_N_m": "N*m",
         "area_m2": "m2", "second_moment_m4": "m4", "length_m": "m"}
BEAM_UNITS = {"length": "m", "mass": "kg", "force": "N", "distributed_load": "N/m",
              "moment": "N*m", "stress": "Pa", "density": "kg/m3", "temperature": "K",
              "rotation": "rpm", "acceleration": "m/s2", "angle": "rad"}


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def number(value, low, high):
    require(type(value) in (int, float) and low <= value <= high and math.isfinite(value),
            "finite number outside declared range")


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"),
                                    allow_nan=False).encode()).hexdigest()


def fields(value, names):
    require(type(value) is dict and set(value) == set(names.split()), "exact record fields required")


def text(value):
    require(type(value) is str and 0 < len(value.strip()) <= 10000, "bounded nonempty identity required")


def sha(value):
    require(type(value) is str and len(value) == 64 and all(c in "0123456789abcdef" for c in value),
            "SHA-256 required")


def close(actual, expected):
    # Arithmetic consistency tolerance, never a reversal/noise filter.
    require(math.isfinite(actual) and math.isfinite(expected) and
            math.isclose(actual, expected, rel_tol=2e-12, abs_tol=0.),
            "independent section-equilibrium reconstruction differs")


def _material_resolution(declaration, resolved, temperature):
    """Check only the two explicitly supported material forms, without imports."""
    kind = declaration["kind"]
    if kind == "authored_isotropic_sensitivity":
        fields(declaration, "material_id kind density_kg_m3 youngs_modulus_Pa temperature_min_K temperature_max_K provenance")
        text(declaration["provenance"])
        number(declaration["temperature_min_K"], 1, 1e5)
        number(declaration["temperature_max_K"], 1, 1e5)
        require(declaration["temperature_min_K"] <= temperature <= declaration["temperature_max_K"],
                "authored material temperature unsupported")
        require(resolved == {"material_id": declaration["material_id"],
                            "density_kg_m3": declaration["density_kg_m3"],
                            "youngs_modulus_Pa": declaration["youngs_modulus_Pa"],
                            "evidence_class": "authored_sensitivity", "reference": declaration,
                            "qualified_allowable_stress_Pa": None, "strength_assessment": "not_available"},
                "authored declaration/resolved material contradiction")
    elif kind == "nasa6061_partial_reference":
        fields(declaration, "material_id kind")
        # Deliberately finite support: only this study's registered59degF point.
        # Independent exact-rational conversion of report knots interpolated at
        # fraction59/100: rho=.09741lbm/in3; E=10.0384millionpsi. No NASA code runs.
        require(temperature == 288.15, "NASA material admission supports only288.15K")
        density = float(Fraction(".09741")*Fraction(".45359237")/Fraction(".0254")**3)
        modulus = float(Fraction("10.0384")*1_000_000*Fraction(".45359237")*
                        Fraction("9.80665")/Fraction(".0254")**2)
        require(resolved["density_kg_m3"] == density and resolved["youngs_modulus_Pa"] == modulus and
                resolved["evidence_class"] == "sourced_report_parameterization" and
                digest(resolved["reference"]) == NASA_288_15_REFERENCE_SHA256 and
                resolved["consumer_decimal_context"] == {"precision": 50, "rounding": "ROUND_HALF_EVEN",
                    "Emin": -999999, "Emax": 999999, "clamp": 0,
                    "traps": ["InvalidOperation", "DivisionByZero", "Overflow"]},
                "NASA finite material-reference mapping differs")
    else:
        raise ValueError("unsupported independently checked material form")


def rainflow_closed(stresses):
    """Count full cycles in an explicitly closed scalar periodic block.

    Strict circular extrema remove the arbitrary observation seam. The maximum
    signed peak anchors the already closed block; no unclosed input is completed.
    Cycle order is reduction order, not an inferred chronology of damage events.
    """
    require(type(stresses) is list and 2 <= len(stresses) <= 4096, "bounded closed history required")
    for value in stresses:
        number(value, -1e15, 1e15)
    require(stresses[0] == stresses[-1], "unclosed history; no forced closure allowed")
    vertices = []
    for index, value in enumerate(stresses[:-1]):
        if not vertices or value != vertices[-1][0]:
            vertices.append((value, index))
    # A plateau can straddle the periodic seam after dropping the final endpoint.
    while len(vertices) > 1 and vertices[-1][0] == vertices[0][0]:
        vertices.pop()
    reversals = []
    if len(vertices) > 1:
        for index, point in enumerate(vertices):
            previous, following = vertices[index-1][0], vertices[(index+1) % len(vertices)][0]
            if (point[0] > previous and point[0] > following or
                    point[0] < previous and point[0] < following):
                reversals.append(point)
    cycles = []
    if reversals:
        require(len(reversals) % 2 == 0, "closed reversal sequence is inconsistent")
        anchor = max(range(len(reversals)), key=lambda i: reversals[i][0])
        ordered = reversals[anchor:]+reversals[:anchor]
        # This terminal repeat merely rebases the declared closed periodic path.
        ordered = ordered+[ordered[0]]
        stack = []
        for point in ordered:
            stack.append(point)
            while len(stack) >= 3:
                older, middle, newest = stack[-3:]
                previous_range = abs(middle[0]-older[0])
                newest_range = abs(newest[0]-middle[0])
                if newest_range < previous_range:
                    break
                require(previous_range > 0, "zero reversal range is inconsistent")
                amplitude = previous_range/2
                summed_stress = older[0]+middle[0]
                mean = summed_stress/2
                require(amplitude > 0 and 2*amplitude == previous_range and 2*mean == summed_stress,
                        "cycle half-range or mean below supported numeric resolution")
                cycles.append({"range_Pa": previous_range, "amplitude_Pa": amplitude,
                               "mean_stress_Pa": mean, "count": 1,
                               "reversal_indices": [older[1], middle[1]]})
                del stack[-3:-1]
        require(len(stack) == 1 and stack[0][0] == ordered[0][0], "unresolved closed-block residue")
        require(2*len(cycles) == len(reversals), "closed cycle count is inconsistent")
    variation = math.fsum(abs(b-a) for a, b in zip(stresses, stresses[1:]))
    counted_variation = 2*math.fsum(cycle["count"]*cycle["range_Pa"] for cycle in cycles)
    require(math.isclose(variation, counted_variation, rel_tol=2e-12, abs_tol=0.),
            "rainflow total-variation identity failed")
    return {"cycles": cycles, "full_cycle_count": len(cycles), "half_cycle_count": 0,
            "cyclic_reversal_indices": [point[1] for point in reversals],
            "total_variation_Pa": variation, "twice_counted_range_sum_Pa": counted_variation,
            "boundary_policy": "explicit closed periodic block; no forced closure or residual half-cycles",
            "cycle_order": "algorithm reduction order, not a damage-event chronology",
            "filtering_or_binning": "none"}


def _admit(history, pin):
    """Check the explicit exchange and independently reconstruct its fixed section.

    This does not execute or import the producer, certify its provenance, or
    validate the quasi-static assumption against physical observations.
    """
    fields(pin, "payload_sha256 payload_bytes producer_version source_sha256 history_id component_id configuration_sha256 material_point_sha256")
    for key in ("payload_sha256", "configuration_sha256", "material_point_sha256"):
        sha(pin[key])
    require(type(pin["payload_bytes"]) is int and 0 < pin["payload_bytes"] <= 8_000_000, "bounded payload size required")
    require(pin["producer_version"] == PRODUCER_VERSION, "unsupported pinned producer")
    sources = pin["source_sha256"]
    require(type(sources) is dict and set(sources) == set(FROZEN_SOURCES) | {PRODUCER_SOURCE}, "complete producer source pin required")
    for key, expected in FROZEN_SOURCES.items():
        require(sources[key] == expected, "unsupported frozen mechanics source")
    sha(sources[PRODUCER_SOURCE])
    require(history["schema_version"] == PRODUCER_VERSION and history["source_sha256"] == sources,
            "producer version/source binding differs")
    for key in ("history_id", "component_id", "configuration_sha256", "material_point_sha256"):
        require(history[key] == pin[key], "explicit history identity binding differs")
    require(history["status"] == "produced" and history["eligible_for_cycle_counting"] is True,
            "entire history must be within the producer domain; no knot filtering")
    require(history["assumptions"] == ASSUMPTIONS and history["assumptions"]["quasi_static"] is True,
            "authored quasi-static fixed-point assumptions required")
    require(history["units"] == UNITS and history["stress_channel"] == "signed_nominal_uniaxial_surface_normal_stress",
            "signed dimensioned normal-stress channel required")
    require(history["qualified_fatigue_curve"] is None and history["physical_Miner_damage"] is None and
            history["remaining_life"] is None and history["new_measurements"] == 0 and
            history["physical_validation"] is False and history["maintenance_authority"] == "none",
            "exchange must not claim a fatigue curve, damage, life or physical validation")
    for key in ("history_id", "component_id"):
        text(history[key])
    provenance = history["provenance"]
    fields(provenance, "loading identity rights evidence_class")
    for value in provenance.values():
        text(value)
    require(provenance["evidence_class"] == "authored_sensitivity", "authored loading evidence required")
    base = history["base_beam"]
    fields(base, "schema_version case_id units blade_count rpm material_temperature_K equivalent_transverse_acceleration_m_s2 materials segments criteria provenance")
    require(base["schema_version"] == "spanwise-blade-mechanics/1.0.0" and base["units"] == BEAM_UNITS,
            "unsupported beam model or source units")
    number(base["rpm"], 0, 1e7)
    number(base["material_temperature_K"], 1, 1e5)
    number(base["equivalent_transverse_acceleration_m_s2"], 0, 1e4)
    segments = base["segments"]
    require(type(segments) is list and 1 <= len(segments) <= 64, "bounded segment list required")
    configuration = {key: deepcopy(value) for key, value in base.items() if key not in ("case_id", "provenance")}
    for segment in configuration["segments"]:
        del segment["aerodynamic_load_inner_N_m"], segment["aerodynamic_load_outer_N_m"]
    require(history["fixed_configuration"] == configuration and history["configuration_sha256"] == digest(configuration),
            "fixed geometry/material/temperature/RPM configuration differs")
    materials = history["resolved_materials"]
    require(type(materials) is list and 1 <= len(materials) <= 16, "resolved materials required")
    resolved = {}
    for material in materials:
        identity = material["material_id"]
        text(identity)
        require(identity not in resolved, "duplicate resolved material")
        number(material["density_kg_m3"], 1e-3, 1e7)
        number(material["youngs_modulus_Pa"], 1, 1e16)
        require(material["qualified_allowable_stress_Pa"] is None and material["strength_assessment"] == "not_available",
                "unqualified strength must remain absent")
        resolved[identity] = material
    require({s["material_id"] for s in segments} == set(resolved) == {m["material_id"] for m in base["materials"]},
            "declared/resolved material identities differ")
    require(len(base["materials"]) == len(resolved), "duplicate declared material identity")
    for declaration in base["materials"]:
        _material_resolution(declaration, resolved[declaration["material_id"]], base["material_temperature_K"])
    previous = None
    for segment in segments:
        fields(segment, "r_inner_m r_outer_m chord_m thickness_m material_id aerodynamic_load_inner_N_m aerodynamic_load_outer_N_m")
        for key in ("r_inner_m", "r_outer_m"):
            number(segment[key], 0, 100)
        require(segment["r_outer_m"]-segment["r_inner_m"] >= 1e-6 and
                (previous is None or previous == segment["r_inner_m"]), "contiguous supported spans required")
        previous = segment["r_outer_m"]
        for key in ("chord_m", "thickness_m"):
            number(segment[key], 1e-6, 10)
        for key in ("aerodynamic_load_inner_N_m", "aerodynamic_load_outer_N_m"):
            number(segment[key], 0, 1e8)
    point = history["material_point"]
    fields(point, "point_id interface_index side surface_normalized_y radius_m material_id chord_m thickness_m")
    text(point["point_id"])
    index = point["interface_index"]
    require(type(index) is int and 0 <= index <= len(segments), "integer fixed interface required")
    require(point["side"] in ("inboard_section_limit", "outboard_section_limit"), "fixed one-sided section required")
    require(type(point["surface_normalized_y"]) is int and point["surface_normalized_y"] in (-1, 1), "fixed signed free surface required")
    segment_index = index-(point["side"] == "inboard_section_limit")
    require(0 <= segment_index < len(segments), "selected side has no material")
    section = segments[segment_index]
    radius = segments[index]["r_inner_m"] if index < len(segments) else segments[-1]["r_outer_m"]
    require(all(point[key] == section[key] for key in ("material_id", "chord_m", "thickness_m")) and point["radius_m"] == radius,
            "fixed material-point geometry differs")
    require(history["material_point_sha256"] == digest({"component_id": history["component_id"],
                                                       "configuration": configuration, "point": point}), "point hash differs")
    material = resolved[point["material_id"]]
    reference = history["material_reference"]
    require(reference == {"material_id": material["material_id"], "evidence_class": material["evidence_class"],
                          "density_kg_m3": material["density_kg_m3"], "youngs_modulus_Pa": material["youngs_modulus_Pa"],
                          "resolved_reference_sha256": digest(material), "qualified_allowable_stress_Pa": None,
                          "qualified_fatigue_curve": None}, "selected material reference differs")
    rows = history["samples"]
    require(type(rows) is list and 2 <= len(rows) <= 1024 and
            history["scheduled_knots"] == history["evaluated_knots"] == len(rows) and history["failed_domain_knots"] == [],
            "all scheduled knots must be evaluated and supported")
    area = section["chord_m"]*section["thickness_m"]
    inertia = section["chord_m"]*section["thickness_m"]**3/12
    omega = base["rpm"]*2*math.pi/60
    previous_time = -1.
    for i, row in enumerate(rows):
        fields(row, "time_s flap_load_scale normal_stress_Pa centrifugal_normal_stress_Pa surface_bending_stress_Pa surface_transverse_shear_stress_Pa axial_force_N bending_moment_N_m area_m2 second_moment_m4 source_input_sha256 source_calculation_sha256 source_domain_status source_domain_reasons")
        number(row["time_s"], 0, 1e6)
        number(row["flap_load_scale"], 0, 100)
        require(row["time_s"] > previous_time, "strictly increasing block-relative times required")
        previous_time = row["time_s"]
        require(row["source_domain_status"] == "computed_within_declared_1D_domain" and row["source_domain_reasons"] == [],
                "unsupported source knot")
        normal_terms, moment_terms = [], []
        for outer in segments[index:]:
            length = outer["r_outer_m"]-outer["r_inner_m"]
            line_mass = resolved[outer["material_id"]]["density_kg_m3"]*outer["chord_m"]*outer["thickness_m"]
            q_body = line_mass*base["equivalent_transverse_acceleration_m_s2"]
            q0 = outer["aerodynamic_load_inner_N_m"]*row["flap_load_scale"]+q_body
            q1 = outer["aerodynamic_load_outer_N_m"]*row["flap_load_scale"]+q_body
            normal_terms.append(line_mass*omega**2*length*(outer["r_inner_m"]+outer["r_outer_m"])/2)
            moment_terms.append(length*(q0+q1)/2*(outer["r_inner_m"]-radius)+length**2*(q0+2*q1)/6)
        normal, moment = math.fsum(normal_terms), math.fsum(moment_terms)
        axial, bending = normal/area, moment*section["thickness_m"]/(2*inertia)
        for key, expected in (("axial_force_N", normal), ("bending_moment_N_m", moment), ("area_m2", area),
                              ("second_moment_m4", inertia), ("centrifugal_normal_stress_Pa", axial),
                              ("surface_bending_stress_Pa", bending)):
            number(row[key], 0, 1e100)
            close(row[key], expected)
        require(row["surface_transverse_shear_stress_Pa"] == 0, "only source rectangular free-surface channel supported")
        number(row["normal_stress_Pa"], -1e15, 1e15)
        # Use the actual section's signed terms; near cancellation is not scaled
        # against the small signed residual in the independent summation check.
        require(row["normal_stress_Pa"] == row["centrifugal_normal_stress_Pa"]+
                point["surface_normalized_y"]*row["surface_bending_stress_Pa"], "signed physical-point stress differs")
        beam = deepcopy(base)
        beam["case_id"] += ":history-knot-"+str(i)
        for scaled in beam["segments"]:
            scaled["aerodynamic_load_inner_N_m"] *= row["flap_load_scale"]
            scaled["aerodynamic_load_outer_N_m"] *= row["flap_load_scale"]
        require(row["source_input_sha256"] == digest(beam), "source snapshot input hash differs")
        numerical_sources = {key: value for key, value in sources.items() if key != PRODUCER_SOURCE and key not in
                             ("successors/spanwise-blade-v1/src/spanwise_blade.py",)}
        numerical_sources["spanwise_blade.py"] = sources["successors/spanwise-blade-v1/src/spanwise_blade.py"]
        require(row["source_calculation_sha256"] == digest({"model": base["schema_version"], "input": beam, "sources": numerical_sources}),
                "source snapshot calculation hash differs")
    require(rows[0]["time_s"] == 0 and history["period_s"] == rows[-1]["time_s"] > 0,
            "closed block duration differs")
    require(rows[0]["flap_load_scale"] == rows[-1]["flap_load_scale"] and
            rows[0]["normal_stress_Pa"] == rows[-1]["normal_stress_Pa"], "open load/stress block")
    request = {"schema_version": "blade-stress-history-request/1.0.0", "history_id": history["history_id"],
               "component_id": history["component_id"], "point": {key: point[key] for key in
                   ("point_id", "interface_index", "side", "surface_normalized_y")},
               "base_beam": base, "load_knots": [{"time_s": r["time_s"], "flap_load_scale": r["flap_load_scale"]} for r in rows],
               "assumptions": history["assumptions"], "provenance": provenance}
    require(history["input_sha256"] == digest(request) and history["calculation_sha256"] ==
            digest({"version": PRODUCER_VERSION, "input": request, "sources": sources}), "reconstructable request binding differs")


def consume_file(path, expected_pin):
    """Consume exact caller-pinned JSON data only; never import AE03 code.

    The caller must obtain the expected pin from the registered handoff. A pin
    computed from an arbitrary file does not authenticate its physical origin.
    """
    require(hashlib.sha256(Path(__file__).read_bytes()).hexdigest() == IMPLEMENTATION_SHA256, "consumer changed after import")
    fields(expected_pin, "payload_sha256 payload_bytes producer_version source_sha256 history_id component_id configuration_sha256 material_point_sha256")
    sha(expected_pin["payload_sha256"])
    size = expected_pin["payload_bytes"]
    require(type(size) is int and 0 < size <= 8_000_000, "bounded payload size required")
    with Path(path).open("rb") as stream:
        raw = stream.read(size+1)
    require(len(raw) == size and hashlib.sha256(raw).hexdigest() == expected_pin["payload_sha256"], "raw payload pin differs")

    def unique(pairs):
        record = {}
        for key, value in pairs:
            require(key not in record, "duplicate JSON field")
            record[key] = value
        return record

    def nonfinite(value):
        raise ValueError("nonfinite JSON constant: "+value)

    try:
        history = json.loads(raw, object_pairs_hook=unique, parse_constant=nonfinite)
        digest(history)
        _admit(history, expected_pin)
    except (KeyError, TypeError, OverflowError, UnicodeError, RecursionError) as exc:
        raise ValueError("malformed or unsupported history exchange") from exc
    counted = rainflow_closed([row["normal_stress_Pa"] for row in history["samples"]])
    return {"schema_version": VERSION, "history_id": history["history_id"], "component_id": history["component_id"],
            "status": "closed_block_exposure_counted", "exchange_pin": deepcopy(expected_pin),
            "implementation_sha256": IMPLEMENTATION_SHA256,
            "calculation_sha256": digest({"model": VERSION, "exchange_pin": expected_pin, "source": IMPLEMENTATION_SHA256}),
            "material_point": history["material_point"], "configuration_sha256": history["configuration_sha256"],
            "period_s": history["period_s"], "cycle_exposure": counted,
            "qualified_fatigue_curve": None, "physical_Miner_damage": None, "remaining_life": None,
            "new_measurements": 0, "physical_validation": False, "maintenance_authority": "none",
            "limits": ["One explicitly closed authored quasi-static fixed-point block; no forced closure, filtering or RPM-derived cycles.",
                       "Ranges and signed means are nominal scalar exposure, not local notch stress, damage or fatigue life.",
                       "Binary64 serialization/counting establishes neither physical resolution nor a noise threshold.",
                       "Caller source/data pins bind a calculation; they do not authenticate provenance declarations or validate dynamics."]}
