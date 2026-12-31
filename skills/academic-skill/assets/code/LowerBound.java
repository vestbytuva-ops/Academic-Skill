/** Precondition: values are sorted in nondecreasing order. */
public final class LowerBound {
    private LowerBound() {}

    public static int index(int[] values, int target) {
        int lo = 0;
        int hi = values.length;
        while (lo < hi) {
            int mid = lo + (hi - lo) / 2;
            if (values[mid] < target) {
                lo = mid + 1;
            } else {
                hi = mid;
            }
        }
        return lo;
    }
}
