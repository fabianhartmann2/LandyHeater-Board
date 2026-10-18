/* Querschnitts-Feldlöser (2D, Laplace, finite Differenzen) für gekoppelte Microstrip-Leitungen auf L1 über der
 * GND-Ebene L2. Gegentakt (odd mode) mit Symmetrie: Mittellinie x = 0 auf 0 V, Leiter x ∈ [s/2, s/2 + w] auf 1 V.
 * Kapazität je Länge aus der Feldenergie, einmal mit Dielektrika, einmal in Luft:
 *   Z_odd = 1 / (c0 · sqrt(C · C_luft)),  Z_diff = 2 · Z_odd.
 * Aufruf: usb_impedanz w s h er t tm erm   (mm bzw. relative Permittivität)
 *   w Leiterbreite, s Abstand, h Prepreg-Dicke, er Prepreg, t Kupferdicke, tm Lötstopplack-Dicke, erm Lack.
 * Ausgabe: Z_diff Z_odd eps_eff
 */
#include <math.h>
#include <stdio.h>
#include <stdlib.h>

static double D;            /* Rastermaß mm, verfeinert 0,02 → 0,0025 */

static int NX, NY;
static double *V, *E;       /* Potential an Knoten, Permittivität je Zelle */
static char *FIX;

#define IV(i, j) ((j) * (NX + 1) + (i))
#define IE(i, j) ((j) * NX + (i))

static double eps(int i, int j) {   /* Zelle (i, j); außerhalb: Randzelle */
    if (i < 0) i = 0; if (i >= NX) i = NX - 1; if (j < 0) j = 0; if (j >= NY) j = NY - 1;
    return E[IE(i, j)];
}

static double solve(void) {
    int n = NX > NY ? NX : NY; double om = 2.0 / (1.0 + 3.14159265 / n);
    for (int it = 0; it < 200000; it++) {
        double dmax = 0;
        for (int j = 1; j < NY; j++)
            for (int i = 1; i < NX; i++) {
                int k = IV(i, j);
                if (FIX[k]) continue;
                double ee = 0.5 * (eps(i, j) + eps(i, j - 1)), ew = 0.5 * (eps(i - 1, j) + eps(i - 1, j - 1));
                double en = 0.5 * (eps(i, j) + eps(i - 1, j)), es = 0.5 * (eps(i, j - 1) + eps(i - 1, j - 1));
                double v = (ee * V[k + 1] + ew * V[k - 1] + en * V[k + NX + 1] + es * V[k - NX - 1]) / (ee + ew + en + es);
                double d = v - V[k];
                V[k] += om * d;
                if (fabs(d) > dmax) dmax = fabs(d);
            }
        if (dmax < 1e-7) break;
    }
    /* Energie: Summe über Kanten ε·ΔV² (Rastermaß kürzt sich in 2D heraus) */
    double w = 0;
    for (int j = 0; j <= NY; j++)
        for (int i = 0; i < NX; i++) {
            double d = V[IV(i + 1, j)] - V[IV(i, j)];
            w += 0.5 * (eps(i, j) + eps(i, j - 1)) * d * d;
        }
    for (int j = 0; j < NY; j++)
        for (int i = 0; i <= NX; i++) {
            double d = V[IV(i, j + 1)] - V[IV(i, j)];
            w += 0.5 * (eps(i, j) + eps(i - 1, j)) * d * d;
        }
    return 8.8541878128e-12 * w;     /* C je Meter für die Halbstruktur (ein Leiter gegen Mitte + GND) */
}

static void setup(double w, double s, double h, double er, double t, double tm, double erm, int air) {
    double X = s / 2 + w + 1.2, Y = h + t + 1.2;
    int ox = NX, oy = NY; double *OV = V, od = 2 * D;
    NX = (int)(X / D); NY = (int)(Y / D);
    V = calloc((NX + 1) * (NY + 1), sizeof *V); FIX = calloc((NX + 1) * (NY + 1), 1); E = malloc(NX * NY * sizeof *E);
    if (OV)   /* Startwert: bilinear aus dem gröberen Raster */
        for (int j = 0; j <= NY; j++)
            for (int i = 0; i <= NX; i++) {
                double fx = i * D / od, fy = j * D / od; int a = (int)fx, b = (int)fy;
                if (a >= ox) a = ox - 1; if (b >= oy) b = oy - 1;
                double u = fx - a, v = fy - b;
                V[IV(i, j)] = (1 - u) * (1 - v) * OV[b * (ox + 1) + a] + u * (1 - v) * OV[b * (ox + 1) + a + 1] +
                              (1 - u) * v * OV[(b + 1) * (ox + 1) + a] + u * v * OV[(b + 1) * (ox + 1) + a + 1];
            }
    free(OV);
    double x0 = s / 2, x1 = s / 2 + w, y1 = h + t;
    for (int j = 0; j < NY; j++)
        for (int i = 0; i < NX; i++) {
            double x = (i + 0.5) * D, y = (j + 0.5) * D, e = 1.0;
            if (y < h) e = er;
            else if (!(x > x0 && x < x1 && y < y1)) {
                int mask = (y < h + tm) ||                                           /* Lack auf dem Prepreg */
                           (x > x0 - tm && x < x1 + tm && y < y1 + tm);              /* Lack um den Leiter */
                if (mask) e = erm;
            }
            E[IE(i, j)] = air ? 1.0 : e;
        }
    for (int j = 0; j <= NY; j++)
        for (int i = 0; i <= NX; i++) {
            double x = i * D, y = j * D; int k = IV(i, j);
            if (j == 0 || i == 0 || i == NX || j == NY) { FIX[k] = 1; V[k] = 0; }
            if (x >= x0 - 1e-9 && x <= x1 + 1e-9 && y >= h - 1e-9 && y <= y1 + 1e-9) { FIX[k] = 1; V[k] = 1; }
        }
}

int main(int argc, char **argv) {
    if (argc < 8) { fprintf(stderr, "usb_impedanz w s h er t tm erm\n"); return 1; }
    double a[7]; for (int k = 0; k < 7; k++) a[k] = atof(argv[k + 1]);
    double cc[2];
    for (int air = 0; air < 2; air++) {
        V = NULL;
        for (D = 0.02; D > 0.002; D /= 2) {
            if (V) { free(FIX); free(E); }
            setup(a[0], a[1], a[2], a[3], a[4], a[5], a[6], air); cc[air] = solve();
        }
        free(V); free(FIX); free(E);
    }
    double c = cc[0], c0 = cc[1];
    double zo = 1.0 / (299792458.0 * sqrt(c * c0));
    printf("%.2f %.2f %.3f\n", 2 * zo, zo, c / c0);
    return 0;
}
