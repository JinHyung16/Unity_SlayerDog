using System.Collections.Generic;
using UnityEngine;
using TMPro;
using UnityEngine.UI;
using Jinhyeong_Common;
using Jinhyeong_Constellation;
using Jinhyeong_UI.Framework;

namespace Jinhyeong_UI.Lobby
{

    public class LobbySkillPanel : BasePanel, ConstellationNodeComponent.IListener
    {
        public static readonly PrefabAuto<LobbySkillPanel> PrefabAuto = new PrefabAuto<LobbySkillPanel>(PrefabPath);
        public const string PrefabPath = "UI/Lobby/SkillPanel";

        private const float TipMargin = 18f;
        private const string VignetteName = "Vignette";
        private const string VignetteSprite = "ui_tree_vignette";

        [SerializeField] private TMP_Text _hint;
        [SerializeField] private RectTransform _content;
        [SerializeField] private ConstellationEdgeGraphic _edges;
        [SerializeField] private ConstellationView _view;
        [SerializeField] private RectTransform _tooltip;
        [SerializeField] private TMP_Text _tipName;
        [SerializeField] private TMP_Text _tipDesc;
        [SerializeField] private TMP_Text _tipCost;

        private readonly List<ConstellationNodeComponent> _nodes = new List<ConstellationNodeComponent>(256);
        private readonly Dictionary<int, ConstellationNodeComponent> _byId =
            new Dictionary<int, ConstellationNodeComponent>(256);
        private readonly List<int> _path = new List<int>(24);
        private Dictionary<int, Color> _familyColor;

        private Image _tipIcon;
        private int _selected;

        protected override void Opening()
        {
            ConstellationManager.Ensure();
            _familyColor = ConstellationPalette.BuildFamilyColors();

            ConstellationManager.OnChanged -= HandleStarChanged;
            ConstellationManager.OnChanged += HandleStarChanged;

            if (_view != null)
            {
                _view.OnZoomBandChanged -= HandleZoomChanged;
                _view.OnZoomBandChanged += HandleZoomChanged;
            }

            ApplyBackdrop();
            if (_view != null)
            {
                _view.SetBounds(ConstellationManager.Graph.Extent);
            }
            BuildNodes();

            if (_edges != null)
            {
                _edges.Setup(ConstellationManager.Graph, _familyColor);
            }

            if (_view != null)
            {
                _view.FitTo(OpeningExtent());
            }

            Select(0);
            RefreshHint();
        }

        private void ApplyBackdrop()
        {
            if (_view == null || _view.TryGetComponent(out Image back) == false)
            {
                return;
            }
            UISkin.ApplySimple(back, UISkin.TreeBackdrop);
            back.color = Color.white;

            // 화면 가장자리에서 노드가 반쯤 잘려 보이지 않게 어둡게 흐린다
            if (_view.transform.Find(VignetteName) == null)
            {
                GameObject go = new GameObject(VignetteName, typeof(RectTransform), typeof(CanvasRenderer), typeof(Image));
                go.transform.SetParent(_view.transform, false);
                RectTransform rt = (RectTransform)go.transform;
                rt.anchorMin = Vector2.zero;
                rt.anchorMax = Vector2.one;
                rt.offsetMin = Vector2.zero;
                rt.offsetMax = Vector2.zero;
                Image img = go.GetComponent<Image>();
                img.raycastTarget = false;
                UISkin.ApplySimple(img, VignetteSprite);
            }

            // 어둡게 흐림은 노드 위, 금색 틀 테두리는 그 위
            Transform frame = _view.transform.Find("Outline");
            if (frame != null)
            {
                frame.SetAsLastSibling();
            }
        }

        private void SetTipIcon(ConstellationNode node)
        {
            if (_tooltip == null)
            {
                return;
            }
            if (_tipIcon == null)
            {
                GameObject go = new GameObject("TipIcon", typeof(RectTransform), typeof(CanvasRenderer), typeof(Image));
                go.transform.SetParent(_tooltip, false);
                RectTransform rt = (RectTransform)go.transform;
                rt.anchorMin = rt.anchorMax = new Vector2(0f, 1f);
                rt.pivot = new Vector2(0f, 1f);
                rt.sizeDelta = new Vector2(72f, 72f);
                rt.anchoredPosition = new Vector2(16f, -16f);
                _tipIcon = go.GetComponent<Image>();
                _tipIcon.raycastTarget = false;
                _tipIcon.preserveAspect = true;
            }
            Sprite sprite = ConstellationNodeComponent.IconOf(node);
            _tipIcon.sprite = sprite;
            _tipIcon.enabled = sprite != null;
        }

        // 처음 열 때는 전체가 아니라 코어 주변(링 0~1)을 화면에 채운다 — 전체를 맞추면 노드가 점이 되고 이름이 안 뜬다 (10-04 사용자 UX 지적).
        // 휠로 줄이면 전체가 보인다
        private static Vector2 OpeningExtent()
        {
            float[] ring = Jinhyeong_Common.CommonConfig.Constellation.RingRadius;
            float r = ring[Mathf.Min(1, ring.Length - 1)];
            Vector2 full = ConstellationManager.Graph.Extent;
            return new Vector2(Mathf.Min(full.x, r * 2f), Mathf.Min(full.y, r * 2f * Jinhyeong_Common.CommonConfig.Constellation.AspectY));
        }

        protected override void OnReShown()
        {
            ConstellationManager.Ensure();
            if (_nodes.Count == 0)
            {
                BuildNodes();
                if (_edges != null)
                {
                    _edges.Setup(ConstellationManager.Graph, _familyColor);
                }
            }
            if (_view != null)
            {
                _view.FitTo(OpeningExtent());
            }
            Select(0);
            RepaintAll();
            RefreshHint();
        }

        protected override void OnClose()
        {
            ConstellationManager.OnChanged -= HandleStarChanged;
            if (_view != null)
            {
                _view.OnZoomBandChanged -= HandleZoomChanged;
            }
            Release();
            _selected = 0;
        }

        private void BuildNodes()
        {
            Release();

            ConstellationGraph graph = ConstellationManager.Graph;
            for (int i = 0; i < graph.Nodes.Count; i++)
            {
                ConstellationNode node = graph.Nodes[i];
                ConstellationNodeComponent comp = ConstellationNodeComponent.PrefabAuto.CreateForUI(_content);
                if (comp == null)
                {
                    continue;
                }
                comp.Open(this, node, ColorOf(node));
                _nodes.Add(comp);
                _byId[node.Id] = comp;
            }
        }

        private void Release()
        {
            for (int i = 0; i < _nodes.Count; i++)
            {
                UILoader.Restore(_nodes[i]);
            }
            _nodes.Clear();
            _byId.Clear();
        }

        private Color ColorOf(ConstellationNode node)
        {
            if (_familyColor != null && _familyColor.TryGetValue((int)node.Family, out Color c))
            {
                return c;
            }
            return ConstellationPalette.CoreColor;
        }

        private void RepaintAll()
        {
            ConstellationGraph graph = ConstellationManager.Graph;
            for (int i = 0; i < _nodes.Count; i++)
            {
                ConstellationNode node = graph.Get(_nodes[i].NodeId);
                if (node == null)
                {
                    continue;
                }
                _nodes[i].Paint(node, ColorOf(node));
            }

            if (_selected != 0 && _byId.TryGetValue(_selected, out ConstellationNodeComponent picked))
            {
                picked.SetSelected(true);
            }
            if (_edges != null)
            {
                _edges.Refresh();
            }
        }

        private void RefreshHint()
        {
            if (_hint == null)
            {
                return;
            }
            _hint.text = Loc.F("Skill_Hint", "슈퍼 DNA {0} · 별 {1}/{2} · 끌어서 이동 · 휠로 확대",
                SaveData.SuperDna, ConstellationManager.OwnedCount, ConstellationManager.Graph.Nodes.Count - 1);
        }

        private void HandleZoomChanged()
        {
            PlaceTooltip();
        }

        private void HandleStarChanged()
        {
            RepaintAll();
            RefreshHint();
        }

        private void Select(int nodeId)
        {
            _selected = nodeId;

            if (nodeId == 0)
            {
                _path.Clear();
                if (_edges != null)
                {
                    _edges.SetPathPreview(null);
                }
                ShowTooltip(false);
                RepaintAll();
                return;
            }

            ConstellationNode node = ConstellationManager.Graph.Get(nodeId);
            if (node == null)
            {
                return;
            }

            bool hasPath = ConstellationManager.PathTo(nodeId, _path);
            if (_edges != null)
            {
                _edges.SetPathPreview(hasPath ? _path : null);
            }

            if (hasPath == false)
            {
                string why = ConstellationManager.IsOwned(nodeId) ? Loc.T("Skill_AlreadyOwned", "이미 열었다") : Loc.T("Skill_Unreachable", "아직 길이 닿지 않습니다");
                SetTip(node.DisplayName, node.Description, why, false);
            }
            else
            {
                int cost = ConstellationManager.PathCost(_path);
                bool afford = SaveData.SuperDna >= cost;
                string tail = afford
                    ? Loc.F("Skill_CostAfford", "별 {0}개 · DNA {1} — 한 번 더 누르면 산다", _path.Count, cost)
                    : Loc.F("Skill_CostShort", "별 {0}개 · DNA {1} — {2} 부족합니다", _path.Count, cost, cost - SaveData.SuperDna);
                SetTip(node.DisplayName, node.Description, tail, afford == false);
            }

            SetTipIcon(node);
            ShowTooltip(true);
            PlaceTooltip();
            RepaintAll();
        }

        private void SetTip(string title, string desc, string cost, bool warn)
        {
            if (_tipName != null)
            {
                _tipName.text = title;
            }
            if (_tipDesc != null)
            {
                _tipDesc.text = desc;
            }
            if (_tipCost != null)
            {
                _tipCost.text = cost;
                _tipCost.color = warn ? UIBuild.ColorWarn : UIBuild.ColorGold;
            }
        }

        private void ShowTooltip(bool on)
        {
            if (_tooltip != null)
            {
                _tooltip.gameObject.SetActive(on);
            }
        }

        // 노드 옆이 아니라 트리 화면 오른쪽 아래에 고정한다 — 화면 밖 노드를 골라도 프레임 밖으로 안 삐져나온다
        private void PlaceTooltip()
        {
            if (_tooltip == null || _view == null || _tooltip.gameObject.activeSelf == false)
            {
                return;
            }

            RectTransform area = _tooltip.parent as RectTransform;
            RectTransform viewRt = _view.transform as RectTransform;
            if (area == null || viewRt == null)
            {
                return;
            }

            Vector3[] corners = new Vector3[4];
            viewRt.GetWorldCorners(corners);
            Vector2 bottomRight = area.InverseTransformPoint(corners[3]);

            _tooltip.anchorMin = _tooltip.anchorMax = new Vector2(0.5f, 0.5f);
            _tooltip.pivot = new Vector2(1f, 0f);
            _tooltip.anchoredPosition = new Vector2(bottomRight.x - TipMargin, bottomRight.y + TipMargin);
        }

        void ConstellationNodeComponent.IListener.OnClickStarNode(int nodeId)
        {
            if (_selected != nodeId)
            {
                Select(nodeId);
                return;
            }

            if (ConstellationManager.BuyPath(nodeId) == false)
            {
                return;
            }

            Select(nodeId);
        }

        public bool DebugBuyFirstAffordable()
        {
            ConstellationGraph graph = ConstellationManager.Graph;
            for (int i = 0; i < graph.Nodes.Count; i++)
            {
                ConstellationNode node = graph.Nodes[i];
                if (ConstellationManager.CanReach(node) == false)
                {
                    continue;
                }
                if (ConstellationManager.BuyPath(node.Id))
                {
                    return true;
                }
            }
            return false;
        }

        public void DebugSelectShowcase()
        {
            ConstellationGraph graph = ConstellationManager.Graph;
            List<int> probe = new List<int>(32);
            ConstellationNode far = null;
            float best = -1f;

            for (int i = 0; i < graph.Nodes.Count; i++)
            {
                ConstellationNode n = graph.Nodes[i];
                if (n.Type == EConstellationNodeType.Core)
                {
                    continue;
                }
                if (ConstellationManager.PathTo(n.Id, probe) == false)
                {
                    continue;
                }
                float d = n.X * n.X + n.Y * n.Y;
                if (d > best)
                {
                    best = d;
                    far = n;
                }
            }
            if (far != null)
            {
                Select(far.Id);
            }
        }
    }
}
