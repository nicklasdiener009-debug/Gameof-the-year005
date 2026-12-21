shader_type spatial;
#ifdef TEXTURED
render_mode world_vertex_coords;
#else
render_mode specular_disabled, world_vertex_coords;
#endif

// INSTANCE_CUSTOM: how far the good moved in the last tick, then its item number.
uniform float tick_part;
uniform vec4 item_colour[512] : source_color;

varying flat vec3 item;

//SHEET

void vertex() {
	VERTEX -= INSTANCE_CUSTOM.xyz * (1.0 - tick_part);
	item = item_colour[int(INSTANCE_CUSTOM.w + 0.5)].rgb;
}

void fragment() {
#ifdef TEXTURED
	ALBEDO = texture(sheet_colour, UV).rgb * COLOR.rgb;
	NORMAL_MAP = texture(sheet_normal, UV).rgb;
	vec3 orm = texture(sheet_orm, UV).rgb;
	AO = orm.r;
	ROUGHNESS = orm.g;
	METALLIC = orm.b;
#else
	ALBEDO = item * COLOR.rgb;
	ROUGHNESS = 1.0;
#endif
}
