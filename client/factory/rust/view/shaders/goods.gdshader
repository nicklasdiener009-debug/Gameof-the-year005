shader_type spatial;
#ifdef TEXTURED
render_mode world_vertex_coords;
#else
render_mode specular_disabled, world_vertex_coords;
#endif

// INSTANCE_CUSTOM: how far the good moved in the last tick, then its item number, with nine tenths of
// its heat behind the point.
uniform float tick_part;
uniform vec4 item_colour[512] : source_color;

varying flat vec3 item;
varying flat float hot;

//SHEET

void vertex() {
	VERTEX -= INSTANCE_CUSTOM.xyz * (1.0 - tick_part);
	item = item_colour[int(INSTANCE_CUSTOM.w + 0.001)].rgb;
	hot = clamp(fract(INSTANCE_CUSTOM.w + 0.001) / 0.9, 0.0, 1.0);
}

void fragment() {
#ifdef TEXTURED
	ALBEDO = texture(sheet_colour, UV).rgb * COLOR.rgb;
	NORMAL_MAP = texture(sheet_normal, UV).rgb;
	vec3 orm = texture(sheet_orm, UV).rgb;
	AO = orm.r;
	ROUGHNESS = orm.g;
	METALLIC = orm.b * (1.0 - hot);
#else
	ALBEDO = item * COLOR.rgb;
	ROUGHNESS = 1.0;
#endif
	// Dark red when it cools, orange when it comes out of the fire.
	EMISSION = mix(vec3(0.6, 0.02, 0.0), vec3(1.15, 0.26, 0.01), hot) * hot * hot;
	ALBEDO *= 1.0 - 0.9 * hot;
}
