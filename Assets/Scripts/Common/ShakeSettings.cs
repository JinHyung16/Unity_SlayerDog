using UnityEngine;

namespace Jinhyeong_Common
{
    // 화면 흔들림 세기 (접근성). 세 단계 · PlayerPrefs 에 남긴다. CameraFollow 가 흔들림 양에 곱한다
    public static class ShakeSettings
    {
        public static readonly float[] Steps = { 1f, 0.5f, 0f };

        public const int DefaultIndex = 0;

        private const string KeyIndex = "fx.shake";

        public static int Index { get; private set; } = DefaultIndex;

        public static float Strength { get { return Steps[Index]; } }

        public static string LabelOf(int i)
        {
            return Mathf.RoundToInt(Steps[Mathf.Clamp(i, 0, Steps.Length - 1)] * 100f) + "%";
        }

        public static void Load()
        {
            Index = Mathf.Clamp(PlayerPrefs.GetInt(KeyIndex, DefaultIndex), 0, Steps.Length - 1);
        }

        // 버튼 한 번에 다음 단계로 (100 → 50 → 0 → 100)
        public static void Cycle()
        {
            Index = (Index + 1) % Steps.Length;
            PlayerPrefs.SetInt(KeyIndex, Index);
            PlayerPrefs.Save();
        }
    }
}
