#version 330 core

in vec3 vCor;
in float vBrilho;
out vec4 corFinal;

void main() {
    float distancia = length(gl_PointCoord * 2.0 - 1.0);
    float borda = 1.0 - smoothstep(0.05, 0.97, distancia);
    corFinal = vec4(vCor, 0.44 * borda * vBrilho);
}
