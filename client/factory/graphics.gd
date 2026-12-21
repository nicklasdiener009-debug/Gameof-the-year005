class_name Graphics
extends Node
## Sun, sky, light and picture settings of the factory look, and what keeps them smooth.
##
## Add it to a scene. It makes its own sun and sky, unless `sun` and `surroundings` are set.
## Nobody has measured these settings on a real graphics chip yet. So it looks at the time the
## chip needs per picture, and draws fewer pixels when that is too long.

enum Level { MAC, PC, SIMPLE }

## MAC is meant for a MacBook Air with an M5, PC for a gaming computer.
@export var level: Level = Level.MAC
@export var sun: DirectionalLight3D
@export var surroundings: WorldEnvironment
## Milliseconds the graphics chip may take per picture. 60 pictures a second leave 16.6.
@export var budget: float = 13.5
@export var adapts: bool = true

const LEAST: float = 0.5
const STEP: float = 0.07
const LOOK_EVERY: float = 0.5

var most: float = 1.0
var scale: float = 1.0
## Smoothed time of the graphics chip per picture, in milliseconds. 0 where it can't be measured.
var chip: float = 0.0
var waited: float = 0.0
var calm: float = 0.0
## How many extras are off because fewer pixels alone were not enough.
var given_up: int = 0


func _ready() -> void:
	if sun == null:
		sun = DirectionalLight3D.new()
		sun.rotation_degrees = Vector3(-22.0, -128.0, 0.0)
		add_child(sun)
	if surroundings == null:
		surroundings = WorldEnvironment.new()
		add_child(surroundings)
	if surroundings.environment == null:
		surroundings.environment = Environment.new()
	if RenderingServer.get_current_rendering_method() == "gl_compatibility":
		level = Level.SIMPLE
	apply()
	RenderingServer.viewport_set_measure_render_time(get_viewport().get_viewport_rid(), true)


func apply() -> void:
	var view: Viewport = get_viewport()
	light()
	sky()
	given_up = 0
	# A Mac's screen has far more pixels than anyone sees while playing.
	var high: float = float(DisplayServer.window_get_size().y)
	var wanted: float = 1440.0 if level == Level.PC else 1200.0
	most = clampf(wanted / maxf(high, 1.0), LEAST, 1.0)
	scale = most
	view.scaling_3d_scale = scale
	if OS.get_name() == "macOS" and level != Level.SIMPLE:
		view.scaling_3d_mode = Viewport.SCALING_3D_MODE_METALFX_SPATIAL
	elif level == Level.PC:
		view.scaling_3d_mode = Viewport.SCALING_3D_MODE_FSR
	# Cheap on Apple's chips, and steady on ropes, shingles and belts where other ways shimmer.
	view.msaa_3d = Viewport.MSAA_4X
	view.anisotropic_filtering_level = Viewport.ANISOTROPY_8X
	view.positional_shadow_atlas_size = 4096 if level == Level.PC else 2048
	RenderingServer.directional_shadow_atlas_set_size(4096, true)
	RenderingServer.directional_soft_shadow_filter_set_quality(
			RenderingServer.SHADOW_QUALITY_SOFT_HIGH if level == Level.PC
			else RenderingServer.SHADOW_QUALITY_SOFT_MEDIUM)
	RenderingServer.environment_set_ssao_quality(
			RenderingServer.ENV_SSAO_QUALITY_HIGH if level == Level.PC
			else RenderingServer.ENV_SSAO_QUALITY_MEDIUM, level != Level.PC, 0.5, 2, 50.0, 300.0)


func light() -> void:
	sun.light_color = Color(1.0, 0.78, 0.55)
	sun.light_energy = 2.8
	sun.light_angular_distance = 0.5
	sun.shadow_enabled = true
	sun.shadow_blur = 1.0
	sun.directional_shadow_mode = DirectionalLight3D.SHADOW_PARALLEL_4_SPLITS
	sun.directional_shadow_max_distance = 200.0 if level == Level.PC else 110.0
	sun.directional_shadow_blend_splits = level == Level.PC


func sky() -> void:
	var e: Environment = surroundings.environment
	if e.sky == null:
		var paint: ProceduralSkyMaterial = ProceduralSkyMaterial.new()
		paint.sky_top_color = Color(0.15, 0.25, 0.42)
		paint.sky_horizon_color = Color(0.72, 0.60, 0.48)
		paint.sky_curve = 0.1
		paint.ground_horizon_color = Color(0.50, 0.43, 0.36)
		paint.ground_bottom_color = Color(0.22, 0.20, 0.17)
		paint.sun_angle_max = 12.0
		e.sky = Sky.new()
		e.sky.sky_material = paint
	e.background_mode = Environment.BG_SKY
	# Blue shade against the warm sun gives the stone its depth.
	e.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
	e.ambient_light_energy = 0.85
	e.tonemap_mode = Environment.TONE_MAPPER_AGX
	e.tonemap_exposure = 1.2
	e.ssao_enabled = level != Level.SIMPLE
	e.ssao_radius = 1.0
	e.ssao_intensity = 2.6
	e.ssao_light_affect = 0.15
	e.ssil_enabled = level == Level.PC
	e.glow_enabled = true
	e.glow_intensity = 0.6
	e.glow_bloom = 0.02
	e.glow_hdr_threshold = 1.3
	e.fog_enabled = true
	e.fog_density = 0.005
	e.fog_light_color = Color(0.56, 0.50, 0.44)
	e.fog_sun_scatter = 0.15
	e.fog_sky_affect = 0.15
	e.volumetric_fog_enabled = level == Level.PC
	e.volumetric_fog_density = 0.006
	e.volumetric_fog_length = 90.0
	e.adjustment_enabled = true
	e.adjustment_contrast = 1.1
	e.adjustment_saturation = 1.0


func _process(delta: float) -> void:
	var now: float = RenderingServer.viewport_get_measured_render_time_gpu(get_viewport().get_viewport_rid())
	# A chip that can't tell gives 0, and one long picture is no reason to change anything.
	chip = lerpf(chip, minf(now, 100.0), 0.05)
	waited += delta
	if not adapts or chip <= 0.01 or waited < LOOK_EVERY:
		return
	if chip > budget:
		calm = 0.0
		waited = -1.0
		if scale > LEAST:
			set_scale(scale - STEP)
		else:
			give_up()
	elif chip < budget * 0.7:
		calm += waited
		waited = 0.0
		# Going up again has to last, or the picture would keep changing.
		if calm > 8.0 and scale < most:
			calm = 0.0
			set_scale(scale + STEP)
	else:
		calm = 0.0
		waited = 0.0


func set_scale(to: float) -> void:
	scale = clampf(to, LEAST, most)
	get_viewport().scaling_3d_scale = scale


## What costs most for what it adds goes first.
func give_up() -> void:
	var e: Environment = surroundings.environment
	match given_up:
		0:
			e.ssil_enabled = false
			e.volumetric_fog_enabled = false
		1:
			e.ssao_enabled = false
		2:
			RenderingServer.directional_soft_shadow_filter_set_quality(RenderingServer.SHADOW_QUALITY_SOFT_LOW)
			sun.directional_shadow_mode = DirectionalLight3D.SHADOW_PARALLEL_2_SPLITS
			sun.directional_shadow_max_distance = 60.0
		3:
			get_viewport().msaa_3d = Viewport.MSAA_2X
		_:
			return
	given_up += 1


## One line for the screen or a report.
func report() -> String:
	return "%.1f ms on the chip, %d%% of the pixels wide, %d extras off" % [chip, roundi(scale * 100.0), given_up]
