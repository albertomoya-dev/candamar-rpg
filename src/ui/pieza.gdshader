shader_type canvas_item;
// Casas, árboles y trastos de un exterior: abre un hueco tramado donde tapan al personaje y, de día, apaga cristales y faroles.
uniform bool lit = false;
uniform vec2 hole = vec2(0.0); // el centro del hueco, medido desde el pie del dibujo
uniform float open = 0.0; // de 0, cerrado, a 1

// Los colores del fuego (FIRE en tools/arte/generar.py), los mismos que brillan en luz.gdshader.
const vec3 FIRE[4] = {vec3(184.0, 86.0, 43.0), vec3(235.0, 156.0, 63.0), vec3(255.0, 216.0, 121.0), vec3(255.0, 244.0, 196.0)};
varying vec2 at;

float bayer(ivec2 p) {
	int m[16] = {0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5};
	return (float(m[(p.y % 4) * 4 + p.x % 4]) + 0.5) / 16.0;
}

void vertex() { at = VERTEX; }

void fragment() {
	if (!lit) {
		for (int i = 0; i < 4; i++) {
			if (distance(COLOR.rgb * 255.0, FIRE[i]) < 1.5) {
				COLOR.rgb = i > 1 ? vec3(0.42, 0.47, 0.50) : vec3(0.24, 0.28, 0.33);
				break;
			}
		}
	}
	if (open > 0.0) {
		float away = length((floor(at) - hole) * vec2(1.15, 1.0)) / (46.0 * open);
		if (smoothstep(0.72, 1.0, away) < bayer(ivec2(floor(at)) + ivec2(4096))) COLOR.a = 0.0;
	}
}
