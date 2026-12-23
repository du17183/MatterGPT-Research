#include <math.h>
#include <stddef.h>

/* Caller supplies the three already rounded frozen metric factors.
 * Each off-diagonal expression uses the two original multiply operations. */
void fill_metric(size_t batch, size_t dim, const double *x,
                 const int *groups, const double *coefficient, double *out) {
    for (size_t b = 0; b < batch; ++b) {
        const double *p = x + dim*b;
        double *g = out + 9*b;
        g[0] = p[groups[0]];
        g[4] = p[groups[1]];
        g[8] = p[groups[2]];
        double r0 = sqrt(g[0]), r1 = sqrt(g[4]), r2 = sqrt(g[8]);
        g[1] = g[3] = (coefficient[0]*r0)*r1;
        g[2] = g[6] = (coefficient[1]*r0)*r2;
        g[5] = g[7] = (coefficient[2]*r1)*r2;
    }
}
