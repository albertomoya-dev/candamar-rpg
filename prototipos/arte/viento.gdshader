shader_type canvas_item;
// Mece por filas de píxeles la parte alta del dibujo.
uniform float still_from = 0.62;
uniform float clock = 0.0;
void fragment() {
	vec2 size = 1.0 / TEXTURE_PIXEL_SIZE;
	vec2 cell = floor(UV * size / vec2(9.0, 7.0));
	float gust = sin(clock * 1.3 + cell.x * 0.55 + cell.y * 0.35) + sin(clock * 0.47 + cell.x * 0.2) * 0.7;
	float amount = UV.y < still_from ? floor(gust * 0.75 + 0.5) : 0.0;
	COLOR = texture(TEXTURE, UV + vec2(amount, 0.0) * TEXTURE_PIXEL_SIZE);
}
