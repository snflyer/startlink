from __future__ import annotations

from manim import (
    BLACK,
    BLUE_A,
    BLUE_E,
    DEGREES,
    DL,
    DOWN,
    GREEN_C,
    GREY_A,
    GREY_B,
    IN,
    LEFT,
    OUT,
    UL,
    UR,
    YELLOW,
    Circle,
    Dot3D,
    Line,
    Sphere,
    Text,
    ThreeDScene,
    ValueTracker,
    VGroup,
    VMobject,
)

from .config import EARTH_SCENE_RADIUS, SIMULATED_SECONDS_PER_SCENE_SECOND, RenderSettings
from .orbit import (
    dominant_shell_lines,
    km_to_scene,
    make_satellite_trajectory,
    orbital_period_minutes,
    position_eci_km,
    trajectory_position,
)
from .tle import fetch_starlink_tles, propagation_label


def make_orbit_curve(satellite, samples: int) -> VMobject:
    period_seconds = orbital_period_minutes(satellite.mean_motion_rev_day) * 60.0
    points = [km_to_scene(position_eci_km(satellite, period_seconds * step / samples)) for step in range(samples + 1)]
    curve = VMobject()
    curve.set_points_as_corners(points)
    curve.set_stroke(BLUE_E, width=0.35, opacity=0.22)
    return curve


class StarlinkConstellationScene(ThreeDScene):
    """3D Starlink constellation visualization from current public CelesTrak TLE records."""

    def construct(self):
        settings = RenderSettings.from_environment()
        satellites = fetch_starlink_tles(settings)
        satellite_count = len(satellites)
        propagation_name = propagation_label()

        self.camera.background_color = BLACK
        self.set_camera_orientation(phi=68 * DEGREES, theta=-42 * DEGREES, zoom=0.72, focal_distance=8)

        title = Text("SpaceX Starlink constellation", font_size=30)
        subtitle = Text(
            f"{satellite_count:,} current public CelesTrak STARLINK TLE records · propagation: {propagation_name}",
            font_size=18,
            color=GREY_B,
        )
        title.to_corner(UL)
        subtitle.next_to(title, DOWN, aligned_edge=LEFT)
        self.add_fixed_in_frame_mobjects(title, subtitle)

        earth = Sphere(
            radius=EARTH_SCENE_RADIUS,
            resolution=(48, 96),
            fill_color=BLUE_E,
            fill_opacity=0.92,
            stroke_color=BLUE_A,
            stroke_opacity=0.25,
        )
        atmosphere = Sphere(
            radius=EARTH_SCENE_RADIUS * 1.025,
            resolution=(32, 64),
            fill_color=BLUE_A,
            fill_opacity=0.08,
            stroke_opacity=0,
        )
        equator = Circle(radius=EARTH_SCENE_RADIUS, color=GREEN_C, stroke_width=1.2, stroke_opacity=0.45)
        polar_axis = Line(
            EARTH_SCENE_RADIUS * 1.28 * OUT,
            EARTH_SCENE_RADIUS * 1.28 * IN,
            color=GREY_B,
            stroke_width=1,
            stroke_opacity=0.45,
        )
        self.add(earth, atmosphere, equator, polar_axis)

        orbit_group = VGroup(
            *(
                make_orbit_curve(satellite, settings.orbit_samples)
                for satellite in satellites[:: settings.orbit_line_stride]
            )
        )
        self.add(orbit_group)

        orbit_note = Text(
            f"Orbit curves shown: every {settings.orbit_line_stride} record(s); "
            "all loaded satellite markers animate on precomputed paths",
            font_size=15,
            color=GREY_B,
        ).next_to(subtitle, DOWN, aligned_edge=LEFT)
        self.add_fixed_in_frame_mobjects(orbit_note)

        trajectories = [make_satellite_trajectory(satellite, settings.trajectory_samples) for satellite in satellites]
        periods = [orbital_period_minutes(satellite.mean_motion_rev_day) * 60.0 for satellite in satellites]

        satellite_dots = VGroup(
            *[Dot3D(point=trajectory[0], radius=0.01, color=YELLOW, resolution=(5, 5)) for trajectory in trajectories]
        )
        self.add(satellite_dots)

        time_tracker = ValueTracker(0.0)
        self.add(time_tracker)

        def advance_time(tracker: ValueTracker, dt: float):
            tracker.increment_value(dt)

        def update_satellites(group: VGroup):
            elapsed_seconds = time_tracker.get_value() * SIMULATED_SECONDS_PER_SCENE_SECOND
            for dot, trajectory, period_seconds in zip(group, trajectories, periods, strict=True):
                dot.move_to(trajectory_position(trajectory, elapsed_seconds, period_seconds))

        time_tracker.add_updater(advance_time)
        satellite_dots.add_updater(update_satellites)

        elapsed_group = Text("0.0 simulated hours", font_size=20, color=YELLOW).to_corner(UR)

        def update_elapsed_label(mob):
            hours = time_tracker.get_value() * SIMULATED_SECONDS_PER_SCENE_SECOND / 3600.0
            mob.become(Text(f"{hours:.1f} simulated hours", font_size=20, color=YELLOW).move_to(mob))

        elapsed_group.add_updater(update_elapsed_label)
        self.add_fixed_in_frame_mobjects(elapsed_group)

        shell_label = Text(
            "Dominant shells derived from TLE mean motion/inclination:\n" + "\n".join(dominant_shell_lines(satellites)),
            font_size=17,
            line_spacing=0.72,
            color=GREY_A,
        ).to_corner(DL)
        self.add_fixed_in_frame_mobjects(shell_label)

        source_note = Text(
            "Data: CelesTrak GROUP=starlink TLE · Camera: scripted zoom/rotation; OpenGL interactive_embed optional",
            font_size=15,
            color=GREY_B,
        ).to_edge(DOWN)
        self.add_fixed_in_frame_mobjects(source_note)

        self.wait(1.5)
        self.begin_ambient_camera_rotation(rate=0.035, about="theta")
        self.wait(6)

        self.move_camera(phi=78 * DEGREES, theta=35 * DEGREES, zoom=0.95, run_time=3)
        self.wait(4)
        self.move_camera(phi=54 * DEGREES, theta=155 * DEGREES, zoom=1.35, run_time=4)
        self.wait(4)
        self.move_camera(phi=72 * DEGREES, theta=260 * DEGREES, zoom=0.62, run_time=4)
        self.wait(4)

        self.stop_ambient_camera_rotation()
        satellite_dots.clear_updaters()
        time_tracker.clear_updaters()
        elapsed_group.clear_updaters()

        if settings.interactive_embed:
            self.interactive_embed()
