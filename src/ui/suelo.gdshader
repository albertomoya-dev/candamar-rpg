shader_type canvas_item;
// El suelo de un exterior. Donde la máscara dice que hay agua, le corren brillos río abajo.
uniform sampler2D water : filter_nearest;
uniform float beat = 0.0; // segundos, a saltos: el agua se mueve a dibujos, como todo lo demás
uniform float turn = 540.0; // a esta altura el río deja de bajar y tuerce a la derecha

const vec3 CREST = vec3(157.0, 188.0, 170.0) / 255.0;
const vec3 RIPPLE = vec3(90.0, 136.0, 134.0) / 255.0;
const vec3 DEEP = vec3(36.0, 64.0, 74.0) / 255.0;

float hash(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
float noise(vec2 p) {
	vec2 i = floor(p), f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(hash(i), hash(i + vec2(1, 0)), f.x), mix(hash(i + vec2(0, 1)), hash(i + vec2(1, 1)), f.x), f.y);
}

void fragment() {
	vec4 base = texture(TEXTURE, UV);
	if (texture(water, UV).r > 0.5) {
		vec2 p = floor(UV / TEXTURE_PIXEL_SIZE);
		vec2 flow = p.y < turn + (p.x - 2180.0) * 0.35 ? vec2(p.x, p.y - beat * 34.0) : vec2(p.y, p.x - beat * 34.0);
		float n = noise(flow * vec2(0.11, 0.035)) * 0.7 + noise(flow * vec2(0.30, 0.08) + 9.0) * 0.3;
		if (n > 0.76) base.rgb = CREST;
		else if (n > 0.64) base.rgb = mix(base.rgb, RIPPLE, 0.75);
		else if (n < 0.27) base.rgb = mix(base.rgb, DEEP, 0.6);
	}
	COLOR = base;
}
