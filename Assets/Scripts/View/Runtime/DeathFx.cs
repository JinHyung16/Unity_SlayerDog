using System.Collections.Generic;
using UnityEngine;
using Jinhyeong_Common;

namespace Jinhyeong_View
{
    // 죽은 자리에서 죽음 프레임을 한 번 보여 주고 사라지는 그림. 꺼진 것을 다시 쓴다
    public class DeathFx : BaseBehaviour
    {
        private static readonly List<DeathFx> _pool = new List<DeathFx>(32);
        private static readonly int FlashId = Shader.PropertyToID("_Flash");
        private static MaterialPropertyBlock _mpb;

        private SpriteRenderer _renderer;
        private Sprite[] _frames;
        private Color _color;
        private float _time;

        public static void Spawn(SpriteRenderer source, Sprite[] frames, Vector3 scale)
        {
            if (source == null || frames == null || frames.Length == 0)
                return;

            DeathFx fx = Rent();
            fx.transform.SetPositionAndRotation(source.transform.position, source.transform.rotation);
            fx.transform.localScale = scale;

            SpriteRenderer r = fx._renderer;
            r.sharedMaterial = source.sharedMaterial;
            r.sortingLayerID = source.sortingLayerID;
            r.sortingOrder = source.sortingOrder;
            r.color = source.color;

            // 엘리트 · 종류 색은 남기고 피격 번쩍임만 끈다
            if (_mpb == null)
                _mpb = new MaterialPropertyBlock();
            source.GetPropertyBlock(_mpb);
            _mpb.SetFloat(FlashId, 0f);
            r.SetPropertyBlock(_mpb);

            fx._frames = frames;
            fx._color = source.color;
            fx._time = 0f;
            r.sprite = frames[0];
            fx.gameObject.SetActive(true);
        }

        private static DeathFx Rent()
        {
            for (int i = _pool.Count - 1; i >= 0; i--)
            {
                // 씬이 다시 열리면 지난 시체는 이미 파괴돼 있다
                if (_pool[i] == null)
                    _pool.RemoveAt(i);
                else if (_pool[i].gameObject.activeSelf == false)
                    return _pool[i];
            }
            GameObject go = new GameObject("DeathFx");
            DeathFx fx = go.AddComponent<DeathFx>();
            fx._renderer = go.AddComponent<SpriteRenderer>();
            _pool.Add(fx);
            return fx;
        }

        private void Update()
        {
            _time += Time.deltaTime;
            float step = CommonConfig.Combat.DeathFrameTime;
            _renderer.sprite = _frames[Mathf.Min((int)(_time / step), _frames.Length - 1)];

            float fade = (_time - step * _frames.Length) / CommonConfig.Combat.DeathFadeTime;
            if (fade >= 1f)
            {
                gameObject.SetActive(false);
                return;
            }
            Color c = _color;
            c.a *= 1f - Mathf.Clamp01(fade);
            _renderer.color = c;
        }
    }
}
