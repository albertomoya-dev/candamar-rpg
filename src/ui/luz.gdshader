shader_type canvas_item;
// Ilumina la escena ya dibujada: luz ambiente, focos por bandas con tramado, niebla y viñeta.
uniform sampler2D screen : hint_screen_texture, filter_nearest;
uniform vec3 ambient = vec3(0.3, 0.34, 0.55);
uniform vec3 fog_color = vec3(0.16, 0.2, 0.32);
uniform float fog = 0.3;
uniform vec2 size = vec2(640.0, 360.0); // lo pone Stage.fit
uniform vec4 spills[2]; // luz de ventana en el suelo: x centro, y inicio, medio ancho, fuerza
uniform vec3 spill_tints[2];
uniform vec4 lights[32]; // x, y, radio, fuerza
uniform vec3 tints[32];
uniform int light_count = 0;
uniform float clock = 0.0;
uniform bool lit = true; // de día, los cristales y faroles se ven apagados

// Colores que brillan solos: el fuego y las runas (FIRE y RUNE en tools/arte/generar.py)
// y los dos aros de BattleMarks (quién actúa y quién es enemigo).
const vec3 GLOW[10] = {vec3(184.0, 86.0, 43.0), vec3(235.0, 156.0, 63.0), vec3(255.0, 216.0, 121.0), vec3(255.0, 244.0, 196.0),
	vec3(63.0, 127.0, 147.0), vec3(127.0, 196.0, 196.0), vec3(196.0, 240.0, 220.0), vec3(244.0, 255.0, 240.0),
	vec3(240.0, 197.0, 92.0), vec3(208.0, 78.0, 62.0)};

float bayer(ivec2 p) {
	int m[16] = {0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5};
	return (float(m[(p.y % 4) * 4 + p.x % 4]) + 0.5) / 16.0;
}
float hash(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
float noise(vec2 p) {
	vec2 i = floor(p), f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(hash(i), hash(i + vec2(1, 0)), f.x), mix(hash(i + vec2(0, 1)), hash(i + vec2(1, 1)), f.x), f.y);
}
float bands(float v, float steps, float d) { return floor(v * steps + d) / steps; }

void fragment() {
	vec3 base = texture(screen, SCREEN_UV).rgb;
	vec2 p = floor(UV * size);
	float d = 0.5 + (bayer(ivec2(p)) - 0.5) * 0.45; // tramado solo en el borde de cada banda
	int which = 10;
	for (int i = 0; i < 10; i++) if (distance(base * 255.0, GLOW[i]) < 1.5) which = i;
	bool glows = which < 10;
	if (which < 4 && !lit) {
		glows = false;
		base = dot(base, vec3(0.33)) > 0.75 ? vec3(0.42, 0.47, 0.50) : vec3(0.24, 0.28, 0.33);
	}
	vec3 sum = vec3(0.0);
	for (int i = 0; i < light_count; i++) {
		vec2 off = (p - lights[i].xy) * vec2(1.0, 1.25);
		float a = clamp(1.0 - length(off) / lights[i].z, 0.0, 1.0);
		sum += tints[i] * bands(a * a, 9.0, d) * lights[i].w;
	}
	for (int i = 0; i < 2; i++) {
		float down = p.y - spills[i].y;
		float half_w = spills[i].z + down * 0.42;
		if (down > 0.0 && down < 40.0 && abs(p.x - spills[i].x) < half_w) {
			float side_fade = 1.0 - smoothstep(0.45, 1.0, abs(p.x - spills[i].x) / half_w);
			sum += spill_tints[i] * bands((1.0 - down / 40.0) * side_fade, 6.0, d) * spills[i].w;
		}
	}
	sum *= min(1.0, 0.95 / max(0.001, max(sum.r, max(sum.g, sum.b)))); // la luz no quema los tonos claros
	vec3 col = base * (ambient + sum);
	float n = noise(p * vec2(0.018, 0.045) + vec2(clock * 0.10, clock * 0.02)) * 0.65 + noise(p * vec2(0.05, 0.11) - vec2(clock * 0.16, 0.0)) * 0.35;
	float f = bands(smoothstep(0.35, 0.85, n) * mix(0.55, 1.0, p.y / size.y), 6.0, d) * fog;
	col = mix(col, fog_color + sum * 0.30, f);
	col += sum * 0.025;
	if (glows) col = base;
	vec2 v = UV - 0.5;
	col *= 1.0 - bands(clamp(dot(v, v) * 1.5 - 0.12, 0.0, 0.6), 8.0, d);
	COLOR = vec4(col, 1.0);
}
