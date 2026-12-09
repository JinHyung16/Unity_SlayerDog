using UnityEngine;
using Jinhyeong_Common;
using Jinhyeong_Character;
using Jinhyeong_SkillSystem;

namespace Jinhyeong_View
{
    public enum EViewDir
    {
        Down,
        Up,
        Side
    }

    public class CharacterView : BaseBehaviour
    {
        [SerializeField] private CharacterMotor _motor;
        [SerializeField] private CharacterFacing _facing;
        [SerializeField] private SpriteRenderer _renderer;
        [SerializeField] private SpriteAnimator _animator;

        [Header("Frames")]
        [SerializeField] private Sprite[] _idle;
        [SerializeField] private Sprite[] _walk;

        [Header("Frames — 위/옆 (비우면 정면 그림을 그대로 쓴다)")]
        [SerializeField] private Sprite[] _idleUp;
        [SerializeField] private Sprite[] _walkUp;
        [SerializeField] private Sprite[] _idleSide;
        [SerializeField] private Sprite[] _walkSide;

        [SerializeField] private float _idleFps = 4f;
        [SerializeField] private float _walkFps = 10f;

        [Tooltip("이 이상 움직이면 걷기로 본다. 0 으로 두면 미세 흔들림에도 걷기가 켜진다.")]
        [SerializeField] private float _moveThreshold = 0.05f;

        [Tooltip("피격 시 잠깐 흰색으로 물들이는 시간.")]
        [SerializeField] private float _flashTime = 0.08f;

        private bool _walking;
        private float _flashUntil;
        private Damageable _damageable;
        private MaterialPropertyBlock _mpb;
        private static readonly int FlashId = Shader.PropertyToID("_Flash");

        // 피격 찌그러짐. 그림 배율(Enemy.SetArtScale)을 덮지 않게 시작할 때의 배율을 쉼 배율로 잡는다
        // shortcut: 찌그러지는 0.14초 사이에 그림 배율이 바뀌면 끝날 때 옛 배율로 돌아간다. 보스 지정이 피격 뒤로 옮겨 가면 Enemy 가 배율을 이쪽에 넘기게 바꾼다
        private bool _squashing;
        private float _squashStart;
        private Vector3 _restScale;
        private Color _baseColor = Color.white;
        private EViewDir _dir = EViewDir.Down;
        private bool _dirDirty = true;

        private const float DirBias = 1.15f;

        public SpriteRenderer Renderer { get { return _renderer; } }

        private void Awake()
        {
            if (_renderer == null)
                _renderer = GetComponentInChildren<SpriteRenderer>(true);
            if (_animator == null && _renderer != null)
                _animator = _renderer.GetComponent<SpriteAnimator>();
            if (_renderer != null)
                _baseColor = _renderer.color;
            _damageable = GetComponent<Damageable>();
        }

        protected override void OnEnabled()
        {
            if (_damageable != null)
            {
                _damageable.OnDamaged -= HandleDamaged;
                _damageable.OnDamaged += HandleDamaged;
            }
            _walking = false;
            _dir = EViewDir.Down;
            _dirDirty = true;
            _flashUntil = 0f;
            if (_renderer != null)
                _renderer.color = _baseColor;
            PlayIdle();
        }

        public void SetTint(Color c)
        {
            _baseColor = c;
            if (_renderer != null)
                _renderer.color = c;
        }

        public void SetFrameSet(Sprite[] idle, Sprite[] walk)
        {
            SetFrameSet(idle, walk, null, null);
        }

        public void SetFrameSet(Sprite[] idle, Sprite[] walk, Sprite[] idleUp, Sprite[] walkUp, Sprite[] idleSide, Sprite[] walkSide)
        {
            _idle = idle;
            _walk = walk;
            _idleUp = idleUp;
            _walkUp = walkUp;
            _idleSide = idleSide;
            _walkSide = walkSide;
            _walking = false;
            _dirDirty = true;
            PlayIdle();
        }

        public void SetFrameSet(Sprite[] idle, Sprite[] walk, Sprite[] up, Sprite[] side)
        {
            _idle = idle;
            _walk = walk;
            _idleUp = up;
            _walkUp = up;
            _idleSide = side;
            _walkSide = side;
            _walking = false;
            _dirDirty = true;
            PlayIdle();
        }

        protected override void OnDisabled()
        {
            if (_damageable != null)
                _damageable.OnDamaged -= HandleDamaged;
            // 피격 중에 죽어 풀로 돌아가도 다음 출현은 제 모양 · 제 색으로
            if (_flashUntil > 0f)
            {
                _flashUntil = 0f;
                SetFlash(0f);
            }
            EndSquash();
        }

        private void HandleDamaged(Damageable d, float amount, bool crit)
        {
            Flash();
            Squash();
        }

        public void Flash()
        {
            _flashUntil = Time.time + _flashTime;
            SetFlash(1f);
        }

        // 흰 번쩍임은 HitSprite 셰이더의 _Flash. 블록을 읽어 쓴다 — Enemy 가 넣은 색(_Color)을 지우지 않게
        private void SetFlash(float value)
        {
            if (_renderer == null)
                return;
            if (_mpb == null)
                _mpb = new MaterialPropertyBlock();
            _renderer.GetPropertyBlock(_mpb);
            _mpb.SetFloat(FlashId, value);
            _renderer.SetPropertyBlock(_mpb);
        }

        private void Squash()
        {
            if (_renderer == null)
                return;
            if (_squashing == false)
                _restScale = _renderer.transform.localScale;
            _squashing = true;
            _squashStart = Time.time;
        }

        private void TickSquash()
        {
            float k = (Time.time - _squashStart) / CommonConfig.Combat.SquashTime;
            if (k >= 1f)
            {
                EndSquash();
                return;
            }
            Vector3 s = Vector3.LerpUnclamped(CommonConfig.Combat.SquashScale, Vector3.one, Ease.OutBack(k));
            _renderer.transform.localScale = Vector3.Scale(_restScale, s);
        }

        private void EndSquash()
        {
            if (_squashing == false)
                return;
            _squashing = false;
            if (_renderer != null)
                _renderer.transform.localScale = _restScale;
        }

        private void Update()
        {
            if (_flashUntil > 0f && Time.time >= _flashUntil)
            {
                _flashUntil = 0f;
                SetFlash(0f);
            }
            if (_squashing)
                TickSquash();

            if (_motor == null)
                return;

            Vector2 axis = _motor.MoveAxis;
            bool moving = axis.sqrMagnitude > _moveThreshold * _moveThreshold;

            if (moving)
            {
                EViewDir want = DirOf(axis);
                if (want != _dir)
                {
                    _dir = want;
                    _dirDirty = true;
                }
            }

            if (moving != _walking || _dirDirty)
            {
                _walking = moving;
                _dirDirty = false;
                if (moving)
                    PlayWalk();
                else
                    PlayIdle();
            }

            if (_renderer == null)
                return;

            if (_dir == EViewDir.Side)
            {
                if (Mathf.Abs(axis.x) > 0.01f)
                    _renderer.flipX = axis.x < 0f;
            }
            else
            {
                _renderer.flipX = false;
            }
        }

        private static EViewDir DirOf(Vector2 axis)
        {
            if (Mathf.Abs(axis.y) > Mathf.Abs(axis.x) * DirBias)
                return axis.y > 0f ? EViewDir.Up : EViewDir.Down;
            return EViewDir.Side;
        }

        private Sprite[] Pick(Sprite[] up, Sprite[] side, Sprite[] down)
        {
            Sprite[] want = _dir == EViewDir.Up ? up : (_dir == EViewDir.Side ? side : down);
            return (want != null && want.Length > 0) ? want : down;
        }

        private void PlayIdle()
        {
            if (_animator == null)
                return;
            Sprite[] f = Pick(_idleUp, _idleSide, _idle);
            if (f == null || f.Length == 0)
                f = Pick(_walkUp, _walkSide, _walk);
            if (f != null && f.Length > 0)
                _animator.SetFrames(f, _idleFps, true);
        }

        private void PlayWalk()
        {
            if (_animator == null)
                return;
            Sprite[] f = Pick(_walkUp, _walkSide, _walk);
            if (f == null || f.Length == 0)
                f = Pick(_idleUp, _idleSide, _idle);
            if (f != null && f.Length > 0)
                _animator.SetFrames(f, _walkFps, true);
        }
    }
}
