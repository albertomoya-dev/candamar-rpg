shader_type canvas_item;
// Personajes al aire libre: de noche, un filo claro en el borde; detrás de un edificio, solo su silueta.
uniform float rim = 0.0;
uniform bool ghost = false;

void fragment() {
	vec2 px = TEXTURE_PIXEL_SIZE;
	float around = min(min(texture(TEXTURE, UV + vec2(px.x, 0.0)).a, texture(TEXTURE, UV - vec2(px.x, 0.0)).a),
		min(texture(TEXTURE, UV + vec2(0.0, px.y)).a, texture(TEXTURE, UV - vec2(0.0, px.y)).a));
	bool edge = COLOR.a > 0.0 && around < 0.5;
	if (ghost) {
		if (texture(TEXTURE, UV).a > 0.5) COLOR.rgb = edge ? vec3(0.93, 0.87, 0.70) : vec3(0.10, 0.08, 0.15);
		if (!edge) COLOR.a *= 0.62;
	} else if (edge) {
		COLOR.rgb = mix(COLOR.rgb, vec3(0.72, 0.80, 1.0), rim);
	}
}
