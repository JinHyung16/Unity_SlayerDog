namespace Jinhyeong_Common
{
    public static class Ease
    {
        // 0 → 1, 중간에 1 을 약 10% 넘었다가 돌아온다. 튕겨 들어오는 팝에 쓴다
        public static float OutBack(float k)
        {
            const float c1 = 1.70158f;
            const float c3 = c1 + 1f;
            float m = k - 1f;
            return 1f + c3 * m * m * m + c1 * m * m;
        }
    }
}
