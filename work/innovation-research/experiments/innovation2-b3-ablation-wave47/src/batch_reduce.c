#include <math.h>
#include <stddef.h>

/* Preserve the native order within each lane. Compiler flags forbid FMA
 * contraction and any fast-math reassociation. */
void reduce_many(size_t batch, size_t slots, size_t pairs,
                 const double *gram, const double *dist, const double *weights,
                 const double *target, const double *sig_bond, const unsigned char *bond,
                 const double *cutoffs, const double *sig_pairs,
                 const double kb, const double ku, double *out)
{
    for (size_t b = 0; b < batch; ++b) {
        double acc = 0.0;
        for (size_t k = 0; k < slots; ++k) {
            double q = gram[b * slots + k];
            double residual = pow(q - target[k], 2.0);
            if (bond[k]) {
                double clamped = q < 1.0e-10 ? 1.0e-10 : q;
                acc += residual + (4.0 * kb) * pow(sig_bond[k] / sqrt(clamped), 12.0);
            } else {
                acc += weights[k] * residual;
            }
        }
        for (size_t k = 0; k < pairs; ++k) {
            double r = dist[b * pairs + k];
            r = r < 1.0e-8 ? 1.0e-8 : r;
            if (r < cutoffs[k])
                acc += (4.0 * ku) * pow(sig_pairs[k] / r, 12.0);
        }
        out[b] = acc;
    }
}
